"""Best-effort bibliographic metadata extraction from a PDF."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import fitz

from app.pipeline.pdf import page_texts

# Standard Crossref DOI pattern.
_DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(19[5-9]\d|20[0-4]\d)\b")


@dataclass
class PaperMetadata:
    title: str | None = None
    authors: str | None = None
    doi: str | None = None
    year: int | None = None


def extract_metadata(pdf_path: Path) -> PaperMetadata:
    meta = PaperMetadata()
    with fitz.open(pdf_path) as doc:
        info = doc.metadata or {}
        title = (info.get("title") or "").strip()
        authors = (info.get("author") or "").strip()
        if title and not title.lower().endswith((".pdf", ".dvi", ".doc")):
            meta.title = title
        if authors:
            meta.authors = authors
        creation = info.get("creationDate") or ""
        year_match = _YEAR_RE.search(creation)
        if year_match:
            meta.year = int(year_match.group(1))

    # DOI and fallback year from the text of the first two pages.
    text = "\n".join(page_texts(pdf_path, max_pages=2))
    doi_match = _DOI_RE.search(text)
    if doi_match:
        meta.doi = doi_match.group(1).rstrip(".,;)")
    if meta.year is None:
        year_match = _YEAR_RE.search(text)
        if year_match:
            meta.year = int(year_match.group(1))
    return meta
