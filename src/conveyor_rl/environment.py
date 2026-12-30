"""Gymnasium environment for the conveyor gridworld."""

from __future__ import annotations

from numbers import Integral
from typing import Any

import gymnasium as gym
from gymnasium import spaces

from .config import Config, load_config
from .state import encode_state, get_state_space_size
from .transition import transition


def _require_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer, got {type(value).__name__}.")
    return int(value)


class ConveyorGridEnv(gym.Env):
    """Deterministic 5x5 conveyor gridworld with delayed A -> B transfer."""

    metadata = {"render_modes": []}

    def __init__(
        self,
        reset_value: int | None = None,
        config: Config | None = None,
    ) -> None:
        super().__init__()
        self.config = config if config is not None else load_config()
        if reset_value is None:
            reset_value = self.config.counter.reset_initial
        reset_value = _require_int("reset_value", reset_value)
        if not 0 <= reset_value <= self.config.counter.max_value:
            raise ValueError(
                "reset_value must be in [0, "
                f"{self.config.counter.max_value}], got {reset_value}."
            )
        self.reset_value = reset_value

        n = self.config.grid.n
        counter_max = self.config.counter.max_value
        self.observation_space = spaces.Discrete(
            get_state_space_size(rows=n, cols=n, counter_max=counter_max)
        )
        self.action_space = spaces.Discrete(len(self.config.actions))
        self._state: int | None = None
        self._steps = 0

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        """Reset the episode to a start cell with the configured initial counter."""
        super().reset(seed=seed)
        starts = self.config.grid.starts
        if options is not None and "start_index" in options:
            start_index = _require_int("start_index", options["start_index"])
            if not 0 <= start_index < len(starts):
                raise ValueError(
                    f"start_index must be in [0, {len(starts) - 1}], "
                    f"got {start_index}."
                )
        else:
            start_index = int(self.np_random.integers(len(starts)))

        x, y = starts[start_index]
        n = self.config.grid.n
        self._state = encode_state(
            x,
            y,
            self.config.counter.initial,
            rows=n,
            cols=n,
            counter_max=self.config.counter.max_value,
        )
        self._steps = 0
        return self._state, {"start_index": start_index}

    def step(
        self, action: int
    ) -> tuple[int, float, bool, bool, dict[str, Any]]:
        """Apply one action and return observation, reward, flags and diagnostics."""
        if self._state is None:
            raise RuntimeError("reset() must be called before step().")
        if isinstance(action, bool) or not self.action_space.contains(action):
            raise ValueError(
                f"action must be in [0, {self.action_space.n - 1}], got {action!r}."
            )

        result = transition(
            self._state, int(action), self.reset_value, self.config
        )
        self._state = result.next_state
        self._steps += 1
        truncated = (
            not result.terminated
            and self._steps >= self.config.episode.max_steps
        )
        info = {
            "blocked": result.blocked,
            "transferred": result.transferred,
            "pas": self._steps,
        }
        return (
            result.next_state,
            float(result.reward),
            result.terminated,
            truncated,
            info,
        )
