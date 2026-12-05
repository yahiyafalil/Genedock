"""
GeneDock Docking Grid Box Calculator
Calculates search space center (x, y, z) and dimensions (size_x, size_y, size_z)
from reference ligands, active-site residues, or known validation benchmarks.
"""

from pathlib import Path
from typing import Tuple, Dict, Any, List, Optional
import numpy as np
from Bio.PDB import PDBParser


KNOWN_PRESETS = {
    "EGFR_T790M_Gefitinib": {
        "center": (4.770, 3.655, 17.109),
        "size": (22.0, 22.0, 22.0),
        "description": "EGFR T790M kinase binding pocket (2JIV / Gefitinib)"
    },
    "cAbl_Imatinib_1IEP_ChainA": {
        "center": (15.614, 53.380, 15.455),
        "size": (22.0, 22.0, 22.0),
        "description": "c-Abl kinase domain Chain A STI-571 binding site (PDB: 1IEP)"
    },
    "COX2_Ibuprofen_4PH9_ChainA": {
        "center": (13.008, 23.487, 25.256),
        "size": (20.0, 20.0, 20.0),
        "description": "Cyclooxygenase-2 (COX-2) Chain A Ibuprofen channel (PDB: 4PH9)"
    },
    "DPP4_Sitagliptin_1X70_ChainA": {
        "center": (41.184, 51.045, 35.629),
        "size": (20.0, 20.0, 20.0),
        "description": "Dipeptidyl Peptidase-4 (DPP-4) Chain A Sitagliptin catalytic cavity (PDB: 1X70)"
    },
    "TB_InhA_Triclosan_2B35_ChainA": {
        "center": (16.848, 11.571, 9.985),
        "size": (16.0, 14.0, 14.0),
        "description": "M. tuberculosis InhA (Enoyl-ACP Reductase) Chain A Triclosan/NAD+ site (PDB: 2B35)"
    },
    "Malaria_PfDHFR_WR99210_1J3I_ChainA": {
        "center": (28.021, 6.081, 59.787),
        "size": (18.0, 18.0, 18.0),
        "description": "P. falciparum DHFR (Dihydrofolate Reductase) Chain A WR99210 active site (PDB: 1J3I)"
    }
}


def get_active_site_preset(key_or_pdb: str) -> Dict[str, Any]:
    """Retrieve bounding box preset by PDB ID or key."""
    upper = key_or_pdb.upper()
    if "1IEP" in upper or "CABL" in upper or "IMATINIB" in upper:
        return KNOWN_PRESETS["cAbl_Imatinib_1IEP_ChainA"]
    elif "4PH9" in upper or "COX2" in upper or "IBUPROFEN" in upper:
        return KNOWN_PRESETS["COX2_Ibuprofen_4PH9_ChainA"]
    elif "2JIV" in upper or "EGFR" in upper or "GEFITINIB" in upper:
        return KNOWN_PRESETS["EGFR_T790M_Gefitinib"]
    elif "1X70" in upper or "DPP4" in upper or "SITAGLIPTIN" in upper:
        return KNOWN_PRESETS["DPP4_Sitagliptin_1X70_ChainA"]
    elif "2B35" in upper or "INHA" in upper or "TRICLOSAN" in upper or "TUBERCULOSIS" in upper:
        return KNOWN_PRESETS["TB_InhA_Triclosan_2B35_ChainA"]
    elif "1J3I" in upper or "PFDHFR" in upper or "MALARIA" in upper or "WR99210" in upper or "PYRIMETHAMINE" in upper:
        return KNOWN_PRESETS["Malaria_PfDHFR_WR99210_1J3I_ChainA"]
    elif key_or_pdb in KNOWN_PRESETS:
        return KNOWN_PRESETS[key_or_pdb]
    return {
        "center": (0.0, 0.0, 0.0),
        "size": (22.0, 22.0, 22.0),
        "description": "Default generic search space"
    }


def calculate_box_from_pdb_ligand(
    pdb_path: str,
    ligand_resname: str,
    chain: Optional[str] = "A",
    padding: float = 6.0
) -> Dict[str, Tuple[float, float, float]]:
    """
    Calculate grid center and dimensions enclosing a specific ligand in a PDB complex.
    """
    p = Path(pdb_path)
    if not p.exists():
        raise FileNotFoundError(f"PDB file not found: {pdb_path}")

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("complex", str(p))

    ligand_atoms = []
    target_resname = ligand_resname.upper().strip()
    target_chain = chain.upper().strip() if chain else None

    for model in structure:
        for ch in model:
            if target_chain and ch.id.upper() != target_chain:
                continue
            for residue in ch:
                if residue.get_resname().upper().strip() == target_resname:
                    for atom in residue.get_atoms():
                        ligand_atoms.append(atom.coord)
        break

    if not ligand_atoms:
        raise ValueError(
            f"No ligand residue '{ligand_resname}' found in chain '{chain}' of {pdb_path}"
        )

    coords = np.array(ligand_atoms)
    center = np.mean(coords, axis=0)
    span = (np.max(coords, axis=0) - np.min(coords, axis=0)) + (2.0 * padding)
    span = np.maximum(span, 18.0)

    return {
        "center": (round(float(center[0]), 3), round(float(center[1]), 3), round(float(center[2]), 3)),
        "size": (round(float(span[0]), 3), round(float(span[1]), 3), round(float(span[2]), 3))
    }


