"""Repository de persistance : index SQLite et artéfacts JSON/NPZ/CSV par run."""

from __future__ import annotations

import csv
import io
import json
import os
import shutil
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from conveyor_rl.engine import write_transition_journal
from app.errors import ArtifactCorruptedError, ArtifactMissingError

SCHEMA_VERSION = 1
ACTIVE_STATUSES = ("en attente", "en cours")
TERMINAL_STATUSES = ("terminé", "échoué", "annulé")
ALL_STATUSES = ACTIVE_STATUSES + TERMINAL_STATUSES

_SAFE_ID_CHARS = set(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_default(value: Any) -> Any:
    if isinstance(value, np.floating):
        return float(value)
    if isinstance(value, np.integer):
        return int(value)
    raise TypeError(f"Valeur non sérialisable : {type(value).__name__}")


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class RunRepository:
    """Stockage durable : métadonnées SQLite et artéfacts par run."""

    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.db_path = self.data_dir / "lab.sqlite3"
        self.runs_dir = self.data_dir / "runs"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=30.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with self._lock, self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS meta ("
                "key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            row = connection.execute(
                "SELECT value FROM meta WHERE key = 'schema_version'"
            ).fetchone()
            if row is None:
                connection.execute(
                    "INSERT INTO meta(key, value) VALUES ('schema_version', ?)",
                    (str(SCHEMA_VERSION),),
                )
            else:
                existing = int(row["value"])
                if existing > SCHEMA_VERSION:
                    raise RuntimeError(
                        "La base du laboratoire a un schéma plus récent "
                        f"({existing} > {SCHEMA_VERSION})."
                    )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    config_mode TEXT NOT NULL,
                    subject_compliant INTEGER NOT NULL,
                    exploration_mode TEXT NOT NULL,
                    seed INTEGER NOT NULL,
                    engine_version TEXT NOT NULL,
                    episodes_done INTEGER NOT NULL DEFAULT 0,
                    episodes_total INTEGER NOT NULL,
                    error_message TEXT,
                    config_json TEXT NOT NULL,
                    training_json TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_created "
                "ON runs(created_at DESC)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(status)"
            )

    def _assert_safe_id(self, run_id: str) -> None:
        if not run_id or any(char not in _SAFE_ID_CHARS for char in run_id):
            raise ValueError("Identifiant de run invalide.")

    def run_dir(self, run_id: str) -> Path:
        self._assert_safe_id(run_id)
        return self.runs_dir / run_id

    def artifact_path(self, run_id: str, filename: str) -> Path:
        self._assert_safe_id(run_id)
        if "/" in filename or "\\" in filename or filename in ("", ".", ".."):
            raise ValueError("Nom d'artéfact invalide.")
        return self.run_dir(run_id) / filename

    def artifact_exists(self, run_id: str, filename: str) -> bool:
        return self.artifact_path(run_id, filename).is_file()

    def _decode_row(self, row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["subject_compliant"] = bool(item["subject_compliant"])
        item["config_snapshot"] = json.loads(item.pop("config_json"))
        item["training_snapshot"] = json.loads(item.pop("training_json"))
        return item

    def create_run(
        self,
        *,
        run_id: str,
        name: str,
        status: str,
        config_mode: str,
        subject_compliant: bool,
        exploration_mode: str,
        seed: int,
        engine_version: str,
        episodes_total: int,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
    ) -> dict[str, Any]:
        if status not in ALL_STATUSES:
            raise ValueError(f"Statut inconnu : {status}.")
        now = utc_now()
        with self._lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO runs(
                    id, name, created_at, updated_at, status, config_mode,
                    subject_compliant, exploration_mode, seed, engine_version,
                    episodes_done, episodes_total, error_message,
                    config_json, training_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, NULL, ?, ?)
                """,
                (
                    run_id,
                    name,
                    now,
                    now,
                    status,
                    config_mode,
                    int(subject_compliant),
                    exploration_mode,
                    int(seed),
                    engine_version,
                    int(episodes_total),
                    json.dumps(config_snapshot, ensure_ascii=False),
                    json.dumps(training_snapshot, ensure_ascii=False),
                ),
            )
        row = self.get_run(run_id)
        assert row is not None
        return row

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM runs WHERE id = ?", (run_id,)
            ).fetchone()
        return None if row is None else self._decode_row(row)

    def list_runs(
        self,
        *,
        status: str | None = None,
        config_mode: str | None = None,
        exploration_mode: str | None = None,
        seed: int | None = None,
        subject_compliant: bool | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        clauses: list[str] = []
        params: list[Any] = []
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if config_mode is not None:
            clauses.append("config_mode = ?")
            params.append(config_mode)
        if exploration_mode is not None:
            clauses.append("exploration_mode = ?")
            params.append(exploration_mode)
        if seed is not None:
            clauses.append("seed = ?")
            params.append(int(seed))
        if subject_compliant is not None:
            clauses.append("subject_compliant = ?")
            params.append(int(subject_compliant))
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock, self._connect() as connection:
            total = int(
                connection.execute(
                    f"SELECT COUNT(*) AS total FROM runs{where}", params
                ).fetchone()["total"]
            )
            rows = connection.execute(
                f"SELECT * FROM runs{where} "
                "ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
                [*params, int(limit), int(offset)],
            ).fetchall()
        return [self._decode_row(row) for row in rows], total

    def count_active_runs(self) -> int:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM runs "
                "WHERE status IN ('en attente', 'en cours')"
            ).fetchone()
        return int(row["total"])

    def mark_running(self, run_id: str) -> bool:
        now = utc_now()
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "UPDATE runs SET status = 'en cours', updated_at = ? "
                "WHERE id = ? AND status = 'en attente'",
                (now, run_id),
            )
        return cursor.rowcount == 1

    def update_progress(
        self, run_id: str, episodes_done: int, episodes_total: int
    ) -> None:
        now = utc_now()
        with self._lock, self._connect() as connection:
            connection.execute(
                "UPDATE runs SET episodes_done = ?, episodes_total = ?, "
                "updated_at = ? WHERE id = ? AND status = 'en cours'",
                (int(episodes_done), int(episodes_total), now, run_id),
            )

    def mark_completed(self, run_id: str) -> bool:
        now = utc_now()
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "UPDATE runs SET status = 'terminé', updated_at = ?, "
                "episodes_done = episodes_total, error_message = NULL "
                "WHERE id = ? AND status = 'en cours'",
                (now, run_id),
            )
        return cursor.rowcount == 1

    def mark_cancelled(self, run_id: str) -> bool:
        now = utc_now()
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "UPDATE runs SET status = 'annulé', updated_at = ?, "
                "error_message = NULL "
                "WHERE id = ? AND status IN ('en attente', 'en cours')",
                (now, run_id),
            )
        return cursor.rowcount == 1

    def mark_failed(self, run_id: str, message: str) -> bool:
        now = utc_now()
        with self._lock, self._connect() as connection:
            cursor = connection.execute(
                "UPDATE runs SET status = 'échoué', updated_at = ?, "
                "error_message = ? "
                "WHERE id = ? AND status IN ('en attente', 'en cours')",
                (now, message, run_id),
            )
        return cursor.rowcount == 1

    def recover_interrupted_runs(self, message: str) -> int:
        now = utc_now()
        with self._lock, self._connect() as connection:
            rows = connection.execute(
                "SELECT id FROM runs WHERE status IN ('en attente', 'en cours')"
            ).fetchall()
            interrupted = [str(row["id"]) for row in rows]
            if interrupted:
                connection.execute(
                    "UPDATE runs SET status = 'échoué', updated_at = ?, "
                    "error_message = ? "
                    "WHERE status IN ('en attente', 'en cours')",
                    (now, message),
                )
        for run_id in interrupted:
            self.discard_artifacts(run_id)
        return len(interrupted)

    def delete_run(self, run_id: str) -> bool:
        with self._lock, self._connect() as connection:
            row = connection.execute(
                "SELECT status FROM runs WHERE id = ?", (run_id,)
            ).fetchone()
            if row is None:
                return False
            if row["status"] in ACTIVE_STATUSES:
                raise ValueError("Un run actif ne peut pas être supprimé.")
            connection.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        self.discard_artifacts(run_id)
        return True

    def discard_artifacts(self, run_id: str) -> None:
        shutil.rmtree(self.run_dir(run_id), ignore_errors=True)

    # --- Artéfacts -------------------------------------------------------

    def write_text_artifact(self, run_id: str, filename: str, content: str) -> None:
        _atomic_write_text(self.artifact_path(run_id, filename), content)

    def write_json_artifact(
        self, run_id: str, filename: str, payload: Any
    ) -> None:
        content = (
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
                default=_json_default,
            )
            + "\n"
        )
        self.write_text_artifact(run_id, filename, content)

    def read_text_artifact(self, run_id: str, filename: str) -> str:
        path = self.artifact_path(run_id, filename)
        if not path.is_file():
            raise ArtifactMissingError(filename, run_id)
        try:
            return path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ArtifactCorruptedError(filename, str(exc)) from exc

    def read_json_artifact(self, run_id: str, filename: str) -> Any:
        content = self.read_text_artifact(run_id, filename)
        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise ArtifactCorruptedError(filename, str(exc)) from exc

    def write_csv_artifact(
        self,
        run_id: str,
        filename: str,
        columns: tuple[str, ...],
        rows: list[dict[str, Any]],
    ) -> None:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow(
                ["" if row[column] is None else row[column] for column in columns]
            )
        self.write_text_artifact(run_id, filename, buffer.getvalue())

    def write_q_table(self, run_id: str, q_table: np.ndarray) -> None:
        path = self.artifact_path(run_id, "q_table.npy")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp.npy")
        try:
            np.save(temporary, q_table)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def load_q_table(self, run_id: str) -> np.ndarray:
        path = self.artifact_path(run_id, "q_table.npy")
        if not path.is_file():
            raise ArtifactMissingError("q_table.npy", run_id)
        try:
            q_table = np.load(path, allow_pickle=False)
        except Exception as exc:  # noqa: BLE001 - fichier illisible ou corrompu
            raise ArtifactCorruptedError("q_table.npy", str(exc)) from exc
        if not isinstance(q_table, np.ndarray):
            raise ArtifactCorruptedError(
                "q_table.npy", "le fichier ne contient pas un tableau NumPy."
            )
        return q_table

    def write_journal_artifact(self, run_id: str, transitions: Any) -> None:
        path = self.artifact_path(run_id, "transitions.csv")
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        try:
            write_transition_journal(temporary, transitions)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
