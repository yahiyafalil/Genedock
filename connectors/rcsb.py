"""
RCSB PDB Connector
Official REST API integration for macromolecular structure retrieval and experimental metadata.
API Docs: https://www.rcsb.org/docs/programmatic-access/web-apis-overview
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import requests
import re

from core.config import PROTEINS_DIR
from Bio.PDB import PDBParser
from Bio.PDB.Polypeptide import is_aa


RCSB_DATA_URL = "https://data.rcsb.org/rest/v1/core/entry"
RCSB_FILE_URL = "https://files.rcsb.org/download"


def fetch_structure_metadata(pdb_id: str) -> Dict[str, Any]:
    """
    Fetch experimental metadata from RCSB REST API.
    Includes resolution, experimental method, deposition date, title, and organism.
    """
    pdb_clean = pdb_id.strip().upper()
    url = f"{RCSB_DATA_URL}/{pdb_clean}"

    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 404:
            raise ValueError(f"PDB ID '{pdb_clean}' not found in RCSB PDB.")
        response.raise_for_status()
        data = response.json()

        # Extract title
        title = data.get("struct", {}).get("title", "Unknown Title")

        # Extract experimental method
        exptl = data.get("exptl", [{}])
        method = exptl[0].get("method", "Unknown") if exptl else "Unknown"

        # Extract resolution
        entry_info = data.get("rcsb_entry_info", {})
        resolutions = entry_info.get("resolution_combined", [])
        resolution = resolutions[0] if resolutions else None

        # Extract dates
        deposit_date = data.get("rcsb_accession_info", {}).get("deposit_date", "")
        release_date = data.get("rcsb_accession_info", {}).get("initial_release_date", "")

        return {
            "pdb_id": pdb_clean,
            "title": title,
            "method": method,
            "resolution": resolution,
            "deposit_date": deposit_date,
            "release_date": release_date
        }
    except requests.RequestException as e:
        # Graceful fallback: return basic metadata dict
        return {
            "pdb_id": pdb_clean,
            "title": f"Structure {pdb_clean}",
            "method": "Not Available",
            "resolution": None,
            "deposit_date": "",
            "release_date": "",
            "warning": f"Metadata API query failed: {str(e)}"
        }


def download_pdb_file(pdb_id: str, save_dir: Optional[Path] = None) -> Path:
    """
    Download crystallographic PDB file from RCSB.
    Saves to data/proteins/<PDB_ID>.pdb.
    """
    pdb_clean = pdb_id.strip().upper()
    target_dir = save_dir or PROTEINS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    target_file = target_dir / f"{pdb_clean}.pdb"

    url = f"{RCSB_FILE_URL}/{pdb_clean}.pdb"
    response = requests.get(url, timeout=30)
    if response.status_code == 404:
        raise ValueError(f"PDB coordinate file for '{pdb_clean}' not found on RCSB servers.")
    response.raise_for_status()

    # Validate that it looks like a PDB file
    if "HEADER" not in response.text and "ATOM" not in response.text:
        raise ValueError(f"Downloaded content for '{pdb_clean}' is not a valid PDB file.")

    target_file.write_text(response.text, encoding="utf-8")
    return target_file


def parse_structure_details(pdb_path: Path) -> Dict[str, Any]:
    """
    Parse chains, residue counts, and bound ligands (heterogens) from PDB file.
    """
    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("complex", str(pdb_path))

    chains = []
    hetero_residues = set()

    for model in structure:
        for chain in model:
            aa_count = 0
            for residue in chain:
                res_id = residue.id
                # standard amino acid
                if is_aa(residue, standard=True):
                    aa_count += 1
                # heterogen (ligand / cofactor / ion)
                elif res_id[0].startswith("H_"):
                    het_name = residue.get_resname().strip()
                    # Filter out standard water molecules
                    if het_name not in ("HOH", "WAT", "DOD"):
                        hetero_residues.add(het_name)

            if aa_count > 0:
                chains.append({
                    "chain_id": chain.id,
                    "residue_count": aa_count
                })
        break  # examine first model

    return {
        "chains": chains,
        "bound_ligands": sorted(list(hetero_residues))
    }


def fetch_structure(
    pdb_id: str,
    save_local: bool = True
) -> Dict[str, Any]:
    """
    High-level fetch function for a macromolecular structure.
    Downloads metadata, downloads PDB coordinate file, and parses chains & bound ligands.
    """
    pdb_clean = pdb_id.strip().upper()
    if len(pdb_clean) != 4 or not pdb_clean.isalnum():
        raise ValueError(f"Invalid PDB ID '{pdb_id}'. PDB IDs must be 4 alphanumeric characters (e.g. 1IEP).")

    meta = fetch_structure_metadata(pdb_clean)
    saved_path = download_pdb_file(pdb_clean)
    details = parse_structure_details(saved_path)

    source_url = f"https://www.rcsb.org/structure/{pdb_clean}"
    retrieval_date = datetime.now().isoformat()

    return {
        "pdb_id": pdb_clean,
        "title": meta.get("title", ""),
        "method": meta.get("method", "Unknown"),
        "resolution": meta.get("resolution"),
        "deposit_date": meta.get("deposit_date", ""),
        "release_date": meta.get("release_date", ""),
        "chains": details["chains"],
        "bound_ligands": details["bound_ligands"],
        "local_path": str(saved_path),
        "source_url": source_url,
        "retrieved_at": retrieval_date
    }
