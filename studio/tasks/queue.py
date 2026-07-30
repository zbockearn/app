"""Background job queue for generation, mastering, and recovery-safe work."""
from __future__ import annotations

import queue
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Callable, Any


class JobState(str, Enum):
    """Lifecycle states for background jobs."""

    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class JobRecord:
    """Persistent-compatible job history record."""

    id: str
    name: str
    state: JobState
    created_at: float
    started_at: float | None = None
    completed_at: float | None = None
    error: str = ""
    result: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-compatible job data."""
        data = asdict(self)
        data["state"] = self.state.value
        return data


class BackgroundJobQueue:
    """Threaded queue with cancel, pause, resume, and history support."""

    def __init__(self) -> None:
        """Start an idle queue."""
        self._queue: queue.Queue[tuple[str, Callable[[], str]]] = queue.Queue()
        self._jobs: dict[str, JobRecord] = {}
        self._paused = threading.Event()
        self._paused.set()
        self._cancelled: set[str] = set()
        self._lock = threading.RLock()
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def submit(self, name: str, task: Callable[[], str], metadata: dict[str, Any] | None = None) -> JobRecord:
        """Submit a background task and return its record."""
        job_id = uuid.uuid4().hex
        record = JobRecord(job_id, name, JobState.QUEUED, time.time(), metadata=metadata or {})
        with self._lock:
            self._jobs[job_id] = record
        self._queue.put((job_id, task))
        return record

    def cancel(self, job_id: str) -> None:
        """Request cancellation for a queued or running job."""
        with self._lock:
            self._cancelled.add(job_id)
            if job_id in self._jobs and self._jobs[job_id].state == JobState.QUEUED:
                self._jobs[job_id].state = JobState.CANCELLED

    def pause(self) -> None:
        """Pause future job execution."""
        self._paused.clear()

    def resume(self) -> None:
        """Resume job execution."""
        self._paused.set()

    def history(self) -> list[dict[str, Any]]:
        """Return job history sorted newest first."""
        with self._lock:
            return [job.to_dict() for job in sorted(self._jobs.values(), key=lambda item: item.created_at, reverse=True)]

    def counts(self) -> tuple[int, int, int]:
        """Return queue, completed, and failed job counts."""
        with self._lock:
            queued = len([job for job in self._jobs.values() if job.state in {JobState.QUEUED, JobState.RUNNING}])
            completed = len([job for job in self._jobs.values() if job.state == JobState.COMPLETED])
            failed = len([job for job in self._jobs.values() if job.state == JobState.FAILED])
            return queued, completed, failed

    def _run(self) -> None:
        """Worker loop that executes queued jobs."""
        while True:
            job_id, task = self._queue.get()
            with self._lock:
                record = self._jobs[job_id]
            if job_id in self._cancelled or record.state == JobState.CANCELLED:
                with self._lock:
                    record.state = JobState.CANCELLED
                self._queue.task_done()
                continue
            self._paused.wait()
            with self._lock:
                record.state = JobState.RUNNING
                record.started_at = time.time()
            try:
                result = task()
                with self._lock:
                    record.result = result
                    record.state = JobState.COMPLETED if job_id not in self._cancelled else JobState.CANCELLED
            except Exception as exc:
                with self._lock:
                    record.error = str(exc)
                    record.state = JobState.FAILED
            finally:
                with self._lock:
                    record.completed_at = time.time()
                self._queue.task_done()
