"""Validation des configurations du laboratoire RL (grille fixe 5x5).

Deux niveaux sont séparés :

- la **validation structurelle** (toujours bloquante) vérifie les types, les
  bornes, l'unicité des murs et des cases spéciales, et l'absence de
  chevauchement ;
- la **conformité au sujet** (bloquante en mode ``strict``, informative en
  mode ``libre``) vérifie les contraintes de l'énoncé et les distances BFS
  ``6–16`` sur les scénarios référence et variante.

Le module construit l'objet ``Config`` du moteur partagé et délègue le BFS à
``conveyor_rl.validation`` : aucune règle de transition n'est dupliquée.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Integral
from typing import Any, Literal

from .config import (
    Config,
    CounterConfig,
    EpisodeConfig,
    GridConfig,
    RewardsConfig,
    load_config,
)
from .validation import shortest_distance_to_depot

Mode = Literal["strict", "libre"]
MODES: tuple[Mode, ...] = ("strict", "libre")
DEFAULT_MODE: Mode = "strict"

GRID_SIZE = 5
ACTIONS: tuple[str, ...] = ("nord", "sud", "est", "ouest")

MAX_WALLS = 21
MAX_STARTS = 4
MAX_COUNTER_MAX = 10
MAX_EPISODE_STEPS = 1000
MAX_ABS_REWARD = 1000

SUBJECT_WALLS = 3
SUBJECT_STARTS = 2
SUBJECT_COUNTER_MAX = 2
SUBJECT_RESET_REFERENCE = 2
SUBJECT_RESET_VARIANT = 1
SUBJECT_MAX_STEPS = 50
SUBJECT_DISTANCE_MIN = 6
SUBJECT_DISTANCE_MAX = 16
SUBJECT_REWARDS = {
    "pas": -1,
    "bloque": -3,
    "reussite": 20,
    "echec": -20,
    "convention": "additive",
}


@dataclass(frozen=True)
class ValidationIssue:
    """Incident de validation structuré (code stable, champ, message français)."""

    code: str
    field: str
    message: str


@dataclass(frozen=True)
class LabValidationResult:
    """Résultat complet de validation d'une configuration de laboratoire."""

    mode: str
    valid: bool
    subject_compliant: bool
    errors: tuple[ValidationIssue, ...]
    warnings: tuple[ValidationIssue, ...]
    reference_distances: tuple[int | None, ...]
    variant_distances: tuple[int | None, ...]


@dataclass(frozen=True)
class _ParsedEnvironment:
    grid: GridConfig
    counter: CounterConfig
    rewards: RewardsConfig
    episode: EpisodeConfig


def _is_int(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, Integral)


def _issue(code: str, field: str, message: str) -> ValidationIssue:
    return ValidationIssue(code=code, field=field, message=message)


def _parse_coord(
    value: Any,
    field: str,
    errors: list[ValidationIssue],
) -> tuple[int, int] | None:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        errors.append(
            _issue(
                "coordonnee_invalide",
                field,
                f"{field} doit être une paire [x, y].",
            )
        )
        return None
    x, y = value
    if not _is_int(x) or not _is_int(y):
        errors.append(
            _issue(
                "coordonnee_invalide",
                field,
                f"{field} doit contenir deux entiers.",
            )
        )
        return None
    x, y = int(x), int(y)
    if not (0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE):
        errors.append(
            _issue(
                "coordonnee_invalide",
                field,
                f"{field} doit être dans [0, {GRID_SIZE - 1}] x [0, {GRID_SIZE - 1}].",
            )
        )
        return None
    return x, y


def _parse_coord_list(
    value: Any,
    field: str,
    errors: list[ValidationIssue],
) -> list[tuple[int, int]] | None:
    if not isinstance(value, (list, tuple)):
        errors.append(
            _issue(
                "coordonnee_invalide",
                field,
                f"{field} doit être une liste de coordonnées.",
            )
        )
        return None
    coords: list[tuple[int, int]] = []
    for index, item in enumerate(value):
        coord = _parse_coord(item, f"{field}[{index}]", errors)
        if coord is not None:
            coords.append(coord)
    return coords


