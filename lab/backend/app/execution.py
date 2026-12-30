"""Service d'exécution indépendant : entraînement, évaluation et artéfacts.

Ce module ne dépend ni de FastAPI ni du cycle de vie des jobs (threads,
annulation, statuts). Il reçoit des instantanés immuables et des callbacks
optionnels de progression/annulation, exécute le moteur partagé et persiste
les artéfacts via le repository.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Any, Callable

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
)
from app.repository import RunRepository

MOVING_AVERAGE_WINDOW = 50
FINAL_WINDOW = 100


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
        train_seeds=tuple(
            int(seed) for seed in training_snapshot["graines_entrainement"]
        ),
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
            None if not math.isfinite(float(steps)) else float(steps)
        ),
        "truncation_rate": float(summary["truncation_rate"]),
    }


def _moving_average(values: np.ndarray, window: int) -> list[float]:
    cumulative = np.concatenate(([0.0], np.cumsum(values)))
    result: list[float] = []
    for index in range(values.size):
        start = max(0, index - window + 1)
        result.append(
            float(
                (cumulative[index + 1] - cumulative[start]) / (index + 1 - start)
            )
        )
    return result


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


class RunExecutionService:
    """Exécute un run complet et écrit ses artéfacts dans le repository."""

    def __init__(self, repository: RunRepository) -> None:
        self.repository = repository

    def execute(
        self,
        run_id: str,
        *,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
        exploration_mode: str,
        seed: int,
        on_episode: Callable[[int, int], None] | None = None,
        cancel_check: Callable[[], bool] | None = None,
    ) -> None:
        def cancelled() -> bool:
            return cancel_check is not None and bool(cancel_check())

        cfg = build_engine_config(config_snapshot, training_snapshot)
        result = train_q(
            exploration_mode,
            seed,
            cfg,
            on_episode=on_episode,
            cancel_check=cancel_check,
        )
        if cancelled():
            raise TrainingCancelled("training cancelled")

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
                if cancelled():
                    raise TrainingCancelled("training cancelled")

        metrics_payload = self._build_metrics(
            run_id,
            result,
            seed,
            training_snapshot,
            scenarios,
        )
        self._write_artifacts(
            run_id,
            config_snapshot=config_snapshot,
            training_snapshot=training_snapshot,
            exploration_mode=exploration_mode,
            seed=seed,
            result=result,
            evaluation_rows=evaluation_rows,
            evaluation_episodes=evaluation_episodes,
            metrics_payload=metrics_payload,
        )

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
                "final_success_rate": float(np.mean(successes[-final_window:])),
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
        run_id: str,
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
        repository = self.repository
        repository.write_json_artifact(run_id, "config.json", config_snapshot)
        repository.write_json_artifact(
            run_id,
            "training.json",
            {
                "run_id": run_id,
                "exploration_mode": exploration_mode,
                "seed": int(seed),
                "engine_version": ENGINE_VERSION,
                "parametres": training_snapshot,
            },
        )
        repository.write_q_table(run_id, result.q_table)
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
        repository.write_csv_artifact(
            run_id,
            "episodes.csv",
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
        repository.write_journal_artifact(run_id, result.transitions)
        repository.write_csv_artifact(
            run_id,
            "evaluation_episodes.csv",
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
        repository.write_csv_artifact(
            run_id,
            "evaluation_metrics.csv",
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
        repository.write_json_artifact(run_id, "metrics.json", metrics_payload)
