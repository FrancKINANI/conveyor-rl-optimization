"""Load and validate the project configuration ``config/config_grille.json``."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from numbers import Integral
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "config_grille.json"
)

Coord = tuple[int, int]


@dataclass(frozen=True)
class GridConfig:
    n: int
    walls: frozenset[Coord]
    entry: Coord
    exit: Coord
    depot: Coord
    starts: tuple[Coord, ...]


@dataclass(frozen=True)
class CounterConfig:
    max_value: int
    initial: int
    reset_initial: int
    reset_variant: int


@dataclass(frozen=True)
class RewardsConfig:
    step: int
    blocked: int
    success: int
    failure: int
    convention: str


@dataclass(frozen=True)
class EpisodeConfig:
    max_steps: int


@dataclass(frozen=True)
class QLearningConfig:
    alpha: float
    gamma: float
    episodes: int
    train_seeds: tuple[int, ...]
    table_initialization: str
    epsilon_fixed: float
    epsilon_start: float
    epsilon_end: float


@dataclass(frozen=True)
class EvaluationConfig:
    episodes: int
    seeds: tuple[int, ...]
    action_stream_offset: int
    tiebreak_stream_offset: int


@dataclass(frozen=True)
class Config:
    grid: GridConfig
    actions: tuple[str, ...]
    counter: CounterConfig
    rewards: RewardsConfig
    episode: EpisodeConfig
    q_learning: QLearningConfig
    evaluation: EvaluationConfig


def _expect_mapping(value: Any, path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{path} must be an object.")
    return value


def _expect_keys(data: Mapping[str, Any], keys: set[str], path: str) -> None:
    actual = set(data)
    if actual == keys:
        return
    details = []
    missing = sorted(keys - actual)
    extra = sorted(actual - keys)
    if missing:
        details.append(f"missing keys {missing}")
    if extra:
        details.append(f"unexpected keys {extra}")
    raise ValueError(f"{path}: " + ", ".join(details))


def _expect_int(value: Any, path: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{path} must be an integer.")
    return int(value)


def _expect_float(value: Any, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{path} must be a number.")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{path} must be finite.")
    return number


def _expect_coord(value: Any, path: str, n: int) -> Coord:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{path} must be a pair [x, y].")
    x = _expect_int(value[0], f"{path}[0]")
    y = _expect_int(value[1], f"{path}[1]")
    if not (0 <= x < n and 0 <= y < n):
        raise ValueError(f"{path} must be in [0, {n - 1}] x [0, {n - 1}].")
    return x, y


def _expect_coords(value: Any, path: str, n: int) -> tuple[Coord, ...]:
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"{path} must be a list of coordinates.")
    return tuple(
        _expect_coord(item, f"{path}[{index}]", n)
        for index, item in enumerate(value)
    )


def _expect_int_sequence(value: Any, path: str) -> tuple[int, ...]:
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError(f"{path} must be a non-empty list of integers.")
    values = tuple(
        _expect_int(item, f"{path}[{index}]") for index, item in enumerate(value)
    )
    if any(item < 0 for item in values):
        raise ValueError(f"{path} values must be non-negative.")
    if len(set(values)) != len(values):
        raise ValueError(f"{path} values must be unique.")
    return values


def _parse_grid(raw: Any) -> GridConfig:
    data = _expect_mapping(raw, "grille")
    _expect_keys(data, {"n", "murs", "A", "B", "depot", "departs"}, "grille")
    n = _expect_int(data["n"], "grille.n")
    if n != 5:
        raise ValueError("grille.n must be 5 for the 5x5 subject grid.")

    wall_list = _expect_coords(data["murs"], "grille.murs", n)
    if len(wall_list) != 3:
        raise ValueError("grille.murs must contain exactly 3 walls.")
    walls = frozenset(wall_list)
    if len(walls) != len(wall_list):
        raise ValueError("grille.murs must be unique.")

    entry = _expect_coord(data["A"], "grille.A", n)
    exit_cell = _expect_coord(data["B"], "grille.B", n)
    depot = _expect_coord(data["depot"], "grille.depot", n)
    starts = _expect_coords(data["departs"], "grille.departs", n)
    if len(starts) != 2:
        raise ValueError("grille.departs must contain exactly 2 start cells.")

    special = (entry, exit_cell, depot, *starts)
    if len(set(special)) != len(special):
        raise ValueError("special cells must be distinct.")
    if walls & set(special):
        raise ValueError("walls must not overlap special cells.")

    return GridConfig(
        n=n,
        walls=walls,
        entry=entry,
        exit=exit_cell,
        depot=depot,
        starts=starts,
    )


def _parse_actions(raw: Any) -> tuple[str, ...]:
    if not isinstance(raw, (list, tuple)):
        raise ValueError("actions must be a list.")
    actions = tuple(raw)
    expected = ("nord", "sud", "est", "ouest")
    if actions != expected:
        raise ValueError(f"actions must be {list(expected)}.")
    return actions


def _parse_counter(raw: Any) -> CounterConfig:
    data = _expect_mapping(raw, "compteur")
    _expect_keys(
        data,
        {"max", "initial", "reset_initial", "reset_variante"},
        "compteur",
    )
    max_value = _expect_int(data["max"], "compteur.max")
    initial = _expect_int(data["initial"], "compteur.initial")
    reset_initial = _expect_int(
        data["reset_initial"], "compteur.reset_initial"
    )
    reset_variant = _expect_int(
        data["reset_variante"], "compteur.reset_variante"
    )
    if max_value < 1:
        raise ValueError("compteur.max must be at least 1.")
    for name, value in (
        ("compteur.initial", initial),
        ("compteur.reset_initial", reset_initial),
        ("compteur.reset_variante", reset_variant),
    ):
        if not 0 <= value <= max_value:
            raise ValueError(f"{name} must be in [0, {max_value}].")
    return CounterConfig(
        max_value=max_value,
        initial=initial,
        reset_initial=reset_initial,
        reset_variant=reset_variant,
    )


def _parse_rewards(raw: Any) -> RewardsConfig:
    data = _expect_mapping(raw, "recompenses")
    _expect_keys(
        data,
        {"pas", "bloque", "reussite", "echec", "convention"},
        "recompenses",
    )
    rewards = RewardsConfig(
        step=_expect_int(data["pas"], "recompenses.pas"),
        blocked=_expect_int(data["bloque"], "recompenses.bloque"),
        success=_expect_int(data["reussite"], "recompenses.reussite"),
        failure=_expect_int(data["echec"], "recompenses.echec"),
        convention=str(data["convention"]),
    )
    if rewards.convention != "additive":
        raise ValueError("recompenses.convention must be 'additive'.")
    return rewards


def _parse_episode(raw: Any) -> EpisodeConfig:
    data = _expect_mapping(raw, "episode")
    _expect_keys(data, {"max_pas"}, "episode")
    max_steps = _expect_int(data["max_pas"], "episode.max_pas")
    if max_steps < 1:
        raise ValueError("episode.max_pas must be at least 1.")
    return EpisodeConfig(max_steps=max_steps)


def _parse_q_learning(raw: Any) -> QLearningConfig:
    data = _expect_mapping(raw, "q_learning")
    _expect_keys(
        data,
        {
            "alpha",
            "gamma",
            "episodes",
            "graines_entrainement",
            "initialisation_table",
            "eps_fixe",
            "eps_debut",
            "eps_fin",
        },
        "q_learning",
    )
    alpha = _expect_float(data["alpha"], "q_learning.alpha")
    gamma = _expect_float(data["gamma"], "q_learning.gamma")
    if not 0 < alpha <= 1:
        raise ValueError("q_learning.alpha must be in (0, 1].")
    if not 0 <= gamma < 1:
        raise ValueError("q_learning.gamma must be in [0, 1).")

    episodes = _expect_int(data["episodes"], "q_learning.episodes")
    if episodes < 1:
        raise ValueError("q_learning.episodes must be at least 1.")
    train_seeds = _expect_int_sequence(
        data["graines_entrainement"], "q_learning.graines_entrainement"
    )
    table_initialization = str(data["initialisation_table"])
    if table_initialization != "zeros":
        raise ValueError(
            "q_learning.initialisation_table must be 'zeros'."
        )

    epsilon_fixed = _expect_float(data["eps_fixe"], "q_learning.eps_fixe")
    epsilon_start = _expect_float(data["eps_debut"], "q_learning.eps_debut")
    epsilon_end = _expect_float(data["eps_fin"], "q_learning.eps_fin")
    for name, value in (
        ("q_learning.eps_fixe", epsilon_fixed),
        ("q_learning.eps_debut", epsilon_start),
        ("q_learning.eps_fin", epsilon_end),
    ):
        if not 0 <= value <= 1:
            raise ValueError(f"{name} must be in [0, 1].")
    if epsilon_start < epsilon_end:
        raise ValueError("q_learning.eps_debut must be >= eps_fin.")

    return QLearningConfig(
        alpha=alpha,
        gamma=gamma,
        episodes=episodes,
        train_seeds=train_seeds,
        table_initialization=table_initialization,
        epsilon_fixed=epsilon_fixed,
        epsilon_start=epsilon_start,
        epsilon_end=epsilon_end,
    )


def _parse_evaluation(raw: Any) -> EvaluationConfig:
    data = _expect_mapping(raw, "evaluation")
    _expect_keys(
        data,
        {
            "episodes",
            "graines",
            "offset_flux_actions",
            "offset_flux_departage",
        },
        "evaluation",
    )
    episodes = _expect_int(data["episodes"], "evaluation.episodes")
    if episodes < 1:
        raise ValueError("evaluation.episodes must be at least 1.")
    seeds = _expect_int_sequence(data["graines"], "evaluation.graines")
    if len(seeds) != episodes:
        raise ValueError(
            "evaluation.graines length must equal evaluation.episodes."
        )
    action_offset = _expect_int(
        data["offset_flux_actions"], "evaluation.offset_flux_actions"
    )
    tiebreak_offset = _expect_int(
        data["offset_flux_departage"], "evaluation.offset_flux_departage"
    )
    if action_offset < 0 or tiebreak_offset < 0:
        raise ValueError("evaluation stream offsets must be non-negative.")
    return EvaluationConfig(
        episodes=episodes,
        seeds=seeds,
        action_stream_offset=action_offset,
        tiebreak_stream_offset=tiebreak_offset,
    )


def load_config(path: str | Path | None = None) -> Config:
    """Load and validate the configuration from ``path`` (or the repo default)."""
    config_path = DEFAULT_CONFIG_PATH if path is None else Path(path)
    with config_path.open(encoding="utf-8") as handle:
        raw = json.load(handle)

    data = _expect_mapping(raw, "config")
    _expect_keys(
        data,
        {
            "grille",
            "actions",
            "compteur",
            "recompenses",
            "episode",
            "q_learning",
            "evaluation",
        },
        "config",
    )
    return Config(
        grid=_parse_grid(data["grille"]),
        actions=_parse_actions(data["actions"]),
        counter=_parse_counter(data["compteur"]),
        rewards=_parse_rewards(data["recompenses"]),
        episode=_parse_episode(data["episode"]),
        q_learning=_parse_q_learning(data["q_learning"]),
        evaluation=_parse_evaluation(data["evaluation"]),
    )
