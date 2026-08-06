"""Heuristic chemical-structure detector.

This is the dependency-free fallback used when DECIMER-Segmentation is not
installed. It finds connected ink regions on the page and keeps the ones whose
geometry looks like line-art chemistry (sparse ink, multiple long straight
segments at non-text angles) rather than text, tables, or photographs.

It is deliberately conservative: precision over recall. For high-quality
detection install the ``decimer`` extra (see backend/pyproject.toml).
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from app.core.config import get_settings
from app.pipeline.detect.base import Detection

# Geometry thresholds (page rendered at ~300 DPI).
MIN_SIDE_PX = 90  # ignore blobs smaller than ~7.5 mm
MAX_AREA_FRAC = 0.55  # ignore blobs covering most of the page (full-page photos)
MIN_AREA_FRAC = 0.0004
MAX_ASPECT = 4.0  # text lines / captions are wide and short
MIN_INK, MAX_INK = 0.002, 0.30  # structures are sparse line art
MIN_LINE_LEN_PX = 32  # bond-like segment length
SLANT_TOLERANCE_DEG = 8.0  # lines within this of 0/90 deg count as "axis-aligned"
MIN_SLANTED_LINES = 5  # bonds at ring angles; text strokes are axis-aligned


class OpenCVDetector:
    name = "opencv"

    def detect(self, image: np.ndarray) -> list[Detection]:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        # Merge nearby ink so one drawing becomes one blob.
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 25))
        merged = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(merged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        page_h, page_w = binary.shape
        page_area = float(page_h * page_w)

        candidates: list[Detection] = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w < MIN_SIDE_PX or h < MIN_SIDE_PX:
                continue
            area_frac = (w * h) / page_area
            if not (MIN_AREA_FRAC <= area_frac <= MAX_AREA_FRAC):
                continue
            aspect = max(w / h, h / w)
            if aspect > MAX_ASPECT:
                continue
            crop = binary[y : y + h, x : x + w]
            score = self._structure_score(crop)
            if score >= get_settings().min_detection_confidence:
                candidates.append(Detection(x, y, x + w, y + h, confidence=score))

        return _merge_overlapping(candidates)

    @staticmethod
    def _structure_score(binary_crop: np.ndarray) -> float:
        """Score 0..1 for how much a binary ink blob looks like a structure drawing."""
        h, w = binary_crop.shape
        ink = cv2.countNonZero(binary_crop) / float(h * w)
        if not (MIN_INK <= ink <= MAX_INK):
            return 0.0

        lines = cv2.HoughLinesP(
            binary_crop,
            rho=1,
            theta=math.pi / 180,
            threshold=40,
            minLineLength=MIN_LINE_LEN_PX,
            maxLineGap=4,
        )
        if lines is None:
            return 0.0

        slanted = 0
        for segment in np.asarray(lines).reshape(-1, 4):
            x1, y1, x2, y2 = (int(v) for v in segment)
            angle = abs(math.degrees(math.atan2(y2 - y1, x2 - x1))) % 180.0
            distance_from_axis = min(angle, abs(angle - 90.0), abs(angle - 180.0))
            if distance_from_axis > SLANT_TOLERANCE_DEG:
                slanted += 1

        if slanted < MIN_SLANTED_LINES:
            return 0.0
        # More slanted bond-like segments -> higher confidence, saturating at 12.
        return min(1.0, 0.5 + slanted / 24.0)


def _merge_overlapping(detections: list[Detection]) -> list[Detection]:
    """Union boxes that overlap until stable."""
    boxes = list(detections)
    changed = True
    while changed:
        changed = False
        result: list[Detection] = []
        while boxes:
            current = boxes.pop()
            merged_any = False
            for i, other in enumerate(result):
                if _overlaps(current, other):
                    result[i] = Detection(
                        min(current.x0, other.x0),
                        min(current.y0, other.y0),
                        max(current.x1, other.x1),
                        max(current.y1, other.y1),
                        confidence=max(current.confidence, other.confidence),
                    )
                    merged_any = True
                    changed = True
                    break
            if not merged_any:
                result.append(current)
        boxes = result
        if not changed:
            return sorted(boxes, key=lambda d: (d.y0, d.x0))
    return sorted(boxes, key=lambda d: (d.y0, d.x0))


def _overlaps(a: Detection, b: Detection) -> bool:
    return not (a.x1 <= b.x0 or b.x1 <= a.x0 or a.y1 <= b.y0 or b.y1 <= a.y0)
