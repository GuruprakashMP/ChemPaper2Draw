"""In-process background job queue.

Each uploaded paper becomes one Job processed on a thread pool. This keeps the
development setup dependency-free; the JobManager interface (submit / cancel /
status via the jobs table) is deliberately narrow so a Celery/Redis executor
can be dropped in behind it for horizontally scaled deployments.
"""

from __future__ import annotations

import logging
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from app.core.config import get_settings
from app.db.models import Job, JobStatus, Paper, PaperStatus
from app.db.session import get_sessionmaker

logger = logging.getLogger(__name__)


class JobCancelled(Exception):
    pass


class JobManager:
    def __init__(self) -> None:
        self._executor: ThreadPoolExecutor | None = None

    @property
    def executor(self) -> ThreadPoolExecutor:
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=get_settings().max_workers, thread_name_prefix="cp2d-job"
            )
        return self._executor

    def submit(self, paper_id: str) -> str:
        """Create a Job row for the paper and schedule processing."""
        session = get_sessionmaker()()
        try:
            job = Job(paper_id=paper_id)
            session.add(job)
            session.commit()
            job_id = job.id
        finally:
            session.close()

        if get_settings().sync_jobs:
            self._run(job_id)
        else:
            self.executor.submit(self._run, job_id)
        return job_id

    def request_cancel(self, job_id: str) -> bool:
        session = get_sessionmaker()()
        try:
            job = session.get(Job, job_id)
            if job is None or job.status in (
                JobStatus.COMPLETED.value,
                JobStatus.FAILED.value,
                JobStatus.CANCELLED.value,
            ):
                return False
            job.cancel_requested = True
            session.commit()
            return True
        finally:
            session.close()

    # -- worker ------------------------------------------------------------
    def _run(self, job_id: str) -> None:
        from app.pipeline.runner import process_paper  # deferred: heavy imports

        session = get_sessionmaker()()
        try:
            job = session.get(Job, job_id)
            if job is None:
                return
            paper = session.get(Paper, job.paper_id)
            if paper is None:
                return

            job.status = JobStatus.RUNNING.value
            job.started_at = datetime.now(timezone.utc)
            paper.status = PaperStatus.PROCESSING.value
            session.commit()

            def report(progress: float, message: str) -> None:
                session.refresh(job)
                if job.cancel_requested:
                    raise JobCancelled
                job.progress = min(max(progress, 0.0), 1.0)
                job.message = message
                session.commit()

            try:
                process_paper(session, paper, report)
            except JobCancelled:
                job.status = JobStatus.CANCELLED.value
                paper.status = PaperStatus.CANCELLED.value
                job.message = "Cancelled by user"
            except Exception as exc:  # pragma: no cover - defensive
                logger.exception("Job %s failed", job_id)
                job.status = JobStatus.FAILED.value
                job.error = f"{exc}\n{traceback.format_exc(limit=5)}"
                paper.status = PaperStatus.FAILED.value
                paper.error = str(exc)
            else:
                job.status = JobStatus.COMPLETED.value
                job.progress = 1.0
                job.message = "Done"
                paper.status = PaperStatus.COMPLETED.value
            job.finished_at = datetime.now(timezone.utc)
            session.commit()
        finally:
            session.close()


job_manager = JobManager()
