"""Gestionnaire de jobs : file bornée, statuts, progression et annulation.

Le gestionnaire ne contient ni règles du moteur ni accès HTTP. Il orchestre
le service d'exécution et le repository de persistance.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from conveyor_rl.engine import TrainingCancelled
from app.errors import ActiveRunLimitError
from app.execution import RunExecutionService
from app.repository import RunRepository

INTERRUPT_MESSAGE = "Run interrompu par le redémarrage du serveur."
DEFAULT_MAX_WORKERS = 2
DEFAULT_MAX_ACTIVE_RUNS = 12


class JobManager:
    """File d'exécution bornée : workers threads et événements d'annulation."""

    def __init__(
        self,
        repository: RunRepository,
        *,
        executor: RunExecutionService | None = None,
        max_workers: int = DEFAULT_MAX_WORKERS,
        max_active_runs: int = DEFAULT_MAX_ACTIVE_RUNS,
    ) -> None:
        self.repository = repository
        self.executor = (
            executor if executor is not None else RunExecutionService(repository)
        )
        self.max_active_runs = int(max_active_runs)
        self._lock = threading.RLock()
        self._cancel_events: dict[str, threading.Event] = {}
        self._futures: dict[str, Future[None]] = {}
        self._executor = ThreadPoolExecutor(
            max_workers=max(1, int(max_workers)),
            thread_name_prefix="lab-run",
        )
        self.repository.recover_interrupted_runs(INTERRUPT_MESSAGE)

    def ensure_capacity(self, planned_runs: int) -> None:
        if (
            self.repository.count_active_runs() + int(planned_runs)
            > self.max_active_runs
        ):
            raise ActiveRunLimitError(self.max_active_runs)

    def submit(
        self,
        run_id: str,
        *,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
        exploration_mode: str,
        seed: int,
    ) -> None:
        event = threading.Event()
        with self._lock:
            self._cancel_events[run_id] = event
        future = self._executor.submit(
            self._run_job,
            run_id,
            config_snapshot,
            training_snapshot,
            exploration_mode,
            int(seed),
            event,
        )
        with self._lock:
            self._futures[run_id] = future

    def request_cancel(self, run_id: str) -> bool:
        with self._lock:
            event = self._cancel_events.get(run_id)
        if event is None:
            return False
        event.set()
        return True

    def wait_for(self, run_id: str, timeout: float | None = None) -> bool:
        """Attendre la fin du worker (utilitaire de tests et d'arrêt propre)."""
        with self._lock:
            future = self._futures.get(run_id)
        if future is None:
            return True
        try:
            future.result(timeout=timeout)
        except Exception:
            return False
        return True

    def shutdown(self, wait: bool = True) -> None:
        self._executor.shutdown(wait=wait, cancel_futures=True)

    def _run_job(
        self,
        run_id: str,
        config_snapshot: dict[str, Any],
        training_snapshot: dict[str, Any],
        exploration_mode: str,
        seed: int,
        cancel_event: threading.Event,
    ) -> None:
        repository = self.repository
        try:
            if cancel_event.is_set():
                repository.mark_cancelled(run_id)
                return
            if not repository.mark_running(run_id):
                return
            total_episodes = int(training_snapshot["episodes"])
            progress_step = max(1, total_episodes // 100)

            def on_episode(done: int, total: int) -> None:
                if done == total or done % progress_step == 0:
                    repository.update_progress(run_id, done, total)

            def cancel_check() -> bool:
                return cancel_event.is_set()

            self.executor.execute(
                run_id,
                config_snapshot=config_snapshot,
                training_snapshot=training_snapshot,
                exploration_mode=exploration_mode,
                seed=seed,
                on_episode=on_episode,
                cancel_check=cancel_check,
            )
            if cancel_event.is_set():
                repository.discard_artifacts(run_id)
                repository.mark_cancelled(run_id)
                return
            repository.mark_completed(run_id)
        except TrainingCancelled:
            repository.discard_artifacts(run_id)
            repository.mark_cancelled(run_id)
        except Exception as exc:  # noqa: BLE001 - le run doit exposer son échec
            repository.discard_artifacts(run_id)
            repository.mark_failed(run_id, f"Échec de l'exécution : {exc}")
        finally:
            with self._lock:
                self._cancel_events.pop(run_id, None)
                self._futures.pop(run_id, None)
