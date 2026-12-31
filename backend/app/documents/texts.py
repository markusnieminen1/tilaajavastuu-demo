"""The page texts of the latest runs, kept only in memory: they are never saved."""

from threading import Lock
from uuid import UUID

MAX_RUNS = 50


class DocumentTexts:
    def __init__(self):
        self._runs: dict[UUID, dict[str, list[str]]] = {}
        self._lock = Lock()

    def add(self, run_id: UUID, texts: dict[str, list[str]]) -> None:
        with self._lock:
            self._runs[run_id] = texts
            if len(self._runs) > MAX_RUNS:
                oldest = next(iter(self._runs))
                del self._runs[oldest]

    def get(self, run_id: UUID) -> dict[str, list[str]] | None:
        with self._lock:
            return self._runs.get(run_id)
