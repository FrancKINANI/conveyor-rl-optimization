"""Q-learning training loop with separate environment and action streams."""

from __future__ import annotations

import csv
import math
from collections.abc import Callable
from dataclasses import dataclass
from numbers import Integral
from pathlib import Path

import numpy as np

from .agent import (
    MODES,
    create_q_table,
    epsilon_at,
    epsilon_greedy_action,
    update_q,
)
from .config import Config, load_config
from .environment import ConveyorGridEnv
from .transition import transition

LOG_FIRST_EPISODES = 5
LOG_LAST_EPISODES = 5
JOURNAL_COLUMNS = (
    "run",
    "episode",
    "pas",
    "etat",
    "action",
    "recompense",
    "etat_suivant",
    "termine",
    "tronque",
)


@dataclass(frozen=True)
class EpisodeMetric:
    run: str
    episode: int
    mode: str
    seed: int
    epsilon: float
    total_reward: float
    length: int
    success: bool
    terminated: bool
    truncated: bool


@dataclass(frozen=True)
class TransitionRecord:
    run: str
    episode: int
    step: int
    state: int
    action: int
    reward: float
    next_state: int
    terminated: bool
    truncated: bool


@dataclass(frozen=True)
class TrainingResult:
    run_id: str
    mode: str
    seed: int
    q_table: np.ndarray
    episodes: tuple[EpisodeMetric, ...]
    transitions: tuple[TransitionRecord, ...]
    visited_states: tuple[int, ...] = ()


class TrainingCancelled(Exception):
    """Raised when a cooperative cancellation is requested during training."""


def _require_seed(seed: int) -> int:
    if isinstance(seed, bool) or not isinstance(seed, Integral):
        raise TypeError(f"seed must be an integer, got {type(seed).__name__}.")
    value = int(seed)
    if value < 0:
        raise ValueError(f"seed must be non-negative, got {value}.")
    return value


def train_q(
    mode: str,
    seed: int,
    config: Config | None = None,
    *,
    on_episode: Callable[[int, int], None] | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> TrainingResult:
    """Train one Q-table using the configured initial reset value.

    Optional ``on_episode(done, total)`` and ``cancel_check()`` callbacks allow
    a caller (the lab backend) to report progress and request cancellation
    without changing the training dynamics when they are omitted.
    """
    cfg = load_config() if config is None else config
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}.")
    seed = _require_seed(seed)
    run_id = f"{mode}_s{seed}"

    env = ConveyorGridEnv(cfg.counter.reset_initial, config=cfg)
    q_table = create_q_table(cfg)
    action_rng = np.random.default_rng(seed)
    n_episodes = cfg.q_learning.episodes
    logged_episodes = set(range(min(LOG_FIRST_EPISODES, n_episodes)))
    logged_episodes.update(
        range(max(0, n_episodes - LOG_LAST_EPISODES), n_episodes)
    )

    episodes: list[EpisodeMetric] = []
    transitions: list[TransitionRecord] = []
    visited: set[int] = set()

    for episode in range(n_episodes):
        if cancel_check is not None and cancel_check():
            raise TrainingCancelled("training cancelled")
        state, _ = env.reset(seed=seed) if episode == 0 else env.reset()
        visited.add(state)
        epsilon = epsilon_at(episode, mode, cfg)
        total_reward = 0.0
        length = 0
        terminated = False
        truncated = False

        while True:
            action = epsilon_greedy_action(q_table[state], epsilon, action_rng)
            next_state, reward, terminated, truncated, _ = env.step(action)
            visited.add(next_state)
            update_q(
                q_table,
                state,
                action,
                reward,
                next_state,
                terminated,
                cfg,
            )
            length += 1
            total_reward += reward
            if episode in logged_episodes:
                transitions.append(
                    TransitionRecord(
                        run=run_id,
                        episode=episode,
                        step=length,
                        state=state,
                        action=action,
                        reward=reward,
                        next_state=next_state,
                        terminated=terminated,
                        truncated=truncated,
                    )
                )
            state = next_state
            if terminated or truncated:
                break

        episodes.append(
            EpisodeMetric(
                run=run_id,
                episode=episode,
                mode=mode,
                seed=seed,
                epsilon=epsilon,
                total_reward=total_reward,
                length=length,
                success=terminated,
                terminated=terminated,
                truncated=truncated,
            )
        )
        if on_episode is not None:
            on_episode(episode + 1, n_episodes)

    return TrainingResult(
        run_id=run_id,
        mode=mode,
        seed=seed,
        q_table=q_table,
        episodes=tuple(episodes),
        transitions=tuple(transitions),
        visited_states=tuple(sorted(visited)),
    )


def write_transition_journal(
    path: str | Path,
    transitions: tuple[TransitionRecord, ...] | list[TransitionRecord],
) -> None:
    """Write transitions using the nine required CSV columns."""
    journal_path = Path(path)
    journal_path.parent.mkdir(parents=True, exist_ok=True)
    with journal_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(JOURNAL_COLUMNS)
        for record in transitions:
            writer.writerow(
                [
                    record.run,
                    record.episode,
                    record.step,
                    record.state,
                    record.action,
                    record.reward,
                    record.next_state,
                    "true" if record.terminated else "false",
                    "true" if record.truncated else "false",
                ]
            )


