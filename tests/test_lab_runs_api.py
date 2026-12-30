"""Tests P7.3 : jobs, persistance, résultats et rejeu du laboratoire."""

from __future__ import annotations

import copy
import math
import time
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.jobs import INTERRUPT_MESSAGE, JobManager  # noqa: E402
from app.main import create_app  # noqa: E402
from app.repository import RunRepository  # noqa: E402
from app.results import REQUIRED_ARTIFACTS, RunResultService  # noqa: E402
from conveyor_rl.engine import (  # noqa: E402
    JOURNAL_COLUMNS,
    encode_state,
    evaluate_policy,
    greedy_actions,
    load_config,
    replay_episode,
    subject_preset,
    summarize,
    train_q,
    validate_transition_journal,
)

TERMINAL = {"terminé", "échoué", "annulé"}


def _make_client(
    tmp_path,
    *,
    max_workers: int = 2,
    max_active_runs: int = 12,
):
    repository = RunRepository(tmp_path)
    manager = JobManager(
        repository,
        max_workers=max_workers,
        max_active_runs=max_active_runs,
    )
    application = create_app(repository, manager)
    return TestClient(application), repository, manager


def _training(**overrides) -> dict:
    payload = {
        "alpha": 0.1,
        "gamma": 0.95,
        "episodes": 4,
        "modes_exploration": ["fixe"],
        "graines_entrainement": [11],
        "eps_fixe": 0.2,
        "eps_debut": 1.0,
        "eps_fin": 0.05,
        "graines_evaluation": [101, 102],
    }
    payload.update(overrides)
    return payload


def _run_request(
    config: dict | None = None,
    nom: str | None = None,
    **training_overrides,
) -> dict:
    request = {
        "config": copy.deepcopy(subject_preset() if config is None else config),
        "training": _training(**training_overrides),
    }
    if nom is not None:
        request["nom"] = nom
    return request


