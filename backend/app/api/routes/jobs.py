"""Job status and cancellation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.schemas import JobOut
from app.db.models import Job, JobStatus
from app.db.session import get_db
from app.services.jobs import job_manager

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_active_jobs(db: Session = Depends(get_db)) -> list[JobOut]:
    jobs = db.scalars(
        select(Job)
        .where(Job.status.in_([JobStatus.QUEUED.value, JobStatus.RUNNING.value]))
        .order_by(Job.created_at)
    ).all()
    return [JobOut.model_validate(j) for j in jobs]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)) -> JobOut:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return JobOut.model_validate(job)


@router.post("/{job_id}/cancel", response_model=JobOut)
def cancel_job(job_id: str, db: Session = Depends(get_db)) -> JobOut:
    if not job_manager.request_cancel(job_id):
        raise HTTPException(409, "Job is not running or does not exist")
    job = db.get(Job, job_id)
    assert job is not None
    db.refresh(job)
    return JobOut.model_validate(job)