def _parse_grid(
    raw: Any,
    errors: list[ValidationIssue],
) -> GridConfig | None:
    if not isinstance(raw, Mapping):
        errors.append(
            _issue("champ_manquant", "grille", "La section grille est requise.")
        )
        return None

    n = raw.get("n")
    if not _is_int(n) or int(n) != GRID_SIZE:
        errors.append(
            _issue(
                "taille_grille",
                "grille.n",
                f"La grille du laboratoire doit mesurer {GRID_SIZE}x{GRID_SIZE}.",
            )
        )

    walls_raw = raw.get("murs")
    walls_list = _parse_coord_list(walls_raw, "grille.murs", errors)
    walls: list[tuple[int, int]] = []
    if walls_list is not None:
        if len(walls_list) > MAX_WALLS:
            errors.append(
                _issue(
                    "trop_de_murs",
                    "grille.murs",
                    f"Le nombre de murs est limité à {MAX_WALLS}.",
                )
            )
        seen_walls: set[tuple[int, int]] = set()
        for index, coord in enumerate(walls_list):
            if coord in seen_walls:
                errors.append(
                    _issue(
                        "mur_duplique",
                        f"grille.murs[{index}]",
                        f"Le mur {list(coord)} est présent plusieurs fois.",
                    )
                )
            else:
                seen_walls.add(coord)
                walls.append(coord)

    entry = _parse_coord(raw.get("A"), "grille.A", errors)
    exit_cell = _parse_coord(raw.get("B"), "grille.B", errors)
    depot = _parse_coord(raw.get("depot"), "grille.depot", errors)

    starts_raw = raw.get("departs")
    starts_list = _parse_coord_list(starts_raw, "grille.departs", errors)
    starts: list[tuple[int, int]] = []
    if starts_list is not None:
        if not starts_list:
            errors.append(
                _issue(
                    "depart_manquant",
                    "grille.departs",
                    "Au moins un départ est requis.",
                )
            )
        if len(starts_list) > MAX_STARTS:
            errors.append(
                _issue(
                    "trop_de_departs",
                    "grille.departs",
                    f"Le nombre de départs est limité à {MAX_STARTS}.",
                )
            )
        starts = starts_list

    special_named = [
        ("grille.A", entry, "A"),
        ("grille.B", exit_cell, "B"),
        ("grille.depot", depot, "D"),
        *(
            (f"grille.departs[{index}]", coord, f"départ {index}")
            for index, coord in enumerate(starts)
        ),
    ]
    seen_special: dict[tuple[int, int], str] = {}
    for field, coord, label in special_named:
        if coord is None:
            continue
        if coord in seen_special:
            errors.append(
                _issue(
                    "case_dupliquee",
                    field,
                    f"La case {list(coord)} ({label}) est déjà utilisée par {seen_special[coord]}.",
                )
            )
        else:
            seen_special[coord] = label

    wall_set = set(walls)
    for field, coord, label in special_named:
        if coord is not None and coord in wall_set:
            errors.append(
                _issue(
                    "chevauchement_mur",
                    field,
                    f"La case {list(coord)} ({label}) chevauche un mur.",
                )
            )

    if entry is None or exit_cell is None or depot is None or not starts:
        return None
    return GridConfig(
        n=GRID_SIZE,
        walls=frozenset(walls),
        entry=entry,
        exit=exit_cell,
        depot=depot,
        starts=tuple(starts),
    )


