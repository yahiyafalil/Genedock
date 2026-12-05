"""
Unit Tests for Guided Research Wizard (Zero-to-Dock)
"""

import unittest
from pathlib import Path
from guided_wizard_view import GUIDED_HYPOTHESES


class TestGuidedWizard(unittest.TestCase):

    def test_guided_hypotheses_definitions(self):
        self.assertIn("c-Abl_Imatinib", GUIDED_HYPOTHESES)
        self.assertIn("COX2_Ibuprofen", GUIDED_HYPOTHESES)
        self.assertIn("EGFR_T790M_Gefitinib", GUIDED_HYPOTHESES)
        self.assertIn("DPP4_Sitagliptin", GUIDED_HYPOTHESES)

        for key, case in GUIDED_HYPOTHESES.items():
            self.assertIn("title", case)
            self.assertIn("target_name", case)
            self.assertIn("ligand_name", case)
            self.assertIn("pdb_id", case)
            self.assertIn("question", case)
            self.assertIn("receptor_pdbqt", case)
            self.assertIn("receptor_clean", case)
            self.assertIn("ligand_pdbqt", case)
            self.assertIn("center", case)
            self.assertIn("size", case)
            self.assertIn("key_residues", case)

            # Check coordinate dimensions
            self.assertEqual(len(case["center"]), 3)
            self.assertEqual(len(case["size"]), 3)

            # Check asset file existence
            rec_p = Path(case["receptor_pdbqt"])
            rec_c = Path(case["receptor_clean"])
            lig_p = Path(case["ligand_pdbqt"])

            self.assertTrue(rec_p.exists(), f"Receptor PDBQT missing for {key}: {rec_p}")
            self.assertTrue(rec_c.exists(), f"Receptor clean PDB missing for {key}: {rec_c}")
            self.assertTrue(lig_p.exists(), f"Ligand PDBQT missing for {key}: {lig_p}")


if __name__ == "__main__":
    unittest.main()
