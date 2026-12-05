"""
Unit tests for molecular preparation and bounding box calculation modules.
"""

import unittest
from pathlib import Path
from docking.ligand_prep import prepare_ligand_from_sdf, prepare_ligand_from_smiles
from docking.protein_prep import clean_protein_pdb, extract_crystallographic_ligand
from docking.box_calculator import calculate_box_from_pdb_ligand, KNOWN_PRESETS
from core.config import DATA_DIR, PREPARED_DIR, PROTEINS_DIR


class TestPreparation(unittest.TestCase):

    def test_prepare_ligand_from_sdf(self):
        """Test Meeko ligand preparation from existing 3D SDF."""
        sdf_path = DATA_DIR / "gefitinib.sdf"
        if not sdf_path.exists():
            self.skipTest("gefitinib.sdf not found.")

        out_pdbqt, meta = prepare_ligand_from_sdf(str(sdf_path))
        self.assertTrue(out_pdbqt.exists())
        self.assertGreater(out_pdbqt.stat().st_size, 0)
        self.assertIn("suggested_center", meta)
        self.assertEqual(len(meta["suggested_center"]), 3)

    def test_prepare_ligand_from_smiles(self):
        """Test Meeko ligand preparation from SMILES."""
        smiles = "CC(=O)Oc1ccccc1C(=O)O"  # Aspirin
        out_pdbqt, meta = prepare_ligand_from_smiles(smiles, name="aspirin_test")
        self.assertTrue(out_pdbqt.exists())
        self.assertGreater(out_pdbqt.stat().st_size, 0)

    def test_clean_protein_pdb(self):
        """Test extracting standard residues for Chain A."""
        pdb_path = DATA_DIR / "2JIV.pdb"
        if not pdb_path.exists():
            self.skipTest("2JIV.pdb not found.")

        clean_out = clean_protein_pdb(str(pdb_path), target_chain="A")
        self.assertTrue(clean_out.exists())
        self.assertGreater(clean_out.stat().st_size, 0)

    def test_box_calculator_presets(self):
        """Verify known binding pocket presets."""
        self.assertIn("EGFR_T790M_Gefitinib", KNOWN_PRESETS)
        self.assertIn("cAbl_Imatinib_1IEP_ChainA", KNOWN_PRESETS)
        self.assertIn("DPP4_Sitagliptin_1X70_ChainA", KNOWN_PRESETS)
        egfr = KNOWN_PRESETS["EGFR_T790M_Gefitinib"]
        self.assertEqual(egfr["center"], (4.770, 3.655, 17.109))
        dpp4 = KNOWN_PRESETS["DPP4_Sitagliptin_1X70_ChainA"]
        self.assertEqual(dpp4["center"], (41.184, 51.045, 35.629))

    def test_extract_crystallographic_ligand_1iep(self):
        """Verify extracting STI from PDB 1IEP Chain A."""
        iep_path = PROTEINS_DIR / "1IEP.pdb"
        if not iep_path.exists():
            self.skipTest("1IEP.pdb not downloaded yet.")

        extracted = extract_crystallographic_ligand(str(iep_path), ligand_resname="STI", target_chain="A")
        self.assertIsNotNone(extracted)
        self.assertTrue(extracted.exists())


if __name__ == "__main__":
    unittest.main()
