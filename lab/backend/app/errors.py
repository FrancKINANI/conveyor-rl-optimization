"""Erreurs métier du laboratoire, indépendantes de FastAPI."""

from __future__ import annotations


class LabError(Exception):
    """Erreur structurée traduite en réponse HTTP par la couche API."""

    def __init__(self, code: str, message: str, field: str = "") -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


class ConfigurationRejectedError(LabError):
    """Configuration refusée par la validation du moteur (mode strict)."""

    def __init__(self, errors: list[dict[str, str]]) -> None:
        super().__init__("configuration_invalide", "Configuration refusée.")
        self.errors = errors


class RunNotFoundError(LabError):
    def __init__(self, run_id: str) -> None:
        super().__init__("run_introuvable", f"Run {run_id} introuvable.", "id")


class RunNotCompletedError(LabError):
    def __init__(self, status: str) -> None:
        super().__init__(
            "run_non_termine",
            "Les résultats ne sont disponibles que pour un run terminé "
            f"(statut actuel : {status}).",
            "status",
        )


class RunFinishedError(LabError):
    def __init__(self) -> None:
        super().__init__(
            "run_termine",
            "Le run est déjà terminé et ne peut pas être annulé.",
            "status",
        )


class RunActiveError(LabError):
    def __init__(self) -> None:
        super().__init__(
            "run_actif",
            "Annulez le run avant de le supprimer.",
            "status",
        )


class ActiveRunLimitError(LabError):
    def __init__(self, limit: int) -> None:
        super().__init__(
            "trop_de_runs_actifs",
            f"Limite de {limit} runs actifs atteinte. "
            "Attendez la fin ou annulez un run.",
        )


class InvalidParameterError(LabError):
    pass


class ArtifactMissingError(LabError):
    def __init__(self, filename: str, run_id: str | None = None) -> None:
        prefix = f"Artéfact manquant pour le run {run_id} : " if run_id else "Artéfact manquant : "
        super().__init__("artefact_manquant", f"{prefix}{filename}.")


class ArtifactNotFoundError(LabError):
    def __init__(self, filename: str) -> None:
        super().__init__(
            "artefact_introuvable",
            f"Artéfact {filename} introuvable pour ce run.",
            "artifact",
        )


class ArtifactCorruptedError(LabError):
    def __init__(self, filename: str, detail: str) -> None:
        super().__init__(
            "artefact_corrompu",
            f"Artéfact {filename} illisible ou incohérent : {detail}",
        )
