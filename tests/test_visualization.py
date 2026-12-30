"""Tests for textual grid rendering and trajectory formatting."""

from __future__ import annotations

from conveyor_rl.config import load_config
from conveyor_rl.evaluation import EvaluationEpisode, EvaluationTransition
from conveyor_rl.visualization import format_trajectory, render_grid

CONFIG = load_config()


def test_render_grid_contains_all_landmarks_and_legend():
    rendered = render_grid(CONFIG)
    lines = rendered.splitlines()

    assert len(lines) == CONFIG.grid.n + 2
    assert "# mur" in lines[-1]
    assert "S0" in rendered
    assert "S1" in rendered
    assert "A" in rendered
    assert "B" in rendered
    assert "D" in rendered
    assert rendered.count("#") == len(CONFIG.grid.walls) + 1


def test_format_trajectory_annotates_transfer_and_blocked_events():
    episode = EvaluationEpisode(
        policy="fixe",
        scenario="variante",
        reset_value=1,
        training_seed=11,
        evaluation_seed=101,
        start_index=0,
        success=False,
        total_reward=-3.0,
        length=2,
        terminated=False,
        truncated=False,
        transitions=(
            EvaluationTransition(
                step=1,
                state=51,
                action=3,
                reward=-1.0,
                next_state=66,
                terminated=False,
                truncated=False,
                blocked=True,
                transferred=False,
            ),
            EvaluationTransition(
                step=2,
                state=66,
                action=1,
                reward=-1.0,
                next_state=51,
                terminated=False,
                truncated=False,
                blocked=False,
                transferred=True,
            ),
        ),
    )

    text = format_trajectory(episode, CONFIG)

    assert "Politique fixe" in text
    assert "départ S0" in text
    assert "[bloqué]" in text
    assert "[transfert A→B]" in text
