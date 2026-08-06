"""Health/introspection endpoint."""

from __future__ import annotations

import rdkit
from fastapi import APIRouter

import app as app_package
from app.api.schemas import HealthOut
from app.pipeline.detect import detector_availability
from app.pipeline.recognize import engine_availability

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    detectors = detector_availability()
    return HealthOut(
        status="ok",
        version=app_package.__version__,
        rdkit_version=rdkit.__version__,
        detector="decimer-segmentation" if detectors["decimer"] else "opencv",
        recognition_engines=engine_availability(),
    )
