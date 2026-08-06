"""Optical chemical structure recognition (OCSR) engines.

``get_engine()`` returns the best available engine or ``None`` when no ML
engine is installed — the pipeline still runs (detection, cropping, preview)
and structures are stored as ``unrecognized`` so users can see what was found
and re-process after installing an engine.

Engines are optional extras because they pull in multi-GB ML stacks:

* ``molscribe`` (PyTorch) — returns a molfile with coordinates; preferred.
* ``decimer``   (TensorFlow) — returns SMILES.
"""

from __future__ import annotations

import importlib.util
import logging

from app.core.config import get_settings
from app.pipeline.recognize.base import RecognitionEngine, RecognitionResult

logger = logging.getLogger(__name__)

__all__ = ["RecognitionEngine", "RecognitionResult", "get_engine", "engine_availability"]

_engine: RecognitionEngine | None = None
_engine_resolved = False


def engine_availability() -> dict[str, bool]:
    return {
        "molscribe": importlib.util.find_spec("molscribe") is not None,
        "decimer": importlib.util.find_spec("DECIMER") is not None,
    }


def get_engine() -> RecognitionEngine | None:
    """Resolve (once) and return the configured recognition engine."""
    global _engine, _engine_resolved
    if _engine_resolved:
        return _engine

    choice = get_settings().recognition_engine
    availability = engine_availability()
    order: list[str]
    if choice == "auto":
        order = ["molscribe", "decimer"]
    elif choice == "none":
        order = []
    else:
        order = [choice]

    for name in order:
        if not availability.get(name, False):
            if choice != "auto":
                logger.warning("Recognition engine %r requested but not installed", name)
            continue
        try:
            if name == "molscribe":
                from app.pipeline.recognize.molscribe_engine import MolScribeEngine

                _engine = MolScribeEngine()
            elif name == "decimer":
                from app.pipeline.recognize.decimer_engine import DecimerEngine

                _engine = DecimerEngine()
            logger.info("Using recognition engine: %s", name)
            break
        except Exception:  # pragma: no cover - engine init is environment-dependent
            logger.exception("Failed to initialise recognition engine %r", name)
            _engine = None

    if _engine is None and choice != "none":
        logger.warning(
            "No OCSR engine available - structures will be detected but not recognized. "
            "Install the 'molscribe' or 'decimer' extra to enable recognition."
        )
    _engine_resolved = True
    return _engine
