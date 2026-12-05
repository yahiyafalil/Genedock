"""
GeneDock Ligand Preparation Module
Uses RDKit and Meeko to generate protonated, charge-assigned, flexible PDBQT ligand files.
"""

from pathlib import Path
from typing import Tuple, Dict, Any, Optional
import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem
from meeko import MoleculePreparation, PDBQTWriterLegacy

from core.config import PREPARED_DIR, LIGANDS_DIR


def get_ligand_centroid_and_size(mol: Chem.Mol, padding: float = 8.0) -> Tuple[Tuple[float, float, float], Tuple[float, float, float]]:
    """
    Calculate the centroid and bounding-box dimensions of an RDKit 3D molecule.
    """
    if mol.GetNumConformers() == 0:
        raise ValueError("Molecule has no 3D conformers for centroid calculation.")

    conf = mol.GetConformer()
    positions = conf.GetPositions()

    center = np.mean(positions, axis=0)
    min_coords = np.min(positions, axis=0)
    max_coords = np.max(positions, axis=0)

    span = (max_coords - min_coords) + (2.0 * padding)
    # Ensure minimum box dimension of 18 Å
    span = np.maximum(span, 18.0)

    return (
        (float(center[0]), float(center[1]), float(center[2])),
        (float(span[0]), float(span[1]), float(span[2]))
    )


def prepare_ligand_from_sdf(
    sdf_path: str,
    output_pdbqt_path: Optional[str] = None
) -> Tuple[Path, Dict[str, Any]]:
    """
    Prepare a ligand from a 3D SDF file using Meeko.
    Returns (path_to_pdbqt, metadata_dict).
    """
    sdf_file = Path(sdf_path)
    if not sdf_file.exists():
        raise FileNotFoundError(f"SDF file not found: {sdf_path}")

    supplier = Chem.SDMolSupplier(str(sdf_file), removeHs=False)
    mol = next((m for m in supplier if m is not None), None)
    if mol is None:
        raise ValueError(f"Could not parse valid molecule from {sdf_path}")

    # Ensure hydrogens are present
    if mol.GetNumAtoms() == mol.GetNumHeavyAtoms():
        mol = Chem.AddHs(mol, addCoords=True)

    if mol.GetNumConformers() == 0:
        AllChem.EmbedMolecule(mol, randomSeed=42)
        AllChem.MMFFOptimizeMolecule(mol)

    preparator = MoleculePreparation()
    mol_setups = preparator.prepare(mol)
    pdbqt_string, is_ok, error_msg = PDBQTWriterLegacy.write_string(mol_setups[0])

    if not is_ok:
        raise RuntimeError(f"Meeko ligand preparation failed: {error_msg}")

    stem = sdf_file.stem
    out_file = Path(output_pdbqt_path) if output_pdbqt_path else (PREPARED_DIR / f"{stem}.pdbqt")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(pdbqt_string, encoding="utf-8")

    center, size = get_ligand_centroid_and_size(mol)

    metadata = {
        "source_sdf": str(sdf_file),
        "output_pdbqt": str(out_file),
        "num_atoms": mol.GetNumAtoms(),
        "heavy_atoms": mol.GetNumHeavyAtoms(),
        "suggested_center": center,
        "suggested_size": size
    }
    return out_file, metadata


def prepare_ligand_from_smiles(
    smiles: str,
    name: str = "ligand",
    output_pdbqt_path: Optional[str] = None
) -> Tuple[Path, Dict[str, Any]]:
    """
    Generate a 3D conformer from SMILES and prepare it as PDBQT using Meeko.
    """
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES string: {smiles}")

    mol = Chem.AddHs(mol)
    status = AllChem.EmbedMolecule(mol, randomSeed=42)
    if status != 0:
        # Fallback ETKDG
        params = AllChem.ETKDGv3()
        params.randomSeed = 42
        status = AllChem.EmbedMolecule(mol, params)
        if status != 0:
            raise RuntimeError(f"Could not generate 3D conformer for SMILES: {smiles}")

    AllChem.MMFFOptimizeMolecule(mol)

    preparator = MoleculePreparation()
    mol_setups = preparator.prepare(mol)
    pdbqt_string, is_ok, error_msg = PDBQTWriterLegacy.write_string(mol_setups[0])

    if not is_ok:
        raise RuntimeError(f"Meeko ligand preparation failed: {error_msg}")

    out_file = Path(output_pdbqt_path) if output_pdbqt_path else (PREPARED_DIR / f"{name}.pdbqt")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(pdbqt_string, encoding="utf-8")

    center, size = get_ligand_centroid_and_size(mol)

    metadata = {
        "smiles": smiles,
        "name": name,
        "output_pdbqt": str(out_file),
        "num_atoms": mol.GetNumAtoms(),
        "heavy_atoms": mol.GetNumHeavyAtoms(),
        "suggested_center": center,
        "suggested_size": size
    }
    return out_file, metadata


