"""Schémas Pydantic du contrat API ``/api/v1`` du laboratoire."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from conveyor_rl.engine import ACTIONS, DEFAULT_MODE

Mode = Literal["strict", "libre"]
RunStatus = Literal["en attente", "en cours", "terminé", "échoué", "annulé"]
ExplorationMode = Literal["fixe", "decroissant"]
ExportFormat = Literal["json", "csv"]
ExportArtifact = Literal["journal", "episodes", "evaluation", "evaluation_episodes"]
MaxSeed = 1_000_000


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


class TrainingPayload(BaseModel):
    """Hyperparamètres d'entraînement et d'évaluation d'une demande de runs."""

    model_config = ConfigDict(extra="forbid")

    alpha: float = Field(default=0.1, gt=0, le=1, description="Taux d'apprentissage.")
    gamma: float = Field(
        default=0.95, ge=0, lt=1, description="Facteur d'actualisation."
    )
    episodes: int = Field(
        default=1500, ge=1, le=10_000, description="Épisodes d'entraînement par run."
    )
    modes_exploration: list[ExplorationMode] = Field(
        default_factory=lambda: ["fixe", "decroissant"],
        min_length=1,
        max_length=2,
        description="Modes d'exploration évalués.",
    )
    graines_entrainement: list[int] = Field(
        default_factory=lambda: [11, 22, 33],
        min_length=1,
        max_length=6,
        description="Graines d'entraînement (une par run et par mode).",
    )
    eps_fixe: float = Field(
        default=0.2, ge=0, le=1, description="Epsilon constant du mode fixe."
    )
    eps_debut: float = Field(
        default=1.0, ge=0, le=1, description="Epsilon initial du mode décroissant."
    )
    eps_fin: float = Field(
        default=0.05, ge=0, le=1, description="Epsilon final du mode décroissant."
    )
    graines_evaluation: list[int] = Field(
        default_factory=lambda: list(range(101, 201)),
        min_length=1,
        max_length=200,
        description="Graines d'évaluation (mêmes départs pour toutes les politiques).",
    )

    @field_validator("modes_exploration")
    @classmethod
    def modes_unique(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Les modes d'exploration doivent être uniques.")
        return value

    @field_validator("graines_entrainement", "graines_evaluation")
    @classmethod
    def seeds_valid(cls, value: list[int]) -> list[int]:
        if any(seed < 0 or seed > MaxSeed for seed in value):
            raise ValueError(f"Les graines doivent être dans [0, {MaxSeed}].")
        if len(set(value)) != len(value):
            raise ValueError("Les graines doivent être uniques.")
        return value

    @model_validator(mode="after")
    def schedule_and_volume(self) -> "TrainingPayload":
        if self.eps_debut < self.eps_fin:
            raise ValueError("eps_debut doit être supérieur ou égal à eps_fin.")
        if len(self.modes_exploration) * len(self.graines_entrainement) > 12:
            raise ValueError("Une demande est limitée à 12 runs.")
        return self


class RunCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    config: ConfigPayload = Field(description="Configuration validée à figer.")
    training: TrainingPayload = Field(
        default_factory=TrainingPayload,
        description="Paramètres d'entraînement et d'évaluation.",
    )
    nom: str | None = Field(
        default=None, max_length=80, description="Libellé optionnel des runs."
    )


class RunProgressOut(BaseModel):
    episodes_done: int = Field(description="Épisodes d'entraînement terminés.")
    episodes_total: int = Field(description="Épisodes d'entraînement prévus.")
    percent: float = Field(description="Progression en pourcentage (0 à 100).")


class RunSummaryOut(BaseModel):
    id: str = Field(description="Identifiant unique du run.")
    name: str = Field(description="Nom lisible du run.")
    created_at: str = Field(description="Date de création UTC ISO-8601.")
    updated_at: str = Field(description="Dernière mise à jour UTC ISO-8601.")
    status: RunStatus = Field(description="Statut du job.")
    mode: Mode = Field(description="Mode de configuration strict ou libre.")
    subject_compliant: bool = Field(
        description="Vrai si le run est conforme au sujet strict."
    )
    exploration_mode: ExplorationMode = Field(
        description="Politique d'exploration entraînée."
    )
    seed: int = Field(description="Graine d'entraînement du run.")
    engine_version: str = Field(description="Version du moteur partagé.")
    progress: RunProgressOut = Field(description="Progression d'entraînement.")
    error: str | None = Field(description="Message d'erreur éventuel.")


class RunDetailOut(RunSummaryOut):
    config: ConfigPayload = Field(description="Instantané immuable de la configuration.")
    validation: ConfigValidationResponse = Field(
        description="Validation de la configuration au lancement."
    )
    training: TrainingPayload = Field(
        description="Instantané immuable des paramètres d'entraînement."
    )


class RunCreateResponse(BaseModel):
    runs: list[RunDetailOut] = Field(description="Runs créés et soumis.")


class RunListResponse(BaseModel):
    items: list[RunSummaryOut] = Field(description="Runs de la page demandée.")
    total: int = Field(description="Nombre total de runs correspondant aux filtres.")
    limit: int = Field(description="Taille de page appliquée.")
    offset: int = Field(description="Décalage appliqué.")


class TrainingEpisodeOut(BaseModel):
    episode: int = Field(description="Index zéro de l'épisode.")
    epsilon: float = Field(description="Epsilon utilisé pour cet épisode.")
    total_reward: float = Field(description="Récompense cumulée de l'épisode.")
    length: int = Field(description="Nombre de pas de l'épisode.")
    success: bool = Field(description="Vrai si le dépôt a été atteint.")
    terminated: bool = Field(description="Vrai si terminaison sur le dépôt.")
    truncated: bool = Field(description="Vrai si troncature à la limite de pas.")


class TrainingMetricsOut(BaseModel):
    episodes_count: int = Field(description="Nombre d'épisodes journalisés.")
    episodes: list[TrainingEpisodeOut] = Field(description="Métriques par épisode.")
    moving_average_window: int = Field(description="Fenêtre de la moyenne mobile.")
    moving_average_success_rate: list[float] = Field(
        description="Moyenne mobile du taux de réussite par épisode."
    )
    moving_average_return: list[float] = Field(
        description="Moyenne mobile de la récompense par épisode."
    )
    final_window: int = Field(
        description="Fenêtre finale utilisée pour le résumé d'entraînement."
    )
    final_success_rate: float = Field(
        description="Taux de réussite moyen sur les derniers épisodes."
    )
    final_mean_return: float = Field(
        description="Récompense moyenne sur les derniers épisodes."
    )


class EvaluationSummaryOut(BaseModel):
    episodes: int = Field(description="Nombre d'épisodes d'évaluation.")
    success_rate: float = Field(description="Taux de réussite.")
    mean_return: float = Field(description="Récompense cumulée moyenne.")
    mean_steps_success: float | None = Field(
        description="Pas moyens parmi les réussites (null si aucune réussite)."
    )
    truncation_rate: float = Field(description="Taux de troncature.")


class EvaluationScenarioOut(BaseModel):
    reset_value: int = Field(description="Valeur de reset du scénario.")
    policies: dict[str, EvaluationSummaryOut] = Field(
        description="Métriques par politique ('aleatoire' et politique apprise)."
    )


class EvaluationMetricsOut(BaseModel):
    training_seed: int = Field(description="Graine d'entraînement évaluée.")
    seeds: list[int] = Field(description="Graines d'évaluation utilisées.")
    scenarios: dict[str, EvaluationScenarioOut] = Field(
        description="Scénarios 'reference' et 'variante'."
    )


class RunMetricsResponse(BaseModel):
    run_id: str = Field(description="Identifiant du run.")
    training: TrainingMetricsOut = Field(description="Courbes d'entraînement.")
    evaluation: EvaluationMetricsOut = Field(description="Métriques d'évaluation.")
    visited_states: list[int] = Field(
        description="États encodés visités pendant l'entraînement."
    )


class PolicyCellOut(BaseModel):
    x: int = Field(description="Ligne de la cellule.")
    y: int = Field(description="Colonne de la cellule.")
    state: int = Field(description="État encodé pour le compteur demandé.")
    kind: str = Field(description="Type de case : mur, A, B, depot, depart, vide.")
    visited: bool = Field(description="Vrai si l'état a été visité à l'entraînement.")
    q_values: list[float] = Field(description="Valeurs Q des quatre actions.")
    greedy_actions: list[int] = Field(description="Actions maximisantes (ex æquo inclus).")
    greedy_action_names: list[str] = Field(
        description="Noms des actions maximisantes."
    )


class RunPolicyResponse(BaseModel):
    run_id: str = Field(description="Identifiant du run.")
    counter: int = Field(description="Valeur de compteur affichée.")
    counter_max: int = Field(description="Compteur maximal de la configuration.")
    actions: list[str] = Field(description="Actions cardinales.")
    grid: GridPayload = Field(description="Grille de la configuration du run.")
    cells: list[PolicyCellOut] = Field(description="Cellules de la grille 5x5.")
    visited_states: list[int] = Field(description="États visités à l'entraînement.")
    unvisited_states: list[int] = Field(description="États jamais visités.")


class TrajectoryStepOut(BaseModel):
    step: int = Field(description="Numéro de pas (1-indexé).")
    state: int = Field(description="État encodé avant l'action.")
    x: int = Field(description="Ligne avant l'action.")
    y: int = Field(description="Colonne avant l'action.")
    counter: int = Field(description="Compteur avant l'action.")
    action: int = Field(description="Action choisie (0 à 3).")
    action_name: str = Field(description="Nom de l'action.")
    reward: float = Field(description="Récompense reçue.")
    next_state: int = Field(description="État encodé après l'action.")
    next_x: int = Field(description="Ligne après l'action.")
    next_y: int = Field(description="Colonne après l'action.")
    next_counter: int = Field(description="Compteur après l'action.")
    terminated: bool = Field(description="Terminaison sur le dépôt.")
    truncated: bool = Field(description="Troncature à la limite de pas.")
    blocked: bool = Field(description="Action bloquée par un mur ou un bord.")
    transferred: bool = Field(description="Transfert A vers B effectué.")


class RunTrajectoryResponse(BaseModel):
    run_id: str = Field(description="Identifiant du run.")
    scenario: str = Field(description="Scénario demandé : reference ou variante.")
    reset_value: int = Field(description="Valeur de reset du scénario.")
    requested_policy: str = Field(description="Politique demandée : apprise ou aleatoire.")
    policy: str = Field(description="Politique moteur résolue.")
    training_seed: int = Field(description="Graine d'entraînement du run.")
    evaluation_seed: int = Field(description="Graine d'évaluation rejouée.")
    start_index: int = Field(description="Index du départ effectif.")
    starts: list[list[int]] = Field(description="Cases de départ configurées.")
    success: bool = Field(description="Vrai si le dépôt a été atteint.")
    total_reward: float = Field(description="Récompense cumulée de l'épisode.")
    length: int = Field(description="Nombre de pas.")
    terminated: bool = Field(description="Terminaison sur le dépôt.")
    truncated: bool = Field(description="Troncature à la limite de pas.")
    transitions: list[TrajectoryStepOut] = Field(description="Pas rejouables.")


class RunExportResponse(BaseModel):
    run_id: str = Field(description="Identifiant du run.")
    name: str = Field(description="Nom du run.")
    created_at: str = Field(description="Date de création UTC ISO-8601.")
    engine_version: str = Field(description="Version du moteur partagé.")
    config: ConfigPayload = Field(description="Configuration du run.")
    validation: ConfigValidationResponse = Field(description="Validation du run.")
    training: dict[str, Any] = Field(
        description="Paramètres d'entraînement et mode/graine du run."
    )
    metrics: RunMetricsResponse = Field(description="Métriques complètes du run.")
    q_table: list[list[float]] = Field(description="Table Q persistée.")
