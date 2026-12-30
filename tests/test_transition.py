"""Deterministic transition tests ``T1`` to ``T7`` and edge cases."""

from __future__ import annotations

from dataclasses import replace

import pytest

from conveyor_rl.config import load_config
from conveyor_rl.state import decode_state, encode_state
from conveyor_rl.transition import transition

CONFIG = load_config()

NORD, SUD, EST, OUEST = range(4)
REFERENCE_RESET = CONFIG.counter.reset_initial
VARIANT_RESET = CONFIG.counter.reset_variant

_DELTAS = {
    NORD: (-1, 0),
    SUD: (1, 0),
    EST: (0, 1),
    OUEST: (0, -1),
}


def _step(x, y, counter, action, *, reset_value=REFERENCE_RESET, config=CONFIG):
    state = encode_state(x, y, counter)
    return transition(state, action, reset_value, config)


def _pose(result):
    return decode_state(result.next_state)


def test_t1_entry_on_a_with_zero_counter_transfers_to_b():
    result = _step(4, 1, 0, OUEST, reset_value=REFERENCE_RESET)

    assert _pose(result) == (4, 2, 2)
    assert result.next_state == encode_state(4, 2, 2)
    assert result.reward == -1
    assert result.blocked is False
    assert result.transferred is True
    assert result.terminated is False


def test_t2_entry_on_a_with_counter_one_does_not_transfer():
    result = _step(4, 1, 1, OUEST)

    assert _pose(result) == (4, 0, 0)
    assert result.reward == -1
    assert result.blocked is False
    assert result.transferred is False
    assert result.terminated is False


def test_t3_entry_on_a_with_counter_two_does_not_transfer():
    result = _step(4, 1, 2, OUEST)

    assert _pose(result) == (4, 0, 1)
    assert result.reward == -1
    assert result.blocked is False
    assert result.transferred is False
    assert result.terminated is False


def test_t4_counter_decrements_and_is_floored_at_zero():
    state = encode_state(0, 1, 2)
    expected = [
        ((0, 2), 1),
        ((0, 3), 0),
        ((0, 4), 0),
        ((0, 4), 0),
    ]

    for action, (expected_xy, expected_counter) in zip(
        (EST, EST, EST, EST), expected, strict=True
    ):
        result = transition(state, action, REFERENCE_RESET, CONFIG)
        x, y, counter = decode_state(result.next_state)
        assert (x, y) == expected_xy
        assert counter == expected_counter
        state = result.next_state


def test_t5_variant_transfer_uses_reset_value_one():
    result = _step(4, 1, 0, OUEST, reset_value=VARIANT_RESET)

    assert _pose(result) == (4, 2, 1)
    assert result.next_state == encode_state(4, 2, 1)
    assert result.reward == -1
    assert result.blocked is False
    assert result.transferred is True
    assert result.terminated is False


@pytest.mark.parametrize(
    ("start", "actions", "expected_total"),
    [
        (
            (3, 2),
            (SUD, OUEST, OUEST, OUEST, OUEST, NORD),
            14,
        ),
        (
            (0, 4),
            (SUD, OUEST, OUEST, OUEST, SUD, OUEST, SUD),
            13,
        ),
    ],
    ids=["S0-reference-6-steps", "S1-reference-7-steps"],
)
def test_t6_complete_reference_trajectory_reaches_depot(
    start, actions, expected_total
):
    state = encode_state(*start, 0)
    total_reward = 0

    for index, action in enumerate(actions):
        result = transition(state, action, REFERENCE_RESET, CONFIG)
        total_reward += result.reward
        if index < len(actions) - 1:
            assert result.terminated is False
        else:
            assert result.terminated is True
        state = result.next_state

    assert decode_state(state)[:2] == CONFIG.grid.depot
    assert total_reward == expected_total
    assert total_reward == (
        CONFIG.rewards.step * len(actions) + CONFIG.rewards.success
    )


@pytest.mark.parametrize(
    ("start", "action", "wall"),
    [
        ((2, 1), EST, (2, 2)),
        ((4, 1), NORD, (3, 1)),
        ((3, 2), EST, (3, 3)),
    ],
    ids=["wall-2-2", "wall-3-1", "wall-3-3"],
)
def test_t7_blocked_by_wall_keeps_position_and_penalizes(start, action, wall):
    dx, dy = _DELTAS[action]
    assert (start[0] + dx, start[1] + dy) == wall
    assert wall in CONFIG.grid.walls

    result = _step(*start, 2, action)

    assert _pose(result) == (*start, 1)
    assert result.blocked is True
    assert result.transferred is False
    assert result.terminated is False
    assert result.reward == -4


