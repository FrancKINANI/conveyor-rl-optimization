"""Tests for Q-learning: updates, exploration, tie-breaking and reproducibility."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from conveyor_rl.agent import (
    MODES,
    create_q_table,
    epsilon_at,
    epsilon_greedy_action,
    greedy_action,
    q_learning_target,
    update_q,
)
from conveyor_rl.config import load_config
from conveyor_rl.state import decode_state
from conveyor_rl.training import train_q

CONFIG = load_config()
NORD, SUD, EST, OUEST = range(4)


def test_q_table_has_direct_shape_and_zero_initialisation():
    q_table = create_q_table(CONFIG)

    assert q_table.shape == (75, 4)
    assert q_table.dtype == np.float64
    assert np.all(q_table == 0.0)


@pytest.mark.parametrize("episode", [0, 1, 749, 1499])
def test_fixed_epsilon_schedule_is_constant(episode):
    assert epsilon_at(episode, "fixe", CONFIG) == CONFIG.q_learning.epsilon_fixed


def test_decaying_epsilon_schedule_endpoints_and_linearity():
    assert epsilon_at(0, "decroissant", CONFIG) == 1.0
    assert epsilon_at(1499, "decroissant", CONFIG) == 0.05
    expected_midpoint = 1.0 + (0.05 - 1.0) * (750 / 1499)
    assert epsilon_at(750, "decroissant", CONFIG) == pytest.approx(
        expected_midpoint
    )


@pytest.mark.parametrize(
    ("episode", "mode", "error"),
    [
        (-1, "fixe", ValueError),
        (1500, "fixe", ValueError),
        (True, "fixe", TypeError),
        (0, "inconnu", ValueError),
    ],
)
def test_epsilon_at_rejects_invalid_inputs(episode, mode, error):
    with pytest.raises(error):
        epsilon_at(episode, mode, CONFIG)


def test_greedy_action_selects_unique_maximiser():
    rng = np.random.default_rng(0)
    values = np.array([1.0, 5.0, 2.0, -3.0])

    assert all(greedy_action(values, rng) == SUD for _ in range(20))


def test_greedy_action_breaks_ties_uniformly_over_all_maximisers():
    rng = np.random.default_rng(123)
    values = np.array([2.0, 7.0, 7.0, 1.0, 7.0])
    draws = [greedy_action(values, rng) for _ in range(6000)]

    assert set(draws) == {1, 2, 4}
    for action in (1, 2, 4):
        assert draws.count(action) / len(draws) == pytest.approx(1 / 3, abs=0.03)


def test_epsilon_greedy_action_epsilon_one_explores_all_actions():
    rng = np.random.default_rng(456)
    values = np.array([10.0, 0.0, 0.0, 0.0])
    draws = [epsilon_greedy_action(values, 1.0, rng) for _ in range(4000)]

    assert set(draws) == {NORD, SUD, EST, OUEST}
    for action in (NORD, SUD, EST, OUEST):
        assert draws.count(action) / len(draws) == pytest.approx(0.25, abs=0.03)


def test_epsilon_greedy_action_epsilon_zero_is_greedy_with_random_ties():
    values = np.array([1.0, 4.0, 4.0, 3.0])
    rng_a = np.random.default_rng(7)
    rng_b = np.random.default_rng(7)

    seq_a = [epsilon_greedy_action(values, 0.0, rng_a) for _ in range(200)]
    seq_b = [epsilon_greedy_action(values, 0.0, rng_b) for _ in range(200)]

    assert seq_a == seq_b
    assert all(action in (SUD, EST) for action in seq_a)
    assert set(seq_a) == {SUD, EST}


def test_epsilon_greedy_action_rejects_invalid_epsilon():
    with pytest.raises(ValueError):
        epsilon_greedy_action(np.zeros(4), 1.1, np.random.default_rng(0))
    with pytest.raises(TypeError):
        epsilon_greedy_action(np.zeros(4), True, np.random.default_rng(0))


def test_non_terminal_update_matches_hand_calculation_and_changes_one_cell():
    q_table = create_q_table(CONFIG)
    q_table[1, 2] = 5.0
    before = q_table.copy()

    updated = update_q(
        q_table,
        state=0,
        action=0,
        reward=-1.0,
        next_state=1,
        terminated=False,
        config=CONFIG,
    )

    target = -1.0 + 0.95 * 5.0
    expected = 0.0 + 0.10 * (target - 0.0)
    assert q_learning_target(q_table, -1.0, 1, False, 0.95) == pytest.approx(
        target
    )
    assert updated == pytest.approx(expected)
    assert q_table[0, 0] == pytest.approx(expected)
    changed = np.argwhere(q_table != before)
    assert changed.tolist() == [[0, 0]]


def test_terminal_update_does_not_bootstrap():
    q_table = create_q_table(CONFIG)
    next_state = 51
    q_table[next_state, :] = 100.0

    updated = update_q(
        q_table,
        state=50,
        action=NORD,
        reward=19.0,
        next_state=next_state,
        terminated=True,
        config=CONFIG,
    )

    assert q_learning_target(
        q_table, 19.0, next_state, True, 0.95
    ) == pytest.approx(19.0)
    assert updated == pytest.approx(1.9)
    assert q_table[50, NORD] == pytest.approx(1.9)
    assert np.all(q_table[next_state] == 100.0)


def test_truncated_step_keeps_bootstrap_on_next_state():
    q_table = create_q_table(CONFIG)
    q_table[2, SUD] = 4.0

    updated = update_q(
        q_table,
        state=1,
        action=EST,
        reward=-4.0,
        next_state=2,
        terminated=False,
        config=CONFIG,
    )

    target = -4.0 + 0.95 * 4.0
    assert updated == pytest.approx(0.10 * target)


def test_previous_q_value_is_used_in_incremental_update():
    q_table = create_q_table(CONFIG)
    q_table[0, 0] = 2.0
    q_table[1, 3] = 6.0

    updated = update_q(
        q_table,
        state=0,
        action=0,
        reward=-1.0,
        next_state=1,
        terminated=False,
        config=CONFIG,
    )

    target = -1.0 + 0.95 * 6.0
    assert updated == pytest.approx(2.0 + 0.10 * (target - 2.0))


def short_config(episodes=12):
    return replace(
        CONFIG,
        q_learning=replace(CONFIG.q_learning, episodes=episodes),
    )


def test_train_q_is_reproducible_and_keeps_wall_states_untouched():
    config = short_config()
    result_a = train_q("fixe", 11, config)
    result_b = train_q("fixe", 11, config)

    assert result_a.run_id == "fixe_s11"
    assert len(result_a.episodes) == 12
    assert np.array_equal(result_a.q_table, result_b.q_table)
    assert result_a.episodes == result_b.episodes
    assert result_a.transitions == result_b.transitions
    assert result_a.q_table.shape == (75, 4)
    wall_positions = {12, 16, 18}
    for state in range(75):
        x, y, _ = decode_state(state)
        if x * 5 + y in wall_positions:
            assert np.all(result_a.q_table[state] == 0.0)
    assert all(
        episode.terminated or episode.truncated for episode in result_a.episodes
    )
    assert all(
        not (episode.terminated and episode.truncated)
        for episode in result_a.episodes
    )


def test_train_q_logs_first_and_last_five_episodes_without_duplicates():
    result = train_q("decroissant", 22, short_config(episodes=12))
    logged = {record.episode for record in result.transitions}

    assert logged == {0, 1, 2, 3, 4, 7, 8, 9, 10, 11}
    for episode in sorted(logged):
        records = [r for r in result.transitions if r.episode == episode]
        assert [r.step for r in records] == list(range(1, len(records) + 1))
        assert records[-1].terminated or records[-1].truncated
        assert all(
            not (r.terminated and r.truncated) for r in records[:-1]
        )


def test_train_q_replay_matches_logged_transitions_and_updates():
    config = short_config(episodes=6)
    result = train_q("fixe", 33, config)
    q_replay = create_q_table(CONFIG)

    for record in result.transitions:
        expected_target = (
            record.reward
            if record.terminated
            else record.reward
            + config.q_learning.gamma * np.max(q_replay[record.next_state])
        )
        expected_value = q_replay[record.state, record.action] + (
            config.q_learning.alpha
            * (expected_target - q_replay[record.state, record.action])
        )
        q_replay[record.state, record.action] = expected_value

    assert np.array_equal(q_replay, result.q_table)


def test_train_q_rejects_invalid_mode_and_seed():
    config = short_config(episodes=2)
    with pytest.raises(ValueError):
        train_q("inconnu", 11, config)
    with pytest.raises(ValueError):
        train_q("fixe", -1, config)
    with pytest.raises(TypeError):
        train_q("fixe", True, config)


def test_modes_are_exposed():
    assert MODES == ("fixe", "decroissant")
