"""
PubChem Connector
Official REST API integration for chemical compound retrieval and property extraction.
API Docs: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import requests

from core.config import LIGANDS_DIR


PUBCHEM_BASE_URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"


def search_compound_by_name(name: str) -> List[int]:
    """
    Search PubChem for compounds matching a common name or synonym.
    Returns a list of matching CIDs (up to 5).
    """
    cleaned_name = name.strip()
    if not cleaned_name:
        return []

    url = f"{PUBCHEM_BASE_URL}/compound/name/{requests.utils.quote(cleaned_name)}/cids/JSON"
    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 404:
            return []
        response.raise_for_status()
        data = response.json()
        cids = data.get("IdentifierList", {}).get("CID", [])
        return cids[:5]
    except Exception as e:
        raise RuntimeError(f"PubChem search failed for '{name}': {str(e)}") from e


def fetch_compound_properties(cid: int) -> Dict[str, Any]:
    """
    Fetch computed physicochemical properties from PubChem for a given CID.
    """
    properties = (
        "MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,"
        "InChIKey,IUPACName,XLogP,TPSA,HBondDonorCount,HBondAcceptorCount,"
        "RotatableBondCount,HeavyAtomCount"
    )
    url = f"{PUBCHEM_BASE_URL}/compound/cid/{cid}/property/{properties}/JSON"

    response = requests.get(url, timeout=15)
    response.raise_for_status()
    data = response.json()

    props_list = data.get("PropertyTable", {}).get("Properties", [])
    if not props_list:
        raise ValueError(f"No properties returned for PubChem CID {cid}")

    return props_list[0]


def fetch_compound_sdf(cid: int, prefer_3d: bool = True) -> str:
    """
    Download SDF structure for a CID.
    Attempts 3D conformer first; falls back to 2D if 3D is unavailable.
    """
    if prefer_3d:
        url_3d = f"{PUBCHEM_BASE_URL}/compound/cid/{cid}/SDF?record_type=3d"
        try:
            r = requests.get(url_3d, timeout=20)
            if r.status_code == 200 and "M  END" in r.text:
                return r.text
        except requests.RequestException:
            pass

    # Fallback to 2D SDF
    url_2d = f"{PUBCHEM_BASE_URL}/compound/cid/{cid}/SDF"
    r = requests.get(url_2d, timeout=20)
    r.raise_for_status()
    if "M  END" not in r.text:
        raise ValueError(f"Downloaded SDF for CID {cid} does not contain valid molecular data.")
    return r.text


def fetch_compound(
    identifier: str,
    save_local: bool = True
) -> Dict[str, Any]:
    """
    High-level fetch function for a compound by name or CID.
    Downloads properties and 3D/2D SDF, optionally saving to data/ligands/.
    """
    identifier_str = str(identifier).strip()
    if identifier_str.isdigit():
        cid = int(identifier_str)
    else:
        cids = search_compound_by_name(identifier_str)
        if not cids:
            raise ValueError(f"No PubChem compound found for name '{identifier}'")
        cid = cids[0]

    props = fetch_compound_properties(cid)
    sdf_text = fetch_compound_sdf(cid, prefer_3d=True)

    local_path = None
    if save_local:
        # Determine a safe filename
        name_part = identifier_str.lower().replace(" ", "_").replace("/", "_")
        if not name_part.isalnum():
            name_part = f"cid_{cid}"
        filename = f"{name_part}.sdf"
        local_file = LIGANDS_DIR / filename
        local_file.write_text(sdf_text, encoding="utf-8")
        local_path = str(local_file)

    source_url = f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}"
    retrieval_date = datetime.now().isoformat()

    smiles = props.get("CanonicalSMILES") or props.get("SMILES", "")
    iso_smiles = props.get("IsomericSMILES") or smiles

    return {
        "cid": cid,
        "name": identifier_str,
        "iupac_name": props.get("IUPACName", ""),
        "formula": props.get("MolecularFormula", ""),
        "molecular_weight": float(props.get("MolecularWeight", 0.0)),
        "smiles": smiles,
        "isomeric_smiles": iso_smiles,
        "inchikey": props.get("InChIKey", ""),
        "xlogp": float(props["XLogP"]) if "XLogP" in props else None,
        "tpsa": float(props["TPSA"]) if "TPSA" in props else None,
        "hbd": int(props.get("HBondDonorCount", 0)),
        "hba": int(props.get("HBondAcceptorCount", 0)),
        "rotatable_bonds": int(props.get("RotatableBondCount", 0)),
        "heavy_atoms": int(props.get("HeavyAtomCount", 0)),
        "local_path": local_path,
        "sdf_content": sdf_text,
        "source_url": source_url,
        "retrieved_at": retrieval_date
    }
