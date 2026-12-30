"""Tests P7.1 : validation structurelle et conformité sujet du laboratoire."""

from __future__ import annotations

import copy

import pytest

from conveyor_rl import engine
from conveyor_rl.config import load_config
from conveyor_rl.environment import ConveyorGridEnv
from conveyor_rl.lab_config import (
    LabValidationResult,
    config_to_raw,
    lab_config_from_raw,
    subject_preset,
    validate_lab_config,
)


def _preset() -> dict:
    return copy.deepcopy(subject_preset())


def test_subject_preset_matches_reference_config():
    assert subject_preset() == config_to_raw(load_config(), mode="strict")
    raw = subject_preset()
    assert raw["mode"] == "strict"
    assert raw["grille"] == {
        "n": 5,
        "murs": [[2, 2], [3, 1], [3, 3]],
        "A": [4, 0],
        "B": [4, 2],
        "depot": [3, 0],
        "departs": [[3, 2], [0, 4]],
    }
    assert raw["compteur"] == {
        "max": 2,
        "initial": 0,
        "reset_initial": 2,
        "reset_variante": 1,
    }
    assert raw["recompenses"] == {
        "pas": -1,
        "bloque": -3,
        "reussite": 20,
        "echec": -20,
        "convention": "additive",
    }
    assert raw["episode"] == {"max_pas": 50}


def test_preset_is_valid_strict_and_returns_reference_bfs_distances():
    result = validate_lab_config(subject_preset())
    assert isinstance(result, LabValidationResult)
    assert result.mode == "strict"
    assert result.valid is True
    assert result.subject_compliant is True
    assert result.errors == ()
    assert result.warnings == ()
    assert result.reference_distances == (6, 7)
    assert result.variant_distances == (12, 7)


def test_actions_may_be_omitted_and_default_to_cardinal_actions():
    raw = _preset()
    del raw["actions"]
    result = validate_lab_config(raw)
    assert result.valid is True
    assert result.subject_compliant is True


@pytest.mark.parametrize(
    ("mutate", "expected_code"),
    [
        pytest.param(
            lambda raw: raw["grille"]["murs"].pop(), "murs_sujet", id="two-walls"
        ),
        pytest.param(
            lambda raw: raw["grille"]["departs"].pop(), "departs_sujet", id="one-start"
        ),
        pytest.param(
            lambda raw: raw["grille"]["departs"].append([1, 1]),
            "departs_sujet",
            id="three-starts",
        ),
        pytest.param(
            lambda raw: raw["recompenses"].__setitem__("pas", -2),
            "recompenses_sujet",
            id="non-subject-reward",
        ),
        pytest.param(
            lambda raw: raw["compteur"].__setitem__("max", 3),
            "compteur_max_sujet",
            id="counter-max",
        ),
        pytest.param(
            lambda raw: raw["compteur"].__setitem__("reset_initial", 1),
            "reset_sujet",
            id="reference-reset",
        ),
        pytest.param(
            lambda raw: raw["compteur"].__setitem__("reset_variante", 2),
            "reset_sujet",
            id="variant-reset",
        ),
        pytest.param(
            lambda raw: raw["episode"].__setitem__("max_pas", 49),
            "limite_episode_sujet",
            id="episode-limit",
        ),
    ],
)
def test_strict_mode_refuses_subject_violations(mutate, expected_code):
    raw = _preset()
    mutate(raw)
    result = validate_lab_config(raw, mode="strict")
    assert result.valid is False
    assert result.subject_compliant is False
    assert expected_code in {issue.code for issue in result.errors}


def test_strict_mode_refuses_out_of_range_bfs_distance():
    raw = _preset()
    raw["grille"]["depot"] = [0, 3]
    result = validate_lab_config(raw, mode="strict")
    assert result.valid is False
    assert result.subject_compliant is False
    assert "distance_hors_plage" in {issue.code for issue in result.errors}
    assert any(issue.field == "grille.departs[1]" for issue in result.errors)


def test_strict_mode_refuses_insoluble_start():
    raw = _preset()
    raw["grille"]["murs"] = [[0, 1], [1, 0], [2, 2]]
    raw["grille"]["departs"] = [[0, 0], [0, 4]]
    result = validate_lab_config(raw, mode="strict")
    assert result.valid is False
    assert result.subject_compliant is False
    assert "depart_insoluble" in {issue.code for issue in result.errors}


def test_free_mode_accepts_non_subject_but_technically_valid_config():
    raw = _preset()
    raw["mode"] = "libre"
    raw["grille"]["murs"].pop()
    raw["recompenses"]["pas"] = -2
    raw["compteur"] = {
        "max": 3,
        "initial": 1,
        "reset_initial": 2,
        "reset_variante": 0,
    }
    raw["episode"]["max_pas"] = 20
    result = validate_lab_config(raw)
    assert result.mode == "libre"
    assert result.valid is True
    assert result.subject_compliant is False
    assert result.errors == ()
    assert result.reference_distances == (6, 7)
    assert result.variant_distances == (8, 7)


def test_free_mode_reports_bfs_warnings_without_blocking():
    raw = _preset()
    raw["mode"] = "libre"
    raw["grille"]["depot"] = [0, 3]
    result = validate_lab_config(raw)
    assert result.valid is True
    assert result.errors == ()
    assert "distance_hors_plage" in {issue.code for issue in result.warnings}