def _wait_terminal(client: TestClient, run_id: str, timeout: float = 15.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/runs/{run_id}")
        assert response.status_code == 200
        body = response.json()
        if body["status"] in TERMINAL:
            return body
        time.sleep(0.01)
    raise AssertionError(f"run {run_id} non terminal après {timeout} s")


def _reference_config(episodes: int, eval_seeds: tuple[int, ...]):
    cfg = load_config()
    return replace(
        cfg,
        q_learning=replace(
            cfg.q_learning,
            episodes=episodes,
            train_seeds=(11,),
        ),
        evaluation=replace(
            cfg.evaluation,
            episodes=len(eval_seeds),
            seeds=eval_seeds,
        ),
    )


def test_openapi_exposes_run_endpoints_and_schemas(tmp_path):
    client, _store, manager = _make_client(tmp_path)
    try:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        paths = schema["paths"]
        for path in (
            "/api/v1/runs",
            "/api/v1/runs/{run_id}",
            "/api/v1/runs/{run_id}/cancel",
            "/api/v1/runs/{run_id}/metrics",
            "/api/v1/runs/{run_id}/policy",
            "/api/v1/runs/{run_id}/trajectory",
            "/api/v1/runs/{run_id}/export",
        ):
            assert path in paths
        for name in (
            "RunCreateRequest",
            "RunDetailOut",
            "RunListResponse",
            "RunMetricsResponse",
            "RunPolicyResponse",
            "RunTrajectoryResponse",
            "RunExportResponse",
        ):
            assert name in schema["components"]["schemas"]

        create_op = paths["/api/v1/runs"]["post"]
        assert "201" in create_op["responses"]
        request_schema = create_op["requestBody"]["content"]["application/json"][
            "schema"
        ]
        assert request_schema["$ref"].endswith("/RunCreateRequest")
        assert "422" in create_op["responses"]

        detail_schema = paths["/api/v1/runs/{run_id}"]["get"]["responses"][
            "200"
        ]["content"]["application/json"]["schema"]
        assert detail_schema["$ref"].endswith("/RunDetailOut")
        metrics_schema = paths["/api/v1/runs/{run_id}/metrics"]["get"][
            "responses"
        ]["200"]["content"]["application/json"]["schema"]
        assert metrics_schema["$ref"].endswith("/RunMetricsResponse")
        policy_schema = paths["/api/v1/runs/{run_id}/policy"]["get"][
            "responses"
        ]["200"]["content"]["application/json"]["schema"]
        assert policy_schema["$ref"].endswith("/RunPolicyResponse")
        trajectory_schema = paths["/api/v1/runs/{run_id}/trajectory"]["get"][
            "responses"
        ]["200"]["content"]["application/json"]["schema"]
        assert trajectory_schema["$ref"].endswith("/RunTrajectoryResponse")
        export_response = paths["/api/v1/runs/{run_id}/export"]["get"][
            "responses"
        ]["200"]["content"]
        assert "application/json" in export_response
        assert "text/csv" in export_response
    finally:
        manager.shutdown()


def test_create_runs_list_filters_pagination_and_status_lifecycle(tmp_path):
    client, store, manager = _make_client(tmp_path)
    try:
        payload = _run_request(
            episodes=2,
            modes_exploration=["fixe", "decroissant"],
            graines_entrainement=[11, 22],
            graines_evaluation=[101],
            nom="campagne",
        )
        response = client.post("/api/v1/runs", json=payload)
        assert response.status_code == 201
        runs = response.json()["runs"]
        assert len(runs) == 4
        assert {run["status"] for run in runs} == {"en attente"}
        assert {(run["exploration_mode"], run["seed"]) for run in runs} == {
            ("fixe", 11),
            ("fixe", 22),
            ("decroissant", 11),
            ("decroissant", 22),
        }
        assert all("campagne" in run["name"] for run in runs)
        assert all(run["engine_version"] == "0.1.0" for run in runs)
        assert all(run["progress"]["percent"] == 0.0 for run in runs)

        for run in runs:
            detail = _wait_terminal(client, run["id"])
            assert detail["status"] == "terminé"
            assert detail["progress"] == {
                "episodes_done": 2,
                "episodes_total": 2,
                "percent": 100.0,
            }
            assert detail["error"] is None
            assert detail["config"] == subject_preset()
            assert detail["validation"]["valid"] is True
            assert detail["validation"]["subject_compliant"] is True
            assert detail["training"]["episodes"] == 2
            assert detail["training"]["graines_evaluation"] == [101]
            run_dir = store.run_dir(run["id"])
            for filename in (
                "config.json",
                "training.json",
                "q_table.npy",
                "episodes.csv",
                "transitions.csv",
                "evaluation_episodes.csv",
                "evaluation_metrics.csv",
                "metrics.json",
            ):
                assert (run_dir / filename).is_file(), filename

        listing = client.get("/api/v1/runs").json()
        assert listing["total"] == 4
        assert len(listing["items"]) == 4
        assert listing["limit"] == 20
        assert listing["offset"] == 0

        page = client.get("/api/v1/runs?limit=2&offset=2").json()
        assert page["total"] == 4
        assert len(page["items"]) == 2

        filtered = client.get(
            "/api/v1/runs?exploration_mode=fixe&seed=11&mode=strict"
            "&subject_compliant=true&status=termin%C3%A9"
        ).json()
        assert filtered["total"] == 1
        assert filtered["items"][0]["exploration_mode"] == "fixe"
        assert filtered["items"][0]["seed"] == 11

        empty = client.get("/api/v1/runs?status=annul%C3%A9").json()
        assert empty["total"] == 0
        assert empty["items"] == []
    finally:
        manager.shutdown()


def test_run_results_match_reference_engine(tmp_path):
    client, _store, manager = _make_client(tmp_path)
    try:
        eval_seeds = (101, 102)
        response = client.post(
            "/api/v1/runs",
            json=_run_request(
                episodes=4,
                graines_evaluation=list(eval_seeds),
            ),
        )
        assert response.status_code == 201
        run_id = response.json()["runs"][0]["id"]
        detail = _wait_terminal(client, run_id)
        assert detail["status"] == "terminé"

        cfg = _reference_config(4, eval_seeds)
        result = train_q("fixe", 11, cfg)

        metrics_response = client.get(f"/api/v1/runs/{run_id}/metrics")
        assert metrics_response.status_code == 200
        metrics = metrics_response.json()
        assert metrics["run_id"] == run_id
        training = metrics["training"]
        assert training["episodes_count"] == 4
        assert len(training["episodes"]) == 4
        assert [row["episode"] for row in training["episodes"]] == [0, 1, 2, 3]
        assert [row["epsilon"] for row in training["episodes"]] == [
            ep.epsilon for ep in result.episodes
        ]
        assert [row["total_reward"] for row in training["episodes"]] == [
            ep.total_reward for ep in result.episodes
        ]
        assert [row["length"] for row in training["episodes"]] == [
            ep.length for ep in result.episodes
        ]
        assert [row["success"] for row in training["episodes"]] == [
            ep.success for ep in result.episodes
        ]
        assert len(training["moving_average_success_rate"]) == 4
        assert len(training["moving_average_return"]) == 4
        assert training["final_window"] == 4
        assert training["final_success_rate"] == pytest.approx(
            np.mean([1.0 if ep.success else 0.0 for ep in result.episodes])
        )
        assert training["final_mean_return"] == pytest.approx(
            np.mean([ep.total_reward for ep in result.episodes])
        )
        assert metrics["visited_states"] == list(result.visited_states)
        assert set(result.visited_states), "des états doivent être visités"

        expected_scenarios = {
            "reference": cfg.counter.reset_initial,
            "variante": cfg.counter.reset_variant,
        }
        for scenario, reset_value in expected_scenarios.items():
            group = metrics["evaluation"]["scenarios"][scenario]
            assert group["reset_value"] == reset_value
            for policy, q_table in (
                ("aleatoire", None),
                ("fixe", result.q_table),
            ):
                episodes = evaluate_policy(
                    policy,
                    reset_value,
                    11,
                    q_table=q_table,
                    config=cfg,
                )
                expected = summarize(episodes)
                actual = group["policies"][policy]
                assert actual["episodes"] == expected["episodes"] == 2
                assert actual["success_rate"] == pytest.approx(
                    expected["success_rate"]
                )
                assert actual["mean_return"] == pytest.approx(
                    expected["mean_return"]
                )
                assert actual["truncation_rate"] == pytest.approx(
                    expected["truncation_rate"]
                )
                if math.isnan(expected["mean_steps_success"]):
                    assert actual["mean_steps_success"] is None
                else:
                    assert actual["mean_steps_success"] == pytest.approx(
                        expected["mean_steps_success"]
                    )

        export = client.get(f"/api/v1/runs/{run_id}/export").json()
        exported_q = np.array(export["q_table"], dtype=np.float64)
        assert exported_q.shape == (75, 4)
        assert np.array_equal(exported_q, result.q_table)
        assert export["config"] == subject_preset()
        assert export["training"]["exploration_mode"] == "fixe"
        assert export["training"]["seed"] == 11
        assert export["metrics"]["run_id"] == run_id
    finally:
        manager.shutdown()


def test_strict_config_is_refused_and_free_mode_run_is_marked_out_of_subject(
    tmp_path,
):
    client, _store, manager = _make_client(tmp_path)
    try:
        bad = _run_request()
        bad["config"]["grille"]["murs"].pop()
        response = client.post("/api/v1/runs", json=bad)
        assert response.status_code == 422
        body = response.json()
        assert body["errors"]
        assert "murs_sujet" in {issue["code"] for issue in body["errors"]}
        for issue in body["errors"]:
            assert set(issue) == {"code", "champ", "message"}
            assert issue["message"]
        assert client.get("/api/v1/runs").json()["total"] == 0

        free_config = copy.deepcopy(subject_preset())
        free_config["mode"] = "libre"
        free_config["grille"]["depot"] = [0, 3]
        response = client.post(
            "/api/v1/runs",
            json=_run_request(
                config=free_config,
                episodes=2,
                graines_evaluation=[101],
            ),
        )
        assert response.status_code == 201
        run = response.json()["runs"][0]
        assert run["mode"] == "libre"
        assert run["subject_compliant"] is False
        assert run["validation"]["mode"] == "libre"
        assert run["validation"]["valid"] is True
        assert run["validation"]["subject_compliant"] is False
        assert "distance_hors_plage" in {
            issue["code"] for issue in run["validation"]["warnings"]
        }

        detail = _wait_terminal(client, run["id"])
        assert detail["status"] == "terminé"
        assert detail["subject_compliant"] is False
        assert detail["mode"] == "libre"
        assert detail["validation"]["warnings"]
        listing = client.get("/api/v1/runs?mode=libre").json()
        assert listing["total"] == 1
        assert listing["items"][0]["subject_compliant"] is False
    finally:
        manager.shutdown()


@pytest.mark.parametrize(
    ("mutate", "expected_field"),
    [
        pytest.param(
            lambda training: training.__setitem__("episodes", 0),
            "training.episodes",
            id="episodes-zero",
        ),
        pytest.param(
            lambda training: training.__setitem__("eps_debut", 0.01),
            "training",
            id="epsilon-order",
        ),
        pytest.param(
            lambda training: training.__setitem__(
                "graines_entrainement", [11, 11]
            ),
            "training.graines_entrainement",
            id="duplicate-seed",
        ),
        pytest.param(
            lambda training: training.__setitem__(
                "graines_evaluation", [-1]
            ),
            "training.graines_evaluation",
            id="negative-eval-seed",
        ),
        pytest.param(
            lambda training: training.__setitem__(
                "modes_exploration", ["fixe", "fixe"]
            ),
            "training.modes_exploration",
            id="duplicate-mode",
        ),
    ],
)
def test_invalid_training_payload_returns_structured_french_error(
    tmp_path, mutate, expected_field
):
    client, _store, manager = _make_client(tmp_path)
    try:
        payload = _run_request()
        mutate(payload["training"])
        response = client.post("/api/v1/runs", json=payload)
        assert response.status_code == 422
        issues = response.json()["errors"]
        assert issues
        assert expected_field in {issue["champ"] for issue in issues}
        for issue in issues:
            assert set(issue) == {"code", "champ", "message"}
            assert issue["message"]
        assert client.get("/api/v1/runs").json()["total"] == 0
    finally:
        manager.shutdown()


def test_unknown_run_and_active_results_errors_are_structured(tmp_path):
    client, _store, manager = _make_client(tmp_path)
    try:
        response = client.get("/api/v1/runs/inconnu")
        assert response.status_code == 404
        assert response.json()["errors"][0]["code"] == "run_introuvable"

        response = client.post("/api/v1/runs/inconnu/cancel")
        assert response.status_code == 404
        response = client.delete("/api/v1/runs/inconnu")
        assert response.status_code == 404

        created = client.post(
            "/api/v1/runs",
            json=_run_request(
                episodes=2,
                graines_evaluation=[101],
            ),
        )
        run_id = created.json()["runs"][0]["id"]
        for suffix in ("metrics", "policy", "trajectory", "export"):
            response = client.get(f"/api/v1/runs/{run_id}/{suffix}")
            if response.status_code == 409:
                assert response.json()["errors"][0]["code"] == "run_non_termine"
            else:
                # Le run court a pu se terminer avant l'appel : le contrat reste valide.
                assert response.status_code == 200
        detail = _wait_terminal(client, run_id)
        assert detail["status"] == "terminé"
    finally:
        manager.shutdown()


def test_policy_endpoint_exposes_q_values_and_unvisited_states(tmp_path):
    client, _store, manager = _make_client(tmp_path)
    try:
        created = client.post(
            "/api/v1/runs",
            json=_run_request(episodes=5, graines_evaluation=[101]),
        )
        run_id = created.json()["runs"][0]["id"]
        assert _wait_terminal(client, run_id)["status"] == "terminé"
        export = client.get(f"/api/v1/runs/{run_id}/export").json()
        q_table = np.array(export["q_table"], dtype=np.float64)
        visited = set(export["metrics"]["visited_states"])

        default_policy = client.get(f"/api/v1/runs/{run_id}/policy")
        assert default_policy.status_code == 200
        body = default_policy.json()
        assert body["counter"] == 0
        assert body["counter_max"] == 2
        assert body["actions"] == ["nord", "sud", "est", "ouest"]
        assert len(body["cells"]) == 25
        assert body["visited_states"] == sorted(visited)
        assert set(body["unvisited_states"]) == set(range(75)) - visited
        by_coord = {(cell["x"], cell["y"]): cell for cell in body["cells"]}
        assert by_coord[(2, 2)]["kind"] == "mur"
        assert by_coord[(4, 0)]["kind"] == "A"
        assert by_coord[(4, 2)]["kind"] == "B"
        assert by_coord[(3, 0)]["kind"] == "depot"
        assert by_coord[(3, 2)]["kind"] == "depart"
        for cell in body["cells"]:
            state = encode_state(
                cell["x"],
                cell["y"],
                body["counter"],
                rows=5,
                cols=5,
                counter_max=body["counter_max"],
            )
            assert cell["state"] == state
            assert cell["q_values"] == [float(v) for v in q_table[state]]
            assert cell["visited"] == (state in visited)
            assert cell["greedy_actions"] == list(
                greedy_actions(q_table[state])
            )
            assert cell["greedy_action_names"] == [
                body["actions"][index] for index in cell["greedy_actions"]
            ]

        counter_two = client.get(f"/api/v1/runs/{run_id}/policy?counter=2").json()
        assert counter_two["counter"] == 2
        assert counter_two["cells"][0]["state"] == 2

        too_high = client.get(f"/api/v1/runs/{run_id}/policy?counter=3")
        assert too_high.status_code == 422
        assert too_high.json()["errors"][0]["code"] == "compteur_invalide"
    finally:
        manager.shutdown()


def test_trajectory_is_deterministic_and_matches_engine_replay(tmp_path):
    client, _store, manager = _make_client(tmp_path)
    try:
        eval_seeds = (101, 102)
        created = client.post(
            "/api/v1/runs",
            json=_run_request(
                episodes=4,
                graines_evaluation=list(eval_seeds),
            ),
        )
        run_id = created.json()["runs"][0]["id"]
        assert _wait_terminal(client, run_id)["status"] == "terminé"

        export = client.get(f"/api/v1/runs/{run_id}/export").json()
        q_table = np.array(export["q_table"], dtype=np.float64)
        cfg = _reference_config(4, eval_seeds)
        for seed in eval_seeds:
            response = client.get(
                f"/api/v1/runs/{run_id}/trajectory?evaluation_seed={seed}"
            )
            assert response.status_code == 200
            body = response.json()
            expected = replay_episode(
                "fixe",
                cfg.counter.reset_initial,
                11,
                seed,
                q_table=q_table,
                config=cfg,
            )
            assert body["run_id"] == run_id
            assert body["scenario"] == "reference"
            assert body["requested_policy"] == "apprise"
            assert body["policy"] == "fixe"
            assert body["evaluation_seed"] == seed
            assert body["training_seed"] == 11
            assert body["start_index"] == expected.start_index
            assert body["success"] == expected.success
            assert body["total_reward"] == expected.total_reward
            assert body["length"] == expected.length == len(body["transitions"])
            assert body["terminated"] == expected.terminated
            assert body["truncated"] == expected.truncated
            for step, expected_step in zip(
                body["transitions"], expected.transitions, strict=True
            ):
                assert step["step"] == expected_step.step
                assert step["state"] == expected_step.state
                assert step["action"] == expected_step.action
                assert step["reward"] == expected_step.reward
                assert step["next_state"] == expected_step.next_state
                assert step["terminated"] == expected_step.terminated
                assert step["truncated"] == expected_step.truncated
                assert step["blocked"] == expected_step.blocked
                assert step["transferred"] == expected_step.transferred
            again = client.get(
                f"/api/v1/runs/{run_id}/trajectory?evaluation_seed={seed}"
            ).json()
            assert again == body

        forced = client.get(
            f"/api/v1/runs/{run_id}/trajectory?evaluation_seed=101"
            "&start_index=1&scenario=variante"
        )
        assert forced.status_code == 200
        forced_body = forced.json()
        assert forced_body["scenario"] == "variante"
        assert forced_body["reset_value"] == cfg.counter.reset_variant
        assert forced_body["start_index"] == 1
        assert forced_body["transitions"][0]["x"] == 0
        assert forced_body["transitions"][0]["y"] == 4
        assert forced_body["transitions"][0]["counter"] == 0
        assert client.get(
            f"/api/v1/runs/{run_id}/trajectory?evaluation_seed=101"
            "&start_index=1&scenario=variante"
        ).json() == forced_body

        random_body = client.get(
            f"/api/v1/runs/{run_id}/trajectory?policy=aleatoire"
        )
        assert random_body.status_code == 200
        assert random_body.json()["policy"] == "aleatoire"
        assert random_body.json()["requested_policy"] == "aleatoire"

        invalid_seed = client.get(
            f"/api/v1/runs/{run_id}/trajectory?evaluation_seed=999"
        )
        assert invalid_seed.status_code == 422
        assert (
            invalid_seed.json()["errors"][0]["code"]
            == "graine_evaluation_invalide"
        )

        invalid_start = client.get(
            f"/api/v1/runs/{run_id}/trajectory?start_index=2"
        )
        assert invalid_start.status_code == 422
        assert invalid_start.json()["errors"][0]["code"] == "parametre_invalide"
    finally:
        manager.shutdown()


def test_export_csv_artifacts_are_compatible_with_project_deliverables(tmp_path):
    client, store, manager = _make_client(tmp_path)
    try:
        created = client.post(
            "/api/v1/runs",
            json=_run_request(
                episodes=3,
                graines_evaluation=[101, 102],
            ),
        )
        run_id = created.json()["runs"][0]["id"]
        assert _wait_terminal(client, run_id)["status"] == "terminé"

        journal = client.get(
            f"/api/v1/runs/{run_id}/export?format=csv&artifact=journal"
        )
        assert journal.status_code == 200
        assert journal.headers["content-type"].startswith("text/csv")
        assert "attachment" in journal.headers["content-disposition"]
        assert journal.text.splitlines()[0] == ",".join(JOURNAL_COLUMNS)
        journal_path = store.artifact_path(run_id, "transitions.csv")
        stats = validate_transition_journal(
            journal_path, _reference_config(3, (101, 102))
        )
        assert stats["episodes"] >= 1
        assert stats["runs"] == 1

        episodes = client.get(
            f"/api/v1/runs/{run_id}/export?format=csv&artifact=episodes"
        )
        assert episodes.status_code == 200
        assert episodes.text.splitlines()[0] == (
            "run,episode,mode,seed,epsilon,total_reward,length,success,"
            "terminated,truncated"
        )
        assert len(episodes.text.splitlines()) == 4

        evaluation = client.get(
            f"/api/v1/runs/{run_id}/export?format=csv&artifact=evaluation"
        )
        assert evaluation.status_code == 200
        assert evaluation.text.splitlines()[0] == (
            "policy,scenario,training_seed,episodes,success_rate,mean_return,"
            "mean_steps_success,truncation_rate"
        )
        assert len(evaluation.text.splitlines()) == 5

        evaluation_episodes = client.get(
            f"/api/v1/runs/{run_id}/export?format=csv"
            "&artifact=evaluation_episodes"
        )
        assert evaluation_episodes.status_code == 200
        assert len(evaluation_episodes.text.splitlines()) == 9

        bad_artifact = client.get(
            f"/api/v1/runs/{run_id}/export?format=csv&artifact=inconnu"
        )
        assert bad_artifact.status_code == 422
        assert bad_artifact.json()["errors"][0]["code"] == "requete_invalide"
    finally:
        manager.shutdown()


def test_cancel_running_run_blocks_delete_and_leaves_no_artifacts(tmp_path):
    client, store, manager = _make_client(tmp_path, max_workers=1)
    try:
        # En mode libre, deux départs totalement enclos produisent des
        # épisodes tronqués à 200 pas : le run reste assez long pour être annulé.
        config = copy.deepcopy(subject_preset())
        config["mode"] = "libre"
        config["grille"]["murs"] = [[0, 1], [1, 0], [0, 3], [1, 4]]
        config["grille"]["departs"] = [[0, 0], [0, 4]]
        config["episode"]["max_pas"] = 200
        payload = _run_request(
            config=config,
            episodes=5000,
            graines_evaluation=[101],
        )
        created = client.post("/api/v1/runs", json=payload)
        assert created.status_code == 201
        run_id = created.json()["runs"][0]["id"]

        deadline = time.monotonic() + 10.0
        progress_seen = False
        while time.monotonic() < deadline:
            detail = client.get(f"/api/v1/runs/{run_id}").json()
            if detail["status"] == "en cours" and detail["progress"]["episodes_done"] > 0:
                progress_seen = True
                break
            if detail["status"] in TERMINAL:
                raise AssertionError(f"run terminé trop tôt : {detail['status']}")
            time.sleep(0.005)
        assert progress_seen, "la progression du run en cours doit être visible"

        active_delete = client.delete(f"/api/v1/runs/{run_id}")
        assert active_delete.status_code == 409
        assert active_delete.json()["errors"][0]["code"] == "run_actif"

        cancel = client.post(f"/api/v1/runs/{run_id}/cancel")
        assert cancel.status_code == 200
        assert manager.wait_for(run_id, timeout=5.0)
        detail = _wait_terminal(client, run_id)
        assert detail["status"] == "annulé"
        assert detail["error"] is None
        assert not store.run_dir(run_id).exists()
        assert client.get(f"/api/v1/runs/{run_id}/metrics").status_code == 409
        assert client.get(f"/api/v1/runs/{run_id}/policy").status_code == 409

        idempotent = client.post(f"/api/v1/runs/{run_id}/cancel")
        assert idempotent.status_code == 200
        assert idempotent.json()["status"] == "annulé"

        deleted = client.delete(f"/api/v1/runs/{run_id}")
        assert deleted.status_code == 204
        assert client.get(f"/api/v1/runs/{run_id}").status_code == 404
    finally:
        manager.shutdown()


def test_failed_run_status_and_error_are_exposed(tmp_path, monkeypatch):
    client, store, manager = _make_client(tmp_path)
    try:
        import app.execution as execution_module

        def boom(*args, **kwargs):
            raise RuntimeError("panne simulée")

        monkeypatch.setattr(execution_module, "train_q", boom)
        created = client.post(
            "/api/v1/runs",
            json=_run_request(episodes=2, graines_evaluation=[101]),
        )
        assert created.status_code == 201
        run_id = created.json()["runs"][0]["id"]
        detail = _wait_terminal(client, run_id)
        assert detail["status"] == "échoué"
        assert "panne simulée" in detail["error"]
        assert "Échec de l'exécution" in detail["error"]
        assert not store.run_dir(run_id).exists()
        assert client.get(f"/api/v1/runs/{run_id}/export").status_code == 409
        assert client.delete(f"/api/v1/runs/{run_id}").status_code == 204
    finally:
        manager.shutdown()


def test_active_run_limit_is_enforced(tmp_path):
    client, _store, manager = _make_client(
        tmp_path, max_workers=1, max_active_runs=1
    )
    try:
        config = copy.deepcopy(subject_preset())
        config["mode"] = "libre"
        config["grille"]["murs"] = [[0, 1], [1, 0], [0, 3], [1, 4]]
        config["grille"]["departs"] = [[0, 0], [0, 4]]
        config["episode"]["max_pas"] = 200
        payload = _run_request(
            config=config,
            episodes=5000,
            graines_evaluation=[101],
        )
        first = client.post("/api/v1/runs", json=payload)
        assert first.status_code == 201
        second = client.post("/api/v1/runs", json=payload)
        assert second.status_code == 409
        assert second.json()["errors"][0]["code"] == "trop_de_runs_actifs"
        run_id = first.json()["runs"][0]["id"]
        client.post(f"/api/v1/runs/{run_id}/cancel")
        assert _wait_terminal(client, run_id)["status"] == "annulé"
    finally:
        manager.shutdown()


def test_history_and_artifacts_survive_application_restart(tmp_path):
    client, _store, manager = _make_client(tmp_path)
    try:
        created = client.post(
            "/api/v1/runs",
            json=_run_request(
                episodes=3,
                graines_evaluation=[101, 102],
            ),
        )
        run_id = created.json()["runs"][0]["id"]
        assert _wait_terminal(client, run_id)["status"] == "terminé"
        metrics_before = client.get(f"/api/v1/runs/{run_id}/metrics").json()
        policy_before = client.get(f"/api/v1/runs/{run_id}/policy").json()
        trajectory_before = client.get(
            f"/api/v1/runs/{run_id}/trajectory"
        ).json()
        export_before = client.get(f"/api/v1/runs/{run_id}/export").json()
    finally:
        manager.shutdown()

    restarted_client, restarted_store, restarted_manager = _make_client(tmp_path)
    try:
        listing = restarted_client.get("/api/v1/runs").json()
        assert listing["total"] == 1
        assert listing["items"][0]["id"] == run_id
        detail = restarted_client.get(f"/api/v1/runs/{run_id}")
        assert detail.status_code == 200
        assert detail.json()["status"] == "terminé"
        assert restarted_client.get(
            f"/api/v1/runs/{run_id}/metrics"
        ).json() == metrics_before
        assert restarted_client.get(
            f"/api/v1/runs/{run_id}/policy"
        ).json() == policy_before
        assert restarted_client.get(
            f"/api/v1/runs/{run_id}/trajectory"
        ).json() == trajectory_before
        assert restarted_client.get(
            f"/api/v1/runs/{run_id}/export"
        ).json() == export_before

        # Un run laissé "en cours" par un processus arrêté est marqué échoué.
        snapshot = restarted_store.get_run(run_id)
        interrupted_id = "interrompu01"
        restarted_store.create_run(
            run_id=interrupted_id,
            name="interrompu",
            status="en cours",
            config_mode=snapshot["config_mode"],
            subject_compliant=snapshot["subject_compliant"],
            exploration_mode="fixe",
            seed=11,
            engine_version=snapshot["engine_version"],
            episodes_total=2,
            config_snapshot=snapshot["config_snapshot"],
            training_snapshot=snapshot["training_snapshot"],
        )
        interrupted_dir = restarted_store.run_dir(interrupted_id)
        interrupted_dir.mkdir(parents=True)
        (interrupted_dir / "metrics.json").write_text("{}", encoding="utf-8")
        recovered_manager = JobManager(restarted_store)
        try:
            interrupted = restarted_store.get_run(interrupted_id)
            assert interrupted["status"] == "échoué"
            assert interrupted["error_message"] == INTERRUPT_MESSAGE
            assert not interrupted_dir.exists()
        finally:
            recovered_manager.shutdown()
    finally:
        restarted_manager.shutdown()


def test_completed_run_artifacts_integrity_and_corruption_are_detected(tmp_path):
    client, repository, manager = _make_client(tmp_path)
    try:
        created = client.post(
            "/api/v1/runs",
            json=_run_request(
                episodes=3,
                graines_evaluation=[101, 102],
            ),
        )
        run_id = created.json()["runs"][0]["id"]
        assert _wait_terminal(client, run_id)["status"] == "terminé"

        results = RunResultService(repository)
        report = results.verify_integrity(run_id)
        assert report == {
            "run_id": run_id,
            "artifacts": list(REQUIRED_ARTIFACTS),
            "q_table_shape": [75, 4],
        }
        run_dir = repository.run_dir(run_id)
        for filename in REQUIRED_ARTIFACTS:
            assert (run_dir / filename).is_file(), filename

        row = repository.get_run(run_id)
        assert repository.read_json_artifact(run_id, "config.json") == (
            row["config_snapshot"]
        )
        training_artifact = repository.read_json_artifact(
            run_id, "training.json"
        )
        assert training_artifact["run_id"] == run_id
        assert training_artifact["exploration_mode"] == "fixe"
        assert training_artifact["seed"] == 11
        assert training_artifact["engine_version"] == "0.1.0"
        assert training_artifact["parametres"] == row["training_snapshot"]
        q_table = repository.load_q_table(run_id)
        assert q_table.shape == (75, 4)
        assert q_table.dtype == np.float64
        metrics = client.get(f"/api/v1/runs/{run_id}/metrics").json()
        assert repository.read_json_artifact(run_id, "metrics.json") == metrics

        metrics_path = repository.artifact_path(run_id, "metrics.json")
        metrics_content = metrics_path.read_text(encoding="utf-8")
        metrics_path.unlink()
        missing = client.get(f"/api/v1/runs/{run_id}/metrics")
        assert missing.status_code == 500
        assert missing.json()["errors"][0]["code"] == "artefact_manquant"
        metrics_path.write_text(metrics_content, encoding="utf-8")

        metrics_path.write_text("{", encoding="utf-8")
        corrupted_metrics = client.get(f"/api/v1/runs/{run_id}/metrics")
        assert corrupted_metrics.status_code == 500
        assert corrupted_metrics.json()["errors"][0]["code"] == (
            "artefact_corrompu"
        )
        metrics_path.write_text(metrics_content, encoding="utf-8")

        q_path = repository.artifact_path(run_id, "q_table.npy")
        q_backup = q_path.read_bytes()
        np.save(q_path, np.zeros((2, 4), dtype=np.float64))
        corrupted_q = client.get(f"/api/v1/runs/{run_id}/policy")
        assert corrupted_q.status_code == 500
        assert corrupted_q.json()["errors"][0]["code"] == "artefact_corrompu"
        q_path.write_bytes(q_backup)
        assert client.get(f"/api/v1/runs/{run_id}/policy").status_code == 200
        assert results.verify_integrity(run_id)["q_table_shape"] == [75, 4]

        with pytest.raises(ValueError):
            repository.artifact_path(run_id, "../lab.sqlite3")
        with pytest.raises(ValueError):
            repository.artifact_path("../hors-run", "metrics.json")
    finally:
        manager.shutdown()


def test_identical_request_is_reproducible_across_runs(tmp_path):
    client, _repository, manager = _make_client(tmp_path)
    try:
        payload = _run_request(
            episodes=4,
            modes_exploration=["fixe"],
            graines_entrainement=[11],
            graines_evaluation=[101, 102],
        )
        run_ids: list[str] = []
        for _ in range(2):
            created = client.post("/api/v1/runs", json=payload)
            assert created.status_code == 201
            run_id = created.json()["runs"][0]["id"]
            assert _wait_terminal(client, run_id)["status"] == "terminé"
            run_ids.append(run_id)
        first, second = run_ids

        first_metrics = client.get(f"/api/v1/runs/{first}/metrics").json()
        second_metrics = client.get(f"/api/v1/runs/{second}/metrics").json()
        assert first_metrics["training"] == second_metrics["training"]
        assert first_metrics["evaluation"] == second_metrics["evaluation"]
        assert first_metrics["visited_states"] == (
            second_metrics["visited_states"]
        )

        first_export = client.get(f"/api/v1/runs/{first}/export").json()
        second_export = client.get(f"/api/v1/runs/{second}/export").json()
        assert np.array_equal(
            np.array(first_export["q_table"]),
            np.array(second_export["q_table"]),
        )
        assert first_export["config"] == second_export["config"]
        assert first_export["validation"] == second_export["validation"]
        assert first_export["training"] == second_export["training"]

        first_trajectory = client.get(
            f"/api/v1/runs/{first}/trajectory?evaluation_seed=101"
        ).json()
        second_trajectory = client.get(
            f"/api/v1/runs/{second}/trajectory?evaluation_seed=101"
        ).json()
        for body in (first_trajectory, second_trajectory):
            body.pop("run_id")
        assert first_trajectory == second_trajectory
    finally:
        manager.shutdown()
