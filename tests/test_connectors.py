"""
Integration and unit tests for scientific data connectors (PubChem & RCSB PDB).
"""

import unittest
import socket
from pathlib import Path

from connectors.pubchem import (
    search_compound_by_name,
    fetch_compound_properties,
    fetch_compound,
)
from connectors.rcsb import (
    fetch_structure_metadata,
    fetch_structure,
)
from database.db import save_entity, get_saved_entities


def is_internet_available() -> bool:
    """Check if external internet is reachable for live connector queries."""
    try:
        s = socket.create_connection(("pubchem.ncbi.nlm.nih.gov", 443), timeout=2.0)
        s.close()
        return True
    except OSError:
        return False


class TestConnectors(unittest.TestCase):

    def setUp(self):
        self.online = is_internet_available()

    def test_pubchem_search_imatinib(self):
        """Test searching PubChem for Imatinib (STI-571)."""
        if not self.online:
            self.skipTest("External internet connection is not available (offline environment).")
        cids = search_compound_by_name("Imatinib")
        self.assertGreater(len(cids), 0)
        self.assertEqual(cids[0], 5291, "Expected CID 5291 for Imatinib")

    def test_pubchem_fetch_properties(self):
        """Test fetching computed properties for Imatinib (CID 5291)."""
        if not self.online:
            self.skipTest("External internet connection is not available (offline environment).")
        props = fetch_compound_properties(5291)
        self.assertEqual(props.get("MolecularFormula"), "C29H31N7O")
        self.assertAlmostEqual(float(props.get("MolecularWeight")), 493.6, delta=0.5)
        self.assertTrue("CanonicalSMILES" in props or "SMILES" in props)

    def test_pubchem_fetch_compound(self):
        """Test full high-level fetch of Gefitinib."""
        if not self.online:
            self.skipTest("External internet connection is not available (offline environment).")
        data = fetch_compound("Gefitinib", save_local=True)
        self.assertEqual(data["cid"], 123631)
        self.assertEqual(data["formula"], "C22H24ClFN4O3")
        self.assertTrue(Path(data["local_path"]).exists())
        self.assertIn("pubchem.ncbi.nlm.nih.gov", data["source_url"])

    def test_rcsb_fetch_1iep(self):
        """Test fetching the primary validation case PDB 1IEP (c-Abl kinase with Imatinib)."""
        if not self.online:
            self.skipTest("External internet connection is not available (offline environment).")
        data = fetch_structure("1IEP", save_local=True)
        self.assertEqual(data["pdb_id"], "1IEP")
        self.assertIn("ABL", data["title"].upper())
        self.assertAlmostEqual(data["resolution"], 2.10, delta=0.1)
        # Check that crystallographic ligand STI (imatinib) is among bound ligands
        self.assertIn("STI", data["bound_ligands"], "Expected STI (imatinib) in 1IEP ligands.")
        self.assertTrue(Path(data["local_path"]).exists())
        self.assertIn("rcsb.org", data["source_url"])

    def test_save_and_retrieve_entity(self):
        """Test recording saved entity provenance in the database (Offline Unit Test)."""

        entity_id = save_entity(
            entity_type="compound",
            identifier="5291",
            name="Imatinib",
            source_url="https://pubchem.ncbi.nlm.nih.gov/compound/5291",
            local_path="data/ligands/imatinib.sdf",
            metadata={"formula": "C29H31N7O", "target": "c-Abl"}
        )
        self.assertGreater(entity_id, 0)
        entities = get_saved_entities("compound")
        self.assertGreater(len(entities), 0)
        self.assertEqual(entities[0]["name"], "Imatinib")


if __name__ == "__main__":
    unittest.main()
