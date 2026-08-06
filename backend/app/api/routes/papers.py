"""Paper upload and management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.api.schemas import JobOut, PaperDetail, PaperOut, UploadResult
from app.core.config import get_settings
from app.db.models import Job, Paper, Structure
from app.db.session import get_db
from app.services.jobs import job_manager
from app.services.storage import get_storage

router = APIRouter(prefix="/papers", tags=["papers"])


def _counts(db: Session, paper_ids: list[str]) -> dict[str, tuple[int, int]]:
    if not paper_ids:
        return {}
    rows = db.execute(
        select(
            Structure.paper_id,
            func.count(Structure.id),
            func.sum(case((Structure.recognition_status == "recognized", 1), else_=0)),
        )
        .where(Structure.paper_id.in_(paper_ids))
        .group_by(Structure.paper_id)
    ).all()
    return {pid: (int(total), int(recognized or 0)) for pid, total, recognized in rows}


def _to_out(paper: Paper, counts: dict[str, tuple[int, int]]) -> PaperOut:
    out = PaperOut.model_validate(paper)
    total, recognized = counts.get(paper.id, (0, 0))
    out.structure_count = total
    out.recognized_count = recognized
    return out


@router.post("", response_model=UploadResult, status_code=201)
async def upload_papers(files: list[UploadFile], db: Session = Depends(get_db)) -> UploadResult:
    settings = get_settings()
    storage = get_storage()
    max_bytes = settings.max_upload_mb * 1024 * 1024

    papers: list[PaperOut] = []
    job_ids: list[str] = []
    for file in files:
        filename = file.filename or "paper.pdf"
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(415, f"{filename}: only PDF files are supported")
        payload = await file.read()
        if len(payload) > max_bytes:
            raise HTTPException(413, f"{filename}: exceeds {settings.max_upload_mb} MB limit")
        if not payload.startswith(b"%PDF"):
            raise HTTPException(415, f"{filename}: not a valid PDF")

        paper = Paper(filename=filename, file_size=len(payload))
        db.add(paper)
        db.commit()
        storage.save_bytes(storage.pdf_key(paper.id), payload)
        job_ids.append(job_manager.submit(paper.id))
        db.refresh(paper)
        papers.append(_to_out(paper, {}))

    return UploadResult(papers=papers, job_ids=job_ids)


@router.get("", response_model=list[PaperOut])
def list_papers(db: Session = Depends(get_db)) -> list[PaperOut]:
    papers = db.scalars(select(Paper).order_by(Paper.created_at.desc())).all()
    counts = _counts(db, [p.id for p in papers])
    return [_to_out(p, counts) for p in papers]


@router.get("/{paper_id}", response_model=PaperDetail)
def get_paper(paper_id: str, db: Session = Depends(get_db)) -> PaperDetail:
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise HTTPException(404, "Paper not found")
    counts = _counts(db, [paper.id])
    detail = PaperDetail.model_validate(paper)
    total, recognized = counts.get(paper.id, (0, 0))
    detail.structure_count = total
    detail.recognized_count = recognized
    return detail


@router.get("/{paper_id}/jobs", response_model=list[JobOut])
def paper_jobs(paper_id: str, db: Session = Depends(get_db)) -> list[JobOut]:
    if db.get(Paper, paper_id) is None:
        raise HTTPException(404, "Paper not found")
    jobs = db.scalars(
        select(Job).where(Job.paper_id == paper_id).order_by(Job.created_at.desc())
    ).all()
    return [JobOut.model_validate(j) for j in jobs]


@router.delete("/{paper_id}", status_code=204)
def delete_paper(paper_id: str, db: Session = Depends(get_db)) -> None:
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise HTTPException(404, "Paper not found")
    storage = get_storage()
    db.delete(paper)
    db.commit()
    storage.delete_prefix(storage.paper_dir(paper_id))
