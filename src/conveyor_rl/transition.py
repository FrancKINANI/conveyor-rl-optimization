"""Pure single-step transition function for the conveyor gridworld."""

from __future__ import annotations

from dataclasses import dataclass
from numbers import Integral

from .config import Config
from .state import decode_state, encode_state

_ACTION_DELTAS = ((-1, 0), (1, 0), (0, 1), (0, -1))


@dataclass(frozen=True)
class TransitionResult:
    next_state: int
    reward: int
    blocked: bool
    transferred: bool
    terminated: bool


def _require_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(
            f"{name} must be an integer, got {type(value).__name__}."
        )
    return int(value)


def transition(
    state: int,
    action: int,
    reset_value: int,
    config: Config,
) -> TransitionResult:
    """Apply one action to an encoded state and return the next transition."""
    action = _require_int("action", action)
    if not 0 <= action < len(_ACTION_DELTAS):
        raise ValueError(f"action must be in [0, 3], got {action}.")

    reset_value = _require_int("reset_value", reset_value)
    max_counter = config.counter.max_value
    if not 0 <= reset_value <= max_counter:
        raise ValueError(
            f"reset_value must be in [0, {max_counter}], got {reset_value}."
        )

    n = config.grid.n
    x, y, counter = decode_state(
        state, rows=n, cols=n, counter_max=max_counter
    )
    dx, dy = _ACTION_DELTAS[action]
    target_x, target_y = x + dx, y + dy
    target = (target_x, target_y)
    blocked = not (0 <= target_x < n and 0 <= target_y < n) or (
        target in config.grid.walls
    )

    transferred = False
    if blocked:
        next_x, next_y = x, y
        next_counter = max(0, counter - 1)
    elif target == config.grid.entry and counter == 0:
        next_x, next_y = config.grid.exit
        next_counter = reset_value
        transferred = True
    else:
        next_x, next_y = target_x, target_y
        next_counter = max(0, counter - 1)

    next_state = encode_state(
        next_x,
        next_y,
        next_counter,
        rows=n,
        cols=n,
        counter_max=max_counter,
    )
    terminated = (next_x, next_y) == config.grid.depot
    reward = config.rewards.step
    if blocked:
        reward += config.rewards.blocked
    if terminated:
        reward += config.rewards.success

    return TransitionResult(
        next_state=next_state,
        reward=reward,
        blocked=blocked,
        transferred=transferred,
        terminated=terminated,
    )
