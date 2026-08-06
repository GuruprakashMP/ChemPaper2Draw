"""MolScribe recognition engine (optional dependency, PyTorch).

https://github.com/thomas0809/MolScribe — predicts SMILES *and* a molfile with
2D coordinates, which preserves the drawing layout from the paper. The model
checkpoint (~1.5 GB) is downloaded once from Hugging Face on first use.
"""

from __future__ import annotations

import logging
from pathlib import Path

from app.pipeline.recognize.base import RecognitionResult

logger = logging.getLogger(__name__)

_CHECKPOINT_REPO = "yujieq/MolScribe"
_CHECKPOINT_FILE = "swin_base_char_aux_1m.pth"


class MolScribeEngine:
    name = "molscribe"

    def __init__(self) -> None:
        self._model = None

    def _load(self):
        if self._model is None:
            import torch
            from huggingface_hub import hf_hub_download
            from molscribe import MolScribe

            logger.info("Loading MolScribe checkpoint (first run downloads ~1.5 GB)...")
            ckpt = hf_hub_download(_CHECKPOINT_REPO, _CHECKPOINT_FILE)
            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self._model = MolScribe(ckpt, device=device)
            logger.info("MolScribe ready on %s", device)
        return self._model

    def recognize(self, image_path: Path) -> RecognitionResult:
        model = self._load()
        output = model.predict_image_file(
            str(image_path), return_atoms_bonds=False, return_confidence=True
        )
        return RecognitionResult(
            smiles=output.get("smiles"),
            molblock=output.get("molfile"),
            confidence=output.get("confidence"),
        )