@pytest.mark.parametrize(
    ("start", "action"),
    [
        ((0, 2), NORD),
        ((4, 4), SUD),
        ((2, 0), OUEST),
        ((1, 4), EST),
    ],
    ids=["top", "bottom", "left", "right"],
)
def test_t7_blocked_by_grid_border_decrements_counter_and_penalizes(
    start, action
):
    result = _step(*start, 2, action)

    assert _pose(result) == (*start, 1)
    assert result.blocked is True
    assert result.transferred is False
    assert result.terminated is False
    assert result.reward == -4


@pytest.mark.parametrize(
    ("counter", "expected_counter"),
    [(2, 1), (1, 0), (0, 0)],
)
def test_blocked_step_decrements_counter_with_floor(counter, expected_counter):
    result = _step(0, 0, counter, NORD)

    assert _pose(result) == (0, 0, expected_counter)
    assert result.blocked is True
    assert result.reward == -4


@pytest.mark.parametrize(
    ("counter", "expected_counter"),
    [(0, 0), (2, 1)],
)
def test_leaving_a_decrements_counter_without_transfer(
    counter, expected_counter
):
    result = _step(4, 0, counter, EST)

    assert _pose(result) == (4, 1, expected_counter)
    assert result.blocked is False
    assert result.transferred is False
    assert result.reward == -1


def test_west_of_a_is_blocked_and_decrements_counter():
    result = _step(4, 0, 2, OUEST)

    assert _pose(result) == (4, 0, 1)
    assert result.blocked is True
    assert result.transferred is False
    assert result.reward == -4


def test_north_of_a_reaches_depot():
    result = _step(4, 0, 1, NORD)

    assert _pose(result) == (3, 0, 0)
    assert result.blocked is False
    assert result.transferred is False
    assert result.terminated is True
    assert result.reward == 19


def test_transition_reads_reward_components_from_config():
    rewards = replace(
        CONFIG.rewards,
        step=-2,
        blocked=-5,
        success=30,
        failure=-100,
    )
    config = replace(CONFIG, rewards=rewards)

    normal = _step(0, 0, 0, EST, config=config)
    blocked = _step(0, 0, 0, NORD, config=config)
    success = _step(4, 0, 1, NORD, config=config)

    assert normal.reward == -2
    assert blocked.reward == -7
    assert success.reward == 28


def test_failure_component_is_never_applied():
    allowed_rewards = {
        CONFIG.rewards.step,
        CONFIG.rewards.step + CONFIG.rewards.blocked,
        CONFIG.rewards.step + CONFIG.rewards.success,
    }
    effective_failure = CONFIG.rewards.step + CONFIG.rewards.failure
    assert effective_failure == -21

    for x in range(CONFIG.grid.n):
        for y in range(CONFIG.grid.n):
            if (x, y) in CONFIG.grid.walls or (x, y) == CONFIG.grid.depot:
                continue
            for counter in range(CONFIG.counter.max_value + 1):
                state = encode_state(x, y, counter)
                for action in range(len(CONFIG.actions)):
                    for reset_value in (REFERENCE_RESET, VARIANT_RESET):
                        result = transition(
                            state, action, reset_value, CONFIG
                        )
                        assert result.reward in allowed_rewards
                        assert result.reward != effective_failure


def test_transition_is_deterministic_and_does_not_mutate_config():
    state = encode_state(4, 1, 0)
    first = transition(state, OUEST, REFERENCE_RESET, CONFIG)
    second = transition(state, OUEST, REFERENCE_RESET, CONFIG)

    assert first == second
    assert CONFIG == load_config()


@pytest.mark.parametrize("action", [-1, 4])
def test_rejects_out_of_range_action(action):
    with pytest.raises(ValueError):
        transition(encode_state(0, 0, 0), action, REFERENCE_RESET, CONFIG)


@pytest.mark.parametrize("value", [True, False, 1.0, "1"])
def test_rejects_non_integer_action(value):
    with pytest.raises(TypeError):
        transition(encode_state(0, 0, 0), value, REFERENCE_RESET, CONFIG)


@pytest.mark.parametrize("reset_value", [-1, 3])
def test_rejects_out_of_range_reset_value(reset_value):
    with pytest.raises(ValueError):
        transition(encode_state(0, 0, 0), NORD, reset_value, CONFIG)


@pytest.mark.parametrize("value", [True, False, 1.0, "1"])
def test_rejects_non_integer_reset_value(value):
    with pytest.raises(TypeError):
        transition(encode_state(0, 0, 0), NORD, value, CONFIG)
