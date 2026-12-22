"""State encoding utilities for the conveyor gridworld.

The environment state is represented by:
    state = (position * (counter_max + 1)) + counter

where:
    position = x * cols + y

with x the row index (0..rows-1) and y the column index (0..cols-1).

The functions in this module are pure: they do not modify any environment
state and do not depend on Gymnasium or NumPy.
"""

from __future__ import annotations

from numbers import Integral


def _require_int(name: str, value: object) -> int:
    """Return value as a Python int, rejecting booleans and non-integers."""
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise TypeError(f"{name} must be an integer, got {type(value).__name__}.")
    return int(value)


def _validate_grid_size(rows: int, cols: int) -> tuple[int, int]:
    rows = _require_int("rows", rows)
    cols = _require_int("cols", cols)

    if rows <= 0:
        raise ValueError("rows must be greater than 0.")
    if cols <= 0:
        raise ValueError("cols must be greater than 0.")

    return rows, cols


def _validate_dimensions(rows: int, cols: int, counter_max: int) -> tuple[int, int, int]:
    rows, cols = _validate_grid_size(rows, cols)
    counter_max = _require_int("counter_max", counter_max)

    if counter_max < 0:
        raise ValueError("counter_max must be greater than or equal to 0.")

    return rows, cols, counter_max


def encode_position(x: int, y: int, *, rows: int = 5, cols: int = 5) -> int:
    """Convert a grid coordinate (x=row, y=col) into a linear position index."""
    x = _require_int("x", x)
    y = _require_int("y", y)
    rows, cols = _validate_grid_size(rows, cols)

    if not 0 <= x < rows:
        raise ValueError(f"x must be in [0, {rows - 1}], got {x}.")
    if not 0 <= y < cols:
        raise ValueError(f"y must be in [0, {cols - 1}], got {y}.")

    return x * cols + y


def decode_position(position: int, *, rows: int = 5, cols: int = 5) -> tuple[int, int]:
    """Convert a linear position index into (x=row, y=col)."""
    position = _require_int("position", position)
    rows, cols = _validate_grid_size(rows, cols)

    if not 0 <= position < rows * cols:
        raise ValueError(
            f"position must be in [0, {rows * cols - 1}], got {position}."
        )

    return divmod(position, cols)


def encode_state(
    x: int,
    y: int,
    counter: int,
    *,
    rows: int = 5,
    cols: int = 5,
    counter_max: int = 2,
) -> int:
    """Encode (x=row, y=col, counter) as one discrete integer state."""
    rows, cols, counter_max = _validate_dimensions(rows, cols, counter_max)
    x = _require_int("x", x)
    y = _require_int("y", y)
    counter = _require_int("counter", counter)

    if not 0 <= counter <= counter_max:
        raise ValueError(
            f"counter must be in [0, {counter_max}], got {counter}."
        )

    position = encode_position(x, y, rows=rows, cols=cols)
    return position * (counter_max + 1) + counter


def decode_state(
    state: int,
    *,
    rows: int = 5,
    cols: int = 5,
    counter_max: int = 2,
) -> tuple[int, int, int]:
    """Decode an integer state into (x=row, y=col, counter)."""
    rows, cols, counter_max = _validate_dimensions(rows, cols, counter_max)
    state = _require_int("state", state)

    n_states = rows * cols * (counter_max + 1)
    if not 0 <= state < n_states:
        raise ValueError(f"state must be in [0, {n_states - 1}], got {state}.")

    position, counter = divmod(state, counter_max + 1)
    x, y = decode_position(position, rows=rows, cols=cols)
    return x, y, counter


def get_state_space_size(
    *, rows: int = 5, cols: int = 5, counter_max: int = 2
) -> int:
    """Return the total number of encoded states, including wall positions."""
    rows, cols, counter_max = _validate_dimensions(rows, cols, counter_max)
    return rows * cols * (counter_max + 1)
