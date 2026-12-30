"""Schémas Pydantic du contrat API ``/api/v1`` du laboratoire."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from conveyor_rl.engine import ACTIONS, DEFAULT_MODE

Mode = Literal["strict", "libre"]


class GridPayload(BaseModel):
    """Grille fixe 5x5 : coordonnées ``[x, y]`` (x ligne, y colonne)."""

    model_config = ConfigDict(extra="forbid")

    n: int = Field(default=5, description="Dimension fixe de la grille (5x5).")
    murs: list[list[int]] = Field(description="Coordonnées des murs.")
    A: list[int] = Field(description="Case d'entrée du convoyeur.")
    B: list[int] = Field(description="Case de sortie du convoyeur.")
    depot: list[int] = Field(description="Case du dépôt D.")
    departs: list[list[int]] = Field(description="Cases de départ.")


class CounterPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max: int = Field(description="Valeur maximale du compteur.")
    initial: int = Field(description="Valeur initiale du compteur.")
    reset_initial: int = Field(description="Valeur de reset du scénario référence.")
    reset_variante: int = Field(description="Valeur de reset du scénario variante.")


class RewardsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pas: int = Field(description="Composante additive par pas.")
    bloque: int = Field(description="Composante additive en cas de blocage.")
    reussite: int = Field(description="Composante additive en cas de réussite.")
    echec: int = Field(description="Composante additive d'échec (non déclenchée).")
    convention: str = Field(description="Convention de récompense ('additive').")


class EpisodePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_pas: int = Field(description="Limite de pas avant troncature.")


class ConfigPayload(BaseModel):
    """Configuration d'environnement éditable dans le laboratoire."""

    model_config = ConfigDict(extra="forbid")

    mode: Mode = Field(default=DEFAULT_MODE, description="Mode strict ou libre.")
    grille: GridPayload
    actions: list[str] = Field(
        default_factory=lambda: list(ACTIONS),
        description="Actions cardinales fixes.",
    )
    compteur: CounterPayload
    recompenses: RewardsPayload
    episode: EpisodePayload


class ValidationIssueOut(BaseModel):
    code: str = Field(description="Code stable de l'incident.")
    champ: str = Field(description="Champ concerné de la configuration.")
    message: str = Field(description="Message lisible en français.")


class ConfigValidationResponse(BaseModel):
    mode: str = Field(description="Mode de validation appliqué.")
    valid: bool = Field(description="Vrai si aucune erreur bloquante.")
    subject_compliant: bool = Field(
        description="Vrai uniquement en mode strict sans violation du sujet."
    )
    errors: list[ValidationIssueOut] = Field(description="Erreurs bloquantes.")
    warnings: list[ValidationIssueOut] = Field(
        description="Avertissements non bloquants (BFS en mode libre)."
    )
    reference_distances: list[int | None] = Field(
        description="Distances BFS minimales par départ en référence."
    )
    variant_distances: list[int | None] = Field(
        description="Distances BFS minimales par départ en variante."
    )


class ErrorResponse(BaseModel):
    errors: list[ValidationIssueOut] = Field(description="Liste d'erreurs structurées.")
