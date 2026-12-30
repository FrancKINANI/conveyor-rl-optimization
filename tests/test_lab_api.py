"""Tests P7.2 : contrats OpenAPI et routes de configuration du laboratoire."""

from __future__ import annotations

import copy

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from conveyor_rl.lab_config import subject_preset  # noqa: E402

CLIENT = TestClient(app)


def _preset() -> dict:
    return copy.deepcopy(subject_preset())


def test_openapi_exposes_versioned_config_endpoints_and_schemas():
    response = CLIENT.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"].startswith("3.")
    assert "/api/v1/config/preset" in schema["paths"]
    assert "/api/v1/config/validate" in schema["paths"]
    assert "ConfigPayload" in schema["components"]["schemas"]
    assert "ConfigValidationResponse" in schema["components"]["schemas"]
    assert "ErrorResponse" in schema["components"]["schemas"]

    validate_op = schema["paths"]["/api/v1/config/validate"]["post"]
    assert "422" in validate_op["responses"]
    request_schema = validate_op["requestBody"]["content"]["application/json"][
        "schema"
    ]
    assert request_schema["$ref"].endswith("/ConfigPayload")
    response_schema = validate_op["responses"]["200"]["content"]["application/json"][
        "schema"
    ]
    assert response_schema["$ref"].endswith("/ConfigValidationResponse")
    error_schema = validate_op["responses"]["422"]["content"]["application/json"][
        "schema"
    ]
    assert error_schema["$ref"].endswith("/ErrorResponse")

    validation_schema = schema["components"]["schemas"]["ConfigValidationResponse"]
    assert set(validation_schema["required"]) == {
        "mode",
        "valid",
        "subject_compliant",
        "errors",
        "warnings",
        "reference_distances",
        "variant_distances",
    }
    issue_schema = schema["components"]["schemas"]["ValidationIssueOut"]
    assert set(issue_schema["required"]) == {"code", "champ", "message"}


def test_get_preset_returns_subject_configuration():
    response = CLIENT.get("/api/v1/config/preset")
    assert response.status_code == 200
    assert response.json() == subject_preset()
    assert response.json()["mode"] == "strict"
    assert response.json()["grille"]["n"] == 5


def test_validate_preset_is_strict_valid_and_returns_bfs_distances():
    response = CLIENT.post("/api/v1/config/validate", json=_preset())
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "mode": "strict",
        "valid": True,
        "subject_compliant": True,
        "errors": [],
        "warnings": [],
        "reference_distances": [6, 7],
        "variant_distances": [12, 7],
    }


@pytest.mark.parametrize(
    ("mutate", "expected_code"),
    [
        pytest.param(
            lambda raw: raw["grille"]["murs"].pop(), "murs_sujet", id="two-walls"
        ),
        pytest.param(
            lambda raw: raw["recompenses"].__setitem__("pas", -2),
            "recompenses_sujet",
            id="reward",
        ),
        pytest.param(
            lambda raw: raw["grille"].__setitem__("depot", [0, 3]),
            "distance_hors_plage",
            id="distance-out-of-range",
        ),
        pytest.param(
            lambda raw: raw["grille"].update(
                {"murs": [[0, 1], [1, 0], [2, 2]], "departs": [[0, 0], [0, 4]]}
            ),
            "depart_insoluble",
            id="insoluble",
        ),
    ],
)
def test_validate_strict_refuses_non_compliant_configuration(mutate, expected_code):
    raw = _preset()
    mutate(raw)
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "strict"
    assert body["valid"] is False
    assert body["subject_compliant"] is False
    assert expected_code in {issue["code"] for issue in body["errors"]}
    for issue in body["errors"]:
        assert set(issue) == {"code", "champ", "message"}
        assert issue["message"]


def test_validate_free_mode_accepts_with_warnings_and_marks_out_of_subject():
    raw = _preset()
    raw["mode"] = "libre"
    raw["grille"]["depot"] = [0, 3]
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "libre"
    assert body["valid"] is True
    assert body["subject_compliant"] is False
    assert body["errors"] == []
    assert "distance_hors_plage" in {issue["code"] for issue in body["warnings"]}


