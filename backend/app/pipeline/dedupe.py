"""Duplicate detection: same molecule extracted more than once from a paper."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Structure


def flag_duplicates(session: Session, paper_id: str) -> int:
    """Mark repeated molecules (same InChIKey) with duplicate_of; returns count."""
    structures = session.scalars(
        select(Structure)
        .where(Structure.paper_id == paper_id, Structure.inchikey.is_not(None))
        .order_by(Structure.index)
    ).all()

    first_seen: dict[str, str] = {}
    duplicates = 0
    for structure in structures:
        assert structure.inchikey is not None
        original_id = first_seen.get(structure.inchikey)
        if original_id is None:
            first_seen[structure.inchikey] = structure.id
            structure.duplicate_of = None
        else:
            structure.duplicate_of = original_id
            duplicates += 1
    session.commit()
    return duplicates
