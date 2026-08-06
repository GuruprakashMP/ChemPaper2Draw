"""Export conversions for structures: single files and batch archives."""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass

from rdkit import Chem

from app.chem.cdxml import mol_to_cdxml, mols_to_cdxml
from app.chem.render import mol_to_png, mol_to_svg
from app.db.models import Structure

SINGLE_FORMATS = {
    "mol": ("chemical/x-mdl-molfile", "mol"),
    "sdf": ("chemical/x-mdl-sdfile", "sdf"),
    "smi": ("chemical/x-daylight-smiles", "smi"),
    "inchi": ("chemical/x-inchi", "inchi.txt"),
    "cdxml": ("text/xml", "cdxml"),
    "png": ("image/png", "png"),
    "svg": ("image/svg+xml", "svg"),
}

# Formats that can be combined into one file for a whole paper.
COMBINED_FORMATS = {"sdf", "cdxml", "smi"}


class ExportError(ValueError):
    pass


@dataclass
class ExportFile:
    filename: str
    content: bytes
    media_type: str


def _mol_for(structure: Structure) -> Chem.Mol:
    mol = None
    if structure.molblock:
        mol = Chem.MolFromMolBlock(structure.molblock)
    if mol is None and structure.smiles:
        mol = Chem.MolFromSmiles(structure.smiles)
    if mol is None:
        raise ExportError(f"Structure {structure.id} has no valid molecule to export")
    return mol


def _structure_name(structure: Structure) -> str:
    return structure.label or f"structure-{structure.index:04d}"


def _sdf_block(structure: Structure) -> str:
    mol = _mol_for(structure)
    molblock = structure.molblock or Chem.MolToMolBlock(mol)
    # Molblock title line -> structure name for downstream tools.
    lines = molblock.split("\n")
    lines[0] = _structure_name(structure)
    props = {
        "SMILES": structure.smiles or "",
        "InChI": structure.inchi or "",
        "Formula": structure.formula or "",
        "MolWeight": structure.mol_weight or "",
        "PageNumber": structure.page_number,
        "Confidence": structure.confidence if structure.confidence is not None else "",
        "Engine": structure.engine or "",
    }
    parts = ["\n".join(lines).rstrip("\n")]
    for key, value in props.items():
        parts.append(f">  <{key}>\n{value}\n")
    return "\n".join(parts) + "\n$$$$\n"


def export_structure(structure: Structure, fmt: str) -> ExportFile:
    if fmt not in SINGLE_FORMATS:
        raise ExportError(f"Unsupported format {fmt!r}; expected one of {sorted(SINGLE_FORMATS)}")
    media_type, ext = SINGLE_FORMATS[fmt]
    name = _structure_name(structure)

    if fmt == "mol":
        content = (structure.molblock or Chem.MolToMolBlock(_mol_for(structure))).encode()
    elif fmt == "sdf":
        content = _sdf_block(structure).encode()
    elif fmt == "smi":
        if not structure.smiles:
            raise ExportError("Structure has no SMILES")
        content = f"{structure.smiles}\t{name}\n".encode()
    elif fmt == "inchi":
        if not structure.inchi:
            raise ExportError("Structure has no InChI")
        content = f"{structure.inchi}\n".encode()
    elif fmt == "cdxml":
        content = mol_to_cdxml(_mol_for(structure), name=name).encode()
    elif fmt == "png":
        content = mol_to_png(_mol_for(structure))
    else:  # svg
        content = mol_to_svg(_mol_for(structure)).encode()

    return ExportFile(filename=f"{name}.{ext}", content=content, media_type=media_type)


def export_combined(structures: list[Structure], fmt: str, basename: str) -> ExportFile:
    """One file containing every structure (sdf / cdxml / smi)."""
    if fmt not in COMBINED_FORMATS:
        raise ExportError(
            f"Format {fmt!r} cannot be combined; use one of {sorted(COMBINED_FORMATS)}"
        )
    if not structures:
        raise ExportError("No exportable structures")

    if fmt == "sdf":
        content = "".join(_sdf_block(s) for s in structures).encode()
        return ExportFile(f"{basename}.sdf", content, SINGLE_FORMATS["sdf"][0])
    if fmt == "smi":
        lines = [f"{s.smiles}\t{_structure_name(s)}" for s in structures if s.smiles]
        return ExportFile(
            f"{basename}.smi", ("\n".join(lines) + "\n").encode(), SINGLE_FORMATS["smi"][0]
        )
    # cdxml: all molecules laid out on one page
    mols = [_mol_for(s) for s in structures]
    names = [_structure_name(s) for s in structures]
    content = mols_to_cdxml(mols, names).encode()
    return ExportFile(f"{basename}.cdxml", content, SINGLE_FORMATS["cdxml"][0])


def export_zip(structures: list[Structure], formats: list[str], basename: str) -> ExportFile:
    """ZIP archive: one file per structure per format, plus a CSV summary."""
    bad = [f for f in formats if f not in SINGLE_FORMATS]
    if bad:
        raise ExportError(f"Unsupported formats: {bad}")
    if not structures:
        raise ExportError("No exportable structures")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for structure in structures:
            for fmt in formats:
                try:
                    exported = export_structure(structure, fmt)
                except ExportError:
                    continue  # e.g. unrecognized structure has no SMILES
                archive.writestr(f"{fmt}/{exported.filename}", exported.content)
        archive.writestr(f"{basename}.csv", _summary_csv(structures))
    return ExportFile(f"{basename}.zip", buffer.getvalue(), "application/zip")


def _summary_csv(structures: list[Structure]) -> str:
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "label",
            "page",
            "smiles",
            "formula",
            "mol_weight",
            "inchikey",
            "confidence",
            "engine",
            "status",
            "duplicate_of",
        ]
    )
    for s in structures:
        writer.writerow(
            [
                _structure_name(s),
                s.page_number,
                s.smiles or "",
                s.formula or "",
                s.mol_weight or "",
                s.inchikey or "",
                s.confidence or "",
                s.engine or "",
                s.recognition_status,
                s.duplicate_of or "",
            ]
        )
    return output.getvalue()
