"""Breadth-first search over the encoded conveyor state space."""

from __future__ import annotations

from collections import deque

from .config import Config
from .state import decode_state, encode_state
from .transition import transition


def bfs_distances(
    start_index: int,
    reset_value: int,
    config: Config,
) -> dict[int, int]:
    """Return shortest distances from a configured start to every reachable state.

    Depot states are terminal and are included but not expanded.
    """
    start_x, start_y = config.grid.starts[start_index]
    n = config.grid.n
    counter_max = config.counter.max_value
    start_state = encode_state(
        start_x,
        start_y,
        config.counter.initial,
        rows=n,
        cols=n,
        counter_max=counter_max,
    )
    distances = {start_state: 0}
    queue = deque([start_state])

    while queue:
        state = queue.popleft()
        x, y, _ = decode_state(
            state, rows=n, cols=n, counter_max=counter_max
        )
        if (x, y) == config.grid.depot:
            continue
        for action in range(len(config.actions)):
            next_state = transition(
                state, action, reset_value, config
            ).next_state
            if next_state not in distances:
                distances[next_state] = distances[state] + 1
                queue.append(next_state)

    return distances


def shortest_distance_to_depot(
    start_index: int,
    reset_value: int,
    config: Config,
) -> int | None:
    """Return the shortest number of steps to the depot, or ``None`` if unreachable."""
    distances = bfs_distances(start_index, reset_value, config)
    n = config.grid.n
    counter_max = config.counter.max_value
    return min(
        (
            distance
            for state, distance in distances.items()
            if decode_state(
                state, rows=n, cols=n, counter_max=counter_max
            )[:2]
            == config.grid.depot
        ),
        default=None,
    )
