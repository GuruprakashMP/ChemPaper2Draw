"""CDXML writer: RDKit molecules -> ChemDraw-compatible CDXML.

CDXML is ChemDraw's XML file format. The subset written here — fragments with
node coordinates, element numbers, charges, isotopes, bond orders, and wedge
display for stereochemistry — opens as fully editable structures in ChemDraw
(and is also parsed back by RDKit's ``MolsFromCDXML``, which the test suite
uses for round-trip verification).

Reference: CambridgeSoft CDXML DTD (http://www.cambridgesoft.com/xml/cdxml.dtd).
"""

from __future__ import annotations

import contextlib
import xml.etree.ElementTree as ET
from statistics import median

from rdkit import Chem
from rdkit.Chem import rdDepictor

# ChemDraw's default fixed bond length in CDXML coordinate units (points).
BOND_LENGTH = 30.0
PAGE_MARGIN = 40.0
FRAGMENT_GAP = 60.0

_XML_HEADER = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<!DOCTYPE CDXML SYSTEM "http://www.cambridgesoft.com/xml/cdxml.dtd">\n'
)

_WEDGE_DISPLAY = {
    Chem.BondDir.BEGINWEDGE: "WedgeBegin",
    Chem.BondDir.BEGINDASH: "WedgedHashBegin",
}

_RADICAL_NAMES = {1: "Doublet", 2: "Triplet"}


def mol_to_cdxml(mol: Chem.Mol, name: str | None = None) -> str:
    """Serialize a single molecule to a CDXML document string."""
    return mols_to_cdxml([mol], [name] if name else None)


def mols_to_cdxml(mols: list[Chem.Mol], names: list[str | None] | None = None) -> str:
    """Serialize molecules to one CDXML document, laid out in a grid."""
    root = ET.Element(
        "CDXML",
        {
            "CreationProgram": "ChemPaper2Draw",
            "BondLength": f"{BOND_LENGTH:g}",
            "LabelFont": "3",
            "CaptionFont": "3",
        },
    )
    fonttable = ET.SubElement(root, "fonttable")
    ET.SubElement(fonttable, "font", {"id": "3", "charset": "utf-8", "name": "Arial"})
    page = ET.SubElement(root, "page", {"HeaderPosition": "36"})

    id_counter = _IdCounter()
    offset_x = PAGE_MARGIN
    offset_y = PAGE_MARGIN
    row_height = 0.0
    max_row_width = 750.0  # roughly a US-letter page width in points

    for i, mol in enumerate(mols):
        prepared = _prepare(mol)
        coords, width, height = _layout_coordinates(prepared)
        if offset_x > PAGE_MARGIN and offset_x + width > max_row_width:
            offset_x = PAGE_MARGIN
            offset_y += row_height + FRAGMENT_GAP
            row_height = 0.0

        name = names[i] if names and i < len(names) else None
        _append_fragment(page, prepared, coords, offset_x, offset_y, id_counter)
        if name:
            _append_caption(page, name, offset_x, offset_y + height + 14.0, id_counter)

        offset_x += width + FRAGMENT_GAP
        row_height = max(row_height, height)

    body = ET.tostring(root, encoding="unicode")
    return _XML_HEADER + body + "\n"


class _IdCounter:
    def __init__(self) -> None:
        self._next = 10

    def take(self) -> int:
        value = self._next
        self._next += 1
        return value


def _prepare(mol: Chem.Mol) -> Chem.Mol:
    """Kekulized copy with 2D coordinates and wedge bonds assigned."""
    prepared = Chem.Mol(mol)
    # If kekulization fails, aromatic bond orders are kept (handled in _bond_order).
    with contextlib.suppress(Chem.KekulizeException):
        Chem.Kekulize(prepared, clearAromaticFlags=True)
    if prepared.GetNumConformers() == 0:
        rdDepictor.Compute2DCoords(prepared)
    with contextlib.suppress(Exception):
        Chem.WedgeMolBonds(prepared, prepared.GetConformer())
    return prepared


