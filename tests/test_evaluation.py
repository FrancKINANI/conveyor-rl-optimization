"""Tests for evaluation, metrics, journal writing and journal validation."""

from __future__ import annotations

import csv
import math
from dataclasses import replace

import numpy as np
import pytest

from conveyor_rl.agent import create_q_table
from conveyor_rl.config import load_config
from conveyor_rl.state import encode_state
from conveyor_rl.evaluation import (
    EvaluationEpisode,
    evaluate_policy,
    replay_episode,
    scenario_name,
    summarize,
)
from conveyor_rl.training import (
    JOURNAL_COLUMNS,
    train_q,
    validate_transition_journal,
    write_transition_journal,
)

CONFIG = load_config()
REFERENCE = CONFIG.counter.reset_initial
VARIANT = CONFIG.counter.reset_variant
SHORT_EVALUATION = replace(
    CONFIG,
    evaluation=replace(
        CONFIG.evaluation,
        episodes=4,
        seeds=(101, 102, 103, 104),
    ),
)
SHORT_TRAINING = replace(
    CONFIG,
    q_learning=replace(CONFIG.q_learning, episodes=6),
)


def _episode(policy="fixe", success=True, length=6, reward=13.0, **kwargs):
    values = {
        "policy": policy,
        "scenario": "reference",
        "reset_value": REFERENCE,
        "training_seed": 11,
        "evaluation_seed": 101,
        "start_index": 0,
        "success": success,
        "total_reward": reward,
        "length": length,
        "terminated": success,
        "truncated": not success,
    }
    values.update(kwargs)
    return EvaluationEpisode(**values)


def test_evaluate_policy_is_deterministic_and_frozen():
    q_table = create_q_table(CONFIG)
    q_table[51, :] = [1.0, 2.0, 3.0, 4.0]
    q_table[12, :] = [4.0, 3.0, 2.0, 1.0]
    before = q_table.copy()

    first = evaluate_policy(
        "fixe", REFERENCE, 11, q_table=q_table, config=SHORT_EVALUATION
    )
    second = evaluate_policy(
        "fixe", REFERENCE, 11, q_table=q_table, config=SHORT_EVALUATION
    )

    assert first == second
    assert np.array_equal(q_table, before)
    assert [episode.evaluation_seed for episode in first] == [101, 102, 103, 104]
    assert all(episode.scenario == "reference" for episode in first)
    assert all(episode.reset_value == REFERENCE for episode in first)


def test_all_policies_see_the_same_starts_for_each_scenario_and_seed():
    q_table = create_q_table(CONFIG)
    for reset_value in (REFERENCE, VARIANT):
        baseline = evaluate_policy(
            "aleatoire",
            reset_value,
            11,
            config=SHORT_EVALUATION,
        )
        fixed = evaluate_policy(
            "fixe",
            reset_value,
            11,
            q_table=q_table,
            config=SHORT_EVALUATION,
        )
        decaying = evaluate_policy(
            "decroissant",
            reset_value,
            11,
            q_table=q_table,
            config=SHORT_EVALUATION,
        )
        expected_starts = [episode.start_index for episode in baseline]
        assert [episode.start_index for episode in fixed] == expected_starts
        assert [episode.start_index for episode in decaying] == expected_starts
        assert all(episode.scenario == scenario_name(reset_value) for episode in baseline)


def test_baseline_reproducibility_and_seed_sensitive_stream():
    first = evaluate_policy(
        "aleatoire", REFERENCE, 11, config=SHORT_EVALUATION
    )
    second = evaluate_policy(
        "aleatoire", REFERENCE, 11, config=SHORT_EVALUATION
    )
    other_seed = evaluate_policy(
        "aleatoire", REFERENCE, 22, config=SHORT_EVALUATION
    )

    assert first == second
    assert other_seed != first
    assert [episode.evaluation_seed for episode in first] == [101, 102, 103, 104]


