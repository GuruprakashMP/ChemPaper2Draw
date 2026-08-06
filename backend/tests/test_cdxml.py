"""CDXML writer tests, including a ChemDraw-format round-trip through RDKit."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest
from rdkit import Chem

from app.chem.cdxml import mol_to_cdxml, mols_to_cdxml


def _fragment(cdxml: str) -> ET.Element:
    root = ET.fromstring(cdxml.split("?>", 1)[1].split('CDXML.dtd">', 1)[-1].strip())
    fragment = root.find(".//fragment")
    assert fragment is not None
    return fragment


def test_simple_molecule_counts() -> None:
    mol = Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")  # aspirin
    cdxml = mol_to_cdxml(mol, name="aspirin")
    fragment = _fragment(cdxml)
    assert len(fragment.findall("n")) == mol.GetNumAtoms()
    assert len(fragment.findall("b")) == mol.GetNumBonds()
    # Kekulized: no aromatic 1.5 orders, but some double bonds present.
    orders = {b.get("Order") for b in fragment.findall("b")}
    assert "1.5" not in orders
    assert "2" in orders


def test_heteroatoms_and_charges() -> None:
    mol = Chem.MolFromSmiles("CC(=O)[O-]")  # acetate
    fragment = _fragment(mol_to_cdxml(mol))
    elements = {n.get("Element") for n in fragment.findall("n")}
    assert "8" in elements  # oxygen
    charges = {n.get("Charge") for n in fragment.findall("n")}
    assert "-1" in charges


def test_stereo_wedges_present() -> None:
    mol = Chem.MolFromSmiles("C[C@H](N)C(=O)O")  # L-alanine
    fragment = _fragment(mol_to_cdxml(mol))
    displays = {b.get("Display") for b in fragment.findall("b")}
    assert displays & {"WedgeBegin", "WedgedHashBegin"}


def test_multiple_molecules_one_document() -> None:
    mols = [Chem.MolFromSmiles(s) for s in ("c1ccccc1", "CCO", "C1CCCCC1")]
    cdxml = mols_to_cdxml(mols, ["benzene", "ethanol", "cyclohexane"])
    root = ET.fromstring(cdxml.split('CDXML.dtd">', 1)[-1].strip())
    assert len(root.findall(".//fragment")) == 3


def test_roundtrip_through_rdkit_cdxml_parser() -> None:
    if not hasattr(Chem, "MolsFromCDXML"):
        pytest.skip("RDKit build lacks CDXML parser")
    original = Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")
    cdxml = mol_to_cdxml(original)
    parsed = Chem.MolsFromCDXML(cdxml)
    assert len(parsed) == 1
    assert Chem.MolToSmiles(parsed[0]) == Chem.MolToSmiles(original)