def _parse_counter(
    raw: Any,
    errors: list[ValidationIssue],
) -> CounterConfig | None:
    if not isinstance(raw, Mapping):
        errors.append(
            _issue("champ_manquant", "compteur", "La section compteur est requise.")
        )
        return None

    values: dict[str, int] = {}
    for key in ("max", "initial", "reset_initial", "reset_variante"):
        value = raw.get(key)
        if not _is_int(value):
            errors.append(
                _issue(
                    "compteur_invalide",
                    f"compteur.{key}",
                    f"compteur.{key} doit être un entier.",
                )
            )
        else:
            values[key] = int(value)
    if len(values) != 4:
        return None

    max_value = values["max"]
    max_ok = 1 <= max_value <= MAX_COUNTER_MAX
    if not max_ok:
        errors.append(
            _issue(
                "compteur_max_invalide",
                "compteur.max",
                f"compteur.max doit être dans [1, {MAX_COUNTER_MAX}].",
            )
        )
    initial = values["initial"]
    if initial < 0 or (max_ok and initial > max_value):
        errors.append(
            _issue(
                "compteur_initial_invalide",
                "compteur.initial",
                "compteur.initial doit être dans [0, compteur.max].",
            )
        )
    for key in ("reset_initial", "reset_variante"):
        value = values[key]
        if value < 0 or (max_ok and value > max_value):
            errors.append(
                _issue(
                    "reset_invalide",
                    f"compteur.{key}",
                    f"compteur.{key} doit être dans [0, compteur.max].",
                )
            )
    if not max_ok:
        return None
    return CounterConfig(
        max_value=max_value,
        initial=initial,
        reset_initial=values["reset_initial"],
        reset_variant=values["reset_variante"],
    )


def _parse_rewards(
    raw: Any,
    errors: list[ValidationIssue],
) -> RewardsConfig | None:
    if not isinstance(raw, Mapping):
        errors.append(
            _issue(
                "champ_manquant",
                "recompenses",
                "La section recompenses est requise.",
            )
        )
        return None
    values: dict[str, int] = {}
    for key in ("pas", "bloque", "reussite", "echec"):
        value = raw.get(key)
        if not _is_int(value) or not -MAX_ABS_REWARD <= int(value) <= MAX_ABS_REWARD:
            errors.append(
                _issue(
                    "recompense_invalide",
                    f"recompenses.{key}",
                    f"recompenses.{key} doit être un entier dans [{-MAX_ABS_REWARD}, {MAX_ABS_REWARD}].",
                )
            )
        else:
            values[key] = int(value)
    convention = raw.get("convention")
    if convention != "additive":
        errors.append(
            _issue(
                "convention_recompense_invalide",
                "recompenses.convention",
                "recompenses.convention doit valoir 'additive'.",
            )
        )
    if len(values) != 4:
        return None
    return RewardsConfig(
        step=values["pas"],
        blocked=values["bloque"],
        success=values["reussite"],
        failure=values["echec"],
        convention="additive",
    )


def _parse_episode(
    raw: Any,
    errors: list[ValidationIssue],
) -> EpisodeConfig | None:
    if not isinstance(raw, Mapping):
        errors.append(
            _issue("champ_manquant", "episode", "La section episode est requise.")
        )
        return None
    max_steps = raw.get("max_pas")
    if (
        not _is_int(max_steps)
        or not 1 <= int(max_steps) <= MAX_EPISODE_STEPS
    ):
        errors.append(
            _issue(
                "limite_episode_invalide",
                "episode.max_pas",
                f"episode.max_pas doit être dans [1, {MAX_EPISODE_STEPS}].",
            )
        )
        return None
    return EpisodeConfig(max_steps=int(max_steps))


def _parse_actions(raw: Any, errors: list[ValidationIssue]) -> None:
    actions = ACTIONS if raw is None else raw
    if not isinstance(actions, (list, tuple)) or tuple(actions) != ACTIONS:
        errors.append(
            _issue(
                "actions_invalides",
                "actions",
                f"actions doit valoir {list(ACTIONS)}.",
            )
        )


def _build_config(parts: _ParsedEnvironment) -> Config:
    reference = load_config()
    return Config(
        grid=parts.grid,
        actions=ACTIONS,
        counter=parts.counter,
        rewards=parts.rewards,
        episode=parts.episode,
        q_learning=reference.q_learning,
        evaluation=reference.evaluation,
    )


