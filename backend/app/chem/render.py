"""2D depiction rendering (SVG / PNG) via RDKit."""

from __future__ import annotations

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D


def _prepared(mol: Chem.Mol) -> Chem.Mol:
    return rdMolDraw2D.PrepareMolForDrawing(mol)


def mol_to_svg(mol: Chem.Mol, width: int = 400, height: int = 320) -> str:
    drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
    drawer.drawOptions().padding = 0.08
    drawer.DrawMolecule(_prepared(mol))
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def mol_to_png(mol: Chem.Mol, width: int = 800, height: int = 640) -> bytes:
    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    drawer.drawOptions().padding = 0.08
    drawer.DrawMolecule(_prepared(mol))
    drawer.FinishDrawing()
    return drawer.GetDrawingText()