def _parse_bool(value: str, column: str, row_number: int) -> bool:
    lowered = value.strip().lower()
    if lowered in ("true", "1"):
        return True
    if lowered in ("false", "0"):
        return False
    raise ValueError(
        f"row {row_number}: {column} must be a boolean, got {value!r}."
    )


def validate_transition_journal(
    path: str | Path,
    config: Config | None = None,
) -> dict[str, int]:
    """Validate structure, ranges, continuity, replay and endings of a journal."""
    cfg = load_config() if config is None else config
    journal_path = Path(path)
    with journal_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise ValueError("journal is empty.") from exc
        if tuple(header) != JOURNAL_COLUMNS:
            raise ValueError(
                f"journal columns must be {list(JOURNAL_COLUMNS)}, got {header}."
            )
        rows: list[dict[str, str]] = []
        for line_number, raw in enumerate(reader, start=2):
            if len(raw) != len(JOURNAL_COLUMNS):
                raise ValueError(
                    f"row {line_number}: expected {len(JOURNAL_COLUMNS)} fields."
                )
            if any(field.strip() == "" for field in raw):
                raise ValueError(f"row {line_number}: missing field.")
            rows.append(dict(zip(JOURNAL_COLUMNS, raw, strict=True)))

    if not rows:
        raise ValueError("journal has no transition rows.")

    seen_keys: set[tuple[str, int, int]] = set()
    groups: dict[tuple[str, int], list[dict[str, object]]] = {}
    for offset, raw in enumerate(rows, start=2):
        try:
            run = raw["run"]
            episode = int(raw["episode"])
            step = int(raw["pas"])
            state = int(raw["etat"])
            action = int(raw["action"])
            reward = float(raw["recompense"])
            next_state = int(raw["etat_suivant"])
        except ValueError as exc:
            raise ValueError(f"row {offset}: invalid numeric field.") from exc
        if episode < 0 or step < 1:
            raise ValueError(f"row {offset}: invalid episode or step.")
        if not 0 <= state <= 74 or not 0 <= next_state <= 74:
            raise ValueError(f"row {offset}: state out of range.")
        if not 0 <= action <= 3:
            raise ValueError(f"row {offset}: action out of range.")
        if not math.isfinite(reward):
            raise ValueError(f"row {offset}: reward must be finite.")
        terminated = _parse_bool(raw["termine"], "termine", offset)
        truncated = _parse_bool(raw["tronque"], "tronque", offset)
        key = (run, episode, step)
        if key in seen_keys:
            raise ValueError(f"duplicate journal key {key}.")
        seen_keys.add(key)
        groups.setdefault((run, episode), []).append(
            {
                "episode": episode,
                "step": step,
                "state": state,
                "action": action,
                "reward": reward,
                "next_state": next_state,
                "terminated": terminated,
                "truncated": truncated,
            }
        )

    start_states = {
        (x * cfg.grid.n + y) * (cfg.counter.max_value + 1)
        + cfg.counter.initial
        for x, y in cfg.grid.starts
    }

    for (run, episode), records in groups.items():
        records.sort(key=lambda item: int(item["step"]))
        expected_step = 1
        previous_next_state: int | None = None
        for index, record in enumerate(records):
            if int(record["step"]) != expected_step:
                raise ValueError(
                    f"{run} episode {episode}: step sequence is not contiguous."
                )
            expected_step += 1
            state = int(record["state"])
            action = int(record["action"])
            if previous_next_state is not None and state != previous_next_state:
                raise ValueError(
                    f"{run} episode {episode}: transition continuity broken."
                )
            if index == 0 and state not in start_states:
                raise ValueError(
                    f"{run} episode {episode}: first state is not a start state."
                )
            result = transition(
                state,
                action,
                cfg.counter.reset_initial,
                cfg,
            )
            if result.next_state != record["next_state"]:
                raise ValueError(
                    f"{run} episode {episode} step {record['step']}: next_state replay mismatch."
                )
            if not math.isclose(
                float(result.reward), float(record["reward"]), abs_tol=1e-9
            ):
                raise ValueError(
                    f"{run} episode {episode} step {record['step']}: reward replay mismatch."
                )
            if bool(record["terminated"]) != result.terminated:
                raise ValueError(
                    f"{run} episode {episode} step {record['step']}: terminated replay mismatch."
                )
            expected_truncated = (
                not result.terminated
                and int(record["step"]) == cfg.episode.max_steps
            )
            if bool(record["truncated"]) != expected_truncated:
                raise ValueError(
                    f"{run} episode {episode} step {record['step']}: truncated replay mismatch."
                )
            is_last = index == len(records) - 1
            if not is_last and (record["terminated"] or record["truncated"]):
                raise ValueError(
                    f"{run} episode {episode}: episode continues after an end flag."
                )
            previous_next_state = int(record["next_state"])
        last = records[-1]
        if not (last["terminated"] or last["truncated"]):
            raise ValueError(
                f"{run} episode {episode}: missing final termination or truncation flag."
            )
        if last["terminated"] == last["truncated"]:
            raise ValueError(
                f"{run} episode {episode}: end flags must be exclusive."
            )

    return {
        "rows": len(rows),
        "episodes": len(groups),
        "runs": len({run for run, _ in groups}),
    }
