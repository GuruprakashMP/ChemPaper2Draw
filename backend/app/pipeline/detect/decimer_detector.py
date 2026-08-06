"""DECIMER-Segmentation detector (optional dependency).

Uses the Mask R-CNN model from https://github.com/Kohulan/DECIMER-Image-Segmentation
trained specifically to find chemical structure depictions in scanned
literature. Install with the ``decimer`` extra (Linux / WSL2 / Docker; recent
TensorFlow has no native Windows builds).
"""

from __future__ import annotations

import logging

import numpy as np

from app.pipeline.detect.base import Detection

logger = logging.getLogger(__name__)


class DecimerSegmentationDetector:
    name = "decimer-segmentation"

    def detect(self, image: np.ndarray) -> list[Detection]:
        # BGR (OpenCV) -> RGB expected by the model.
        rgb = image[:, :, ::-1] if image.ndim == 3 else np.stack([image] * 3, axis=-1)

        masks = self._predict_masks(rgb)
        detections: list[Detection] = []
        for i in range(masks.shape[2]):
            ys, xs = np.nonzero(masks[:, :, i])
            if xs.size == 0:
                continue
            detections.append(
                Detection(
                    int(xs.min()),
                    int(ys.min()),
                    int(xs.max()) + 1,
                    int(ys.max()) + 1,
                    confidence=0.95,
                )
            )
        return sorted(detections, key=lambda d: (d.y0, d.x0))

    @staticmethod
    def _predict_masks(rgb: np.ndarray) -> np.ndarray:
        """Return an (H, W, N) boolean mask stack of detected structures."""
        from decimer_segmentation import get_expanded_masks

        masks = get_expanded_masks(rgb)
        if masks.ndim == 2:  # single mask
            masks = masks[:, :, np.newaxis]
        return masks
