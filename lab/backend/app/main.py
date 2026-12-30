"""Application FastAPI du laboratoire : configuration, runs et résultats P7."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from conveyor_rl.engine import (
    ENGINE_VERSION,
    LabValidationResult,
    decode_state,
    encode_state,
    greedy_actions,
    replay_episode,
    subject_preset,
    validate_lab_config,
)
from app.jobs import RunManager, build_engine_config
from app.schemas import (
    ConfigPayload,
    ConfigValidationResponse,
    ErrorResponse,
    ExplorationMode,
    ExportArtifact,
    ExportFormat,
    GridPayload,
    Mode,
    PolicyCellOut,
    RunCreateRequest,
    RunCreateResponse,
    RunDetailOut,
    RunExportResponse,
    RunListResponse,
    RunMetricsResponse,
    RunPolicyResponse,
    RunProgressOut,
    RunStatus,
    RunSummaryOut,
    RunTrajectoryResponse,
    TrainingPayload,
    TrajectoryStepOut,
    ValidationIssueOut,
)
from app.store import RunStore

API_PREFIX = "/api/v1"
_CSV_ARTIFACTS: dict[str, tuple[str, str]] = {
    "journal": ("transitions.csv", "journal_transitions"),
    "episodes": ("episodes.csv", "episodes_entrainement"),
    "evaluation": ("evaluation_metrics.csv", "metriques_evaluation"),
    "evaluation_episodes": (
        "evaluation_episodes.csv",
        "episodes_evaluation",
    ),
}


def _default_data_dir() -> Path:
    configured = os.environ.get("LAB_DATA_DIR")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[2] / "data"


def _format_field(loc: tuple[Any, ...]) -> str:
    parts = [part for part in loc if part != "body"]
    field = ""
    for part in parts:
        if isinstance(part, int):
            field += f"[{part}]"
        elif field:
            field += f".{part}"
        else:
            field = str(part)
    return field


def _validation_error_message(error_type: str, field: str) -> str:
    if error_type == "missing":
        if not field:
            return "Le corps de la requête est requis."
        return f"Le champ {field} est requis."
    if error_type == "extra_forbidden":
        return f"Le champ {field} n'est pas autorisé."
    if error_type == "literal_error":
        return f"Valeur non autorisée pour {field}."
    if error_type in ("int_parsing", "int_type"):
        return f"Un entier est attendu pour {field}."
    if error_type in ("list_type", "model_type", "dict_type"):
        return f"Structure invalide pour {field}."
    if not field:
        return "Requête invalide."
    return f"Valeur invalide pour {field}."


def _error_payload(issues: list[dict[str, str]]) -> dict[str, Any]:
    return {"errors": issues}


def _issue_out(issue: Any) -> ValidationIssueOut:
    return ValidationIssueOut(
        code=issue.code,
        champ=issue.field,
        message=issue.message,
    )


def _validation_response(result: LabValidationResult) -> ConfigValidationResponse:
    return ConfigValidationResponse(
        mode=result.mode,
        valid=result.valid,
        subject_compliant=result.subject_compliant,
        errors=[_issue_out(issue) for issue in result.errors],
        warnings=[_issue_out(issue) for issue in result.warnings],
        reference_distances=list(result.reference_distances),
        variant_distances=list(result.variant_distances),
    )


def _summary_from_row(row: dict[str, Any]) -> RunSummaryOut:
    total = int(row["episodes_total"])
    done = int(row["episodes_done"])
    percent = round(100.0 * done / total, 2) if total > 0 else 0.0
    return RunSummaryOut(
        id=row["id"],
        name=row["name"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        status=row["status"],
        mode=row["config_mode"],
        subject_compliant=bool(row["subject_compliant"]),
        exploration_mode=row["exploration_mode"],
        seed=int(row["seed"]),
        engine_version=row["engine_version"],
        progress=RunProgressOut(
            episodes_done=done,
            episodes_total=total,
            percent=percent,
        ),
        error=row["error_message"],
    )


def _detail_from_row(row: dict[str, Any]) -> RunDetailOut:
    summary = _summary_from_row(row)
    snapshot = row["config_snapshot"]
    return RunDetailOut(
        **summary.model_dump(),
        config=ConfigPayload.model_validate(snapshot["config"]),
        validation=ConfigValidationResponse.model_validate(
            snapshot["validation"]
        ),
        training=TrainingPayload.model_validate(row["training_snapshot"]),
    )


def create_app(
    store: RunStore | None = None,
    manager: RunManager | None = None,
) -> FastAPI:
    run_store = store if store is not None else RunStore(_default_data_dir())
    run_manager = manager if manager is not None else RunManager(run_store)

    application = FastAPI(
        title="Convoyeur RL — Laboratoire",
        version="0.1.0",
        description=(
            "API locale du laboratoire RL. Le moteur Python partagé est l'unique "
            "source des règles du convoyeur et du Q-learning."
        ),
    )
    application.state.store = run_store
    application.state.manager = run_manager

    @application.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        issues: list[dict[str, str]] = []
        for error in exc.errors():
            field = _format_field(tuple(error.get("loc", ())))
            error_type = str(error.get("type", ""))
            if error_type == "json_invalid":
                issues.append(
                    {
                        "code": "json_invalide",
                        "champ": "",
                        "message": "Le corps JSON est invalide.",
                    }
                )
                continue
            issues.append(
                {
                    "code": "requete_invalide",
                    "champ": field,
                    "message": _validation_error_message(error_type, field),
                }
            )
        return JSONResponse(status_code=422, content=_error_payload(issues))

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict):
            if "errors" in detail and isinstance(detail["errors"], list):
                content = {"errors": detail["errors"]}
            else:
                code = str(detail.get("code", "erreur_http"))
                champ = str(detail.get("champ", ""))
                message = str(detail.get("message", "Erreur HTTP."))
                content = _error_payload(
                    [{"code": code, "champ": champ, "message": message}]
                )
        elif exc.status_code == 404:
            content = _error_payload(
                [
                    {
                        "code": "introuvable",
                        "champ": "",
                        "message": "Ressource introuvable.",
                    }
                ]
            )
        elif exc.status_code == 405:
            content = _error_payload(
                [
                    {
                        "code": "methode_non_autorisee",
                        "champ": "",
                        "message": "Méthode non autorisée sur cette route.",
                    }
                ]
            )
        else:
            content = _error_payload(
                [
                    {
                        "code": "erreur_http",
                        "champ": "",
                        "message": "Erreur HTTP.",
                    }
                ]
            )
        return JSONResponse(status_code=exc.status_code, content=content)

    @application.exception_handler(ValueError)
    async def handle_value_error(
        request: Request, exc: ValueError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                [
                    {
                        "code": "configuration_invalide",
                        "champ": "",
                        "message": str(exc),
                    }
                ]
            ),
        )

    def _get_run_or_404(run_id: str) -> dict[str, Any]:
        row = run_store.get_run(run_id)
        if row is None:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "run_introuvable",
                    "champ": "id",
                    "message": f"Run {run_id} introuvable.",
                },
            )
        return row

    def _require_completed(row: dict[str, Any]) -> None:
        if row["status"] != "terminé":
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "run_non_termine",
                    "champ": "status",
                    "message": (
                        "Les résultats ne sont disponibles que pour un run "
                        f"terminé (statut actuel : {row['status']})."
                    ),
                },
            )

    def _read_artifact_json(run_id: str, filename: str) -> Any:
        path = run_store.artifact_path(run_id, filename)
        if not path.is_file():
            raise HTTPException(
                status_code=500,
                detail={
                    "code": "artefact_manquant",
                    "champ": "",
                    "message": f"Artéfact manquant pour le run {run_id} : {filename}.",
                },
            )
        return json.loads(path.read_text(encoding="utf-8"))

    def _load_q_table(run_id: str) -> np.ndarray:
        path = run_store.artifact_path(run_id, "q_table.npy")
        if not path.is_file():
            raise HTTPException(
                status_code=500,
                detail={
                    "code": "artefact_manquant",
                    "champ": "",
                    "message": f"Table Q manquante pour le run {run_id}.",
                },
            )
        return np.load(path, allow_pickle=False)

    @application.get(
        f"{API_PREFIX}/config/preset",
        response_model=ConfigPayload,
        summary="Préréglage « sujet » (grille 5x5, mode strict)",
    )
    def get_config_preset() -> ConfigPayload:
        return ConfigPayload.model_validate(subject_preset())

    @application.post(
        f"{API_PREFIX}/config/validate",
        response_model=ConfigValidationResponse,
        responses={422: {"model": ErrorResponse}},
        summary="Valider une configuration et calculer les distances BFS",
    )
    def post_config_validate(
        payload: ConfigPayload,
    ) -> ConfigValidationResponse:
        result = validate_lab_config(payload.model_dump(), mode=payload.mode)
        return _validation_response(result)

    @application.post(
        f"{API_PREFIX}/runs",
        response_model=RunCreateResponse,
        status_code=201,
        responses={422: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Créer et lancer un ou plusieurs runs depuis une configuration validée",
    )
    def post_runs(payload: RunCreateRequest) -> RunCreateResponse:
        raw_config = payload.config.model_dump()
        validation = validate_lab_config(raw_config, mode=payload.config.mode)
        if not validation.valid:
            raise HTTPException(
                status_code=422,
                detail={
                    "errors": [
                        {
                            "code": issue.code,
                            "champ": issue.field,
                            "message": issue.message,
                        }
                        for issue in validation.errors
                    ]
                },
            )
        training_snapshot = payload.training.model_dump()
        modes = training_snapshot["modes_exploration"]
        seeds = training_snapshot["graines_entrainement"]
        planned = len(modes) * len(seeds)
        if run_store.count_active_runs() + planned > run_manager.max_active_runs:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "trop_de_runs_actifs",
                    "champ": "",
                    "message": (
                        f"Limite de {run_manager.max_active_runs} runs actifs "
                        "atteinte. Attendez la fin ou annulez un run."
                    ),
                },
            )
        validation_snapshot = _validation_response(validation).model_dump()
        config_snapshot = {
            "config": raw_config,
            "validation": validation_snapshot,
        }
        created_rows: list[dict[str, Any]] = []
        submissions: list[tuple[str, str, int]] = []
        for exploration_mode in modes:
            for seed_value in seeds:
                run_id = uuid.uuid4().hex[:12]
                if payload.nom:
                    name = f"{payload.nom} · {exploration_mode} · graine {seed_value}"
                else:
                    name = f"{exploration_mode}_s{seed_value}"
                row = run_store.create_run(
                    run_id=run_id,
                    name=name,
                    status="en attente",
                    config_mode=payload.config.mode,
                    subject_compliant=bool(validation.subject_compliant),
                    exploration_mode=exploration_mode,
                    seed=int(seed_value),
                    engine_version=ENGINE_VERSION,
                    episodes_total=int(training_snapshot["episodes"]),
                    config_snapshot=config_snapshot,
                    training_snapshot=training_snapshot,
                )
                created_rows.append(row)
                submissions.append((run_id, exploration_mode, int(seed_value)))
        response = RunCreateResponse(
            runs=[_detail_from_row(row) for row in created_rows]
        )
        for run_id, exploration_mode, seed_value in submissions:
            run_manager.submit(
                run_id,
                config_snapshot=config_snapshot,
                training_snapshot=training_snapshot,
                exploration_mode=exploration_mode,
                seed=seed_value,
            )
        return response

    @application.get(
        f"{API_PREFIX}/runs",
        response_model=RunListResponse,
        summary="Lister l'historique des runs (filtres et pagination)",
    )
    def get_runs(
        status: RunStatus | None = Query(default=None),
        mode: Mode | None = Query(default=None),
        exploration_mode: ExplorationMode | None = Query(default=None),
        seed: int | None = Query(default=None, ge=0),
        subject_compliant: bool | None = Query(default=None),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> RunListResponse:
        rows, total = run_store.list_runs(
            status=status,
            config_mode=mode,
            exploration_mode=exploration_mode,
            seed=seed,
            subject_compliant=subject_compliant,
            limit=limit,
            offset=offset,
        )
        return RunListResponse(
            items=[_summary_from_row(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    @application.get(
        f"{API_PREFIX}/runs/{{run_id}}",
        response_model=RunDetailOut,
        responses={404: {"model": ErrorResponse}},
        summary="Détail, statut et progression d'un run",
    )
    def get_run(run_id: str) -> RunDetailOut:
        return _detail_from_row(_get_run_or_404(run_id))

    @application.post(
        f"{API_PREFIX}/runs/{{run_id}}/cancel",
        response_model=RunDetailOut,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Demander l'annulation d'un run en attente ou en cours",
    )
    def post_run_cancel(run_id: str) -> RunDetailOut:
        row = _get_run_or_404(run_id)
        status = row["status"]
        if status == "annulé":
            return _detail_from_row(row)
        if status in ("terminé", "échoué"):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "run_termine",
                    "champ": "status",
                    "message": (
                        "Le run est déjà terminé et ne peut pas être annulé."
                    ),
                },
            )
        run_manager.request_cancel(run_id)
        if status == "en attente":
            run_store.mark_cancelled(run_id)
        updated = run_store.get_run(run_id)
        assert updated is not None
        if updated["status"] in ("terminé", "échoué"):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "run_termine",
                    "champ": "status",
                    "message": (
                        "Le run est déjà terminé et ne peut pas être annulé."
                    ),
                },
            )
        return _detail_from_row(updated)

    @application.get(
        f"{API_PREFIX}/runs/{{run_id}}/metrics",
        response_model=RunMetricsResponse,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Courbes d'entraînement et métriques d'évaluation",
    )
    def get_run_metrics(run_id: str) -> RunMetricsResponse:
        row = _get_run_or_404(run_id)
        _require_completed(row)
        payload = _read_artifact_json(run_id, "metrics.json")
        return RunMetricsResponse.model_validate(payload)

    @application.get(
        f"{API_PREFIX}/runs/{{run_id}}/policy",
        response_model=RunPolicyResponse,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Politique gloutonne et valeurs Q pour un compteur donné",
    )
    def get_run_policy(
        run_id: str,
        counter: int | None = Query(default=None, ge=0),
    ) -> RunPolicyResponse:
        row = _get_run_or_404(run_id)
        _require_completed(row)
        snapshots = row["config_snapshot"]
        config = snapshots["config"]
        grid = config["grille"]
        counter_max = int(config["compteur"]["max"])
        initial_counter = int(config["compteur"]["initial"])
        selected_counter = initial_counter if counter is None else int(counter)
        if not 0 <= selected_counter <= counter_max:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "compteur_invalide",
                    "champ": "counter",
                    "message": (
                        f"Le compteur doit être dans [0, {counter_max}], "
                        f"reçu {selected_counter}."
                    ),
                },
            )
        metrics = _read_artifact_json(run_id, "metrics.json")
        visited_states = [int(state) for state in metrics["visited_states"]]
        visited_set = set(visited_states)
        q_table = _load_q_table(run_id)
        actions = list(config["actions"])
        n = int(grid["n"])
        walls = {tuple(coord) for coord in grid["murs"]}
        entry = tuple(grid["A"])
        exit_cell = tuple(grid["B"])
        depot = tuple(grid["depot"])
        starts = {tuple(coord) for coord in grid["departs"]}
        cells: list[PolicyCellOut] = []
        for x in range(n):
            for y in range(n):
                state = encode_state(
                    x,
                    y,
                    selected_counter,
                    rows=n,
                    cols=n,
                    counter_max=counter_max,
                )
                position = (x, y)
                if position in walls:
                    kind = "mur"
                elif position == entry:
                    kind = "A"
                elif position == exit_cell:
                    kind = "B"
                elif position == depot:
                    kind = "depot"
                elif position in starts:
                    kind = "depart"
                else:
                    kind = "vide"
                row_values = q_table[state]
                maximisers = list(greedy_actions(row_values))
                cells.append(
                    PolicyCellOut(
                        x=x,
                        y=y,
                        state=state,
                        kind=kind,
                        visited=state in visited_set,
                        q_values=[float(value) for value in row_values],
                        greedy_actions=maximisers,
                        greedy_action_names=[
                            actions[index] for index in maximisers
                        ],
                    )
                )
        return RunPolicyResponse(
            run_id=run_id,
            counter=selected_counter,
            counter_max=counter_max,
            actions=actions,
            grid=GridPayload.model_validate(grid),
            cells=cells,
            visited_states=visited_states,
            unvisited_states=[
                state
                for state in range(q_table.shape[0])
                if state not in visited_set
            ],
        )

    @application.get(
        f"{API_PREFIX}/runs/{{run_id}}/trajectory",
        response_model=RunTrajectoryResponse,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Rejouer une trajectoire déterministe pour un départ et une graine",
    )
    def get_run_trajectory(
        run_id: str,
        scenario: Literal["reference", "variante"] = Query(default="reference"),
        policy: Literal["apprise", "aleatoire"] = Query(default="apprise"),
        evaluation_seed: int | None = Query(default=None, ge=0),
        start_index: int | None = Query(default=None, ge=0),
    ) -> RunTrajectoryResponse:
        row = _get_run_or_404(run_id)
        _require_completed(row)
        cfg = build_engine_config(
            row["config_snapshot"], row["training_snapshot"]
        )
        reset_value = (
            cfg.counter.reset_initial
            if scenario == "reference"
            else cfg.counter.reset_variant
        )
        if evaluation_seed is None:
            selected_seed = int(cfg.evaluation.seeds[0])
        else:
            selected_seed = int(evaluation_seed)
        if selected_seed not in cfg.evaluation.seeds:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "graine_evaluation_invalide",
                    "champ": "evaluation_seed",
                    "message": (
                        "La graine d'évaluation doit être une des graines "
                        "configurées pour ce run."
                    ),
                },
            )
        engine_policy = (
            "aleatoire" if policy == "aleatoire" else row["exploration_mode"]
        )
        q_table = None if engine_policy == "aleatoire" else _load_q_table(run_id)
        try:
            episode = replay_episode(
                engine_policy,
                reset_value,
                int(row["seed"]),
                selected_seed,
                q_table=q_table,
                config=cfg,
                start_index=start_index,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "parametre_invalide",
                    "champ": "start_index",
                    "message": str(exc),
                },
            ) from exc
        n = cfg.grid.n
        counter_max = cfg.counter.max_value
        steps: list[TrajectoryStepOut] = []
        for record in episode.transitions:
            x, y, counter = decode_state(
                record.state,
                rows=n,
                cols=n,
                counter_max=counter_max,
            )
            next_x, next_y, next_counter = decode_state(
                record.next_state,
                rows=n,
                cols=n,
                counter_max=counter_max,
            )
            steps.append(
                TrajectoryStepOut(
                    step=int(record.step),
                    state=int(record.state),
                    x=x,
                    y=y,
                    counter=counter,
                    action=int(record.action),
                    action_name=cfg.actions[int(record.action)],
                    reward=float(record.reward),
                    next_state=int(record.next_state),
                    next_x=next_x,
                    next_y=next_y,
                    next_counter=next_counter,
                    terminated=bool(record.terminated),
                    truncated=bool(record.truncated),
                    blocked=bool(record.blocked),
                    transferred=bool(record.transferred),
                )
            )
        return RunTrajectoryResponse(
            run_id=run_id,
            scenario=scenario,
            reset_value=int(reset_value),
            requested_policy=policy,
            policy=engine_policy,
            training_seed=int(row["seed"]),
            evaluation_seed=selected_seed,
            start_index=int(episode.start_index),
            starts=[list(coord) for coord in cfg.grid.starts],
            success=bool(episode.success),
            total_reward=float(episode.total_reward),
            length=int(episode.length),
            terminated=bool(episode.terminated),
            truncated=bool(episode.truncated),
            transitions=steps,
        )

    @application.get(
        f"{API_PREFIX}/runs/{{run_id}}/export",
        response_model=RunExportResponse,
        responses={
            200: {
                "content": {
                    "text/csv": {"schema": {"type": "string"}},
                }
            },
            404: {"model": ErrorResponse},
            409: {"model": ErrorResponse},
        },
        summary="Exporter un run en JSON complet ou en CSV compatible",
    )
    def get_run_export(
        run_id: str,
        format: ExportFormat = Query(default="json"),
        artifact: ExportArtifact = Query(default="journal"),
    ) -> RunExportResponse | Response:
        row = _get_run_or_404(run_id)
        _require_completed(row)
        if format == "csv":
            filename, suffix = _CSV_ARTIFACTS[artifact]
            path = run_store.artifact_path(run_id, filename)
            if not path.is_file():
                raise HTTPException(
                    status_code=404,
                    detail={
                        "code": "artefact_introuvable",
                        "champ": "artifact",
                        "message": f"Artéfact {filename} introuvable pour ce run.",
                    },
                )
            return Response(
                content=path.read_text(encoding="utf-8"),
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": (
                        f'attachment; filename="{run_id}_{suffix}.csv"'
                    )
                },
            )
        snapshot = row["config_snapshot"]
        metrics_payload = _read_artifact_json(run_id, "metrics.json")
        q_table = _load_q_table(run_id)
        return RunExportResponse(
            run_id=row["id"],
            name=row["name"],
            created_at=row["created_at"],
            engine_version=row["engine_version"],
            config=ConfigPayload.model_validate(snapshot["config"]),
            validation=ConfigValidationResponse.model_validate(
                snapshot["validation"]
            ),
            training={
                **row["training_snapshot"],
                "exploration_mode": row["exploration_mode"],
                "seed": int(row["seed"]),
            },
            metrics=RunMetricsResponse.model_validate(metrics_payload),
            q_table=[[float(value) for value in line] for line in q_table],
        )

    @application.delete(
        f"{API_PREFIX}/runs/{{run_id}}",
        status_code=204,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Supprimer un run terminé et ses artéfacts",
    )
    def delete_run(run_id: str) -> Response:
        row = _get_run_or_404(run_id)
        if row["status"] in ("en attente", "en cours"):
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "run_actif",
                    "champ": "status",
                    "message": "Annulez le run avant de le supprimer.",
                },
            )
        run_store.delete_run(run_id)
        return Response(status_code=204)

    return application


app = create_app()