def validate_and_save_custom_pdbqt(
    pdbqt_content: str,
    name: str = "custom_ligand",
    output_pdbqt_path: Optional[str] = None
) -> Tuple[Path, Dict[str, Any]]:
    """
    Validate and save user-uploaded PDBQT text.
    Computes coordinates, centroid, and bounding box dimensions.
    """
    lines = pdbqt_content.splitlines()
    atom_coords = []
    for line in lines:
        if line.startswith(("ATOM  ", "HETATM")):
            try:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                atom_coords.append([x, y, z])
            except (ValueError, IndexError):
                continue

    if not atom_coords:
        raise ValueError("Uploaded PDBQT content does not contain valid ATOM or HETATM coordinate records.")

    coords = np.array(atom_coords)
    center = np.mean(coords, axis=0)
    span = (np.max(coords, axis=0) - np.min(coords, axis=0)) + 12.0
    span = np.maximum(span, 18.0)

    clean_name = "".join(c for c in name if c.isalnum() or c in "_-").lower() or "custom_ligand"
    out_file = Path(output_pdbqt_path) if output_pdbqt_path else (PREPARED_DIR / f"{clean_name}.pdbqt")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(pdbqt_content, encoding="utf-8")

    metadata = {
        "name": clean_name,
        "output_pdbqt": str(out_file),
        "atom_count": len(atom_coords),
        "suggested_center": (round(float(center[0]), 3), round(float(center[1]), 3), round(float(center[2]), 3)),
        "suggested_size": (round(float(span[0]), 3), round(float(span[1]), 3), round(float(span[2]), 3))
    }
    return out_file, metadata


def prepare_ligand_from_pdb(
    pdb_path: str,
    name: Optional[str] = None,
    output_pdbqt_path: Optional[str] = None
) -> Tuple[Path, Dict[str, Any]]:
    """
    Prepare a docking-ready PDBQT ligand from a user-uploaded PDB file using RDKit and Meeko.
    Adds explicit hydrogens, computes 3D coordinates if missing, and assigns Gasteiger charges.
    """
    pdb_file = Path(pdb_path)
    if not pdb_file.exists():
        raise FileNotFoundError(f"Ligand PDB file not found: {pdb_path}")

    mol = Chem.MolFromPDBFile(str(pdb_file), sanitize=True, removeHs=False)
    if mol is None:
        # Fallback permissive parsing for non-standard PDB ligand atom records
        mol = Chem.MolFromPDBFile(str(pdb_file), sanitize=False, removeHs=False)
        if mol is not None:
            try:
                mol.UpdatePropertyCache(strict=False)
                Chem.SanitizeMol(mol, catchErrors=True)
            except Exception:
                pass

    if mol is None or mol.GetNumAtoms() == 0:
        raise ValueError(
            f"Could not parse a valid small-molecule structure from '{pdb_file.name}'. "
            "Ensure it contains valid ligand ATOM/HETATM records (not a multi-chain protein)."
        )

    if mol.GetNumAtoms() == mol.GetNumHeavyAtoms():
        mol = Chem.AddHs(mol, addCoords=True)

    if mol.GetNumConformers() == 0:
        status = AllChem.EmbedMolecule(mol, randomSeed=42)
        if status != 0:
            params = AllChem.ETKDGv3()
            params.randomSeed = 42
            AllChem.EmbedMolecule(mol, params)
        AllChem.MMFFOptimizeMolecule(mol)

    preparator = MoleculePreparation()
    mol_setups = preparator.prepare(mol)
    pdbqt_string, is_ok, error_msg = PDBQTWriterLegacy.write_string(mol_setups[0])

    if not is_ok:
        raise RuntimeError(f"Meeko ligand preparation failed for PDB '{pdb_file.name}': {error_msg}")

    raw_stem = name or pdb_file.stem
    clean_name = "".join(c for c in raw_stem if c.isalnum() or c in "_-").lower() or "custom_ligand"
    out_file = Path(output_pdbqt_path) if output_pdbqt_path else (PREPARED_DIR / f"{clean_name}.pdbqt")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(pdbqt_string, encoding="utf-8")

    center, size = get_ligand_centroid_and_size(mol)

    metadata = {
        "source_pdb": str(pdb_file),
        "name": raw_stem,
        "output_pdbqt": str(out_file),
        "num_atoms": mol.GetNumAtoms(),
        "heavy_atoms": mol.GetNumHeavyAtoms(),
        "suggested_center": center,
        "suggested_size": size
    }
    return out_file, metadata

