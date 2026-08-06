"""PDF page rendering and text access via PyMuPDF."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import fitz  # PyMuPDF


def page_count(pdf_path: Path) -> int:
    with fitz.open(pdf_path) as doc:
        return doc.page_count


def render_pages(pdf_path: Path, dpi: int = 300) -> Iterator[tuple[int, bytes, int, int]]:
    """Yield ``(page_number, png_bytes, width_px, height_px)`` for each page.

    Pages are rendered one at a time so arbitrarily large PDFs stream through
    without holding every page in memory.
    """
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)
    with fitz.open(pdf_path) as doc:
        for page in doc:
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            yield page.number + 1, pixmap.tobytes("png"), pixmap.width, pixmap.height


def page_texts(pdf_path: Path, max_pages: int | None = None) -> list[str]:
    texts: list[str] = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            if max_pages is not None and page.number >= max_pages:
                break
            texts.append(page.get_text("text"))
    return texts
