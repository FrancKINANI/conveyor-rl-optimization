"""Tests for the Gymnasium environment and episode endings ``T8`` / ``T9``."""

from __future__ import annotations

from dataclasses import replace

import gymnasium as gym
import pytest
from gymnasium.utils.env_checker import check_env

from conveyor_rl.config import load_config
from conveyor_rl.environment import ConveyorGridEnv
from conveyor_rl.state import decode_state, encode_state

CONFIG = load_config()
NORD, SUD, EST, OUEST = range(4)
REFERENCE_RESET = CONFIG.counter.reset_initial
VARIANT_RESET = CONFIG.counter.reset_variant


def test_environment_spaces_and_gymnasium_contract():
    env = ConveyorGridEnv(REFERENCE_RESET)

    assert isinstance(env, gym.Env)
    assert env.observation_space == gym.spaces.Discrete(75)
    assert env.action_space == gym.spaces.Discrete(4)
    check_env(env)


@pytest.mark.parametrize("start_index", [0, 1])
def test_reset_forced_start_uses_initial_counter(start_index):
    env = ConveyorGridEnv(REFERENCE_RESET)

    obs, info = env.reset(options={"start_index": start_index})

    x, y = CONFIG.grid.starts[start_index]
    assert obs == encode_state(x, y, CONFIG.counter.initial)
    assert info == {"start_index": start_index}


def test_reset_random_start_is_deterministic_and_shared():
    env_a = ConveyorGridEnv(REFERENCE_RESET)
    env_b = ConveyorGridEnv(REFERENCE_RESET)

    for seed in range(101, 201):
        obs_a, info_a = env_a.reset(seed=seed)
        obs_b, info_b = env_b.reset(seed=seed)

        assert obs_a == obs_b
        assert info_a == info_b
        start_index = info_a["start_index"]
        assert start_index in (0, 1)
        x, y = CONFIG.grid.starts[start_index]
        assert obs_a == encode_state(x, y, CONFIG.counter.initial)


def test_reset_without_seed_reuses_environment_generator():
    env_a = ConveyorGridEnv(REFERENCE_RESET)
    env_b = ConveyorGridEnv(REFERENCE_RESET)

    env_a.reset(seed=11)
    next_a = env_a.reset()
    env_b.reset(seed=11)
    next_b = env_b.reset()

    assert next_a == next_b


def test_step_returns_transition_result_and_step_count():
    env = ConveyorGridEnv(REFERENCE_RESET)
    env.reset(options={"start_index": 1})

    obs, reward, terminated, truncated, info = env.step(SUD)

    assert obs == encode_state(1, 4, 0)
    assert reward == -1.0
    assert terminated is False
    assert truncated is False
    assert info == {"blocked": False, "transferred": False, "pas": 1}

    obs, reward, terminated, truncated, info = env.step(OUEST)
    assert obs == encode_state(1, 3, 0)
    assert info["pas"] == 2


def test_blocked_step_consumes_one_step_and_reports_info():
    env = ConveyorGridEnv(REFERENCE_RESET)
    start_obs, _ = env.reset(options={"start_index": 1})

    obs, reward, terminated, truncated, info = env.step(NORD)

    assert obs == start_obs
    assert reward == -4.0
    assert terminated is False
    assert truncated is False
    assert info == {"blocked": True, "transferred": False, "pas": 1}


def test_environment_uses_configured_reset_value():
    env = ConveyorGridEnv(VARIANT_RESET)
    env.reset(options={"start_index": 0})

    for action in (SUD, OUEST):
        _, reward, terminated, truncated, info = env.step(action)
        assert reward == -1.0
        assert terminated is False
        assert truncated is False
        assert info["transferred"] is False

    obs, reward, terminated, truncated, info = env.step(OUEST)

    assert obs == encode_state(4, 2, 1)
    assert reward == -1.0
    assert terminated is False
    assert truncated is False
    assert info == {"blocked": False, "transferred": True, "pas": 3}


