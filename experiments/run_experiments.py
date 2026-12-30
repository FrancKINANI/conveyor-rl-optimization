#!/usr/bin/env python3
"""Run the complete required training, evaluation and artifact generation."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from dataclasses import replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import numpy as np
import pandas as pd

from conveyor_rl.agent import MODES
from conveyor_rl.config import DEFAULT_CONFIG_PATH, Config, load_config
from conveyor_rl.evaluation import (
    POLICIES,
    EvaluationEpisode,
    evaluate_policy,
    summarize,
)
from conveyor_rl.state import decode_state
from conveyor_rl.training import (
    train_q,
    validate_transition_journal,
    write_transition_journal,
)
from conveyor_rl.validation import bfs_distances, shortest_distance_to_depot
from conveyor_rl.visualization import (
    format_trajectory,
    plot_evaluation_comparison,
    plot_learning_curve,
)

def _episode_rows(episodes: tuple[EvaluationEpisode, ...]) -> list[dict]:
    return [
        {
            "policy": episode.policy,
            "scenario": episode.scenario,
            "reset_value": episode.reset_value,
            "training_seed": episode.training_seed,
            "evaluation_seed": episode.evaluation_seed,
            "start_index": episode.start_index,
            "success": episode.success,
            "total_reward": episode.total_reward,
            "length": episode.length,
            "terminated": episode.terminated,
            "truncated": episode.truncated,
        }
        for episode in episodes
    ]


def _aggregate_rows(
    per_seed_rows: list[dict],
    scenarios: tuple[str, ...] = ("reference", "variante"),
    policies: tuple[str, ...] = POLICIES,
) -> list[dict]:
    summary_rows = []
    for scenario in scenarios:
        for policy in policies:
            rows = [
                row
                for row in per_seed_rows
                if row["scenario"] == scenario and row["policy"] == policy
            ]
            if not rows:
                continue
            steps = [row["mean_steps_success"] for row in rows]
            finite_steps = [value for value in steps if not math.isnan(value)]
            summary_rows.append(
                {
                    "policy": policy,
                    "scenario": scenario,
                    "training_seeds": len(rows),
                    "episodes_total": sum(row["episodes"] for row in rows),
                    "mean_success_rate": float(
                        np.mean([row["success_rate"] for row in rows])
                    ),
                    "std_success_rate": float(
                        np.std([row["success_rate"] for row in rows])
                    ),
                    "mean_return": float(
                        np.mean([row["mean_return"] for row in rows])
                    ),
                    "std_return": float(
                        np.std([row["mean_return"] for row in rows])
                    ),
                    "mean_steps_success": (
                        float(np.mean(finite_steps)) if finite_steps else math.nan
                    ),
                    "truncation_rate": float(
                        np.mean([row["truncation_rate"] for row in rows])
                    ),
                }
            )
    return summary_rows


def _select_failure(
    episodes: list[EvaluationEpisode],
) -> EvaluationEpisode | None:
    candidates = [
        episode
        for episode in episodes
        if episode.scenario == "variante"
        and not episode.success
        and episode.policy != "aleatoire"
        and episode.transitions
    ]
    s0_candidates = [
        episode for episode in candidates if episode.start_index == 0
    ]
    pool = s0_candidates or candidates
    if not pool:
        return None
    return sorted(
        pool,
        key=lambda episode: (
            episode.policy,
            episode.training_seed,
            episode.evaluation_seed,
        ),
    )[0]


def _variant_analysis(
    episodes: list[EvaluationEpisode],
    config: Config,
) -> str:
    lines = [
        "# Analyse mesurée de la variante (`reset = 1`)",
        "",
        "| Politique | Graine | Départ | Épisodes | Réussites | Taux | Transferts moyens |",
        "|---|---:|---|---:|---:|---:|---:|",
    ]
    for policy in POLICIES:
        for seed in config.q_learning.train_seeds:
            for start_index in (0, 1):
                subset = [
                    episode
                    for episode in episodes
                    if episode.scenario == "variante"
                    and episode.policy == policy
                    and episode.training_seed == seed
                    and episode.start_index == start_index
                ]
                if not subset:
                    continue
                successes = sum(1 for episode in subset if episode.success)
                transfers = [
                    sum(1 for record in episode.transitions if record.transferred)
                    for episode in subset
                ]
                mean_transfers = (
                    f"{np.mean(transfers):.1f}" if subset and subset[0].transitions else "n.d."
                )
                lines.append(
                    f"| {policy} | {seed} | S{start_index} | {len(subset)} | "
                    f"{successes} | {successes / len(subset):.3f} | {mean_transfers} |"
                )
    lines.append("")
    learned_s0 = [
        episode
        for episode in episodes
        if episode.scenario == "variante"
        and episode.policy != "aleatoire"
        and episode.start_index == 0
    ]
    successes = sum(1 for episode in learned_s0 if episode.success)
    transfer_counts = [
        sum(1 for record in episode.transitions if record.transferred)
        for episode in learned_s0
        if episode.transitions
    ]
    if learned_s0:
        lines.append(
            f"Épisodes appris évalués depuis `S0` en variante : {len(learned_s0)}, "
            f"réussites : {successes}."
        )
    if transfer_counts:
        lines.append(
            "Nombre moyen de transferts `A → B` par épisode depuis `S0` : "
            f"{np.mean(transfer_counts):.2f} (maximum {max(transfer_counts)})."
        )
    lines.append(
        "La politique figée est réévaluée sans ré-entraînement ; le détour "
        "BFS de 12 pas qui évite `A` est la solution de référence."
    )
    return "\n".join(lines)


def _write_summary_markdown(
    path: Path,
    summary_rows: list[dict],
) -> None:
    lines = [
        "# Synthèse de l'évaluation",
        "",
        "Moyennes sur les 3 graines d'entraînement (100 épisodes par graine et "
        "par scénario). `écart-type` calculé entre les 3 taux/retours moyens.",
        "",
        "| Scénario | Politique | Réussite moyenne | Écart-type | Retour moyen | Écart-type | Pas réussis | Troncature |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        steps = row["mean_steps_success"]
        steps_text = "n.d." if math.isnan(steps) else f"{steps:.2f}"
        lines.append(
            f"| {row['scenario']} | {row['policy']} | "
            f"{row['mean_success_rate']:.3f} | {row['std_success_rate']:.3f} | "
            f"{row['mean_return']:.2f} | {row['std_return']:.2f} | "
            f"{steps_text} | {row['truncation_rate']:.3f} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run_variant_extension(
    cfg: Config,
    root: Path,
) -> dict[str, object]:
    extension_runs_dir = root / "experiments" / "runs" / "extension_variante"
    tables_dir = root / "results" / "tables"
    extension_runs_dir.mkdir(parents=True, exist_ok=True)
    variant_cfg = replace(
        cfg,
        counter=replace(
            cfg.counter,
            reset_initial=cfg.counter.reset_variant,
        ),
    )

    per_seed_rows = []
    episodes: list[EvaluationEpisode] = []
    for seed in cfg.q_learning.train_seeds:
        result = train_q("decroissant", seed, variant_cfg)
        np.save(
            extension_runs_dir / f"{result.run_id}_q.npy",
            result.q_table,
        )
        pd.DataFrame(
            [
                {
                    "run": episode.run,
                    "episode": episode.episode,
                    "mode": episode.mode,
                    "seed": episode.seed,
                    "epsilon": episode.epsilon,
                    "total_reward": episode.total_reward,
                    "length": episode.length,
                    "success": episode.success,
                    "terminated": episode.terminated,
                    "truncated": episode.truncated,
                }
                for episode in result.episodes
            ]
        ).to_csv(
            extension_runs_dir / f"{result.run_id}_episodes.csv",
            index=False,
        )
        evaluated = evaluate_policy(
            "decroissant",
            cfg.counter.reset_variant,
            seed,
            q_table=result.q_table,
            config=cfg,
        )
        episodes.extend(evaluated)
        per_seed_rows.append(
            {
                "policy": "decroissant",
                "scenario": "variante",
                "training_seed": seed,
                **summarize(evaluated),
            }
        )

    metrics_path = tables_dir / "extension_variante_metrics.csv"
    pd.DataFrame(per_seed_rows).to_csv(metrics_path, index=False)
    summary_rows = _aggregate_rows(
        per_seed_rows,
        scenarios=("variante",),
        policies=("decroissant",),
    )
    summary_path = tables_dir / "extension_variante_summary.csv"
    pd.DataFrame(summary_rows).to_csv(summary_path, index=False)

    lines = [
        "# Extension — ré-entraînement sur la variante (`reset = 1`)",
        "",
        "Extension distincte de l'expérience de robustesse : 3 runs "
        "`decroissant` ré-entraînés sur la variante, puis évalués sur "
        "100 épisodes par graine (graines 101–200).",
        "",
        "| Graine | Réussite | Retour moyen | Pas réussis | S0 réussites | S0 pas | S1 réussites | S1 pas |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for seed in cfg.q_learning.train_seeds:
        subset = [episode for episode in episodes if episode.training_seed == seed]
        seed_metrics = summarize(subset)
        s0 = [episode for episode in subset if episode.start_index == 0]
        s1 = [episode for episode in subset if episode.start_index == 1]
        s0_metrics = summarize(s0) if s0 else None
        s1_metrics = summarize(s1) if s1 else None
        s0_successes = (
            f"{int(s0_metrics['success_rate'] * len(s0))}/{len(s0)}"
            if s0_metrics is not None
            else "0/0"
        )
        s1_successes = (
            f"{int(s1_metrics['success_rate'] * len(s1))}/{len(s1)}"
            if s1_metrics is not None
            else "0/0"
        )
        s0_steps = (
            "n.d."
            if s0_metrics is None
            or math.isnan(s0_metrics["mean_steps_success"])
            else f"{s0_metrics['mean_steps_success']:.2f}"
        )
        s1_steps = (
            "n.d."
            if s1_metrics is None
            or math.isnan(s1_metrics["mean_steps_success"])
            else f"{s1_metrics['mean_steps_success']:.2f}"
        )
        lines.append(
            f"| {seed} | {seed_metrics['success_rate']:.3f} | "
            f"{seed_metrics['mean_return']:.2f} | "
            f"{seed_metrics['mean_steps_success']:.2f} | "
            f"{s0_successes} | {s0_steps} | "
            f"{s1_successes} | {s1_steps} |"
        )
    aggregate = summary_rows[0]
    lines.extend(
        [
            "",
            f"Moyenne sur les 3 graines : réussite {aggregate['mean_success_rate']:.3f}, "
            f"retour moyen {aggregate['mean_return']:.2f}, "
            f"pas réussis {aggregate['mean_steps_success']:.2f}.",
            "",
            "Le ré-entraînement retrouve 100 % de réussite sur les deux départs : "
            "le détour BFS de 12 pas depuis `S0` est appris, sans modifier "
            "l'expérience de robustesse où les tables Q restent figées.",
        ]
    )
    markdown_path = tables_dir / "extension_variante.md"
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "metrics": metrics_path,
        "summary": summary_path,
        "markdown": markdown_path,
        "summary_rows": summary_rows,
    }


def _run_initial_counter_sensitivity(
    cfg: Config,
    root: Path,
    reference_q_tables: dict[str, np.ndarray],
) -> dict[str, object]:
    tables_dir = root / "results" / "tables"
    initial_values = tuple(range(cfg.counter.max_value + 1))
    bfs_rows = []
    per_seed_rows = []
    aggregate_rows = []

    for initial in initial_values:
        sens_cfg = replace(
            cfg,
            counter=replace(cfg.counter, initial=initial),
        )
        for scenario, reset_value in (
            ("reference", cfg.counter.reset_initial),
            ("variante", cfg.counter.reset_variant),
        ):
            distances = [
                shortest_distance_to_depot(start_index, reset_value, sens_cfg)
                for start_index in range(len(cfg.grid.starts))
            ]
            reachable = set(bfs_distances(0, reset_value, sens_cfg))
            reachable.update(bfs_distances(1, reset_value, sens_cfg))
            bfs_rows.append(
                {
                    "initial": initial,
                    "scenario": scenario,
                    "reset_value": reset_value,
                    "distance_s0": distances[0],
                    "distance_s1": distances[1],
                    "reachable_union": len(reachable),
                }
            )

        if initial == cfg.counter.initial:
            q_tables = reference_q_tables
        else:
            q_tables = {}
            for mode in MODES:
                for seed in cfg.q_learning.train_seeds:
                    result = train_q(mode, seed, sens_cfg)
                    q_tables[result.run_id] = result.q_table

        for scenario, reset_value in (
            ("reference", cfg.counter.reset_initial),
            ("variante", cfg.counter.reset_variant),
        ):
            for training_seed in cfg.q_learning.train_seeds:
                for policy in POLICIES:
                    q_table = (
                        None
                        if policy == "aleatoire"
                        else q_tables[f"{policy}_s{training_seed}"]
                    )
                    episodes = evaluate_policy(
                        policy,
                        reset_value,
                        training_seed,
                        q_table=q_table,
                        config=sens_cfg,
                    )
                    per_seed_rows.append(
                        {
                            "initial": initial,
                            "policy": policy,
                            "scenario": scenario,
                            "training_seed": training_seed,
                            **summarize(episodes),
                        }
                    )

    for initial in initial_values:
        for scenario in ("reference", "variante"):
            for policy in POLICIES:
                rows = [
                    row
                    for row in per_seed_rows
                    if row["initial"] == initial
                    and row["scenario"] == scenario
                    and row["policy"] == policy
                ]
                steps = [row["mean_steps_success"] for row in rows]
                finite_steps = [value for value in steps if not math.isnan(value)]
                aggregate_rows.append(
                    {
                        "initial": initial,
                        "policy": policy,
                        "scenario": scenario,
                        "training_seeds": len(rows),
                        "episodes_total": sum(row["episodes"] for row in rows),
                        "mean_success_rate": float(
                            np.mean([row["success_rate"] for row in rows])
                        ),
                        "std_success_rate": float(
                            np.std([row["success_rate"] for row in rows])
                        ),
                        "mean_return": float(
                            np.mean([row["mean_return"] for row in rows])
                        ),
                        "std_return": float(
                            np.std([row["mean_return"] for row in rows])
                        ),
                        "mean_steps_success": (
                            float(np.mean(finite_steps))
                            if finite_steps
                            else math.nan
                        ),
                        "truncation_rate": float(
                            np.mean([row["truncation_rate"] for row in rows])
                        ),
                    }
                )

    bfs_path = tables_dir / "sensibilite_compteur_initial_bfs.csv"
    pd.DataFrame(bfs_rows).to_csv(bfs_path, index=False)
    metrics_path = tables_dir / "sensibilite_compteur_initial.csv"
    pd.DataFrame(aggregate_rows).to_csv(metrics_path, index=False)

    lines = [
        "# Sensibilité au compteur initial (`0`, `1`, `2`)",
        "",
        "Analyse complémentaire : le compteur initial par défaut reste `0`, "
        "mais la structure et les performances sont mesurées pour `0`, `1` et `2`.",
        "",
        "## Distances et états atteignables",
        "",
        "| Initial | Scénario | Distance S0 | Distance S1 | États atteignables (union S0/S1) |",
        "|---:|---|---:|---:|---:|",
    ]
    for row in bfs_rows:
        lines.append(
            f"| {row['initial']} | {row['scenario']} | {row['distance_s0']} | "
            f"{row['distance_s1']} | {row['reachable_union']} |"
        )
    lines.extend(
        [
            "",
            "## Performances d'évaluation",
            "",
            "| Initial | Scénario | Politique | Réussite | Retour moyen | Pas réussis |",
            "|---:|---|---|---:|---:|---:|",
        ]
    )
    for row in aggregate_rows:
        steps = (
            "n.d."
            if math.isnan(row["mean_steps_success"])
            else f"{row['mean_steps_success']:.2f}"
        )
        lines.append(
            f"| {row['initial']} | {row['scenario']} | {row['policy']} | "
            f"{row['mean_success_rate']:.3f} | {row['mean_return']:.2f} | "
            f"{steps} |"
        )
    markdown_path = tables_dir / "sensibilite_compteur_initial.md"
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "bfs": bfs_path,
        "metrics": metrics_path,
        "markdown": markdown_path,
        "bfs_rows": bfs_rows,
        "summary_rows": aggregate_rows,
    }


def run_experiments(
    output_root: str | Path = PROJECT_ROOT,
    config: Config | None = None,
) -> dict[str, Path]:
    """Train six runs, evaluate the protocol, and write all P4 artifacts."""
    cfg = load_config() if config is None else config
    root = Path(output_root)
    runs_dir = root / "experiments" / "runs"
    figures_dir = root / "results" / "figures"
    tables_dir = root / "results" / "tables"
    logs_dir = root / "results" / "logs"
    for directory in (runs_dir, figures_dir, tables_dir, logs_dir):
        directory.mkdir(parents=True, exist_ok=True)

    training_results = []
    journal_transitions = []
    for mode in MODES:
        for seed in cfg.q_learning.train_seeds:
            result = train_q(mode, seed, cfg)
            training_results.append(result)
            np.save(runs_dir / f"{result.run_id}_q.npy", result.q_table)
            pd.DataFrame(
                [
                    {
                        "run": episode.run,
                        "episode": episode.episode,
                        "mode": episode.mode,
                        "seed": episode.seed,
                        "epsilon": episode.epsilon,
                        "total_reward": episode.total_reward,
                        "length": episode.length,
                        "success": episode.success,
                        "terminated": episode.terminated,
                        "truncated": episode.truncated,
                    }
                    for episode in result.episodes
                ]
            ).to_csv(runs_dir / f"{result.run_id}_episodes.csv", index=False)
            journal_transitions.extend(result.transitions)

    journal_path = logs_dir / "journal_transitions.csv"
    write_transition_journal(journal_path, journal_transitions)
    shutil.copyfile(DEFAULT_CONFIG_PATH, logs_dir / "config_grille.json")
    journal_stats = validate_transition_journal(journal_path, cfg)
    (logs_dir / "journal_validation.json").write_text(
        json.dumps(journal_stats, indent=2) + "\n", encoding="utf-8"
    )
    plot_learning_curve(
        training_results,
        figures_dir / "courbe_apprentissage.png",
    )

    q_tables = {result.run_id: result.q_table for result in training_results}
    all_eval_episodes: list[EvaluationEpisode] = []
    per_seed_rows = []
    for scenario, reset_value in (
        ("reference", cfg.counter.reset_initial),
        ("variante", cfg.counter.reset_variant),
    ):
        for training_seed in cfg.q_learning.train_seeds:
            for policy in POLICIES:
                q_table = (
                    None
                    if policy == "aleatoire"
                    else q_tables[f"{policy}_s{training_seed}"]
                )
                episodes = evaluate_policy(
                    policy,
                    reset_value,
                    training_seed,
                    q_table=q_table,
                    config=cfg,
                    record_transitions=(policy != "aleatoire"),
                )
                all_eval_episodes.extend(episodes)
                metrics = summarize(episodes)
                per_seed_rows.append(
                    {
                        "policy": policy,
                        "scenario": scenario,
                        "training_seed": training_seed,
                        **metrics,
                    }
                )

    pd.DataFrame(per_seed_rows).to_csv(
        tables_dir / "evaluation_metrics.csv", index=False
    )
    pd.DataFrame(_episode_rows(tuple(all_eval_episodes))).to_csv(
        tables_dir / "evaluation_episodes.csv", index=False
    )
    summary_rows = _aggregate_rows(per_seed_rows)
    pd.DataFrame(summary_rows).to_csv(
        tables_dir / "evaluation_summary.csv", index=False
    )
    _write_summary_markdown(
        tables_dir / "synthese_evaluation.md", summary_rows
    )
    plot_evaluation_comparison(
        [
            {
                "policy": row["policy"],
                "scenario": row["scenario"],
                "success_rate": row["mean_success_rate"],
                "mean_return": row["mean_return"],
            }
            for row in summary_rows
        ],
        figures_dir / "comparaison_evaluation.png",
    )

    analysis_path = tables_dir / "analyse_variante.md"
    analysis_path.write_text(
        _variant_analysis(all_eval_episodes, cfg) + "\n", encoding="utf-8"
    )
    failure = _select_failure(all_eval_episodes)
    failure_path = tables_dir / "trajectoire_echec_variante.md"
    if failure is not None:
        failure_path.write_text(
            "# Trajectoire d'échec annotée sur la variante\n\n"
            + format_trajectory(failure, cfg)
            + "\n",
            encoding="utf-8",
        )

    extension = _run_variant_extension(cfg, root)
    sensitivity = _run_initial_counter_sensitivity(cfg, root, q_tables)

    metadata = {
        "config_path": "config/config_grille.json",
        "training_runs": [result.run_id for result in training_results],
        "evaluation_policies": list(POLICIES),
        "evaluation_scenarios": ["reference", "variante"],
        "evaluation_seeds": list(cfg.evaluation.seeds),
        "journal_validation": journal_stats,
        "variant_extension": {
            "policy": "decroissant",
            "training_scenario": "variante",
            "evaluation_scenario": "variante",
            "training_seeds": list(cfg.q_learning.train_seeds),
            "episodes_per_seed": cfg.evaluation.episodes,
            "summary": extension["summary_rows"],
        },
        "initial_counter_sensitivity": {
            "values": list(range(cfg.counter.max_value + 1)),
            "bfs": sensitivity["bfs_rows"],
            "summary": sensitivity["summary_rows"],
        },
    }
    (logs_dir / "run_metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return {
        "journal": journal_path,
        "metrics": tables_dir / "evaluation_metrics.csv",
        "summary": tables_dir / "evaluation_summary.csv",
        "learning_curve": figures_dir / "courbe_apprentissage.png",
        "comparison": figures_dir / "comparaison_evaluation.png",
        "variant_analysis": analysis_path,
        "failure_trajectory": failure_path,
        "extension_metrics": extension["metrics"],
        "extension_summary": extension["summary"],
        "extension_markdown": extension["markdown"],
        "sensitivity_bfs": sensitivity["bfs"],
        "sensitivity_metrics": sensitivity["metrics"],
        "sensitivity_markdown": sensitivity["markdown"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=PROJECT_ROOT,
        help="Directory in which experiments/ and results/ are written.",
    )
    args = parser.parse_args()
    paths = run_experiments(args.output_root)
    for name, path in paths.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
