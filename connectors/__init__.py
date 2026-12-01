"""
GeneDock Scientific Connectors Package
"""
from connectors.pubchem import (
    fetch_compound,
    search_compound_by_name,
    fetch_compound_properties,
    fetch_compound_sdf,
)
from connectors.rcsb import (
    fetch_structure,
    fetch_structure_metadata,
    download_pdb_file,
    parse_structure_details,
)

__all__ = [
    "fetch_compound",
    "search_compound_by_name",
    "fetch_compound_properties",
    "fetch_compound_sdf",
    "fetch_structure",
    "fetch_structure_metadata",
    "download_pdb_file",
    "parse_structure_details",
]
