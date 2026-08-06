"""Structure listing, search, and editing endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.schemas import StructureOut, StructureUpdate
from app.db.models import Paper, Structure
from app.db.session import get_db
from app.pipeline.validate import build_record

router = APIRouter(tags=["structures"])


@router.get("/papers/{paper_id}/structures", response_model=list[StructureOut])
def list_structures(
    paper_id: str,
    q: str | None = Query(None, description="Match SMILES, formula, label, or InChIKey"),
    page_number: int | None = Query(None, ge=1),
    include_duplicates: bool = True,
    only_recognized: bool = False,
    db: Session = Depends(get_db),
) -> list[StructureOut]:
    if db.get(Paper, paper_id) is None:
        raise HTTPException(404, "Paper not found")

    stmt = select(Structure).where(Structure.paper_id == paper_id)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(
                Structure.smiles.like(pattern),
                Structure.formula.like(pattern),
                Structure.label.like(pattern),
                Structure.inchikey.like(pattern),
            )
        )
    if page_number is not None:
        stmt = stmt.where(Structure.page_number == page_number)
    if not include_duplicates:
        stmt = stmt.where(Structure.duplicate_of.is_(None))
    if only_recognized:
        stmt = stmt.where(Structure.recognition_status == "recognized")

    structures = db.scalars(stmt.order_by(Structure.index)).all()
    return [StructureOut.model_validate(s) for s in structures]


@router.get("/structures/{structure_id}", response_model=StructureOut)
def get_structure(structure_id: str, db: Session = Depends(get_db)) -> StructureOut:
    structure = db.get(Structure, structure_id)
    if structure is None:
        raise HTTPException(404, "Structure not found")
    return StructureOut.model_validate(structure)


@router.patch("/structures/{structure_id}", response_model=StructureOut)
def update_structure(
    structure_id: str, payload: StructureUpdate, db: Session = Depends(get_db)
) -> StructureOut:
    """Apply a browser edit: revalidate the molecule and refresh derived data."""
    structure = db.get(Structure, structure_id)
    if structure is None:
        raise HTTPException(404, "Structure not found")

    if payload.label is not None:
        structure.label = payload.label.strip() or None

    if payload.molblock is not None or payload.smiles is not None:
        record = build_record(smiles=payload.smiles, molblock=payload.molblock)
        if record is None:
            raise HTTPException(422, "The submitted molecule could not be parsed")
        structure.smiles = record.smiles
        structure.molblock = record.molblock
        structure.inchi = record.inchi
        structure.inchikey = record.inchikey
        structure.formula = record.formula
        structure.mol_weight = record.mol_weight
        structure.num_atoms = record.num_atoms
        structure.num_bonds = record.num_bonds
        structure.validation_issues = record.issues or None
        structure.recognition_status = "recognized"
        structure.edited = True

    db.commit()
    db.refresh(structure)
    return StructureOut.model_validate(structure)


@router.delete("/structures/{structure_id}", status_code=204)
def delete_structure(structure_id: str, db: Session = Depends(get_db)) -> None:
    structure = db.get(Structure, structure_id)
    if structure is None:
        raise HTTPException(404, "Structure not found")
    db.delete(structure)
    db.commit()