def _layout_coordinates(mol: Chem.Mol) -> tuple[list[tuple[float, float]], float, float]:
    """Scale RDKit coords so the median bond is BOND_LENGTH; flip Y for ChemDraw."""
    conf = mol.GetConformer()
    positions = [
        (conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y) for i in range(mol.GetNumAtoms())
    ]

    bond_lengths = []
    for bond in mol.GetBonds():
        (x1, y1) = positions[bond.GetBeginAtomIdx()]
        (x2, y2) = positions[bond.GetEndAtomIdx()]
        length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
        if length > 1e-6:
            bond_lengths.append(length)
    scale = BOND_LENGTH / median(bond_lengths) if bond_lengths else BOND_LENGTH

    xs = [x for x, _ in positions] or [0.0]
    ys = [y for _, y in positions] or [0.0]
    min_x, max_y = min(xs), max(ys)
    # ChemDraw's Y axis grows downward.
    scaled = [((x - min_x) * scale, (max_y - y) * scale) for x, y in positions]
    width = (max(xs) - min(xs)) * scale
    height = (max(ys) - min(ys)) * scale
    return scaled, width, height


def _append_fragment(
    page: ET.Element,
    mol: Chem.Mol,
    coords: list[tuple[float, float]],
    offset_x: float,
    offset_y: float,
    ids: _IdCounter,
) -> None:
    fragment = ET.SubElement(page, "fragment", {"id": str(ids.take())})

    atom_ids: dict[int, int] = {}
    for atom in mol.GetAtoms():
        node_id = ids.take()
        atom_ids[atom.GetIdx()] = node_id
        x, y = coords[atom.GetIdx()]
        attrs: dict[str, str] = {
            "id": str(node_id),
            "p": f"{offset_x + x:.2f} {offset_y + y:.2f}",
        }
        if atom.GetAtomicNum() != 6:
            attrs["Element"] = str(atom.GetAtomicNum())
        if atom.GetFormalCharge() != 0:
            attrs["Charge"] = str(atom.GetFormalCharge())
        if atom.GetIsotope() != 0:
            attrs["Isotope"] = str(atom.GetIsotope())
        radical = _RADICAL_NAMES.get(atom.GetNumRadicalElectrons())
        if radical:
            attrs["Radical"] = radical
        node = ET.SubElement(fragment, "n", attrs)
        # Heteroatoms need a text label so ChemDraw displays the symbol.
        if atom.GetAtomicNum() != 6:
            text = ET.SubElement(node, "t")
            style = ET.SubElement(text, "s", {"font": "3", "size": "10", "face": "96"})
            style.text = atom.GetSymbol()

    for bond in mol.GetBonds():
        attrs = {
            "id": str(ids.take()),
            "B": str(atom_ids[bond.GetBeginAtomIdx()]),
            "E": str(atom_ids[bond.GetEndAtomIdx()]),
        }
        order = _bond_order(bond)
        if order != "1":
            attrs["Order"] = order
        display = _WEDGE_DISPLAY.get(bond.GetBondDir())
        if display:
            attrs["Display"] = display
        ET.SubElement(fragment, "b", attrs)


def _bond_order(bond: Chem.Bond) -> str:
    bond_type = bond.GetBondType()
    if bond_type == Chem.BondType.DOUBLE:
        return "2"
    if bond_type == Chem.BondType.TRIPLE:
        return "3"
    if bond_type == Chem.BondType.AROMATIC:
        return "1.5"
    return "1"


def _append_caption(page: ET.Element, caption: str, x: float, y: float, ids: _IdCounter) -> None:
    text = ET.SubElement(page, "t", {"id": str(ids.take()), "p": f"{x:.2f} {y:.2f}"})
    style = ET.SubElement(text, "s", {"font": "3", "size": "10", "face": "1"})
    style.text = caption