def _subject_errors(parts: _ParsedEnvironment) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if len(parts.grid.walls) != SUBJECT_WALLS:
        issues.append(
            _issue(
                "murs_sujet",
                "grille.murs",
                f"Le mode sujet strict exige exactement {SUBJECT_WALLS} murs uniques.",
            )
        )
    if len(parts.grid.starts) != SUBJECT_STARTS:
        issues.append(
            _issue(
                "departs_sujet",
                "grille.departs",
                f"Le mode sujet strict exige exactement {SUBJECT_STARTS} départs.",
            )
        )
    if parts.rewards != RewardsConfig(
        step=SUBJECT_REWARDS["pas"],
        blocked=SUBJECT_REWARDS["bloque"],
        success=SUBJECT_REWARDS["reussite"],
        failure=SUBJECT_REWARDS["echec"],
        convention=SUBJECT_REWARDS["convention"],
    ):
        issues.append(
            _issue(
                "recompenses_sujet",
                "recompenses",
                "Le mode sujet strict impose les récompenses additives -1 / -3 / +20 / -20.",
            )
        )
    if parts.counter.max_value != SUBJECT_COUNTER_MAX:
        issues.append(
            _issue(
                "compteur_max_sujet",
                "compteur.max",
                f"Le mode sujet strict impose compteur.max = {SUBJECT_COUNTER_MAX}.",
            )
        )
    if (
        parts.counter.reset_initial != SUBJECT_RESET_REFERENCE
        or parts.counter.reset_variant != SUBJECT_RESET_VARIANT
    ):
        issues.append(
            _issue(
                "reset_sujet",
                "compteur.reset_initial",
                "Le mode sujet strict impose reset_initial = 2 et reset_variante = 1.",
            )
        )
    if parts.episode.max_steps != SUBJECT_MAX_STEPS:
        issues.append(
            _issue(
                "limite_episode_sujet",
                "episode.max_pas",
                f"Le mode sujet strict impose episode.max_pas = {SUBJECT_MAX_STEPS}.",
            )
        )
    return issues


def _bfs_issues(
    config: Config,
) -> tuple[list[ValidationIssue], tuple[int | None, ...], tuple[int | None, ...]]:
    reference_distances = tuple(
        shortest_distance_to_depot(start_index, config.counter.reset_initial, config)
        for start_index in range(len(config.grid.starts))
    )
    variant_distances = tuple(
        shortest_distance_to_depot(start_index, config.counter.reset_variant, config)
        for start_index in range(len(config.grid.starts))
    )
    issues: list[ValidationIssue] = []
    scenarios = (
        ("référence", config.counter.reset_initial, reference_distances),
        ("variante", config.counter.reset_variant, variant_distances),
    )
    for scenario, reset_value, distances in scenarios:
        for start_index, distance in enumerate(distances):
            field = f"grille.departs[{start_index}]"
            if distance is None:
                issues.append(
                    _issue(
                        "depart_insoluble",
                        field,
                        f"Départ {start_index} insoluble en {scenario} (reset = {reset_value}).",
                    )
                )
            elif not (
                SUBJECT_DISTANCE_MIN <= distance <= SUBJECT_DISTANCE_MAX
            ):
                issues.append(
                    _issue(
                        "distance_hors_plage",
                        field,
                        f"Départ {start_index} : distance {distance} hors de la plage "
                        f"{SUBJECT_DISTANCE_MIN}–{SUBJECT_DISTANCE_MAX} en {scenario} "
                        f"(reset = {reset_value}).",
                    )
                )
    return issues, reference_distances, variant_distances


