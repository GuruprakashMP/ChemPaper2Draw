"""Test configuration.

Environment overrides are applied *before* any app module is imported so the
cached settings pick them up: temp data dir, synchronous jobs, OpenCV
detector, no ML recognition engine.
"""

from __future__ import annotations

import os
import tempfile

_TMP_DATA = tempfile.mkdtemp(prefix="cp2d-test-data-")
os.environ["CP2D_DATA_DIR"] = _TMP_DATA
os.environ["CP2D_SYNC_JOBS"] = "true"
os.environ["CP2D_RECOGNITION_ENGINE"] = "none"
os.environ["CP2D_DETECTION_BACKEND"] = "opencv"

import fitz  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from rdkit import Chem  # noqa: E402
from rdkit.Chem.Draw import rdMolDraw2D  # noqa: E402

ASPIRIN_SMILES = "CC(=O)Oc1ccccc1C(=O)O"


def _molecule_png(smiles: str, width: int = 600, height: int = 500) -> bytes:
    mol = Chem.MolFromSmiles(smiles)
    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    drawer.DrawMolecule(rdMolDraw2D.PrepareMolForDrawing(mol))
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


@pytest.fixture(scope="session")
def sample_pdf_bytes() -> bytes:
    """A one-page 'paper': title, a paragraph, an aspirin drawing, a caption."""
    doc = fitz.open()
    page = doc.new_page()  # A4-ish, 595 x 842 pt
    page.insert_text((72, 80), "Synthesis of acetylsalicylic acid derivatives", fontsize=14)
    paragraph = (
        "We report a straightforward preparation of acetylsalicylic acid and related "
        "esters. The title compound was obtained in excellent yield after "
        "recrystallization from ethanol and characterized by NMR spectroscopy. "
        "doi:10.1000/demo.12345 (2024)."
    )
    page.insert_textbox(fitz.Rect(72, 100, 523, 200), paragraph, fontsize=10)
    page.insert_image(fitz.Rect(160, 260, 440, 495), stream=_molecule_png(ASPIRIN_SMILES))
    page.insert_text((160, 520), "Figure 1. Compound 1.", fontsize=9)
    payload = doc.tobytes()
    doc.close()
    return payload


@pytest.fixture()
def client() -> TestClient:
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
