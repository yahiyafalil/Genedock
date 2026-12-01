"""
GeneDock Receptor Preparation Module
Cleans crystallographic structures, extracts crystallographic reference ligands,
and generates charge-assigned PDBQT files using Meeko's mk_prepare_receptor.
"""

from pathlib import Path
from typing import Optional, Dict, Any, Tuple, List
import subprocess
import sys
import shutil

from Bio.PDB import PDBParser, PDBIO, Select
from Bio.PDB.Polypeptide import is_aa

from core.config import PREPARED_DIR, BASE_DIR


class TargetChainStandardResidues(Select):
    """Select only standard amino acid residues for the specified chain, excluding waters and heterogens,
    optionally retaining specified essential cofactors (e.g. NAD, FAD, HEM)."""
    def __init__(self, target_chain: str = "A", keep_heterogens: Optional[List[str]] = None):
        self.target_chain = target_chain.upper()
        self.keep_heterogens = [h.upper().strip() for h in keep_heterogens] if keep_heterogens else []

    def accept_chain(self, chain):
        return chain.id.upper() == self.target_chain

    def accept_residue(self, residue):
        resname = residue.get_resname().upper().strip()
        if self.keep_heterogens and resname in self.keep_heterogens:
            return True
        # Exclude waters and heterogens
        res_id = residue.id
        if res_id[0] != " ":
            return False
        return is_aa(residue, standard=True)

    def accept_atom(self, atom):
        # Keep non-hydrogen atoms or polar hydrogens
        return True


class BoundLigandSelect(Select):
    """Select atoms belonging to a specific heterogen / bound ligand."""
    def __init__(self, ligand_resname: str, chain: Optional[str] = None):
        self.ligand_resname = ligand_resname.upper().strip()
        self.chain = chain.upper().strip() if chain else None

    def accept_chain(self, chain):
        if self.chain:
            return chain.id.upper() == self.chain
        return True

    def accept_residue(self, residue):
        return residue.get_resname().upper().strip() == self.ligand_resname

    def accept_atom(self, atom):
        return True


def clean_protein_pdb(
    pdb_path: str,
    target_chain: str = "A",
    output_path: Optional[str] = None,
    keep_heterogens: Optional[List[str]] = None
) -> Path:
    """
    Extract standard amino acid residues for a given chain from a PDB file.
    Removes solvent waters, crystallization buffers, and heterogens, optionally
    retaining essential catalytic cofactors (e.g. NAD).
    """
    in_file = Path(pdb_path)
    if not in_file.exists():
        raise FileNotFoundError(f"Protein PDB file not found: {pdb_path}")

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("protein", str(in_file))

    out_file = Path(output_path) if output_path else (PREPARED_DIR / f"{in_file.stem}_clean_chain{target_chain}.pdb")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    io = PDBIO()
    io.set_structure(structure)
    io.save(str(out_file), TargetChainStandardResidues(target_chain=target_chain, keep_heterogens=keep_heterogens))

    return out_file


def extract_crystallographic_ligand(
    pdb_path: str,
    ligand_resname: str = "STI",
    target_chain: Optional[str] = "A",
    output_path: Optional[str] = None
) -> Optional[Path]:
    """
    Extract a bound crystallographic ligand from a PDB file.
    Saves as a separate PDB file for redocking validation and RMSD benchmarking.
    """
    in_file = Path(pdb_path)
    if not in_file.exists():
        raise FileNotFoundError(f"Protein PDB file not found: {pdb_path}")

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("complex", str(in_file))

    out_file = Path(output_path) if output_path else (PREPARED_DIR / f"{in_file.stem}_{ligand_resname}_crystallographic.pdb")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    io = PDBIO()
    io.set_structure(structure)
    io.save(str(out_file), BoundLigandSelect(ligand_resname=ligand_resname, chain=target_chain))

    if out_file.stat().st_size == 0 or len(out_file.read_text().strip()) == 0:
        if out_file.exists():
            out_file.unlink()
        return None

    return out_file


def prepare_receptor_pdbqt(
    clean_pdb_path: str,
    output_pdbqt_path: Optional[str] = None
) -> Path:
    """
    Convert a cleaned protein PDB file into a receptor PDBQT file using Meeko's mk_prepare_receptor.
    """
    in_file = Path(clean_pdb_path)
    if not in_file.exists():
        raise FileNotFoundError(f"Clean PDB file not found: {clean_pdb_path}")

    stem = in_file.stem
    out_file = Path(output_pdbqt_path) if output_pdbqt_path else (PREPARED_DIR / f"{stem}.pdbqt")
    out_file.parent.mkdir(parents=True, exist_ok=True)

    # Locate mk_prepare_receptor in .venv/Scripts/ or system PATH
    venv_mk = BASE_DIR / ".venv" / "Scripts" / "mk_prepare_receptor.exe"
    mk_exe = str(venv_mk) if venv_mk.exists() else (shutil.which("mk_prepare_receptor") or "mk_prepare_receptor")

    cmd = [
        mk_exe,
        "--read_pdb", str(in_file),
        "-p", str(out_file),
        "-x",
        "--forgive_extra_bonds",
        "--default_altloc", "A"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if not out_file.exists() or out_file.stat().st_size == 0:
        raise RuntimeError(
            f"mk_prepare_receptor failed to produce valid PDBQT:\n"
            f"STDOUT: {result.stdout}\nSTDERR: {result.stderr}"
        )

    return out_file