def test_free_mode_reports_insoluble_start_as_warning():
    raw = _preset()
    raw["mode"] = "libre"
    raw["grille"]["murs"] = [[0, 1], [1, 0], [2, 2]]
    raw["grille"]["departs"] = [[0, 0], [0, 4]]
    result = validate_lab_config(raw)
    assert result.valid is True
    assert result.errors == ()
    codes = {issue.code for issue in result.warnings}
    assert "depart_insoluble" in codes


STRUCTURAL_MUTATIONS = [
    pytest.param(lambda raw: raw["grille"].__setitem__("n", 4), "taille_grille"),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("murs", [[2, 2], [3, 1], [5, 0]]),
        "coordonnee_invalide",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("murs", [[2, 2], [2, 2], [3, 3]]),
        "mur_duplique",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("murs", [[4, 0], [3, 1], [3, 3]]),
        "chevauchement_mur",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("B", [4, 0]),
        "case_dupliquee",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("departs", [[3, 2], [3, 2]]),
        "case_dupliquee",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("departs", []),
        "depart_manquant",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__(
            "departs", [[0, 0], [0, 1], [0, 2], [0, 3], [1, 0]]
        ),
        "trop_de_departs",
    ),
    pytest.param(
        lambda raw: raw["grille"].__setitem__("A", [4]),
        "coordonnee_invalide",
    ),
    pytest.param(
        lambda raw: raw.__setitem__("actions", ["nord", "est", "sud", "ouest"]),
        "actions_invalides",
    ),
    pytest.param(
        lambda raw: raw["compteur"].__setitem__("max", 0),
        "compteur_max_invalide",
    ),
    pytest.param(
        lambda raw: raw["compteur"].__setitem__("max", 11),
        "compteur_max_invalide",
    ),
    pytest.param(
        lambda raw: raw["compteur"].__setitem__("initial", 3),
        "compteur_initial_invalide",
    ),
    pytest.param(
        lambda raw: raw["compteur"].__setitem__("reset_variante", -1),
        "reset_invalide",
    ),
    pytest.param(
        lambda raw: raw["recompenses"].__setitem__("pas", 1.5),
        "recompense_invalide",
    ),
    pytest.param(
        lambda raw: raw["recompenses"].__setitem__("pas", 1001),
        "recompense_invalide",
    ),
    pytest.param(
        lambda raw: raw["recompenses"].__setitem__("convention", "absolute"),
        "convention_recompense_invalide",
    ),
    pytest.param(
        lambda raw: raw["episode"].__setitem__("max_pas", 0),
        "limite_episode_invalide",
    ),
    pytest.param(
        lambda raw: raw["episode"].__setitem__("max_pas", 1001),
        "limite_episode_invalide",
    ),
]


@pytest.mark.parametrize(("mutate", "expected_code"), STRUCTURAL_MUTATIONS)
@pytest.mark.parametrize("mode", ["strict", "libre"])
def test_structural_errors_are_blocking_in_both_modes(mutate, expected_code, mode):
    raw = _preset()
    raw["mode"] = mode
    mutate(raw)
    result = validate_lab_config(raw)
    assert result.valid is False
    assert result.subject_compliant is False
    assert result.reference_distances == ()
    assert result.variant_distances == ()
    assert expected_code in {issue.code for issue in result.errors}


def test_missing_section_and_invalid_mode_are_reported():
    raw = _preset()
    del raw["grille"]
    result = validate_lab_config(raw)
    assert result.valid is False
    assert "champ_manquant" in {issue.code for issue in result.errors}

    raw = _preset()
    raw["mode"] = "expert"
    result = validate_lab_config(raw)
    assert result.valid is False
    assert "mode_invalide" in {issue.code for issue in result.errors}


def test_lab_config_builds_a_motor_config_usable_by_the_shared_engine():
    config = lab_config_from_raw(subject_preset(), mode="strict")
    assert config.grid.n == 5
    assert config.grid.walls == frozenset({(2, 2), (3, 1), (3, 3)})
    env = ConveyorGridEnv(reset_value=config.counter.reset_initial, config=config)
    state, info = env.reset(seed=101)
    assert env.observation_space.n == 75
    assert env.action_space.n == 4
    assert state == (3 * 5 + 2) * 3 + 0
    assert info == {"start_index": 0}
    with pytest.raises(ValueError, match="Configuration invalide"):
        lab_config_from_raw({**subject_preset(), "episode": {"max_pas": 0}})


def test_engine_facade_exposes_shared_motor_without_copy():
    from conveyor_rl.environment import ConveyorGridEnv as EnvClass
    from conveyor_rl.transition import transition as transition_fn
    from conveyor_rl.validation import bfs_distances as bfs_fn

    assert engine.ENGINE_VERSION == "0.1.0"
    assert engine.ConveyorGridEnv is EnvClass
    assert engine.transition is transition_fn
    assert engine.bfs_distances is bfs_fn
    for name in (
        "train_q",
        "evaluate_policy",
        "update_q",
        "epsilon_greedy_action",
        "validate_lab_config",
        "subject_preset",
    ):
        assert hasattr(engine, name)
