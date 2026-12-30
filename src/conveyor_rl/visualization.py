"""Text grid rendering, learning curves and evaluation figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .agent import MODES
from .config import Config, load_config
from .evaluation import EvaluationEpisode
from .state import decode_state
from .training import TrainingResult


def render_grid(config: Config | None = None) -> str:
    """Return a readable text representation of the configured grid."""
    cfg = load_config() if config is None else config
    n = cfg.grid.n
    cells = {(x, y): "." for x in range(n) for y in range(n)}
    for wall in cfg.grid.walls:
        cells[wall] = "#"
    cells[cfg.grid.entry] = "A"
    cells[cfg.grid.exit] = "B"
    cells[cfg.grid.depot] = "D"
    for index, start in enumerate(cfg.grid.starts):
        cells[start] = f"S{index}"
    width = max(len(value) for value in cells.values())
    header = "     " + " ".join(f"y{y}".rjust(width) for y in range(n))
    lines = [header]
    for x in range(n):
        row = " ".join(cells[(x, y)].rjust(width) for y in range(n))
        lines.append(f"x{x}   {row}")
    lines.append(
        "# mur · A entrée du convoyeur · B sortie · D dépôt · "
        "S0/S1 départs · . case libre"
    )
    return "\n".join(lines)


def _moving_average(values: np.ndarray, window: int) -> np.ndarray:
    cumulative = np.concatenate(([0.0], np.cumsum(values)))
    result = np.empty_like(values, dtype=np.float64)
    for index in range(values.size):
        start = max(0, index - window + 1)
        result[index] = (cumulative[index + 1] - cumulative[start]) / (
            index + 1 - start
        )
    return result


def plot_learning_curve(
    training_results: tuple[TrainingResult, ...] | list[TrainingResult],
    path: str | Path,
    window: int = 50,
) -> None:
    """Plot moving-average training return by exploration mode and seed."""
    if not training_results:
        raise ValueError("training_results must not be empty.")
    fig, ax = plt.subplots(figsize=(9, 5))
    modes = [mode for mode in MODES if any(r.mode == mode for r in training_results)]
    for mode in modes:
        runs = [result for result in training_results if result.mode == mode]
        returns = np.array(
            [[episode.total_reward for episode in run.episodes] for run in runs],
            dtype=np.float64,
        )
        episodes = np.arange(1, returns.shape[1] + 1)
        for row in returns:
            ax.plot(episodes, row, color="0.75", linewidth=0.6, alpha=0.45)
        smoothed = _moving_average(returns.mean(axis=0), window)
        ax.plot(episodes, smoothed, linewidth=2.0, label=f"moyenne ε {mode}")
    ax.set_title("Retour d'entraînement par épisode (moyenne mobile 50)")
    ax.set_xlabel("Épisode")
    ax.set_ylabel("Récompense cumulée")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=150)
    plt.close(fig)


def plot_evaluation_comparison(summary_rows: list[dict], path: str | Path) -> None:
    """Plot success rate and mean return by scenario and policy."""
    if not summary_rows:
        raise ValueError("summary_rows must not be empty.")
    scenarios = []
    for row in summary_rows:
        if row["scenario"] not in scenarios:
            scenarios.append(row["scenario"])
    policies = []
    for row in summary_rows:
        if row["policy"] not in policies:
            policies.append(row["policy"])

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    width = 0.8 / max(1, len(policies))
    x = np.arange(len(scenarios), dtype=np.float64)
    for metric_index, (metric, title) in enumerate(
        (("success_rate", "Taux de réussite"), ("mean_return", "Retour moyen"))
    ):
        ax = axes[metric_index]
        for policy_index, policy in enumerate(policies):
            values = []
            for scenario in scenarios:
                match = next(
                    (
                        row
                        for row in summary_rows
                        if row["policy"] == policy
                        and row["scenario"] == scenario
                    ),
                    None,
                )
                values.append(float(match[metric]) if match is not None else 0.0)
            offset = (policy_index - (len(policies) - 1) / 2) * width
            ax.bar(x + offset, values, width=width, label=policy)
        ax.set_xticks(x, scenarios)
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.25)
        ax.legend()
    fig.tight_layout()
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=150)
    plt.close(fig)


def format_trajectory(
    episode: EvaluationEpisode,
    config: Config | None = None,
) -> str:
    """Annotate one evaluated episode step by step."""
    cfg = load_config() if config is None else config
    lines = [
        f"Politique {episode.policy} · scénario {episode.scenario} "
        f"· graine {episode.training_seed} · épisode {episode.evaluation_seed} "
        f"· départ S{episode.start_index} · succès={episode.success} "
        f"· retour={episode.total_reward:g} · longueur={episode.length}",
    ]
    for record in episode.transitions:
        x, y, counter = decode_state(record.state)
        next_x, next_y, next_counter = decode_state(record.next_state)
        event = "pas normal"
        if record.blocked:
            event = "bloqué"
        elif record.transferred:
            event = "transfert A→B"
        elif record.terminated:
            event = "dépôt atteint"
        lines.append(
            f"pas {record.step:2d}: ({x},{y},c={counter}) "
            f"{cfg.actions[record.action]} → "
            f"({next_x},{next_y},c={next_counter}) "
            f"r={record.reward:g} [{event}]"
        )
    return "\n".join(lines)
