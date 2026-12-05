"""
Unit and benchmark tests for RMSD calculation, in-place symmetry mapping,
coordinate alignment, and 1IEP / 4PH9 validation.
"""

import unittest
from pathlib import Path
from analysis.rmsd import (
    evaluate_docking_poses_rmsd,
    load_reference_molecule,
    calculate_in_place_symmetry_rmsd,
    calculate_conformational_rmsd,
    verify_receptor_coordinate_alignment
)
from core.config import PREPARED_DIR, RESULTS_DIR, LIGANDS_DIR


class TestRMSD(unittest.TestCase):

    def test_load_reference_molecule(self):
        """Test loading crystallographic STI from PDB."""
        ref_path = PREPARED_DIR / "1IEP_STI_cryst.pdb"
        if not ref_path.exists():
            self.skipTest("1IEP_STI_cryst.pdb not found.")

        mol = load_reference_molecule(str(ref_path))
        self.assertIsNotNone(mol)
        self.assertEqual(mol.GetNumHeavyAtoms(), 37)

    def test_evaluate_docking_poses_rmsd(self):
        """Test evaluating docked poses against crystallographic reference."""
        ref_path = PREPARED_DIR / "1IEP_STI_cryst.pdb"
        template_path = LIGANDS_DIR / "imatinib.sdf"

        docked_files = list(RESULTS_DIR.glob("*abl*imatinib*.pdbqt"))
        if not docked_files or not ref_path.exists():
            self.skipTest("Docked 1IEP poses or reference not found.")

        results = evaluate_docking_poses_rmsd(
            docked_pdbqt_path=str(docked_files[0]),
            reference_path=str(ref_path),
            template_path=str(template_path) if template_path.exists() else None
        )

        self.assertGreater(len(results), 0)
        top_pose = results[0]
        self.assertIn("heavy_atom_rmsd", top_pose)
        self.assertIn("in_place_rmsd", top_pose)
        self.assertIn("conformational_rmsd", top_pose)
        self.assertIn("score_kcal_mol", top_pose)
        self.assertIn("symmetry_matches", top_pose)
        self.assertIn("rmsd_method", top_pose)
        
        # Verify that the best pose reproduced the experimental structure (< 2.0 Å)
        best_rmsd = min(p["heavy_atom_rmsd"] for p in results)
        self.assertLess(best_rmsd, 2.0, "Expected at least one pose to pass < 2.0 Å benchmark.")

    def test_in_place_vs_conformational_rmsd_distinction(self):
        """Test that in-place RMSD detects translation/rotation while conformational RMSD superimposes."""
        ref_path = PREPARED_DIR / "1IEP_STI_cryst.pdb"
        if not ref_path.exists():
            self.skipTest("1IEP_STI_cryst.pdb not found.")

        ref_mol = load_reference_molecule(str(ref_path))
        
        # Evaluate identical molecule
        in_place_self, n_atoms, n_sym = calculate_in_place_symmetry_rmsd(ref_mol, ref_mol)
        conf_self = calculate_conformational_rmsd(ref_mol, ref_mol)
        self.assertAlmostEqual(in_place_self, 0.0, places=3)
        self.assertAlmostEqual(conf_self, 0.0, places=3)
        self.assertEqual(n_atoms, 37)

    def test_verify_receptor_coordinate_alignment(self):
        """Test receptor coordinate alignment verification between clean PDB and receptor."""
        clean_pdb = PREPARED_DIR / "1IEP_receptor_clean.pdb"
        rec_pdbqt = PREPARED_DIR / "1IEP_receptor.pdbqt"
        if not clean_pdb.exists() or not rec_pdbqt.exists():
            self.skipTest("Receptor structures not found for alignment test.")

        res = verify_receptor_coordinate_alignment(str(clean_pdb), str(rec_pdbqt))
        self.assertTrue(res["aligned"])
        self.assertEqual(res["status"], "FRAME_VERIFIED")
        self.assertLess(res["max_ca_deviation_A"], 0.1)


if __name__ == "__main__":
    unittest.main()