def test_greedy_tie_breaking_uses_dedicated_stream_per_training_seed():
    q_table = create_q_table(CONFIG)
    fixed_11 = evaluate_policy(
        "fixe", REFERENCE, 11, q_table=q_table, config=SHORT_EVALUATION
    )
    decaying_11 = evaluate_policy(
        "decroissant", REFERENCE, 11, q_table=q_table, config=SHORT_EVALUATION
    )
    fixed_22 = evaluate_policy(
        "fixe", REFERENCE, 22, q_table=q_table, config=SHORT_EVALUATION
    )

    def outcome(episodes):
        return [
            (
                episode.start_index,
                episode.success,
                episode.total_reward,
                episode.length,
                episode.terminated,
                episode.truncated,
            )
            for episode in episodes
        ]

    assert outcome(fixed_11) == outcome(decaying_11)
    assert outcome(fixed_22) != outcome(fixed_11)


def test_evaluation_records_transitions_when_requested():
    q_table = create_q_table(CONFIG)
    episodes = evaluate_policy(
        "fixe",
        VARIANT,
        11,
        q_table=q_table,
        config=SHORT_EVALUATION,
        record_transitions=True,
    )

    for episode in episodes:
        assert len(episode.transitions) == episode.length
        assert [t.step for t in episode.transitions] == list(
            range(1, episode.length + 1)
        )
        for previous, current in zip(
            episode.transitions, episode.transitions[1:]
        ):
            assert previous.next_state == current.state
        last = episode.transitions[-1]
        assert last.terminated or last.truncated
        assert not (last.terminated and last.truncated)


def test_summary_metrics_exclude_failed_episodes_from_successful_lengths():
    episodes = [
        _episode(success=True, length=6, reward=13.0),
        _episode(success=False, length=50, reward=-50.0),
    ]

    metrics = summarize(episodes)

    assert metrics["episodes"] == 2
    assert metrics["success_rate"] == 0.5
    assert metrics["mean_return"] == pytest.approx(-18.5)
    assert metrics["mean_steps_success"] == 6.0
    assert metrics["truncation_rate"] == 0.5


def test_summary_metrics_return_nan_successful_length_without_success():
    metrics = summarize(
        [_episode(success=False, length=50, reward=-50.0)]
    )
    assert metrics["success_rate"] == 0.0
    assert math.isnan(metrics["mean_steps_success"])
    assert metrics["truncation_rate"] == 1.0


def test_replay_episode_matches_evaluate_policy_for_every_seed():
    q_table = create_q_table(CONFIG)
    q_table[51, :] = [1.0, 2.0, 3.0, 4.0]
    q_table[12, :] = [4.0, 3.0, 2.0, 1.0]
    for policy in ("fixe", "decroissant", "aleatoire"):
        learned = None if policy == "aleatoire" else q_table
        episodes = evaluate_policy(
            policy,
            VARIANT,
            11,
            q_table=learned,
            config=SHORT_EVALUATION,
            record_transitions=True,
        )
        for expected in episodes:
            replayed = replay_episode(
                policy,
                VARIANT,
                11,
                expected.evaluation_seed,
                q_table=learned,
                config=SHORT_EVALUATION,
            )
            assert replayed == expected


def test_replay_episode_can_force_start_without_changing_prior_streams():
    q_table = create_q_table(CONFIG)
    forced = replay_episode(
        "fixe",
        REFERENCE,
        11,
        102,
        q_table=q_table,
        config=SHORT_EVALUATION,
        start_index=1,
    )
    assert forced.start_index == 1
    assert forced.evaluation_seed == 102
    expected_first_state = encode_state(
        *CONFIG.grid.starts[1],
        CONFIG.counter.initial,
        rows=CONFIG.grid.n,
        cols=CONFIG.grid.n,
        counter_max=CONFIG.counter.max_value,
    )
    assert forced.transitions
    assert forced.transitions[0].state == expected_first_state
    assert replay_episode(
        "fixe",
        REFERENCE,
        11,
        102,
        q_table=q_table,
        config=SHORT_EVALUATION,
        start_index=1,
    ) == forced


def test_replay_episode_rejects_unknown_seed_and_start():
    with pytest.raises(ValueError):
        replay_episode("fixe", REFERENCE, 11, 999, q_table=create_q_table(CONFIG))
    with pytest.raises(ValueError):
        replay_episode(
            "fixe",
            REFERENCE,
            11,
            101,
            q_table=create_q_table(CONFIG),
            start_index=2,
        )


