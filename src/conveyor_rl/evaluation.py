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


def _validate_policy_call(
    policy: str,
    reset_value: int,
    cfg: Config,
    q_table: np.ndarray | None,
) -> None:
    if policy not in POLICIES:
        raise ValueError(f"policy must be one of {POLICIES}, got {policy!r}.")
    scenario_name(reset_value, cfg)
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


def _fresh_evaluation_rng(
    policy: str,
    training_seed: int,
    cfg: Config,
) -> np.random.Generator:
    if policy == "aleatoire":
        return np.random.default_rng(
            cfg.evaluation.action_stream_offset + training_seed
        )
    return np.random.default_rng(
        cfg.evaluation.tiebreak_stream_offset + training_seed
    )


def _run_evaluation_episode(
    *,
    env: ConveyorGridEnv,
    policy: str,
    reset_value: int,
    training_seed: int,
    q_table: np.ndarray | None,
    cfg: Config,
    evaluation_seed: int,
    scenario: str,
    rng: np.random.Generator,
    start_index: int | None,
    record_transitions: bool,
) -> EvaluationEpisode:
    options = None if start_index is None else {"start_index": start_index}
    state, info = env.reset(seed=evaluation_seed, options=options)
    actual_start = int(info["start_index"])
    total_reward = 0.0
    length = 0
    transitions: list[EvaluationTransition] = []
    terminated = False
    truncated = False
    n_actions = len(cfg.actions)

    while True:
        if policy == "aleatoire":
            action = int(rng.integers(n_actions))
        else:
            assert q_table is not None
            action = greedy_action(q_table[state], rng)
        next_state, reward, terminated, truncated, step_info = env.step(action)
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

    return EvaluationEpisode(
        policy=policy,
        scenario=scenario,
        reset_value=reset_value,
        training_seed=training_seed,
        evaluation_seed=evaluation_seed,
        start_index=actual_start,
        success=terminated,
        total_reward=total_reward,
        length=length,
        terminated=terminated,
        truncated=truncated,
        transitions=tuple(transitions),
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
    _validate_policy_call(policy, reset_value, cfg, q_table)
    scenario = scenario_name(reset_value, cfg)
    env = ConveyorGridEnv(reset_value, config=cfg)
    rng = _fresh_evaluation_rng(policy, training_seed, cfg)
    episodes: list[EvaluationEpisode] = []

    for evaluation_seed in cfg.evaluation.seeds:
        episodes.append(
            _run_evaluation_episode(
                env=env,
                policy=policy,
                reset_value=reset_value,
                training_seed=training_seed,
                q_table=q_table,
                cfg=cfg,
                evaluation_seed=evaluation_seed,
                scenario=scenario,
                rng=rng,
                start_index=None,
                record_transitions=record_transitions,
            )
        )

    return tuple(episodes)


def replay_episode(
    policy: str,
    reset_value: int,
    training_seed: int,
    evaluation_seed: int,
    q_table: np.ndarray | None = None,
    config: Config | None = None,
    start_index: int | None = None,
) -> EvaluationEpisode:
    """Replay one evaluation episode deterministically for a given seed.

    The evaluation random stream is advanced through the configured seeds
    preceding ``evaluation_seed`` so the replayed trajectory matches exactly
    the episode produced by :func:`evaluate_policy`. When ``start_index`` is
    provided, the target episode is forced to start at that configured start
    while keeping the same policy and random stream; the preceding streams are
    unchanged.
    """
    cfg = load_config() if config is None else config
    _validate_policy_call(policy, reset_value, cfg, q_table)
    if isinstance(evaluation_seed, bool) or not isinstance(
        evaluation_seed, (int, np.integer)
    ):
        raise ValueError("evaluation_seed must be an integer.")
    evaluation_seed = int(evaluation_seed)
    if evaluation_seed not in cfg.evaluation.seeds:
        raise ValueError(
            f"evaluation_seed must be one of the configured seeds, got {evaluation_seed}."
        )
    if start_index is not None:
        if isinstance(start_index, bool) or not isinstance(
            start_index, (int, np.integer)
        ):
            raise ValueError("start_index must be an integer.")
        start_index = int(start_index)
        if not 0 <= start_index < len(cfg.grid.starts):
            raise ValueError(
                f"start_index must be in [0, {len(cfg.grid.starts) - 1}], "
                f"got {start_index}."
            )

    scenario = scenario_name(reset_value, cfg)
    env = ConveyorGridEnv(reset_value, config=cfg)
    rng = _fresh_evaluation_rng(policy, training_seed, cfg)
    target_index = cfg.evaluation.seeds.index(evaluation_seed)
    episode: EvaluationEpisode | None = None
    for index, seed in enumerate(cfg.evaluation.seeds):
        is_target = index == target_index
        episode = _run_evaluation_episode(
            env=env,
            policy=policy,
            reset_value=reset_value,
            training_seed=training_seed,
            q_table=q_table,
            cfg=cfg,
            evaluation_seed=seed,
            scenario=scenario,
            rng=rng,
            start_index=start_index if is_target else None,
            record_transitions=is_target,
        )
        if is_target:
            return episode
    raise RuntimeError("unreachable: evaluation_seed was validated.")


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
