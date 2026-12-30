"""Tests for loading and validating ``config/config_grille.json``."""

from __future__ import annotations

import json

import pytest

from conveyor_rl.config import DEFAULT_CONFIG_PATH, load_config


def _raw_config() -> dict:
    return json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))


def _write_raw_config(tmp_path, raw: dict):
    path = tmp_path / "config_grille.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def _write_mutated_config(tmp_path, key_path: tuple[str, ...], value):
    raw = _raw_config()
    target = raw
    for key in key_path[:-1]:
        target = target[key]
    target[key_path[-1]] = value
    return _write_raw_config(tmp_path, raw)


def test_default_config_contains_reference_grid():
    config = load_config()
    assert config.grid.n == 5
    assert config.grid.walls == frozenset({(2, 2), (3, 1), (3, 3)})
    assert config.grid.entry == (4, 0)
    assert config.grid.exit == (4, 2)
    assert config.grid.depot == (3, 0)
    assert config.grid.starts == ((3, 2), (0, 4))
    assert config.actions == ("nord", "sud", "est", "ouest")


def test_grid_satisfies_subject_constraints():
    grid = load_config().grid
    assert len(grid.walls) == 3
    assert len(grid.starts) == 2

    special = (grid.entry, grid.exit, grid.depot, *grid.starts)
    assert len(set(special)) == len(special)
    assert grid.walls.isdisjoint(special)
    for x, y in (*grid.walls, *special):
        assert 0 <= x < grid.n
        assert 0 <= y < grid.n


def test_default_config_loads_counter_rewards_and_episode():
    config = load_config()
    assert config.counter.max_value == 2
    assert config.counter.initial == 0
    assert config.counter.reset_initial == 2
    assert config.counter.reset_variant == 1
    assert config.rewards.step == -1
    assert config.rewards.blocked == -3
    assert config.rewards.success == 20
    assert config.rewards.failure == -20
    assert config.rewards.convention == "additive"
    assert config.episode.max_steps == 50


def test_default_config_loads_training_protocol():
    config = load_config()
    q_learning = config.q_learning
    assert q_learning.alpha == 0.1
    assert q_learning.gamma == 0.95
    assert q_learning.episodes == 1500
    assert q_learning.train_seeds == (11, 22, 33)
    assert q_learning.table_initialization == "zeros"
    assert q_learning.epsilon_fixed == 0.2
    assert q_learning.epsilon_start == 1.0
    assert q_learning.epsilon_end == 0.05


def test_default_config_loads_evaluation_protocol():
    config = load_config()
    evaluation = config.evaluation
    assert evaluation.episodes == 100
    assert evaluation.seeds == tuple(range(101, 201))
    assert evaluation.action_stream_offset == 10000
    assert evaluation.tiebreak_stream_offset == 20000


def test_load_config_accepts_explicit_path(tmp_path):
    path = _write_mutated_config(tmp_path, ("recompenses", "pas"), -2)
    assert load_config(path).rewards.step == -2


def test_load_config_accepts_string_path(tmp_path):
    path = _write_mutated_config(tmp_path, ("episode", "max_pas"), 10)
    assert load_config(str(path)).episode.max_steps == 10


