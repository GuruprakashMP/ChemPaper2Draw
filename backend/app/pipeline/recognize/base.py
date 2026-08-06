from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class RecognitionResult:
    smiles: str | None = None
    molblock: str | None = None  # engines that predict coordinates fill this in
    confidence: float | None = None


class RecognitionEngine(Protocol):
    name: str

    def recognize(self, image_path: Path) -> RecognitionResult:
        """Convert a cropped structure image into a molecular representation."""
        ...
