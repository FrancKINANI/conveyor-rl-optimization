"""Application FastAPI du laboratoire : configuration et validation (P7.2)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from conveyor_rl.engine import (
    LabValidationResult,
    subject_preset,
    validate_lab_config,
)
from app.schemas import (
    ConfigPayload,
    ConfigValidationResponse,
    ErrorResponse,
    ValidationIssueOut,
)

API_PREFIX = "/api/v1"

app = FastAPI(
    title="Convoyeur RL — Laboratoire",
    version="0.1.0",
    description=(
        "API locale du laboratoire RL. Le moteur Python partagé est l'unique "
        "source des règles du convoyeur et du Q-learning."
    ),
)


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


@app.exception_handler(RequestValidationError)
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


@app.exception_handler(StarletteHTTPException)
async def handle_http_exception(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict):
        code = str(detail.get("code", "erreur_http"))
        champ = str(detail.get("champ", ""))
        message = str(detail.get("message", "Erreur HTTP."))
    elif exc.status_code == 404:
        code = "introuvable"
        champ = ""
        message = "Ressource introuvable."
    elif exc.status_code == 405:
        code = "methode_non_autorisee"
        champ = ""
        message = "Méthode non autorisée sur cette route."
    else:
        code = "erreur_http"
        champ = ""
        message = "Erreur HTTP."
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(
            [{"code": code, "champ": champ, "message": message}]
        ),
    )


@app.exception_handler(ValueError)
async def handle_value_error(request: Request, exc: ValueError) -> JSONResponse:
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


@app.get(
    f"{API_PREFIX}/config/preset",
    response_model=ConfigPayload,
    summary="Préréglage « sujet » (grille 5x5, mode strict)",
)
def get_config_preset() -> ConfigPayload:
    return ConfigPayload.model_validate(subject_preset())


@app.post(
    f"{API_PREFIX}/config/validate",
    response_model=ConfigValidationResponse,
    responses={422: {"model": ErrorResponse}},
    summary="Valider une configuration et calculer les distances BFS",
)
def post_config_validate(payload: ConfigPayload) -> ConfigValidationResponse:
    result = validate_lab_config(payload.model_dump(), mode=payload.mode)
    return _validation_response(result)
