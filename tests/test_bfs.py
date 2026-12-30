"""BFS tests: solvability, shortest distances and reachable-state counts."""

from __future__ import annotations

from dataclasses import replace

import pytest

from conveyor_rl.config import load_config
from conveyor_rl.state import decode_state
from conveyor_rl.validation import bfs_distances, shortest_distance_to_depot

CONFIG = load_config()


@pytest.mark.parametrize(
    ("reset_value", "start_index", "expected_distance", "expected_reachable"),
    [
        (2, 0, 6, 27),
        (2, 1, 7, 27),
        (1, 0, 12, 22),
        (1, 1, 7, 22),
    ],
    ids=[
        "reference-S0",
        "reference-S1",
        "variant-S0",
        "variant-S1",
    ],
)
def test_bfs_distances_match_reference_map(
    reset_value, start_index, expected_distance, expected_reachable
):
    distances = bfs_distances(start_index, reset_value, CONFIG)

    assert len(distances) == expected_reachable
    assert shortest_distance_to_depot(
        start_index, reset_value, CONFIG
    ) == expected_distance
    assert 6 <= expected_distance <= 16
    assert min(distances.values()) == 0

    for state, distance in distances.items():
        x, y, counter = decode_state(state)
        assert (x, y) not in CONFIG.grid.walls
        assert 0 <= counter <= CONFIG.counter.max_value
        assert distance >= 0


def test_reference_and_variant_distances_satisfy_subject_bounds():
    for start_index in range(len(CONFIG.grid.starts)):
        reference_distance = shortest_distance_to_depot(
            start_index, CONFIG.counter.reset_initial, CONFIG
        )
        variant_distance = shortest_distance_to_depot(
            start_index, CONFIG.counter.reset_variant, CONFIG
        )

        assert reference_distance is not None
        assert variant_distance is not None
        assert 6 <= reference_distance <= 16
        assert 6 <= variant_distance <= 16


@pytest.mark.parametrize("initial", [0, 1, 2])
def test_initial_counter_preserves_shortest_distances(initial):
    config = replace(
        CONFIG,
        counter=replace(CONFIG.counter, initial=initial),
    )

    assert [
        shortest_distance_to_depot(start, CONFIG.counter.reset_initial, config)
        for start in range(2)
    ] == [6, 7]
    assert [
        shortest_distance_to_depot(start, CONFIG.counter.reset_variant, config)
        for start in range(2)
    ] == [12, 7]