def test_validate_free_mode_reports_insoluble_start_as_warning():
    raw = _preset()
    raw["mode"] = "libre"
    raw["grille"]["murs"] = [[0, 1], [1, 0], [2, 2]]
    raw["grille"]["departs"] = [[0, 0], [0, 4]]
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is True
    assert body["subject_compliant"] is False
    assert "depart_insoluble" in {issue["code"] for issue in body["warnings"]}


@pytest.mark.parametrize(
    ("mutate", "expected_code"),
    [
        pytest.param(
            lambda raw: raw["grille"].__setitem__("murs", [[2, 2], [2, 2], [3, 3]]),
            "mur_duplique",
            id="duplicate-wall",
        ),
        pytest.param(
            lambda raw: raw["grille"].__setitem__("murs", [[4, 0], [3, 1], [3, 3]]),
            "chevauchement_mur",
            id="wall-overlap",
        ),
        pytest.param(
            lambda raw: raw["grille"].__setitem__("B", [4, 0]),
            "case_dupliquee",
            id="duplicate-special",
        ),
        pytest.param(
            lambda raw: raw["episode"].__setitem__("max_pas", 0),
            "limite_episode_invalide",
            id="bounds",
        ),
    ],
)
def test_structural_errors_are_returned_as_structured_validation_issues(
    mutate, expected_code
):
    raw = _preset()
    mutate(raw)
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert body["subject_compliant"] is False
    assert expected_code in {issue["code"] for issue in body["errors"]}


def test_invalid_payload_returns_structured_french_errors():
    raw = _preset()
    del raw["grille"]
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 422
    body = response.json()
    assert "errors" in body
    assert body["errors"], "an invalid payload must report at least one issue"
    for issue in body["errors"]:
        assert set(issue) == {"code", "champ", "message"}
        assert issue["code"] == "requete_invalide"
        assert issue["champ"] == "grille"
        assert issue["message"] == "Le champ grille est requis."

    raw = _preset()
    raw["inconnu"] = 1
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 422
    assert response.json()["errors"][0]["message"] == (
        "Le champ inconnu n'est pas autorisé."
    )

    raw = _preset()
    raw["mode"] = "expert"
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 422
    issue = response.json()["errors"][0]
    assert issue["champ"] == "mode"
    assert issue["message"] == "Valeur non autorisée pour mode."

    raw = _preset()
    raw["grille"]["murs"][0] = [2]
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert "coordonnee_invalide" in {issue["code"] for issue in body["errors"]}

    raw = _preset()
    raw["grille"]["murs"][0] = [5, 0]
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 200
    body = response.json()
    assert body["valid"] is False
    assert body["reference_distances"] == []
    assert "coordonnee_invalide" in {issue["code"] for issue in body["errors"]}

    raw = _preset()
    raw["grille"]["murs"] = "invalide"
    response = CLIENT.post("/api/v1/config/validate", json=raw)
    assert response.status_code == 422
    issue = response.json()["errors"][0]
    assert issue["champ"] == "grille.murs"
    assert issue["message"] == "Structure invalide pour grille.murs."


def test_invalid_json_returns_structured_error():
    response = CLIENT.post(
        "/api/v1/config/validate",
        content="{not-json",
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["errors"][0] == {
        "code": "json_invalide",
        "champ": "",
        "message": "Le corps JSON est invalide.",
    }


def test_missing_body_returns_french_structured_error():
    response = CLIENT.post("/api/v1/config/validate", content="")
    assert response.status_code == 422
    issue = response.json()["errors"][0]
    assert issue["code"] == "requete_invalide"
    assert issue["message"] == "Le corps de la requête est requis."


def test_unknown_route_and_method_return_structured_errors():
    response = CLIENT.get("/api/v1/inconnu")
    assert response.status_code == 404
    assert response.json() == {
        "errors": [
            {
                "code": "introuvable",
                "champ": "",
                "message": "Ressource introuvable.",
            }
        ]
    }

    response = CLIENT.post("/api/v1/config/preset")
    assert response.status_code == 405
    assert response.json() == {
        "errors": [
            {
                "code": "methode_non_autorisee",
                "champ": "",
                "message": "Méthode non autorisée sur cette route.",
            }
        ]
    }