def validate_lab_config(
    raw: Mapping[str, Any],
    *,
    mode: str | None = None,
) -> LabValidationResult:
    """Valider une configuration de laboratoire en mode ``strict`` ou ``libre``."""
    if not isinstance(raw, Mapping):
        error = _issue(
            "configuration_invalide",
            "",
            "La configuration doit être un objet JSON.",
        )
        return LabValidationResult(
            mode=mode or DEFAULT_MODE,
            valid=False,
            subject_compliant=False,
            errors=(error,),
            warnings=(),
            reference_distances=(),
            variant_distances=(),
        )

    selected_mode = mode if mode is not None else raw.get("mode", DEFAULT_MODE)
    errors: list[ValidationIssue] = []
    if selected_mode not in MODES:
        errors.append(
            _issue(
                "mode_invalide",
                "mode",
                f"Le mode doit être 'strict' ou 'libre', reçu {selected_mode!r}.",
            )
        )
        mode_label = str(selected_mode)
    else:
        mode_label = str(selected_mode)

    _parse_actions(raw.get("actions"), errors)
    grid = _parse_grid(raw.get("grille"), errors)
    counter = _parse_counter(raw.get("compteur"), errors)
    rewards = _parse_rewards(raw.get("recompenses"), errors)
    episode = _parse_episode(raw.get("episode"), errors)

    if (
        errors
        or grid is None
        or counter is None
        or rewards is None
        or episode is None
    ):
        return LabValidationResult(
            mode=mode_label,
            valid=False,
            subject_compliant=False,
            errors=tuple(errors),
            warnings=(),
            reference_distances=(),
            variant_distances=(),
        )

    parts = _ParsedEnvironment(
        grid=grid,
        counter=counter,
        rewards=rewards,
        episode=episode,
    )
    config = _build_config(parts)
    bfs_issues, reference_distances, variant_distances = _bfs_issues(config)

    subject_errors = _subject_errors(parts)
    if mode_label == "strict":
        errors.extend(subject_errors)
        errors.extend(bfs_issues)
        warnings: list[ValidationIssue] = []
    else:
        warnings = list(bfs_issues)

    valid = not errors
    subject_compliant = mode_label == "strict" and valid and not subject_errors
    return LabValidationResult(
        mode=mode_label,
        valid=valid,
        subject_compliant=subject_compliant,
        errors=tuple(errors),
        warnings=tuple(warnings),
        reference_distances=reference_distances,
        variant_distances=variant_distances,
    )


def lab_config_from_raw(
    raw: Mapping[str, Any],
    *,
    mode: str | None = None,
) -> Config:
    """Construire un ``Config`` moteur après validation, ou lever ``ValueError``.

    Les protocoles d'entraînement et d'évaluation provisoires sont ceux de la
    configuration de référence ; le backend du laboratoire les remplace par
    les paramètres du run avant l'entraînement.
    """
    result = validate_lab_config(raw, mode=mode)
    if not result.valid:
        messages = "; ".join(issue.message for issue in result.errors)
        raise ValueError(f"Configuration invalide : {messages}")
    grid = _parse_grid(raw.get("grille"), [])
    counter = _parse_counter(raw.get("compteur"), [])
    rewards = _parse_rewards(raw.get("recompenses"), [])
    episode = _parse_episode(raw.get("episode"), [])
    assert grid is not None and counter is not None
    assert rewards is not None and episode is not None
    return _build_config(
        _ParsedEnvironment(
            grid=grid,
            counter=counter,
            rewards=rewards,
            episode=episode,
        )
    )


def config_to_raw(config: Config, *, mode: str = DEFAULT_MODE) -> dict[str, Any]:
    """Sérialiser la partie environnement d'un ``Config`` en objet JSON."""
    return {
        "mode": mode,
        "grille": {
            "n": config.grid.n,
            "murs": [list(coord) for coord in sorted(config.grid.walls)],
            "A": list(config.grid.entry),
            "B": list(config.grid.exit),
            "depot": list(config.grid.depot),
            "departs": [list(coord) for coord in config.grid.starts],
        },
        "actions": list(config.actions),
        "compteur": {
            "max": config.counter.max_value,
            "initial": config.counter.initial,
            "reset_initial": config.counter.reset_initial,
            "reset_variante": config.counter.reset_variant,
        },
        "recompenses": {
            "pas": config.rewards.step,
            "bloque": config.rewards.blocked,
            "reussite": config.rewards.success,
            "echec": config.rewards.failure,
            "convention": config.rewards.convention,
        },
        "episode": {"max_pas": config.episode.max_steps},
    }


def subject_preset() -> dict[str, Any]:
    """Renvoyer le préréglage « sujet » (grille 5x5, mode strict)."""
    return config_to_raw(load_config(), mode=DEFAULT_MODE)
