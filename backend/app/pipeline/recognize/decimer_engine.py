"""DECIMER recognition engine (optional dependency, TensorFlow).

https://github.com/Kohulan/DECIMER-Image_transformer — predicts SMILES from a
structure image. No native Windows TensorFlow builds; use WSL2 or Docker.
"""

from __future__ import annotations

import logging
from pathlib import Path

from app.pipeline.recognize.base import RecognitionResult

logger = logging.getLogger(__name__)


class DecimerEngine:
    name = "decimer"

    def recognize(self, image_path: Path) -> RecognitionResult:
        from DECIMER import predict_SMILES

        try:
            # Newer DECIMER releases can return per-token confidences.
            smiles, token_confidences = predict_SMILES(str(image_path), confidence=True)
            confidence = None
            if token_confidences:
                values = [c for _, c in token_confidences]
                confidence = float(sum(values) / len(values))
            return RecognitionResult(smiles=smiles, confidence=confidence)
        except TypeError:
            smiles = predict_SMILES(str(image_path))
            return RecognitionResult(smiles=smiles, confidence=None)
