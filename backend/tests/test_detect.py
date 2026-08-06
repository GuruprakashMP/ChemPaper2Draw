"""Heuristic detector tests on synthetic page images."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D

from app.pipeline.detect.opencv_detector import OpenCVDetector

PAGE_W, PAGE_H = 2480, 3508  # A4 at 300 DPI


def _blank_page() -> np.ndarray:
    return np.full((PAGE_H, PAGE_W, 3), 255, dtype=np.uint8)


def _paste_molecule(page: np.ndarray, smiles: str, x: int, y: int, size: int = 900) -> None:
    mol = Chem.MolFromSmiles(smiles)
    drawer = rdMolDraw2D.MolDraw2DCairo(size, size)
    drawer.DrawMolecule(rdMolDraw2D.PrepareMolForDrawing(mol))
    drawer.FinishDrawing()
    png = np.frombuffer(drawer.GetDrawingText(), dtype=np.uint8)
    image = cv2.imdecode(png, cv2.IMREAD_COLOR)
    page[y : y + size, x : x + size] = image


def _paste_paragraph(page: np.ndarray, x: int, y: int, lines: int = 8) -> None:
    text = "The reaction of the substrate with the reagent gave the product in 92% yield."
    for i in range(lines):
        cv2.putText(
            page,
            text,
            (x, y + i * 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            fontScale=1.2,
            color=(0, 0, 0),
            thickness=2,
            lineType=cv2.LINE_AA,
        )


def test_detects_molecule_region() -> None:
    page = _blank_page()
    _paste_molecule(page, "CC(=O)Oc1ccccc1C(=O)O", x=700, y=1200)
    detections = OpenCVDetector().detect(page)
    assert detections, "molecule drawing should be detected"
    hit = any(d.x0 < 700 + 450 < d.x1 and d.y0 < 1200 + 450 < d.y1 for d in detections)
    assert hit, "a detection should cover the molecule center"


def test_ignores_pure_text_page() -> None:
    page = _blank_page()
    _paste_paragraph(page, 200, 400, lines=12)
    _paste_paragraph(page, 200, 1400, lines=12)
    detections = OpenCVDetector().detect(page)
    assert detections == []


@pytest.mark.parametrize("smiles", ["C1CCCCC1", "c1ccc2ccccc2c1", "CC(C)Cc1ccc(cc1)C(C)C(=O)O"])
def test_detects_various_structures(smiles: str) -> None:
    page = _blank_page()
    _paste_molecule(page, smiles, x=800, y=1000)
    assert OpenCVDetector().detect(page)
