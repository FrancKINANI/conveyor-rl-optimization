#!/usr/bin/env python3
"""Rejouable defense demonstration for the conveyor Q-learning project."""

from __future__ import annotations

import csv
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np

from conveyor_rl.agent import create_q_table, update_q
from conveyor_rl.config import load_config
from conveyor_rl.evaluation import evaluate_policy
from conveyor_rl.state import decode_state, encode_state
from conveyor_rl.transition import transition
from conveyor_rl.validation import shortest_distance_to_depot
from conveyor_rl.visualization import format_trajectory, render_grid


def _show_header(title: str) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def main() -> None:
    config = load_config()
    reference = config.counter.reset_initial
    variant = config.counter.reset_variant
    short_evaluation = replace(
        config,
        evaluation=replace(config.evaluation, episodes=1, seeds=(101,)),
    )

    _show_header("1. Grille configurée et distances BFS")
    print(render_grid(config))
    for reset_label, reset_value in (("référence", reference), ("variante", variant)):
        distances = [
            shortest_distance_to_depot(start, reset_value, config)
            for start in range(len(config.grid.starts))
        ]
        print(f"Distances BFS ({reset_label}, reset={reset_value}) : S0={distances[0]}, S1={distances[1]}")

    _show_header("2. Épisode tracé à la main sur la référence (S0 -> D en 6 pas)")
    state = encode_state(3, 2, 0)
    path_actions = ("sud", "ouest", "ouest", "ouest", "ouest", "nord")
    total = 0
    for step, action_name in enumerate(path_actions, start=1):
        action = config.actions.index(action_name)
        result = transition(state, action, reference, config)
        x, y, counter = decode_state(state)
        nx, ny, next_counter = decode_state(result.next_state)
        total += result.reward
        print(
            f"pas {step}: ({x},{y},c={counter}) {action_name} -> "
            f"({nx},{ny},c={next_counter}) r={result.reward:+d} "
            f"transferred={result.transferred} terminated={result.terminated}"
        )
        state = result.next_state
    print(f"Retour cumulé = {total:+d} (= -1×6 + 20)")

    _show_header("3. Transfert avec compteur nul et entrée sur A avec compteur positif")
    state = encode_state(4, 1, 0)
    result = transition(state, config.actions.index("ouest"), reference, config)
    print(
        "Depuis (4,1,c=0), ouest -> "
        f"{decode_state(result.next_state)} ; transferred={result.transferred}, r={result.reward}"
    )
    state = encode_state(4, 1, 1)
    result = transition(state, config.actions.index("ouest"), reference, config)
    print(
        "Depuis (4,1,c=1), ouest -> "
        f"{decode_state(result.next_state)} ; transferred={result.transferred}, r={result.reward}"
    )

    _show_header("4. Mise à jour Q calculée à la main (alpha=0,10, gamma=0,95)")
    q_table = create_q_table(config)
    state = encode_state(4, 1, 0)
    action = config.actions.index("ouest")
    result = transition(state, action, reference, config)
    updated = update_q(
        q_table,
        state,
        action,
        result.reward,
        result.next_state,
        result.terminated,
        config,
    )
    print(
        "Q(s,a) = Q + 0,10 × (r + 0,95 × max Q(s',·) − Q)\n"
        f"s={decode_state(state)}, a=ouest, s'={decode_state(result.next_state)}, r={result.reward}\n"
        "Q(s,a) = 0 + 0,10 × (-1 + 0,95 × 0 - 0) = "
        f"{updated:.4f}"
    )
    terminal_state = encode_state(4, 0, 0)
    terminal_action = config.actions.index("nord")
    terminal_result = transition(terminal_state, terminal_action, reference, config)
    terminal_q = create_q_table(config)
    terminal_updated = update_q(
        terminal_q,
        terminal_state,
        terminal_action,
        terminal_result.reward,
        terminal_result.next_state,
        terminal_result.terminated,
        config,
    )
    print(
        "Transition terminale (pas de bootstrap) : "
        "Q = 0 + 0,10 × (19 - 0) = "
        f"{terminal_updated:.4f}"
    )

    _show_header("5. Politique gloutonne apprise (table Q figée fixe_s11, départ S0)")
    q_path = ROOT / "experiments" / "runs" / "fixe_s11_q.npy"
    q_table = np.load(q_path)
    original = q_table.copy()
    reference_episode = evaluate_policy(
        "fixe",
        reference,
        11,
        q_table=q_table,
        config=short_evaluation,
        record_transitions=True,
    )[0]
    variant_episode = evaluate_policy(
        "fixe",
        variant,
        11,
        q_table=q_table,
        config=short_evaluation,
        record_transitions=True,
    )[0]
    print(format_trajectory(reference_episode, config))
    print("\nMême table Q figée, même départ S0, scénario variante (reset=1) :")
    for record in variant_episode.transitions[:8]:
        x, y, counter = decode_state(record.state)
        nx, ny, next_counter = decode_state(record.next_state)
        event = "transfert A→B" if record.transferred else "pas normal"
        print(
            f"pas {record.step:2d}: ({x},{y},c={counter}) {config.actions[record.action]} -> "
            f"({nx},{ny},c={next_counter}) r={record.reward:g} [{event}]"
        )
    print(
        f"Suite : boucle de 2 pas répétée jusqu'à la troncature ; "
        f"succès={variant_episode.success}, longueur={variant_episode.length}, "
        f"retour={variant_episode.total_reward:g}"
    )
    print(f"Table Q inchangée après évaluation : {np.array_equal(q_table, original)}")

    _show_header("6. Comparaison synthétique des évaluations mesurées")
    summary_path = ROOT / "results" / "tables" / "evaluation_summary.csv"
    with summary_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    print(
        f"{'Scénario':<10} {'Politique':<12} {'Réussite':>9} "
        f"{'Retour':>9} {'Pas réussis':>12}"
    )
    for row in rows:
        steps = row["mean_steps_success"]
        steps_text = "n.d." if steps.lower() == "nan" else f"{float(steps):.2f}"
        print(
            f"{row['scenario']:<10} {row['policy']:<12} "
            f"{float(row['mean_success_rate']):>9.3f} "
            f"{float(row['mean_return']):>9.2f} {steps_text:>12}"
        )
    extension_path = ROOT / "results" / "tables" / "extension_variante_summary.csv"
    with extension_path.open(newline="", encoding="utf-8") as handle:
        extension = list(csv.DictReader(handle))[0]
    print(
        "Extension de ré-entraînement sur la variante (reset=1) : "
        f"réussite {float(extension['mean_success_rate']):.3f}, "
        f"retour {float(extension['mean_return']):+.2f}, "
        f"pas réussis {float(extension['mean_steps_success']):.2f}."
    )
    sensitivity_path = ROOT / "results" / "tables" / "sensibilite_compteur_initial_bfs.csv"
    with sensitivity_path.open(newline="", encoding="utf-8") as handle:
        bfs_rows = list(csv.DictReader(handle))
    print(
        "Sensibilité au compteur initial (0/1/2) : distances BFS "
        + ", ".join(
            f"{row['scenario']} initial={row['initial']} -> "
            f"S0={row['distance_s0']}/S1={row['distance_s1']}"
            for row in bfs_rows
        )
        + "."
    )


if __name__ == "__main__":
    main()