INVALID_MUTATIONS = [
    pytest.param(("grille", "n"), 4, id="grid-size-not-5"),
    pytest.param(("grille", "murs"), [[2, 2], [3, 1]], id="too-few-walls"),
    pytest.param(
        ("grille", "murs"), [[2, 2], [2, 2], [3, 3]], id="duplicate-wall"
    ),
    pytest.param(
        ("grille", "murs"), [[2, 2], [3, 1], [5, 0]], id="wall-out-of-bounds"
    ),
    pytest.param(
        ("grille", "murs"), [[2, 2], [3, 1], [-1, 0]], id="wall-negative"
    ),
    pytest.param(
        ("grille", "murs"), [[4, 0], [3, 1], [3, 3]], id="wall-overlaps-a"
    ),
    pytest.param(("grille", "A"), [0, 5], id="special-out-of-bounds"),
    pytest.param(("grille", "A"), [4], id="malformed-coordinate"),
    pytest.param(("grille", "B"), [4, 0], id="duplicate-special-cell"),
    pytest.param(
        ("grille", "departs"), [[3, 2], [3, 2]], id="duplicate-start-cell"
    ),
    pytest.param(("grille", "departs"), [[3, 2]], id="too-few-starts"),
    pytest.param(
        ("actions",),
        ["nord", "est", "sud", "ouest"],
        id="wrong-action-order",
    ),
    pytest.param(("actions",), "nord", id="actions-not-a-list"),
    pytest.param(("compteur", "max"), 0, id="counter-max-zero"),
    pytest.param(("compteur", "initial"), 3, id="initial-counter-out-of-range"),
    pytest.param(
        ("compteur", "reset_initial"), 3, id="reference-reset-out-of-range"
    ),
    pytest.param(
        ("compteur", "reset_variante"), -1, id="variant-reset-out-of-range"
    ),
    pytest.param(
        ("recompenses", "convention"), "absolute", id="reward-convention"
    ),
    pytest.param(("recompenses", "pas"), 1.0, id="reward-not-integer"),
    pytest.param(("episode", "max_pas"), 0, id="episode-max-steps-zero"),
    pytest.param(("q_learning", "alpha"), 0, id="alpha-zero"),
    pytest.param(("q_learning", "alpha"), 1.1, id="alpha-above-one"),
    pytest.param(("q_learning", "gamma"), 1.0, id="gamma-one"),
    pytest.param(("q_learning", "episodes"), 0, id="zero-training-episodes"),
    pytest.param(
        ("q_learning", "graines_entrainement"), [], id="empty-training-seeds"
    ),
    pytest.param(
        ("q_learning", "graines_entrainement"),
        [-1, 22, 33],
        id="negative-training-seed",
    ),
    pytest.param(
        ("q_learning", "graines_entrainement"),
        [11, 11, 33],
        id="duplicate-training-seed",
    ),
    pytest.param(
        ("q_learning", "initialisation_table"), "random", id="q-init-not-zeros"
    ),
    pytest.param(("q_learning", "eps_fixe"), 1.1, id="epsilon-fixed-range"),
    pytest.param(("q_learning", "eps_fin"), -0.1, id="epsilon-end-range"),
    pytest.param(
        ("q_learning", "eps_debut"), 0.01, id="epsilon-start-below-end"
    ),
    pytest.param(("evaluation", "episodes"), 0, id="zero-evaluation-episodes"),
    pytest.param(
        ("evaluation", "graines"),
        list(range(101, 200)),
        id="evaluation-seeds-length",
    ),
    pytest.param(
        ("evaluation", "graines"),
        [*range(101, 200), 101],
        id="duplicate-evaluation-seed",
    ),
    pytest.param(
        ("evaluation", "offset_flux_actions"),
        -1,
        id="negative-action-offset",
    ),
    pytest.param(
        ("evaluation", "offset_flux_departage"),
        -1,
        id="negative-tiebreak-offset",
    ),
]


@pytest.mark.parametrize(("key_path", "value"), INVALID_MUTATIONS)
def test_rejects_invalid_configuration(tmp_path, key_path, value):
    path = _write_mutated_config(tmp_path, key_path, value)
    with pytest.raises(ValueError):
        load_config(path)


def test_rejects_missing_top_level_key(tmp_path):
    raw = _raw_config()
    del raw["grille"]
    with pytest.raises(ValueError):
        load_config(_write_raw_config(tmp_path, raw))


def test_rejects_unexpected_top_level_key(tmp_path):
    raw = _raw_config()
    raw["inconnue"] = True
    with pytest.raises(ValueError):
        load_config(_write_raw_config(tmp_path, raw))


def test_rejects_missing_nested_key(tmp_path):
    raw = _raw_config()
    del raw["recompenses"]["bloque"]
    with pytest.raises(ValueError):
        load_config(_write_raw_config(tmp_path, raw))
