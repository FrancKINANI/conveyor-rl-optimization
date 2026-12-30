"""Service de consultation des résultats : métriques, politique, trajectoire, export."""

from __future__ import annotations

from typing import Any

import numpy as np
from pydantic import ValidationError

from conveyor_rl.engine import (
    decode_state,
    encode_state,
    get_state_space_size,
    greedy_actions,
    replay_episode,
)
from app.errors import (
    ArtifactCorruptedError,
    ArtifactMissingError,
    ArtifactNotFoundError,
    InvalidParameterError,
    RunNotFoundError,
    RunNotCompletedError,
)
from app.execution import build_engine_config
from app.repository import RunRepository
from app.schemas import (
    ConfigPayload,
    ConfigValidationResponse,
    GridPayload,
    PolicyCellOut,
    RunExportResponse,
    RunMetricsResponse,
    RunPolicyResponse,
    RunTrajectoryResponse,
    TrajectoryStepOut,
)

CSV_ARTIFACTS: dict[str, tuple[str, str]] = {
    "journal": ("transitions.csv", "journal_transitions"),
    "episodes": ("episodes.csv", "episodes_entrainement"),
    "evaluation": ("evaluation_metrics.csv", "metriques_evaluation"),
    "evaluation_episodes": (
        "evaluation_episodes.csv",
        "episodes_evaluation",
    ),
}
REQUIRED_ARTIFACTS = (
    "config.json",
    "training.json",
    "q_table.npy",
    "episodes.csv",
    "transitions.csv",
    "evaluation_episodes.csv",
    "evaluation_metrics.csv",
    "metrics.json",
)


