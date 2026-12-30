"""Tabular Q-learning agents: action selection, schedules and updates."""

from __future__ import annotations

from numbers import Integral
from typing import Literal

import numpy as np

from .config import Config, load_config
from .state import get_state_space_size

Mode = Literal["fixe", "decroissant"]
MODES: tuple[Mode, ...] = ("fixe", "decroissant")


def _require_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer, got {type(value).__name__}.")
    return int(value)


def _require_epsilon(epsilon: float) -> float:
    if isinstance(epsilon, bool) or not isinstance(epsilon, (int, float)):
        raise TypeError(f"epsilon must be a number, got {type(epsilon).__name__}.")
    value = float(epsilon)
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"epsilon must be in [0, 1], got {value}.")
    return value


def create_q_table(config: Config | None = None) -> np.ndarray:
    """Create the direct ``(75, 4)`` Q-table initialised to zeros."""
    cfg = load_config() if config is None else config
    n_states = get_state_space_size(
        rows=cfg.grid.n,
        cols=cfg.grid.n,
        counter_max=cfg.counter.max_value,
    )
    return np.zeros((n_states, len(cfg.actions)), dtype=np.float64)


def epsilon_at(episode: int, mode: str, config: Config | None = None) -> float:
    """Return epsilon for a zero-based training episode and exploration mode."""
    cfg = load_config() if config is None else config
    episode = _require_int("episode", episode)
    if not 0 <= episode < cfg.q_learning.episodes:
        raise ValueError(
            f"episode must be in [0, {cfg.q_learning.episodes - 1}], got {episode}."
        )
    if mode == "fixe":
        return cfg.q_learning.epsilon_fixed
    if mode == "decroissant":
        if cfg.q_learning.episodes == 1:
            return cfg.q_learning.epsilon_start
        if episode == 0:
            return cfg.q_learning.epsilon_start
        if episode == cfg.q_learning.episodes - 1:
            return cfg.q_learning.epsilon_end
        fraction = episode / (cfg.q_learning.episodes - 1)
        return (
            cfg.q_learning.epsilon_start
            + (cfg.q_learning.epsilon_end - cfg.q_learning.epsilon_start) * fraction
        )
    raise ValueError(f"mode must be one of {MODES}, got {mode!r}.")


def greedy_actions(q_values: np.ndarray) -> tuple[int, ...]:
    """Return all maximising action indices of one state."""
    values = np.asarray(q_values, dtype=np.float64)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("q_values must be a non-empty 1D array.")
    if not np.all(np.isfinite(values)):
        raise ValueError("q_values must be finite.")
    maximisers = np.flatnonzero(values == values.max())
    return tuple(int(index) for index in maximisers)


def greedy_action(q_values: np.ndarray, rng: np.random.Generator) -> int:
    """Choose uniformly among all maximising actions of one state."""
    return int(rng.choice(greedy_actions(q_values)))


def epsilon_greedy_action(
    q_values: np.ndarray,
    epsilon: float,
    rng: np.random.Generator,
) -> int:
    """Select an action by epsilon-greedy with uniform random tie-breaking."""
    values = np.asarray(q_values, dtype=np.float64)
    if values.ndim != 1 or values.size == 0:
        raise ValueError("q_values must be a non-empty 1D array.")
    epsilon = _require_epsilon(epsilon)
    if rng.random() < epsilon:
        return int(rng.integers(values.size))
    return greedy_action(values, rng)


def q_learning_target(
    q_table: np.ndarray,
    reward: float,
    next_state: int,
    terminated: bool,
    gamma: float,
) -> float:
    """Compute the Q-learning target without bootstrapping on termination."""
    if terminated:
        return float(reward)
    return float(reward) + float(gamma) * float(np.max(q_table[next_state]))


def update_q(
    q_table: np.ndarray,
    state: int,
    action: int,
    reward: float,
    next_state: int,
    terminated: bool,
    config: Config | None = None,
) -> float:
    """Apply one in-place Q-learning update and return the updated value.

    A truncated step is not terminal, so the caller passes ``terminated=False``
    and the bootstrap on ``next_state`` is kept.
    """
    cfg = load_config() if config is None else config
    target = q_learning_target(
        q_table,
        reward,
        next_state,
        terminated,
        cfg.q_learning.gamma,
    )
    current = float(q_table[state, action])
    updated = current + cfg.q_learning.alpha * (target - current)
    q_table[state, action] = updated
    return updated
