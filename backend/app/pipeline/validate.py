"""RDKit validation, repair, and property calculation."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdDepictor, rdMolDescriptors

RDLogger.DisableLog("rdApp.*")  # RDKit is chatty; issues are captured explicitly below

logger = logging.getLogger(__name__)


@dataclass
class MoleculeRecord:
    smiles: str
    molblock: str
    inchi: str | None
    inchikey: str | None
    formula: str
    mol_weight: float
    num_atoms: int
    num_bonds: int
    issues: list[str] = field(default_factory=list)


def mol_from_any(
    smiles: str | None = None, molblock: str | None = None
) -> tuple[Chem.Mol | None, list[str]]:
    """Parse a molecule from a molblock (preferred: has coordinates) or SMILES.

    Attempts a light-weight repair pass when strict sanitization fails, so
    slightly-off OCSR output (bad valences, kekulization problems) still loads.
    """
    issues: list[str] = []
    mol: Chem.Mol | None = None

    if molblock:
        mol = Chem.MolFromMolBlock(molblock, sanitize=True, removeHs=True)
        if mol is None:
            mol = Chem.MolFromMolBlock(molblock, sanitize=False, removeHs=False)
            if mol is not None:
                mol = _repair(mol, issues)
            if mol is None:
                issues.append("molblock could not be parsed")

    if mol is None and smiles:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            mol = Chem.MolFromSmiles(smiles, sanitize=False)
            if mol is not None:
                mol = _repair(mol, issues)
            if mol is None:
                issues.append("SMILES could not be parsed")

    return mol, issues


def _repair(mol: Chem.Mol, issues: list[str]) -> Chem.Mol | None:
    """Attempt partial sanitization, skipping the operations that failed."""
    try:
        mol.UpdatePropertyCache(strict=False)
        problems = Chem.DetectChemistryProblems(mol)
        for problem in problems:
            issues.append(f"repaired: {problem.Message()}")
        flags = Chem.SanitizeFlags.SANITIZE_ALL
        if any(p.GetType() == "KekulizeException" for p in problems):
            flags &= ~Chem.SanitizeFlags.SANITIZE_KEKULIZE
        if any(p.GetType() == "AtomValenceException" for p in problems):
            flags &= ~Chem.SanitizeFlags.SANITIZE_PROPERTIES
        Chem.SanitizeMol(mol, sanitizeOps=flags, catchErrors=True)
        # Round-trip through SMILES to normalise what survived.
        smiles = Chem.MolToSmiles(mol)
        repaired = Chem.MolFromSmiles(smiles)
        return repaired if repaired is not None else mol
    except Exception as exc:
        issues.append(f"repair failed: {exc}")
        return None


def build_record(smiles: str | None = None, molblock: str | None = None) -> MoleculeRecord | None:
    """Validate input and compute the full property record, or None if hopeless."""
    mol, issues = mol_from_any(smiles=smiles, molblock=molblock)
    if mol is None or mol.GetNumAtoms() == 0:
        return None

    if mol.GetNumConformers() == 0:
        rdDepictor.Compute2DCoords(mol)

    try:
        Chem.AssignStereochemistry(mol, cleanIt=True, force=False)
    except Exception:
        issues.append("stereochemistry assignment failed")

    inchi: str | None = None
    inchikey: str | None = None
    try:
        inchi = Chem.MolToInchi(mol, treatWarningAsError=False)
        if inchi:
            inchikey = Chem.InchiToInchiKey(inchi)
    except Exception:
        issues.append("InChI generation failed")

    return MoleculeRecord(
        smiles=Chem.MolToSmiles(mol),
        molblock=Chem.MolToMolBlock(mol, includeStereo=True),
        inchi=inchi,
        inchikey=inchikey,
        formula=rdMolDescriptors.CalcMolFormula(mol),
        mol_weight=round(Descriptors.MolWt(mol), 2),
        num_atoms=mol.GetNumAtoms(),
        num_bonds=mol.GetNumBonds(),
        issues=issues,
    )