class RunResultService:
    """Lit les artéfacts persistés et délègue au moteur les calculs de résultats."""

    def __init__(self, repository: RunRepository) -> None:
        self.repository = repository

    def _completed_run(self, run_id: str) -> dict[str, Any]:
        row = self.repository.get_run(run_id)
        if row is None:
            raise RunNotFoundError(run_id)
        if row["status"] != "terminé":
            raise RunNotCompletedError(row["status"])
        return row

    def _validate_payload(
        self, filename: str, model: type, payload: Any
    ) -> Any:
        try:
            return model.model_validate(payload)
        except ValidationError as exc:
            raise ArtifactCorruptedError(filename, str(exc)) from exc

    def _load_q_table(self, row: dict[str, Any]) -> np.ndarray:
        run_id = row["id"]
        config = row["config_snapshot"]["config"]
        n = int(config["grille"]["n"])
        counter_max = int(config["compteur"]["max"])
        expected_shape = (
            get_state_space_size(
                rows=n,
                cols=n,
                counter_max=counter_max,
            ),
            len(config["actions"]),
        )
        q_table = self.repository.load_q_table(run_id)
        if q_table.shape != expected_shape:
            raise ArtifactCorruptedError(
                "q_table.npy",
                f"forme attendue {expected_shape}, obtenue {q_table.shape}.",
            )
        if not np.issubdtype(q_table.dtype, np.number) or not np.all(
            np.isfinite(q_table)
        ):
            raise ArtifactCorruptedError(
                "q_table.npy",
                "la table Q doit contenir des valeurs numériques finies.",
            )
        return q_table

    def verify_integrity(self, run_id: str) -> dict[str, Any]:
        """Vérifier la présence et la lisibilité des artéfacts d'un run."""
        row = self.repository.get_run(run_id)
        if row is None:
            raise RunNotFoundError(run_id)
        missing = [
            filename
            for filename in REQUIRED_ARTIFACTS
            if not self.repository.artifact_exists(run_id, filename)
        ]
        if missing:
            raise ArtifactMissingError(", ".join(missing), run_id)
        for filename in ("config.json", "training.json", "metrics.json"):
            self.repository.read_json_artifact(run_id, filename)
        q_table = self._load_q_table(row)
        return {
            "run_id": run_id,
            "artifacts": list(REQUIRED_ARTIFACTS),
            "q_table_shape": [int(size) for size in q_table.shape],
        }

    def metrics(self, run_id: str) -> RunMetricsResponse:
        self._completed_run(run_id)
        payload = self.repository.read_json_artifact(run_id, "metrics.json")
        return self._validate_payload(
            "metrics.json", RunMetricsResponse, payload
        )

    def policy(
        self, run_id: str, *, counter: int | None = None
    ) -> RunPolicyResponse:
        row = self._completed_run(run_id)
        config = row["config_snapshot"]["config"]
        grid = config["grille"]
        counter_max = int(config["compteur"]["max"])
        initial_counter = int(config["compteur"]["initial"])
        selected_counter = initial_counter if counter is None else int(counter)
        if not 0 <= selected_counter <= counter_max:
            raise InvalidParameterError(
                "compteur_invalide",
                "counter",
                f"Le compteur doit être dans [0, {counter_max}], "
                f"reçu {selected_counter}.",
            )
        metrics_payload = self.repository.read_json_artifact(
            run_id, "metrics.json"
        )
        visited_states = [
            int(state) for state in metrics_payload["visited_states"]
        ]
        visited_set = set(visited_states)
        q_table = self._load_q_table(row)
        actions = list(config["actions"])
        n = int(grid["n"])
        walls = {tuple(coord) for coord in grid["murs"]}
        entry = tuple(grid["A"])
        exit_cell = tuple(grid["B"])
        depot = tuple(grid["depot"])
        starts = {tuple(coord) for coord in grid["departs"]}
        cells: list[PolicyCellOut] = []
        for x in range(n):
            for y in range(n):
                state = encode_state(
                    x,
                    y,
                    selected_counter,
                    rows=n,
                    cols=n,
                    counter_max=counter_max,
                )
                position = (x, y)
                if position in walls:
                    kind = "mur"
                elif position == entry:
                    kind = "A"
                elif position == exit_cell:
                    kind = "B"
                elif position == depot:
                    kind = "depot"
                elif position in starts:
                    kind = "depart"
                else:
                    kind = "vide"
                row_values = q_table[state]
                maximisers = list(greedy_actions(row_values))
                cells.append(
                    PolicyCellOut(
                        x=x,
                        y=y,
                        state=state,
                        kind=kind,
                        visited=state in visited_set,
                        q_values=[float(value) for value in row_values],
                        greedy_actions=maximisers,
                        greedy_action_names=[
                            actions[index] for index in maximisers
                        ],
                    )
                )
        return RunPolicyResponse(
            run_id=run_id,
            counter=selected_counter,
            counter_max=counter_max,
            actions=actions,
            grid=GridPayload.model_validate(grid),
            cells=cells,
            visited_states=visited_states,
            unvisited_states=[
                state
                for state in range(q_table.shape[0])
                if state not in visited_set
            ],
        )

    def trajectory(
        self,
        run_id: str,
        *,
        scenario: str = "reference",
        policy: str = "apprise",
        evaluation_seed: int | None = None,
        start_index: int | None = None,
    ) -> RunTrajectoryResponse:
        row = self._completed_run(run_id)
        cfg = build_engine_config(
            row["config_snapshot"], row["training_snapshot"]
        )
        reset_value = (
            cfg.counter.reset_initial
            if scenario == "reference"
            else cfg.counter.reset_variant
        )
        if evaluation_seed is None:
            selected_seed = int(cfg.evaluation.seeds[0])
        else:
            selected_seed = int(evaluation_seed)
        if selected_seed not in cfg.evaluation.seeds:
            raise InvalidParameterError(
                "graine_evaluation_invalide",
                "evaluation_seed",
                "La graine d'évaluation doit être une des graines "
                "configurées pour ce run.",
            )
        engine_policy = (
            "aleatoire" if policy == "aleatoire" else row["exploration_mode"]
        )
        q_table = None if engine_policy == "aleatoire" else self._load_q_table(row)
        try:
            episode = replay_episode(
                engine_policy,
                reset_value,
                int(row["seed"]),
                selected_seed,
                q_table=q_table,
                config=cfg,
                start_index=start_index,
            )
        except ValueError as exc:
            raise InvalidParameterError(
                "parametre_invalide", "start_index", str(exc)
            ) from exc
        n = cfg.grid.n
        counter_max = cfg.counter.max_value
        steps: list[TrajectoryStepOut] = []
        for record in episode.transitions:
            x, y, counter = decode_state(
                record.state,
                rows=n,
                cols=n,
                counter_max=counter_max,
            )
            next_x, next_y, next_counter = decode_state(
                record.next_state,
                rows=n,
                cols=n,
                counter_max=counter_max,
            )
            steps.append(
                TrajectoryStepOut(
                    step=int(record.step),
                    state=int(record.state),
                    x=x,
                    y=y,
                    counter=counter,
                    action=int(record.action),
                    action_name=cfg.actions[int(record.action)],
                    reward=float(record.reward),
                    next_state=int(record.next_state),
                    next_x=next_x,
                    next_y=next_y,
                    next_counter=next_counter,
                    terminated=bool(record.terminated),
                    truncated=bool(record.truncated),
                    blocked=bool(record.blocked),
                    transferred=bool(record.transferred),
                )
            )
        return RunTrajectoryResponse(
            run_id=run_id,
            scenario=scenario,
            reset_value=int(reset_value),
            requested_policy=policy,
            policy=engine_policy,
            training_seed=int(row["seed"]),
            evaluation_seed=selected_seed,
            start_index=int(episode.start_index),
            starts=[list(coord) for coord in cfg.grid.starts],
            success=bool(episode.success),
            total_reward=float(episode.total_reward),
            length=int(episode.length),
            terminated=bool(episode.terminated),
            truncated=bool(episode.truncated),
            transitions=steps,
        )

    def export_json(self, run_id: str) -> RunExportResponse:
        row = self._completed_run(run_id)
        snapshot = row["config_snapshot"]
        metrics_payload = self.repository.read_json_artifact(
            run_id, "metrics.json"
        )
        q_table = self._load_q_table(row)
        config = self._validate_payload(
            "config.json", ConfigPayload, snapshot["config"]
        )
        validation = self._validate_payload(
            "config.json",
            ConfigValidationResponse,
            snapshot["validation"],
        )
        metrics = self._validate_payload(
            "metrics.json", RunMetricsResponse, metrics_payload
        )
        return RunExportResponse(
            run_id=row["id"],
            name=row["name"],
            created_at=row["created_at"],
            engine_version=row["engine_version"],
            config=config,
            validation=validation,
            training={
                **row["training_snapshot"],
                "exploration_mode": row["exploration_mode"],
                "seed": int(row["seed"]),
            },
            metrics=metrics,
            q_table=[[float(value) for value in line] for line in q_table],
        )

    def export_csv(self, run_id: str, artifact: str) -> tuple[str, str]:
        self._completed_run(run_id)
        filename, suffix = CSV_ARTIFACTS[artifact]
        if not self.repository.artifact_exists(run_id, filename):
            raise ArtifactNotFoundError(filename)
        content = self.repository.read_text_artifact(run_id, filename)
        return content, f"{run_id}_{suffix}.csv"
