"""Crop enhancement before recognition.

Conservative clean-up that helps OCSR models without destroying detail:
upscale small crops, denoise, boost local contrast, add a white margin.
"""

from __future__ import annotations

import cv2
import numpy as np

TARGET_MIN_SIDE = 400
MARGIN_PX = 24


def enhance_crop(image: np.ndarray) -> np.ndarray:
    """Return an enhanced BGR copy of a cropped structure image."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()

    # Upscale small crops so thin bond lines survive model preprocessing.
    h, w = gray.shape
    if min(h, w) < TARGET_MIN_SIDE:
        scale = min(4.0, TARGET_MIN_SIDE / max(1, min(h, w)))
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    gray = cv2.fastNlMeansDenoising(gray, None, h=8, templateWindowSize=7, searchWindowSize=21)

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)

    gray = cv2.copyMakeBorder(
        gray,
        MARGIN_PX,
        MARGIN_PX,
        MARGIN_PX,
        MARGIN_PX,
        cv2.BORDER_CONSTANT,
        value=255,
    )
    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def crop_with_padding(
    image: np.ndarray, x0: int, y0: int, x1: int, y1: int, pad: int = 12
) -> np.ndarray:
    h, w = image.shape[:2]
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(w, x1 + pad)
    y1 = min(h, y1 + pad)
    return image[y0:y1, x0:x1]
