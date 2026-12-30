"""Evaluation of frozen greedy policies and the random baseline."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .agent import greedy_action
from .config import Config, load_config
from .environment import ConveyorGridEnv
from .state import get_state_space_size

POLICIES = ("aleatoire", "fixe", "decroissant")


@dataclass(frozen=True)
class EvaluationTransition:
    step: int
    state: int
    action: int
    reward: float
    next_state: int
    terminated: bool
    truncated: bool
    blocked: bool
    transferred: bool


@dataclass(frozen=True)
class EvaluationEpisode:
    policy: str
    scenario: str
    reset_value: int
    training_seed: int
    evaluation_seed: int
    start_index: int
    success: bool
    total_reward: float
    length: int
    terminated: bool
    truncated: bool
    transitions: tuple[EvaluationTransition, ...] = ()


def scenario_name(reset_value: int, config: Config | None = None) -> str:
    """Return the canonical scenario name for a reset value."""
    cfg = load_config() if config is None else config
    if reset_value == cfg.counter.reset_initial:
        return "reference"
    if reset_value == cfg.counter.reset_variant:
        return "variante"
    raise ValueError(
        f"reset_value must be {cfg.counter.reset_initial} or "
        f"{cfg.counter.reset_variant}, got {reset_value}."
    )


def evaluate_policy(
    policy: str,
    reset_value: int,
    training_seed: int,
    q_table: np.ndarray | None = None,
    config: Config | None = None,
    record_transitions: bool = False,
) -> tuple[EvaluationEpisode, ...]:
    """Evaluate one policy on the configured evaluation seeds.

    Learned policies use greedy selection with a fresh tie-breaking stream
    ``tiebreak_stream_offset + training_seed``. The random baseline uses a
    separate fresh stream ``action_stream_offset + training_seed``.
    """
    cfg = load_config() if config is None else config
    if policy not in POLICIES:
        raise ValueError(f"policy must be one of {POLICIES}, got {policy!r}.")
    scenario = scenario_name(reset_value, cfg)
    if policy != "aleatoire":
        if q_table is None:
            raise ValueError("q_table is required for a learned policy.")
        expected_shape = (
            get_state_space_size(
                rows=cfg.grid.n,
                cols=cfg.grid.n,
                counter_max=cfg.counter.max_value,
            ),
            len(cfg.actions),
        )
        if q_table.shape != expected_shape:
            raise ValueError(
                f"q_table must have shape {expected_shape}, got {q_table.shape}."
            )

    env = ConveyorGridEnv(reset_value, config=cfg)
    if policy == "aleatoire":
        rng = np.random.default_rng(
            cfg.evaluation.action_stream_offset + training_seed
        )
    else:
        rng = np.random.default_rng(
            cfg.evaluation.tiebreak_stream_offset + training_seed
        )
    n_actions = len(cfg.actions)
    episodes: list[EvaluationEpisode] = []

    for evaluation_seed in cfg.evaluation.seeds:
        state, info = env.reset(seed=evaluation_seed)
        start_index = int(info["start_index"])
        total_reward = 0.0
        length = 0
        transitions: list[EvaluationTransition] = []
        terminated = False
        truncated = False

        while True:
            if policy == "aleatoire":
                action = int(rng.integers(n_actions))
            else:
                action = greedy_action(q_table[state], rng)
            next_state, reward, terminated, truncated, step_info = env.step(
                action
            )
            length += 1
            total_reward += reward
            if record_transitions:
                transitions.append(
                    EvaluationTransition(
                        step=length,
                        state=state,
                        action=action,
                        reward=reward,
                        next_state=next_state,
                        terminated=terminated,
                        truncated=truncated,
                        blocked=bool(step_info["blocked"]),
                        transferred=bool(step_info["transferred"]),
                    )
                )
            state = next_state
            if terminated or truncated:
                break

        episodes.append(
            EvaluationEpisode(
                policy=policy,
                scenario=scenario,
                reset_value=reset_value,
                training_seed=training_seed,
                evaluation_seed=evaluation_seed,
                start_index=start_index,
                success=terminated,
                total_reward=total_reward,
                length=length,
                terminated=terminated,
                truncated=truncated,
                transitions=tuple(transitions),
            )
        )

    return tuple(episodes)


def summarize(episodes: tuple[EvaluationEpisode, ...] | list[EvaluationEpisode]) -> dict:
    """Compute success rate, mean return, successful length and truncation rate."""
    episode_list = list(episodes)
    if not episode_list:
        raise ValueError("episodes must not be empty.")
    successes = [episode for episode in episode_list if episode.success]
    return {
        "episodes": len(episode_list),
        "success_rate": len(successes) / len(episode_list),
        "mean_return": float(
            np.mean([episode.total_reward for episode in episode_list])
        ),
        "mean_steps_success": (
            float(np.mean([episode.length for episode in successes]))
            if successes
            else math.nan
        ),
        "truncation_rate": sum(
            1 for episode in episode_list if episode.truncated
        )
        / len(episode_list),
    }