def calculate_box_from_residues(
    pdb_path: str,
    residue_numbers: List[int],
    chain: str = "A",
    padding: float = 8.0
) -> Dict[str, Tuple[float, float, float]]:
    """
    Calculate grid center and dimensions enclosing specified active-site residues.
    """
    p = Path(pdb_path)
    if not p.exists():
        raise FileNotFoundError(f"PDB file not found: {pdb_path}")

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("protein", str(p))

    active_atoms = []
    target_chain = chain.upper().strip()
    res_set = set(residue_numbers)

    for model in structure:
        for ch in model:
            if ch.id.upper() == target_chain:
                for residue in ch:
                    if residue.id[1] in res_set:
                        for atom in residue.get_atoms():
                            if atom.element not in ("H", "D"):
                                active_atoms.append(atom.coord)
        break

    if not active_atoms:
        raise ValueError(
            f"None of residues {residue_numbers} found in chain '{chain}' of {pdb_path}"
        )

    coords = np.array(active_atoms)
    center = np.mean(coords, axis=0)
    span = (np.max(coords, axis=0) - np.min(coords, axis=0)) + (2.0 * padding)
    span = np.maximum(span, 20.0)

    return {
        "center": (round(float(center[0]), 3), round(float(center[1]), 3), round(float(center[2]), 3)),
        "size": (round(float(span[0]), 3), round(float(span[1]), 3), round(float(span[2]), 3))
    }


def inspect_pdb_contents(pdb_path: str) -> Dict[str, Any]:
    """
    Inspect an uploaded PDB file to list protein chains, residue counts,
    bound non-water/non-salt heterogen ligands, and default blind-docking box.
    """
    p = Path(pdb_path)
    if not p.exists():
        raise FileNotFoundError(f"PDB file not found: {pdb_path}")

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("uploaded_pdb", str(p))

    ignored_het = {
        "HOH", "WAT", "DOD", "TIP", "TIP3",
        "CL", "NA", "K", "MG", "ZN", "CA", "FE", "MN",
        "SO4", "PO4", "GOL", "EDO", "PEG", "DMS", "ACT", "ACE", "NH2"
    }

    chains: List[str] = []
    residue_counts: Dict[str, int] = {}
    heterogens: List[Dict[str, Any]] = []
    protein_coords = []

    for model in structure:
        for ch in model:
            ch_id = ch.id.strip() or "A"
            std_count = 0
            het_map: Dict[str, List[Any]] = {}
            for residue in ch:
                res_flag = residue.id[0]
                resname = residue.get_resname().upper().strip()
                if res_flag == " ":
                    std_count += 1
                    for atom in residue.get_atoms():
                        if atom.element not in ("H", "D"):
                            protein_coords.append(atom.coord)
                elif resname not in ignored_het:
                    coords_list = [atom.coord for atom in residue.get_atoms()]
                    if len(coords_list) >= 5:
                        het_map.setdefault(resname, []).extend(coords_list)

            if std_count > 0:
                if ch_id not in chains:
                    chains.append(ch_id)
                residue_counts[ch_id] = residue_counts.get(ch_id, 0) + std_count

            for h_name, h_coords in het_map.items():
                arr = np.array(h_coords)
                c = np.mean(arr, axis=0)
                sp = np.maximum((np.max(arr, axis=0) - np.min(arr, axis=0)) + 12.0, 20.0)
                sp = np.minimum(sp, 40.0)
                heterogens.append({
                    "resname": h_name,
                    "chain": ch_id,
                    "atom_count": len(h_coords),
                    "center": (round(float(c[0]), 3), round(float(c[1]), 3), round(float(c[2]), 3)),
                    "size": (round(float(sp[0]), 3), round(float(sp[1]), 3), round(float(sp[2]), 3)),
                })
        break

    if protein_coords:
        p_arr = np.array(protein_coords)
        p_center = np.mean(p_arr, axis=0)
        p_span = np.clip((np.max(p_arr, axis=0) - np.min(p_arr, axis=0)) * 0.65, 22.0, 45.0)
        default_center = (round(float(p_center[0]), 3), round(float(p_center[1]), 3), round(float(p_center[2]), 3))
        default_size = (round(float(p_span[0]), 3), round(float(p_span[1]), 3), round(float(p_span[2]), 3))
    else:
        default_center = (0.0, 0.0, 0.0)
        default_size = (24.0, 24.0, 24.0)

    return {
        "chains": chains or ["A"],
        "residue_counts": residue_counts,
        "heterogens": heterogens,
        "default_center": default_center,
        "default_size": default_size,
    }


def compute_pdbqt_center_size(pdbqt_path: str) -> Dict[str, Tuple[float, float, float]]:
    """Compute bounding center and suggested search dimensions from any PDB/PDBQT receptor file."""
    coords = []
    for line in Path(pdbqt_path).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("ATOM  "):
            try:
                coords.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
            except (ValueError, IndexError):
                continue
    if not coords:
        return {"center": (0.0, 0.0, 0.0), "size": (24.0, 24.0, 24.0)}
    arr = np.array(coords)
    c = np.mean(arr, axis=0)
    sp = np.clip((np.max(arr, axis=0) - np.min(arr, axis=0)) * 0.65, 22.0, 45.0)
    return {
        "center": (round(float(c[0]), 3), round(float(c[1]), 3), round(float(c[2]), 3)),
        "size": (round(float(sp[0]), 3), round(float(sp[1]), 3), round(float(sp[2]), 3)),
    }
