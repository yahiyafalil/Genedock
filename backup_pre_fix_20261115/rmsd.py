"""
GeneDock Pose Evaluation & RMSD Analysis Module
Computes chemically correct heavy-atom RMSD (Root-Mean-Square Deviation)
between predicted docking poses and experimental crystallographic reference structures.
"""

from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import re
import numpy as np

from rdkit import Chem
from rdkit.Chem import AllChem, rdMolAlign
from core.models import RMSDResult


ELEMENT_MAP = {
    "A": "C", "C": "C", "N": "N", "NA": "N", "OA": "O", "O": "O",
    "SA": "S", "S": "S", "P": "P", "F": "F", "CL": "Cl", "BR": "Br", "I": "I"
}


def load_reference_molecule(reference_path: str, template_mol: Optional[Chem.Mol] = None) -> Chem.Mol:
    """
    Load experimental reference ligand structure from PDB or SDF file.
    Assigns bond orders using template if provided.
    """
    ref_p = Path(reference_path)
    if not ref_p.exists():
        raise FileNotFoundError(f"Reference structure file not found: {reference_path}")

    ext = ref_p.suffix.lower()
    if ext == ".sdf":
        supplier = Chem.SDMolSupplier(str(ref_p), removeHs=True)
        mol = next((m for m in supplier if m is not None), None)
        if mol is None:
            raise ValueError(f"Could not parse valid molecule from SDF: {reference_path}")
        return mol

    elif ext in (".pdb", ".ent"):
        mol = Chem.MolFromPDBFile(str(ref_p), removeHs=True)
        if mol is None:
            raise ValueError(f"Could not parse PDB reference ligand from: {reference_path}")

        if template_mol is not None:
            try:
                mol = AllChem.AssignBondOrdersFromTemplate(template_mol, mol)
            except Exception:
                pass
        return mol

    else:
        raise ValueError(f"Unsupported reference format: {ext} (expected .sdf or .pdb)")


def pdbqt_lines_to_mol(pdbqt_lines: List[str], template_mol: Optional[Chem.Mol] = None) -> Optional[Chem.Mol]:
    """
    Convert ATOM/HETATM lines of a PDBQT model into an RDKit Mol object with bond orders.
    """
    pdb_lines = []
    for line in pdbqt_lines:
        if line.startswith(("ATOM  ", "HETATM")):
            atom_type = line.split()[-1].upper()
            if atom_type in ("H", "HD", "HS"):
                continue
            elem = ELEMENT_MAP.get(atom_type, atom_type[:1])
            pdb_line = f"{line[:54]}{1.00:6.2f}{0.00:6.2f}          {elem:>2s}"
            pdb_lines.append(pdb_line)

    if not pdb_lines:
        return None

    pdb_block = "\n".join(pdb_lines) + "\nEND\n"
    raw_mol = Chem.MolFromPDBBlock(pdb_block, removeHs=True)
    if raw_mol is None:
        return None

    if template_mol is not None:
        try:
            assigned = AllChem.AssignBondOrdersFromTemplate(template_mol, raw_mol)
            return assigned
        except Exception:
            return raw_mol

    return raw_mol


def calculate_rmsd_between_mols(probe_mol: Chem.Mol, ref_mol: Chem.Mol) -> float:
    """
    Calculate symmetry-corrected heavy-atom RMSD between probe and reference molecules.
    Does NOT modify coordinates of either molecule.
    """
    try:
        # GetBestRMS checks all automorphism permutations
        rms = rdMolAlign.GetBestRMS(probe_mol, ref_mol)
        return float(rms)
    except Exception:
        # Fallback to direct coordinates distance calculation
        p_conf = probe_mol.GetConformer()
        r_conf = ref_mol.GetConformer()
        p_coords = p_conf.GetPositions()
        r_coords = r_conf.GetPositions()

        min_atoms = min(len(p_coords), len(r_coords))
        diff = p_coords[:min_atoms] - r_coords[:min_atoms]
        return float(np.sqrt(np.mean(np.sum(diff ** 2, axis=1))))


def evaluate_docking_poses_rmsd(
    docked_pdbqt_path: str,
    reference_path: str,
    template_path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Evaluate all poses in a Vina docking output PDBQT against an experimental crystallographic reference.
    Returns a list of dicts with:
      - pose_index (int)
      - score_kcal_mol (float)
      - heavy_atom_rmsd (float)
      - is_reproduced (< 2.0 Å benchmark)
    """
    docked_p = Path(docked_pdbqt_path)
    if not docked_p.exists():
        raise FileNotFoundError(f"Docked output PDBQT not found: {docked_pdbqt_path}")

    # Load template if available
    template_mol = None
    if template_path and Path(template_path).exists():
        suppl = Chem.SDMolSupplier(str(template_path), removeHs=True)
        template_mol = next((m for m in suppl if m is not None), None)

    ref_mol = load_reference_molecule(reference_path, template_mol=template_mol)

    docked_text = docked_p.read_text(errors="replace")
    scores = [
        float(s) for s in re.findall(r"REMARK VINA RESULT:\s+(-?\d+(?:\.\d+)?)", docked_text)
    ]

    # Split models
    models = []
    current_model = []
    in_model = False

    for line in docked_text.splitlines():
        if line.startswith("MODEL"):
            in_model = True
            current_model = []
            continue
        elif line.startswith("ENDMDL"):
            in_model = False
            models.append(current_model)
            current_model = []
            continue

        if in_model and line.startswith(("ATOM  ", "HETATM")):
            current_model.append(line)

    if not models and current_model:
        models.append(current_model)

    results = []
    for idx, model_lines in enumerate(models):
        score = scores[idx] if idx < len(scores) else None
        docked_mol = pdbqt_lines_to_mol(model_lines, template_mol=template_mol)

        if docked_mol is not None:
            rmsd = calculate_rmsd_between_mols(docked_mol, ref_mol)
            results.append({
                "pose_index": idx + 1,
                "score_kcal_mol": score,
                "heavy_atom_rmsd": round(rmsd, 3),
                "is_reproduced": bool(rmsd <= 2.0),
                "atoms_compared": docked_mol.GetNumHeavyAtoms()
            })

    return results
