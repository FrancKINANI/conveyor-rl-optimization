"""Adaptateur FastAPI du laboratoire : routes minces et gestion des erreurs HTTP."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.errors import (
    ActiveRunLimitError,
    ArtifactCorruptedError,
    ArtifactMissingError,
    ArtifactNotFoundError,
    ConfigurationRejectedError,
    InvalidParameterError,
    LabError,
    RunActiveError,
    RunFinishedError,
    RunNotCompletedError,
    RunNotFoundError,
)
from app.jobs import JobManager
from app.repository import RunRepository
from app.results import RunResultService
from app.schemas import (
    ConfigPayload,
    ConfigValidationResponse,
    ErrorResponse,
    ExplorationMode,
    ExportArtifact,
    ExportFormat,
    Mode,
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
    ValidationIssueOut,
)
from app.service import RunService, validation_to_dict

API_PREFIX = "/api/v1"
_ERROR_STATUS: dict[type[LabError], int] = {
    RunNotFoundError: 404,
    ArtifactNotFoundError: 404,
    ActiveRunLimitError: 409,
    RunNotCompletedError: 409,
    RunFinishedError: 409,
    RunActiveError: 409,
    InvalidParameterError: 422,
    ConfigurationRejectedError: 422,
    ArtifactMissingError: 500,
    ArtifactCorruptedError: 500,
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


def _validation_response(result: Any) -> ConfigValidationResponse:
    return ConfigValidationResponse.model_validate(validation_to_dict(result))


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
    repository: RunRepository | None = None,
    manager: JobManager | None = None,
) -> FastAPI:
    run_repository = (
        repository if repository is not None else RunRepository(_default_data_dir())
    )
    run_manager = manager if manager is not None else JobManager(run_repository)
    run_service = RunService(run_repository, run_manager)
    run_results = RunResultService(run_repository)

    application = FastAPI(
        title="Convoyeur RL — Laboratoire",
        version="0.1.0",
        description=(
            "API locale du laboratoire RL. Le moteur Python partagé est l'unique "
            "source des règles du convoyeur et du Q-learning."
        ),
    )
    application.state.repository = run_repository
    application.state.manager = run_manager
    application.state.service = run_service
    application.state.results = run_results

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

    @application.exception_handler(LabError)
    async def handle_lab_error(
        request: Request, exc: LabError
    ) -> JSONResponse:
        status_code = _ERROR_STATUS.get(type(exc), 500)
        if isinstance(exc, ConfigurationRejectedError):
            content = _error_payload(exc.errors)
        else:
            content = _error_payload(
                [
                    {
                        "code": exc.code,
                        "champ": exc.field,
                        "message": exc.message,
                    }
                ]
            )
        return JSONResponse(status_code=status_code, content=content)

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

    @application.get(
        f"{API_PREFIX}/config/preset",
        response_model=ConfigPayload,
        summary="Préréglage « sujet » (grille 5x5, mode strict)",
    )
    def get_config_preset() -> ConfigPayload:
        return ConfigPayload.model_validate(run_service.preset())

    @application.post(
        f"{API_PREFIX}/config/validate",
        response_model=ConfigValidationResponse,
        responses={422: {"model": ErrorResponse}},
        summary="Valider une configuration et calculer les distances BFS",
    )
    def post_config_validate(
        payload: ConfigPayload,
    ) -> ConfigValidationResponse:
        result = run_service.validate(payload.model_dump(), payload.mode)
        return _validation_response(result)

    @application.post(
        f"{API_PREFIX}/runs",
        response_model=RunCreateResponse,
        status_code=201,
        responses={422: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Créer et lancer un ou plusieurs runs depuis une configuration validée",
    )
    def post_runs(payload: RunCreateRequest) -> RunCreateResponse:
        rows = run_service.create_runs(payload)
        return RunCreateResponse(runs=[_detail_from_row(row) for row in rows])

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
        rows, total = run_service.list_runs(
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
        return _detail_from_row(run_service.get_run(run_id))

    @application.post(
        f"{API_PREFIX}/runs/{{run_id}}/cancel",
        response_model=RunDetailOut,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Demander l'annulation d'un run en attente ou en cours",
    )
    def post_run_cancel(run_id: str) -> RunDetailOut:
        return _detail_from_row(run_service.cancel_run(run_id))

    @application.get(
        f"{API_PREFIX}/runs/{{run_id}}/metrics",
        response_model=RunMetricsResponse,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Courbes d'entraînement et métriques d'évaluation",
    )
    def get_run_metrics(run_id: str) -> RunMetricsResponse:
        return run_results.metrics(run_id)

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
        return run_results.policy(run_id, counter=counter)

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
        return run_results.trajectory(
            run_id,
            scenario=scenario,
            policy=policy,
            evaluation_seed=evaluation_seed,
            start_index=start_index,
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
        if format == "csv":
            content, filename = run_results.export_csv(run_id, artifact)
            return Response(
                content=content,
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": (
                        f'attachment; filename="{filename}"'
                    )
                },
            )
        return run_results.export_json(run_id)

    @application.delete(
        f"{API_PREFIX}/runs/{{run_id}}",
        status_code=204,
        responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
        summary="Supprimer un run terminé et ses artéfacts",
    )
    def delete_run(run_id: str) -> Response:
        run_service.delete_run(run_id)
        return Response(status_code=204)

    return application


app = create_app()
