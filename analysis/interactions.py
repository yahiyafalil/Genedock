"""
GeneDock Interaction Analysis Module
Calculates spatial proximity, hydrogen-bonding candidates, and hydrophobic contacts
between receptor residues and docked ligand poses.
"""

from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd
from Bio.PDB import PDBParser
from scipy.spatial.distance import cdist

from core.models import ResidueContact, InteractionAnalysisResult


def extract_single_pose_pdbqt(pdbqt_text: str, pose_index: int = 1) -> str:
    """
    Extract a single MODEL from multi-pose PDBQT text.
    Returns PDBQT text containing only the specified pose.
    """
    lines = pdbqt_text.splitlines()
    models = []
    current_model = []
    in_model = False

    for line in lines:
        if line.startswith("MODEL"):
            in_model = True
            current_model = [line]
            continue
        elif line.startswith("ENDMDL"):
            in_model = False
            current_model.append(line)
            models.append(current_model)
            current_model = []
            continue

        if in_model:
            current_model.append(line)
        elif not models and line.startswith(("ATOM  ", "HETATM")):
            current_model.append(line)

    if not models and current_model:
        models.append(current_model)

    if not models:
        return pdbqt_text

    target_idx = max(0, min(pose_index - 1, len(models) - 1))
    return "\n".join(models[target_idx])


def extract_protein_heavy_atoms(protein_pdb_path: str) -> List[Dict[str, Any]]:
    """Extract non-hydrogen atoms from a protein PDB file."""
    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("protein", protein_pdb_path)
    atoms = []

    for atom in structure.get_atoms():
        element = atom.element.upper() if atom.element else ""
        if element in ("H", "D"):
            continue
        residue = atom.get_parent()
        chain = residue.get_parent()

        atoms.append({
            "name": atom.get_name().strip(),
            "residue": residue.get_resname().strip(),
            "number": residue.id[1],
            "chain": chain.id.strip(),
            "element": element,
            "coord": np.array(atom.coord, dtype=float)
        })
    return atoms


def extract_pdbqt_ligand_atoms(
    pdbqt_path: str,
    pose_index: int = 1
) -> List[Dict[str, Any]]:
    """
    Extract heavy atoms for a specific model/pose from a PDBQT file.
    pose_index is 1-based (1 for the top-ranked pose).
    """
    path = Path(pdbqt_path)
    if not path.exists():
        raise FileNotFoundError(f"Ligand file not found: {pdbqt_path}")

    lines = path.read_text(errors="replace").splitlines()
    models = []
    current_model_lines = []
    in_model = False

    for line in lines:
        if line.startswith("MODEL"):
            in_model = True
            current_model_lines = []
            continue
        elif line.startswith("ENDMDL"):
            in_model = False
            models.append(current_model_lines)
            current_model_lines = []
            continue

        if in_model:
            current_model_lines.append(line)
        elif not models and line.startswith(("ATOM  ", "HETATM")):
            # File might not have explicit MODEL tags if only 1 pose
            current_model_lines.append(line)

    if not models and current_model_lines:
        models.append(current_model_lines)

    if not models:
        raise ValueError(f"No ligand coordinates found in {pdbqt_path}")

    target_idx = max(0, min(pose_index - 1, len(models) - 1))
    target_lines = models[target_idx]

    atoms = []
    for line in target_lines:
        if line.startswith(("ATOM  ", "HETATM")):
            atom_type = line.split()[-1].upper()
            # Skip non-polar or polar hydrogens in PDBQT
            if atom_type in ("H", "HD", "HS"):
                continue

            try:
                name = line[12:16].strip()
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                atoms.append({
                    "name": name,
                    "element": atom_type[:1],
                    "atom_type": atom_type,
                    "coord": np.array([x, y, z], dtype=float)
                })
            except (ValueError, IndexError):
                continue

    return atoms


INTERACTION_COLORS = {
    "Hydrogen Bond Candidate": "#00E676",
    "Hydrophobic Contact": "#FF9100",
    "Salt Bridge / Electrostatic": "#D500F9",
    "Van der Waals Contact": "#00E5FF",
    "Proximity Contact": "#9E9E9E"
}


