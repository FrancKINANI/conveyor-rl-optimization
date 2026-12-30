"""Integration test for the reproducible experiment runner extensions."""

from __future__ import annotations

import importlib.util
import json
from dataclasses import replace
from pathlib import Path

from conveyor_rl.config import load_config

ROOT = Path(__file__).resolve().parents[1]


def _load_runner():
    path = ROOT / "experiments" / "run_experiments.py"
    spec = importlib.util.spec_from_file_location("run_experiments", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_runner_writes_extension_and_initial_counter_sensitivity(tmp_path):
    config = load_config()
    short_config = replace(
        config,
        q_learning=replace(
            config.q_learning,
            episodes=3,
            train_seeds=(11,),
        ),
        evaluation=replace(
            config.evaluation,
            episodes=2,
            seeds=(101, 102),
        ),
    )

    paths = _load_runner().run_experiments(tmp_path, short_config)

    for key in (
        "extension_metrics",
        "extension_summary",
        "extension_markdown",
        "sensitivity_bfs",
        "sensitivity_metrics",
        "sensitivity_markdown",
    ):
        assert paths[key].is_file()

    metadata = json.loads(
        (tmp_path / "results" / "logs" / "run_metadata.json").read_text(
            encoding="utf-8"
        )
    )
    extension = metadata["variant_extension"]
    assert extension["policy"] == "decroissant"
    assert extension["summary"][0]["scenario"] == "variante"
    assert extension["summary"][0]["episodes_total"] == 2
    sensitivity = metadata["initial_counter_sensitivity"]
    assert sensitivity["values"] == [0, 1, 2]
    assert {row["initial"] for row in sensitivity["summary"]} == {0, 1, 2}
