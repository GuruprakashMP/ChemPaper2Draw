"""Export endpoints: single structures, combined files, and batch ZIPs."""

from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chem.convert import (
    COMBINED_FORMATS,
    SINGLE_FORMATS,
    ExportError,
    ExportFile,
    export_combined,
    export_structure,
    export_zip,
)
from app.db.models import Paper, Structure
from app.db.session import get_db

router = APIRouter(tags=["export"])


def _respond(exported: ExportFile) -> Response:
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(exported.filename)}"},
    )


@router.get("/structures/{structure_id}/export")
def export_one(
    structure_id: str,
    fmt: str = Query(..., description=f"One of {sorted(SINGLE_FORMATS)}"),
    db: Session = Depends(get_db),
) -> Response:
    structure = db.get(Structure, structure_id)
    if structure is None:
        raise HTTPException(404, "Structure not found")
    try:
        return _respond(export_structure(structure, fmt))
    except ExportError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/papers/{paper_id}/export")
def export_paper(
    paper_id: str,
    fmt: str = Query(
        "zip",
        description=(
            f"'zip' for an archive of every format, one of {sorted(COMBINED_FORMATS)} "
            "for a single combined file"
        ),
    ),
    unique_only: bool = Query(True, description="Skip detected duplicates"),
    db: Session = Depends(get_db),
) -> Response:
    paper = db.get(Paper, paper_id)
    if paper is None:
        raise HTTPException(404, "Paper not found")

    stmt = (
        select(Structure)
        .where(Structure.paper_id == paper_id, Structure.recognition_status == "recognized")
        .order_by(Structure.index)
    )
    if unique_only:
        stmt = stmt.where(Structure.duplicate_of.is_(None))
    structures = list(db.scalars(stmt).all())

    basename = (paper.filename.rsplit(".", 1)[0] or "structures")[:80]
    try:
        if fmt == "zip":
            exported = export_zip(
                structures, ["cdxml", "mol", "sdf", "smi", "png", "svg"], basename
            )
        else:
            exported = export_combined(structures, fmt, basename)
    except ExportError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _respond(exported)
