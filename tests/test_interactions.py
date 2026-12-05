"""
Unit tests for interaction analysis module.
"""

import unittest
from pathlib import Path
from analysis.interactions import analyze_interactions, contacts_to_dataframe
from core.config import DATA_DIR


class TestInteractions(unittest.TestCase):

    def test_analyze_interactions_egfr(self):
        """Verify dynamic residue interaction analysis on existing EGFR data."""
        protein_path = DATA_DIR / "2JIV_minimized.pdb"
        ligand_path = DATA_DIR / "docked_poses_final.pdbqt"

        if not protein_path.exists() or not ligand_path.exists():
            self.skipTest("EGFR data files not found for integration test.")

        result = analyze_interactions(
            protein_pdb_path=str(protein_path),
            ligand_pdbqt_path=str(ligand_path),
            cutoff_distance=4.0,
            target_name="EGFR T790M",
            ligand_name="Gefitinib"
        )

        self.assertGreater(result.total_nearby_residues, 0)
        self.assertGreater(len(result.contacts), 0)

        # Check if MET 790 or ASP 855 is among nearby residues
        res_numbers = [c.number for c in result.contacts]
        self.assertIn(790, res_numbers, "Expected MET 790 in binding site contacts.")

        # Test dataframe conversion
        df = contacts_to_dataframe(result)
        self.assertEqual(len(df), result.total_nearby_residues)
        self.assertIn("Interaction Type", df.columns)


if __name__ == "__main__":
    unittest.main()
