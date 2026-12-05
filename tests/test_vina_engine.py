"""
Unit tests for AutoDock Vina engine adapter.
"""

import unittest
from pathlib import Path
from docking.vina_engine import find_vina_executable, parse_vina_scores


class TestVinaEngine(unittest.TestCase):

    def test_find_vina_executable(self):
        """Verify that the Vina binary is found on disk."""
        exe = find_vina_executable()
        self.assertTrue(exe.exists(), f"Vina executable not found at {exe}")
        self.assertTrue(exe.name.lower().endswith(".exe"))

    def test_parse_vina_scores(self):
        """Verify that binding affinities are parsed correctly from PDBQT remarks."""
        sample_pdbqt = """
MODEL 1
REMARK VINA RESULT:    -7.854      0.000      0.000
ATOM      1  N   LIG A   1      10.000  10.000  10.000  1.00  0.00           N
ENDMDL
MODEL 2
REMARK VINA RESULT:    -7.120      1.520      2.140
ATOM      1  N   LIG A   1      10.200  10.100  10.300  1.00  0.00           N
ENDMDL
        """
        scores = parse_vina_scores(sample_pdbqt)
        self.assertEqual(scores, [-7.854, -7.120])


if __name__ == "__main__":
    unittest.main()