def classify_interaction(
    protein_atom: Dict[str, Any],
    ligand_atom: Dict[str, Any],
    distance: float
) -> str:
    """Classify the geometric contact into a scientific category."""
    p_elem = protein_atom["element"]
    l_elem = ligand_atom["element"]
    p_res = protein_atom.get("residue", "")

    # Salt bridge / Electrostatic: Basic residue with acidic atom or vice-versa
    if distance <= 4.0:
        if (p_res in ("ARG", "LYS", "HIS") and p_elem == "N" and l_elem == "O") or \
           (p_res in ("ASP", "GLU") and p_elem == "O" and l_elem == "N"):
            return "Salt Bridge / Electrostatic"

    # Hydrogen bond candidates (N/O with N/O <= 3.5 Å)
    if p_elem in ("N", "O") and l_elem in ("N", "O") and distance <= 3.5:
        return "Hydrogen Bond Candidate"
    # Hydrophobic contacts (C with C <= 4.0 Å)
    elif p_elem == "C" and l_elem == "C" and distance <= 4.0:
        return "Hydrophobic Contact"
    elif distance <= 4.0:
        return "Van der Waals Contact"
    return "Proximity Contact"


def analyze_interactions(
    protein_pdb_path: str,
    ligand_pdbqt_path: str,
    cutoff_distance: float = 4.0,
    pose_index: int = 1,
    target_name: str = "Protein",
    ligand_name: str = "Ligand"
) -> InteractionAnalysisResult:
    """
    Calculate spatial interactions between protein residues and a docked ligand.
    """
    protein_atoms = extract_protein_heavy_atoms(protein_pdb_path)
    if not protein_atoms:
        raise ValueError(f"No protein heavy atoms parsed from {protein_pdb_path}")

    ligand_atoms = extract_pdbqt_ligand_atoms(ligand_pdbqt_path, pose_index=pose_index)
    if not ligand_atoms:
        raise ValueError(f"No ligand heavy atoms parsed from {ligand_pdbqt_path}")

    p_coords = np.array([a["coord"] for a in protein_atoms])
    l_coords = np.array([a["coord"] for a in ligand_atoms])

    distances = cdist(p_coords, l_coords)

    residue_best_contacts: Dict[Tuple[str, str, int], Dict[str, Any]] = {}

    for i, p_atom in enumerate(protein_atoms):
        min_j = int(np.argmin(distances[i]))
        min_dist = float(distances[i, min_j])

        if min_dist <= cutoff_distance:
            key = (p_atom["chain"], p_atom["residue"], p_atom["number"])
            l_atom = ligand_atoms[min_j]

            if key not in residue_best_contacts or min_dist < residue_best_contacts[key]["distance"]:
                itype = classify_interaction(p_atom, l_atom, min_dist)
                residue_best_contacts[key] = {
                    "distance": min_dist,
                    "p_atom": p_atom["name"],
                    "l_atom": l_atom["name"],
                    "p_coord": tuple(float(x) for x in p_atom["coord"]),
                    "l_coord": tuple(float(x) for x in l_atom["coord"]),
                    "interaction_type": itype,
                    "color_hex": INTERACTION_COLORS.get(itype, "#00E5FF")
                }

    contacts: List[ResidueContact] = []
    for (chain, resname, resnum), data in sorted(
        residue_best_contacts.items(),
        key=lambda item: item[1]["distance"]
    ):
        contacts.append(ResidueContact(
            chain=chain,
            residue=resname,
            number=resnum,
            minimum_distance=round(data["distance"], 2),
            interaction_type=data["interaction_type"],
            closest_protein_atom=data["p_atom"],
            closest_ligand_atom=data["l_atom"],
            p_atom_coord=data["p_coord"],
            l_atom_coord=data["l_coord"],
            color_hex=data["color_hex"]
        ))

    return InteractionAnalysisResult(
        target_name=target_name,
        ligand_name=ligand_name,
        cutoff=cutoff_distance,
        total_nearby_residues=len(contacts),
        contacts=contacts
    )


def contacts_to_dataframe(result: InteractionAnalysisResult) -> pd.DataFrame:
    """Convert interaction analysis result to a pandas DataFrame."""
    if not result.contacts:
        return pd.DataFrame(columns=[
            "Chain", "Residue", "Residue Number", "Minimum Distance (Å)", "Interaction Type", "Closest Atoms"
        ])

    rows = []
    for c in result.contacts:
        rows.append({
            "Chain": c.chain,
            "Residue": c.residue,
            "Residue Number": c.number,
            "Minimum Distance (Å)": c.minimum_distance,
            "Interaction Type": c.interaction_type,
            "Closest Atoms": f"{c.closest_protein_atom} - {c.closest_ligand_atom}"
        })
    return pd.DataFrame(rows)
