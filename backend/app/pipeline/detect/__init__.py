"""Chemical-structure detection backends.

``get_detector()`` returns the best available implementation:

* ``decimer`` — DECIMER-Segmentation (Mask R-CNN trained on chemical
  literature). Optional dependency; by far the most accurate.
* ``opencv`` — dependency-free heuristic fallback based on connected
  components and bond-line geometry. Always available.
"""

from __future__ import annotations

import importlib.util
import logging

from app.core.config import get_settings
from app.pipeline.detect.base import Detection, Detector
from app.pipeline.detect.opencv_detector import OpenCVDetector

logger = logging.getLogger(__name__)

__all__ = ["Detection", "Detector", "get_detector", "detector_availability"]

_detector: Detector | None = None


def _decimer_available() -> bool:
    return importlib.util.find_spec("decimer_segmentation") is not None


def detector_availability() -> dict[str, bool]:
    return {"decimer": _decimer_available(), "opencv": True}


def get_detector() -> Detector:
    global _detector
    if _detector is not None:
        return _detector

    backend = get_settings().detection_backend
    if backend in ("auto", "decimer") and _decimer_available():
        from app.pipeline.detect.decimer_detector import DecimerSegmentationDetector

        _detector = DecimerSegmentationDetector()
        logger.info("Using DECIMER-Segmentation detector")
    else:
        if backend == "decimer":
            logger.warning("decimer_segmentation not installed; falling back to OpenCV detector")
        _detector = OpenCVDetector()
        logger.info("Using OpenCV heuristic detector")
    return _detector
