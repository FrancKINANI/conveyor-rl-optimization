"""Orchestration des runs : validation, création, annulation, suppression.

Le service ne dépend pas de FastAPI. Il combine le moteur partagé, le
repository de persistance et le gestionnaire de jobs.
"""

from __future__ import annotations

import uuid
from typing import Any

from conveyor_rl.engine import (
    ENGINE_VERSION,
    LabValidationResult,
    subject_preset,
    validate_lab_config,
)
from app.errors import (
    ConfigurationRejectedError,
    RunActiveError,
    RunFinishedError,
    RunNotFoundError,
)
from app.jobs import JobManager
from app.repository import RunRepository
from app.schemas import RunCreateRequest


def validation_to_dict(result: LabValidationResult) -> dict[str, Any]:
    return {
        "mode": result.mode,
        "valid": result.valid,
        "subject_compliant": result.subject_compliant,
        "errors": [
            {"code": issue.code, "champ": issue.field, "message": issue.message}
            for issue in result.errors
        ],
        "warnings": [
            {"code": issue.code, "champ": issue.field, "message": issue.message}
            for issue in result.warnings
        ],
        "reference_distances": list(result.reference_distances),
        "variant_distances": list(result.variant_distances),
    }


class RunService:
    """Cycle applicatif des runs, indépendant du transport HTTP."""

    def __init__(self, repository: RunRepository, manager: JobManager) -> None:
        self.repository = repository
        self.manager = manager

    def preset(self) -> dict[str, Any]:
        return subject_preset()

    def validate(self, raw_config: dict[str, Any], mode: str) -> LabValidationResult:
        return validate_lab_config(raw_config, mode=mode)

    def create_runs(self, payload: RunCreateRequest) -> list[dict[str, Any]]:
        raw_config = payload.config.model_dump()
        validation = self.validate(raw_config, payload.config.mode)
        if not validation.valid:
            raise ConfigurationRejectedError(
                [
                    {
                        "code": issue.code,
                        "champ": issue.field,
                        "message": issue.message,
                    }
                    for issue in validation.errors
                ]
            )
        training_snapshot = payload.training.model_dump()
        modes = training_snapshot["modes_exploration"]
        seeds = training_snapshot["graines_entrainement"]
        self.manager.ensure_capacity(len(modes) * len(seeds))
        config_snapshot = {
            "config": raw_config,
            "validation": validation_to_dict(validation),
        }
        created_rows: list[dict[str, Any]] = []
        submissions: list[tuple[str, str, int]] = []
        for exploration_mode in modes:
            for seed_value in seeds:
                run_id = uuid.uuid4().hex[:12]
                if payload.nom:
                    name = (
                        f"{payload.nom} · {exploration_mode} · "
                        f"graine {seed_value}"
                    )
                else:
                    name = f"{exploration_mode}_s{seed_value}"
                row = self.repository.create_run(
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
                submissions.append(
                    (run_id, exploration_mode, int(seed_value))
                )
        for run_id, exploration_mode, seed_value in submissions:
            self.manager.submit(
                run_id,
                config_snapshot=config_snapshot,
                training_snapshot=training_snapshot,
                exploration_mode=exploration_mode,
                seed=seed_value,
            )
        return created_rows

    def list_runs(self, **filters: Any) -> tuple[list[dict[str, Any]], int]:
        return self.repository.list_runs(**filters)

    def get_run(self, run_id: str) -> dict[str, Any]:
        row = self.repository.get_run(run_id)
        if row is None:
            raise RunNotFoundError(run_id)
        return row

    def cancel_run(self, run_id: str) -> dict[str, Any]:
        row = self.get_run(run_id)
        status = row["status"]
        if status == "annulé":
            return row
        if status in ("terminé", "échoué"):
            raise RunFinishedError()
        self.manager.request_cancel(run_id)
        if status == "en attente":
            self.repository.mark_cancelled(run_id)
        updated = self.repository.get_run(run_id)
        assert updated is not None
        if updated["status"] in ("terminé", "échoué"):
            raise RunFinishedError()
        return updated

    def delete_run(self, run_id: str) -> None:
        row = self.get_run(run_id)
        if row["status"] in ("en attente", "en cours"):
            raise RunActiveError()
        self.repository.delete_run(run_id)