@pytest.mark.parametrize(
    ("start_index", "actions", "expected_total"),
    [
        (
            0,
            (SUD, OUEST, OUEST, OUEST, OUEST, NORD),
            14.0,
        ),
        (
            1,
            (SUD, OUEST, OUEST, OUEST, SUD, OUEST, SUD),
            13.0,
        ),
    ],
    ids=["S0-reference-6-steps", "S1-reference-7-steps"],
)
def test_t6_complete_episode_reaches_depot_without_truncation(
    start_index, actions, expected_total
):
    env = ConveyorGridEnv(REFERENCE_RESET)
    env.reset(options={"start_index": start_index})
    total_reward = 0.0

    for index, action in enumerate(actions):
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        assert truncated is False
        assert terminated is (index == len(actions) - 1)
        assert info["pas"] == index + 1

    assert decode_state(obs) == (*CONFIG.grid.depot, 0)
    assert total_reward == expected_total


def test_t8_truncates_at_fiftieth_step_only():
    env = ConveyorGridEnv(REFERENCE_RESET)
    start_obs, _ = env.reset(options={"start_index": 1})

    for step_number in range(1, CONFIG.episode.max_steps + 1):
        obs, reward, terminated, truncated, info = env.step(NORD)

        assert obs == start_obs
        assert reward == -4.0
        assert terminated is False
        assert truncated is (step_number == CONFIG.episode.max_steps)
        assert not (terminated and truncated)
        assert info == {
            "blocked": True,
            "transferred": False,
            "pas": step_number,
        }


def test_t9_success_at_fiftieth_step_is_terminal_not_truncated():
    env = ConveyorGridEnv(REFERENCE_RESET)
    env.reset(options={"start_index": 1})
    actions = (
        [NORD] * 43
        + [SUD, OUEST, OUEST, OUEST, SUD, OUEST, SUD]
    )
    total_reward = 0.0

    assert len(actions) == CONFIG.episode.max_steps
    for step_number, action in enumerate(actions, start=1):
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward

        assert not (terminated and truncated)
        assert info["pas"] == step_number
        if step_number < CONFIG.episode.max_steps:
            assert terminated is False
            assert truncated is False
        else:
            assert terminated is True
            assert truncated is False
            assert reward == 19.0

    assert decode_state(obs) == (*CONFIG.grid.depot, 0)
    assert total_reward == -159.0


def test_episode_limit_is_read_from_config():
    episode = replace(CONFIG.episode, max_steps=1)
    config = replace(CONFIG, episode=episode)
    env = ConveyorGridEnv(config=config)
    env.reset(options={"start_index": 1})

    _, reward, terminated, truncated, info = env.step(NORD)

    assert reward == -4.0
    assert terminated is False
    assert truncated is True
    assert info["pas"] == 1


@pytest.mark.parametrize("action", [-1, 4, True, 1.0])
def test_step_rejects_invalid_action(action):
    env = ConveyorGridEnv(REFERENCE_RESET)
    env.reset(options={"start_index": 0})

    with pytest.raises(ValueError):
        env.step(action)


@pytest.mark.parametrize(
    ("start_index", "error"),
    [
        (-1, ValueError),
        (2, ValueError),
        (True, TypeError),
        ("0", TypeError),
    ],
)
def test_reset_rejects_invalid_start_index(start_index, error):
    env = ConveyorGridEnv(REFERENCE_RESET)

    with pytest.raises(error):
        env.reset(options={"start_index": start_index})


@pytest.mark.parametrize(
    ("reset_value", "error"),
    [(-1, ValueError), (3, ValueError), (True, TypeError)],
)
def test_constructor_rejects_invalid_reset_value(reset_value, error):
    with pytest.raises(error):
        ConveyorGridEnv(reset_value)


def test_step_before_reset_raises_runtime_error():
    env = ConveyorGridEnv(REFERENCE_RESET)

    with pytest.raises(RuntimeError):
        env.step(NORD)
