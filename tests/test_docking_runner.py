"""
Integration test for docking execution and manifest generation.
"""

import unittest
from pathlib import Path
from docking.docking_runner import execute_docking_job
from core.config import DATA_DIR, RESULTS_DIR


class TestDockingRunner(unittest.TestCase):

    def test_execute_docking_job(self):
        """Test running a fast docking job with Vina and verifying manifest generation."""
        rec_path = DATA_DIR / "egfr_t790m_final.pdbqt"
        lig_path = DATA_DIR / "gefitinib.pdbqt"

        if not rec_path.exists() or not lig_path.exists():
            self.skipTest("Required PDBQT input files not present for docking test.")

        result = execute_docking_job(
            receptor_path=str(rec_path),
            ligand_path=str(lig_path),
            center=(4.770, 3.655, 17.109),
            size=(20.0, 20.0, 20.0),
            exhaustiveness=1,  # fast test
            num_modes=3,
            target_name="EGFR T790M",
            ligand_name="Gefitinib",
            notes="Fast integration test"
        )

        self.assertTrue(result["success"])
        self.assertGreater(len(result["scores"]), 0)
        self.assertTrue(Path(result["output_file"]).exists())
        self.assertTrue(Path(result["manifest_file"]).exists())

        # Check manifest contents
        manifest = result["manifest"]
        self.assertEqual(manifest["target_name"], "EGFR T790M")
        self.assertEqual(manifest["software"]["engine"], "AutoDock Vina")
        self.assertEqual(manifest["parameters"]["exhaustiveness"], 1)


if __name__ == "__main__":
    unittest.main()
