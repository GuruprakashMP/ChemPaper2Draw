"""Local filesystem storage.

Paths stored in the database are always *relative* to ``data_dir`` so the data
directory can be relocated (or replaced with an S3-backed implementation that
maps the same keys to object names).
"""

from __future__ import annotations

import shutil
from pathlib import Path

from app.core.config import get_settings


class Storage:
    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or get_settings().data_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    # -- key helpers -------------------------------------------------------
    def paper_dir(self, paper_id: str) -> str:
        return f"papers/{paper_id}"

    def pdf_key(self, paper_id: str) -> str:
        return f"papers/{paper_id}/original.pdf"

    def page_key(self, paper_id: str, page_number: int) -> str:
        return f"papers/{paper_id}/pages/page-{page_number:04d}.png"

    def structure_key(self, paper_id: str, index: int) -> str:
        return f"papers/{paper_id}/structures/structure-{index:04d}.png"

    # -- operations --------------------------------------------------------
    def abspath(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError(f"Key escapes storage root: {key}")
        return path

    def save_bytes(self, key: str, payload: bytes) -> Path:
        path = self.abspath(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        return path

    def read_bytes(self, key: str) -> bytes:
        return self.abspath(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self.abspath(key).exists()

    def delete_prefix(self, prefix: str) -> None:
        path = self.abspath(prefix)
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)


def get_storage() -> Storage:
    return Storage()
