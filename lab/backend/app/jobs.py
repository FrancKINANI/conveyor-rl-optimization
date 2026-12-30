"""Exécution asynchrone, progression et annulation coopérative des runs."""

from __future__ import annotations

import csv
import json
import math
import shutil
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from conveyor_rl.engine import (
    ENGINE_VERSION,
    EvaluationConfig,
    QLearningConfig,
    TrainingCancelled,
    evaluate_policy,
    lab_config_from_raw,
    summarize,
    train_q,
    write_transition_journal,
)

INTERRUPT_MESSAGE = "Run interrompu par le redémarrage du serveur."
DEFAULT_MAX_WORKERS = 2
DEFAULT_MAX_ACTIVE_RUNS = 12
MOVING_AVERAGE_WINDOW = 50
FINAL_WINDOW = 100


def _json_default(value: Any) -> Any:
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.integer):
        return int(value)
    raise TypeError(f"Valeur non sérialisable : {type(value).__name__}")


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, default=_json_default)
        + "\n",
        encoding="utf-8",
    )


def build_engine_config(
    config_snapshot: dict[str, Any],
    training_snapshot: dict[str, Any],
) -> Any:
    """Reconstruire le ``Config`` moteur depuis les instantanés persistés."""
    raw_config = config_snapshot["config"]
    base = lab_config_from_raw(raw_config, mode=raw_config.get("mode", "strict"))
    q_learning = QLearningConfig(
        alpha=float(training_snapshot["alpha"]),
        gamma=float(training_snapshot["gamma"]),
        episodes=int(training_snapshot["episodes"]),
        train_seeds=tuple(int(seed) for seed in training_snapshot["graines_entrainement"]),
        table_initialization="zeros",
        epsilon_fixed=float(training_snapshot["eps_fixe"]),
        epsilon_start=float(training_snapshot["eps_debut"]),
        epsilon_end=float(training_snapshot["eps_fin"]),
    )
    evaluation_seeds = tuple(
        int(seed) for seed in training_snapshot["graines_evaluation"]
    )
    evaluation = EvaluationConfig(
        episodes=len(evaluation_seeds),
        seeds=evaluation_seeds,
        action_stream_offset=base.evaluation.action_stream_offset,
        tiebreak_stream_offset=base.evaluation.tiebreak_stream_offset,
    )
    return replace(base, q_learning=q_learning, evaluation=evaluation)


def _clean_summary(summary: dict[str, Any]) -> dict[str, Any]:
    steps = summary["mean_steps_success"]
    return {
        "episodes": int(summary["episodes"]),
        "success_rate": float(summary["success_rate"]),
        "mean_return": float(summary["mean_return"]),
        "mean_steps_success": (
            None
            if not math.isfinite(float(steps))
            else float(steps)
        ),
        "truncation_rate": float(summary["truncation_rate"]),
    }


def _moving_average(values: np.ndarray, window: int) -> list[float]:
    cumulative = np.concatenate(([0.0], np.cumsum(values)))
    result: list[float] = []
    for index in range(values.size):
        start = max(0, index - window + 1)
        result.append(
            float((cumulative[index + 1] - cumulative[start]) / (index + 1 - start))
        )
    return result