def test_evaluation_rejects_invalid_arguments():
    with pytest.raises(ValueError):
        evaluate_policy("inconnue", REFERENCE, 11, config=SHORT_EVALUATION)
    with pytest.raises(ValueError):
        evaluate_policy("fixe", REFERENCE, 11, config=SHORT_EVALUATION)
    with pytest.raises(ValueError):
        evaluate_policy(
            "fixe",
            REFERENCE,
            11,
            q_table=np.zeros((10, 4)),
            config=SHORT_EVALUATION,
        )
    with pytest.raises(ValueError):
        evaluate_policy(
            "aleatoire",
            0,
            11,
            config=SHORT_EVALUATION,
        )
    with pytest.raises(ValueError):
        summarize([])


def test_write_and_validate_journal_from_training_transitions(tmp_path):
    result = train_q("fixe", 11, SHORT_TRAINING)
    path = tmp_path / "journal.csv"

    write_transition_journal(path, result.transitions)
    stats = validate_transition_journal(path, SHORT_TRAINING)

    assert path.read_text(encoding="utf-8").splitlines()[0] == (
        ",".join(JOURNAL_COLUMNS)
    )
    assert stats == {
        "rows": len(result.transitions),
        "episodes": 6,
        "runs": 1,
    }


def _rewrite_rows(path, transform):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    header, body = rows[0], rows[1:]
    body = transform(body)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(body)


def _make_valid_journal(tmp_path):
    result = train_q("fixe", 11, SHORT_TRAINING)
    path = tmp_path / "journal.csv"
    write_transition_journal(path, result.transitions)
    return path


def test_validate_journal_rejects_bad_header_and_empty_journal(tmp_path):
    bad_header = tmp_path / "bad_header.csv"
    bad_header.write_text("run,episode\nfixe_s11,0\n", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_transition_journal(bad_header, SHORT_TRAINING)

    empty = tmp_path / "empty.csv"
    empty.write_text(",".join(JOURNAL_COLUMNS) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_transition_journal(empty, SHORT_TRAINING)


def test_validate_journal_rejects_missing_field_and_bad_ranges(tmp_path):
    path = _make_valid_journal(tmp_path)
    _rewrite_rows(path, lambda body: [[*body[0][:-1], ""], *body[1:]])
    with pytest.raises(ValueError, match="missing field"):
        validate_transition_journal(path, SHORT_TRAINING)

    path = _make_valid_journal(tmp_path)
    _rewrite_rows(
        path,
        lambda body: [
            body[0][:3] + ["99"] + body[0][4:],
            *body[1:],
        ],
    )
    with pytest.raises(ValueError, match="state out of range"):
        validate_transition_journal(path, SHORT_TRAINING)


def test_validate_journal_rejects_duplicate_key_and_broken_continuity(tmp_path):
    path = _make_valid_journal(tmp_path)
    _rewrite_rows(path, lambda body: [body[0], body[0], *body[1:]])
    with pytest.raises(ValueError, match="duplicate"):
        validate_transition_journal(path, SHORT_TRAINING)

    path = _make_valid_journal(tmp_path)
    _rewrite_rows(
        path,
        lambda body: [body[0], body[1][:3] + ["0", *body[1][4:]], *body[2:]],
    )
    with pytest.raises(ValueError):
        validate_transition_journal(path, SHORT_TRAINING)


def test_validate_journal_rejects_replay_mismatch(tmp_path):
    path = _make_valid_journal(tmp_path)
    _rewrite_rows(
        path,
        lambda body: [body[0][:5] + ["99.0"] + body[0][6:], *body[1:]],
    )
    with pytest.raises(ValueError, match="reward replay mismatch"):
        validate_transition_journal(path, SHORT_TRAINING)


def test_validate_journal_rejects_bad_episode_end_flags(tmp_path):
    path = _make_valid_journal(tmp_path)
    _rewrite_rows(
        path,
        lambda body: [
            body[0][:7] + ["true", body[0][8]],
            *body[1:],
        ],
    )
    with pytest.raises(ValueError, match="terminated replay mismatch"):
        validate_transition_journal(path, SHORT_TRAINING)

    path = _make_valid_journal(tmp_path)
    _rewrite_rows(
        path,
        lambda body: [*body[:-1], body[-1][:7] + ["false", "false"]],
    )
    with pytest.raises(ValueError):
        validate_transition_journal(path, SHORT_TRAINING)
