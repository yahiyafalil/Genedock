"""
Unit tests for database module.
"""

import unittest
import tempfile
import os
from pathlib import Path
from database.db import init_db, record_docking_run, get_recent_runs


class TestDatabase(unittest.TestCase):

    def test_record_and_retrieve_run(self):
        """Test recording and retrieving a docking run."""
        run_id = record_docking_run(
            target_name="TestReceptor",
            ligand_name="TestLigand",
            receptor_file="test_rec.pdbqt",
            ligand_file="test_lig.pdbqt",
            output_file="test_out.pdbqt",
            center=(1.0, 2.0, 3.0),
            size=(20.0, 20.0, 20.0),
            exhaustiveness=8,
            num_modes=9,
            best_affinity=-8.5,
            scores=[-8.5, -8.1, -7.9],
            notes="Automated test run"
        )
        self.assertTrue(run_id.startswith("run_"))

        runs = get_recent_runs(limit=5)
        self.assertGreater(len(runs), 0)
        latest = runs[0]
        self.assertEqual(latest["target_name"], "TestReceptor")
        self.assertEqual(latest["best_affinity"], -8.5)
        self.assertEqual(latest["scores"], [-8.5, -8.1, -7.9])


if __name__ == "__main__":
    unittest.main()
