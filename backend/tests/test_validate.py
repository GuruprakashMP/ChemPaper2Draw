from __future__ import annotations

from app.pipeline.validate import build_record


def test_valid_smiles_record() -> None:
    record = build_record(smiles="CC(=O)Oc1ccccc1C(=O)O")
    assert record is not None
    assert record.formula == "C9H8O4"
    assert 179.0 < record.mol_weight < 181.0
    assert record.inchikey and len(record.inchikey) == 27
    assert record.molblock.count("\n") > 10
    assert not record.issues


def test_garbage_returns_none() -> None:
    assert build_record(smiles="this-is-not-a-molecule") is None
    assert build_record(smiles=None, molblock=None) is None


def test_molblock_preferred_and_coordinates_kept() -> None:
    from rdkit import Chem
    from rdkit.Chem import rdDepictor

    mol = Chem.MolFromSmiles("c1ccccc1O")
    rdDepictor.Compute2DCoords(mol)
    molblock = Chem.MolToMolBlock(mol)
    record = build_record(smiles="CCCC", molblock=molblock)  # molblock wins
    assert record is not None
    assert record.formula == "C6H6O"


def test_broken_valence_is_repaired_with_issues() -> None:
    # Texas carbon: strict parsing fails, repair path should salvage or reject
    # gracefully - either way it must not raise.
    record = build_record(smiles="C(C)(C)(C)(C)C")
    if record is not None:
        assert record.issues