def _write_csv(
    path: Path,
    columns: tuple[str, ...],
    rows: list[dict[str, Any]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for row in rows:
            writer.writerow(
                [
                    "" if row[column] is None else row[column]
                    for column in columns
                ]
            )


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


class RunManager:
    """File d'exécution bornée : workers threads et événements d'annulation."""

    def __init__(
        self,
        store: Any,
        *,
        max_workers: int = DEFAULT_MAX_WORKERS,
        max_active_runs: int = DEFAULT_MAX_ACTIVE_RUNS,
    ) -> None:
        self.store = store
        self.max_active_runs = int(max_active_runs)
        self._lock = threading.RLock()
        self._cancel_events: dict[str, threading.Event] = {}
        self._futures: dict[str, Future[None]] = {}
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, int(max_workers)),
            thread_name_prefix="lab-run",
        )
        self.store.recover_interrupted_runs(INTERRUPT_MESSAGE)

    def submit(
        self,
        run_id: str,
        *,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
        exploration_mode: str,
        seed: int,
    ) -> None:
        event = threading.Event()
        with self._lock:
            self._cancel_events[run_id] = event
        future = self._executor.submit(
            self._execute_run,
            run_id,
            config_snapshot,
            training_snapshot,
            exploration_mode,
            int(seed),
            event,
        )
        with self._lock:
            self._futures[run_id] = future

    def request_cancel(self, run_id: str) -> bool:
        with self._lock:
            event = self._cancel_events.get(run_id)
        if event is None:
            return False
        event.set()
        return True

    def wait_for(self, run_id: str, timeout: float | None = None) -> bool:
        """Attendre la fin du worker (utilitaire de tests et d'arrêt propre)."""
        with self._lock:
            future = self._futures.get(run_id)
        if future is None:
            return True
        try:
            future.result(timeout=timeout)
        except Exception:
            return False
        return True

    def shutdown(self, wait: bool = True) -> None:
        self._executor.shutdown(wait=wait, cancel_futures=True)

    def _execute_run(
        self,
        run_id: str,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
        exploration_mode: str,
        seed: int,
        cancel_event: threading.Event,
    ) -> None:
        run_dir = self.store.run_dir(run_id)
        try:
            if cancel_event.is_set():
                self.store.mark_cancelled(run_id)
                return
            if not self.store.mark_running(run_id):
                return
            cfg = build_engine_config(config_snapshot, training_snapshot)
            total_episodes = int(training_snapshot["episodes"])
            progress_step = max(1, total_episodes // 100)

            def on_episode(done: int, total: int) -> None:
                if done == total or done % progress_step == 0:
                    self.store.update_progress(run_id, done, total)

            def cancel_check() -> bool:
                return cancel_event.is_set()

            result = train_q(
                exploration_mode,
                seed,
                cfg,
                on_episode=on_episode,
                cancel_check=cancel_check,
            )
            if cancel_event.is_set():
                self.store.mark_cancelled(run_id)
                return

            evaluation_episodes: list[dict[str, Any]] = []
            evaluation_rows: list[dict[str, Any]] = []
            scenarios: dict[str, Any] = {}
            for scenario, reset_value in (
                ("reference", cfg.counter.reset_initial),
                ("variante", cfg.counter.reset_variant),
            ):
                scenarios[scenario] = {
                    "reset_value": int(reset_value),
                    "policies": {},
                }
                policy_inputs = (
                    ("aleatoire", "aleatoire", None),
                    (exploration_mode, exploration_mode, result.q_table),
                )
                for policy_label, engine_policy, q_table in policy_inputs:
                    episodes = evaluate_policy(
                        engine_policy,
                        reset_value,
                        seed,
                        q_table=q_table,
                        config=cfg,
                    )
                    summary = _clean_summary(summarize(episodes))
                    scenarios[scenario]["policies"][policy_label] = summary
                    evaluation_rows.append(
                        {
                            "policy": policy_label,
                            "scenario": scenario,
                            "training_seed": seed,
                            **summary,
                        }
                    )
                    for episode in episodes:
                        evaluation_episodes.append(
                            {
                                "policy": policy_label,
                                "scenario": scenario,
                                "reset_value": int(reset_value),
                                "training_seed": int(seed),
                                "evaluation_seed": int(episode.evaluation_seed),
                                "start_index": int(episode.start_index),
                                "success": _bool_text(episode.success),
                                "total_reward": episode.total_reward,
                                "length": int(episode.length),
                                "terminated": _bool_text(episode.terminated),
                                "truncated": _bool_text(episode.truncated),
                            }
                        )
            if cancel_event.is_set():
                self.store.mark_cancelled(run_id)
                return

            metrics_payload = self._build_metrics(
                run_id,
                result,
                seed,
                training_snapshot,
                scenarios,
            )
            self._write_artifacts(
                run_dir,
                config_snapshot=config_snapshot,
                training_snapshot=training_snapshot,
                exploration_mode=exploration_mode,
                seed=seed,
                result=result,
                evaluation_rows=evaluation_rows,
                evaluation_episodes=evaluation_episodes,
                metrics_payload=metrics_payload,
            )
            if cancel_event.is_set():
                shutil.rmtree(run_dir, ignore_errors=True)
                self.store.mark_cancelled(run_id)
                return
            self.store.mark_completed(run_id)
        except TrainingCancelled:
            shutil.rmtree(run_dir, ignore_errors=True)
            self.store.mark_cancelled(run_id)
        except Exception as exc:  # noqa: BLE001 - le run doit exposer son échec
            shutil.rmtree(run_dir, ignore_errors=True)
            self.store.mark_failed(run_id, f"Échec de l'exécution : {exc}")
        finally:
            with self._lock:
                self._cancel_events.pop(run_id, None)
                self._futures.pop(run_id, None)

    def _build_metrics(
        self,
        run_id: str,
        result: Any,
        seed: int,
        training_snapshot: dict[str, Any],
        scenarios: dict[str, Any],
    ) -> dict[str, Any]:
        episode_rows = [
            {
                "episode": int(episode.episode),
                "epsilon": float(episode.epsilon),
                "total_reward": float(episode.total_reward),
                "length": int(episode.length),
                "success": bool(episode.success),
                "terminated": bool(episode.terminated),
                "truncated": bool(episode.truncated),
            }
            for episode in result.episodes
        ]
        returns = np.array(
            [row["total_reward"] for row in episode_rows], dtype=np.float64
        )
        successes = np.array(
            [1.0 if row["success"] else 0.0 for row in episode_rows],
            dtype=np.float64,
        )
        count = len(episode_rows)
        final_window = min(FINAL_WINDOW, count)
        return {
            "run_id": run_id,
            "training": {
                "episodes_count": count,
                "episodes": episode_rows,
                "moving_average_window": MOVING_AVERAGE_WINDOW,
                "moving_average_success_rate": _moving_average(
                    successes, MOVING_AVERAGE_WINDOW
                ),
                "moving_average_return": _moving_average(
                    returns, MOVING_AVERAGE_WINDOW
                ),
                "final_window": final_window,
                "final_success_rate": float(
                    np.mean(successes[-final_window:])
                ),
                "final_mean_return": float(np.mean(returns[-final_window:])),
            },
            "evaluation": {
                "training_seed": int(seed),
                "seeds": [
                    int(seed_value)
                    for seed_value in training_snapshot["graines_evaluation"]
                ],
                "scenarios": scenarios,
            },
            "visited_states": [int(state) for state in result.visited_states],
        }

    def _write_artifacts(
        self,
        run_dir: Path,
        *,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
        exploration_mode: str,
        seed: int,
        result: Any,
        evaluation_rows: list[dict[str, Any]],
        evaluation_episodes: list[dict[str, Any]],
        metrics_payload: dict[str, Any],
    ) -> None:
        run_dir.mkdir(parents=True, exist_ok=True)
        _write_json(run_dir / "config.json", config_snapshot)
        _write_json(
            run_dir / "training.json",
            {
                "run_id": run_dir.name,
                "exploration_mode": exploration_mode,
                "seed": int(seed),
                "engine_version": ENGINE_VERSION,
                "parametres": training_snapshot,
            },
        )
        np.save(run_dir / "q_table.npy", result.q_table)
        train_rows = [
            {
                "run": episode.run,
                "episode": int(episode.episode),
                "mode": episode.mode,
                "seed": int(episode.seed),
                "epsilon": float(episode.epsilon),
                "total_reward": float(episode.total_reward),
                "length": int(episode.length),
                "success": _bool_text(episode.success),
                "terminated": _bool_text(episode.terminated),
                "truncated": _bool_text(episode.truncated),
            }
            for episode in result.episodes
        ]
        _write_csv(
            run_dir / "episodes.csv",
            (
                "run",
                "episode",
                "mode",
                "seed",
                "epsilon",
                "total_reward",
                "length",
                "success",
                "terminated",
                "truncated",
            ),
            train_rows,
        )
        write_transition_journal(run_dir / "transitions.csv", result.transitions)
        _write_csv(
            run_dir / "evaluation_episodes.csv",
            (
                "policy",
                "scenario",
                "reset_value",
                "training_seed",
                "evaluation_seed",
                "start_index",
                "success",
                "total_reward",
                "length",
                "terminated",
                "truncated",
            ),
            evaluation_episodes,
        )
        _write_csv(
            run_dir / "evaluation_metrics.csv",
            (
                "policy",
                "scenario",
                "training_seed",
                "episodes",
                "success_rate",
                "mean_return",
                "mean_steps_success",
                "truncation_rate",
            ),
            evaluation_rows,
        )
        _write_json(run_dir / "metrics.json", metrics_payload)
