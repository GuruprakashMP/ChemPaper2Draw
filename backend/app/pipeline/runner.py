"""Pipeline orchestration: everything that happens to an uploaded paper.

    PDF -> render pages -> detect structures -> crop + enhance
        -> recognize (OCSR) -> validate (RDKit) -> dedupe -> done

The ``report(progress, message)`` callback keeps the Job row updated and is
also the cancellation point (it raises JobCancelled when requested).
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Page, Paper, Structure
from app.pipeline.dedupe import flag_duplicates
from app.pipeline.detect import get_detector
from app.pipeline.enhance import crop_with_padding, enhance_crop
from app.pipeline.metadata import extract_metadata
from app.pipeline.pdf import page_count, render_pages
from app.pipeline.recognize import get_engine
from app.pipeline.validate import build_record
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

ProgressFn = Callable[[float, str], None]


def process_paper(session: Session, paper: Paper, report: ProgressFn) -> None:
    settings = get_settings()
    storage = get_storage()
    pdf_path = storage.abspath(storage.pdf_key(paper.id))

    report(0.01, "Reading PDF")
    meta = extract_metadata(pdf_path)
    paper.title = paper.title or meta.title
    paper.authors = meta.authors
    paper.doi = meta.doi
    paper.year = meta.year
    total_pages = page_count(pdf_path)
    paper.page_count = total_pages
    session.commit()

    detector = get_detector()
    structure_index = 0

    # Phase 1 (~60% of progress): render pages, detect and crop structures.
    for page_number, png_bytes, width, height in render_pages(pdf_path, dpi=settings.render_dpi):
        report(
            0.02 + 0.58 * (page_number - 1) / max(1, total_pages),
            f"Scanning page {page_number}/{total_pages}",
        )
        page_key = storage.page_key(paper.id, page_number)
        storage.save_bytes(page_key, png_bytes)
        session.add(
            Page(
                paper_id=paper.id,
                number=page_number,
                image_path=page_key,
                width=width,
                height=height,
            )
        )

        image = cv2.imdecode(np.frombuffer(png_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            logger.warning("Could not decode rendered page %s", page_number)
            continue

        for detection in detector.detect(image):
            crop = crop_with_padding(image, detection.x0, detection.y0, detection.x1, detection.y1)
            if crop.size == 0:
                continue
            enhanced = enhance_crop(crop)
            structure_index += 1
            crop_key = storage.structure_key(paper.id, structure_index)
            ok, encoded = cv2.imencode(".png", enhanced)
            if not ok:
                continue
            storage.save_bytes(crop_key, encoded.tobytes())
            session.add(
                Structure(
                    paper_id=paper.id,
                    index=structure_index,
                    page_number=page_number,
                    bbox=detection.as_dict(),
                    image_path=crop_key,
                    label=f"p{page_number}-{structure_index}",
                )
            )
        session.commit()

    # Phase 2 (~35%): recognition + validation.
    structures = (
        session.query(Structure)
        .filter(Structure.paper_id == paper.id)
        .order_by(Structure.index)
        .all()
    )
    engine = None
    if structures:
        report(0.62, "Loading recognition engine")
        engine = get_engine()

    for position, structure in enumerate(structures):
        report(
            0.65 + 0.30 * position / max(1, len(structures)),
            f"Recognizing structure {position + 1}/{len(structures)}",
        )
        if engine is None:
            structure.recognition_status = "unrecognized"
            continue
        try:
            result = engine.recognize(storage.abspath(structure.image_path))
        except Exception:
            logger.exception("Recognition failed for structure %s", structure.id)
            structure.recognition_status = "invalid"
            structure.validation_issues = ["recognition engine error"]
            continue

        structure.engine = engine.name
        structure.confidence = result.confidence
        record = build_record(smiles=result.smiles, molblock=result.molblock)
        if record is None:
            structure.recognition_status = "invalid"
            structure.smiles = result.smiles
            structure.validation_issues = ["output could not be validated"]
            continue

        structure.recognition_status = "recognized"
        structure.smiles = record.smiles
        structure.molblock = record.molblock
        structure.inchi = record.inchi
        structure.inchikey = record.inchikey
        structure.formula = record.formula
        structure.mol_weight = record.mol_weight
        structure.num_atoms = record.num_atoms
        structure.num_bonds = record.num_bonds
        structure.validation_issues = record.issues or None
    session.commit()

    report(0.97, "Detecting duplicates")
    flag_duplicates(session, paper.id)
    report(0.99, "Finalizing")
