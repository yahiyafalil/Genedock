"""
Unit Tests for Scientific Validation (4PH9) and Drug Resistance Screening Panel
"""

import unittest
from pathlib import Path

from docking.validation import run_4ph9_validation_benchmark
from analysis.resistance_panel import get_resistance_panel_summary, RESISTANCE_PANEL_PRESETS


class TestValidationAndResistance(unittest.TestCase):

    def test_run_4ph9_validation_benchmark(self):
        res = run_4ph9_validation_benchmark(exhaustiveness=4, num_modes=5)
        self.assertIn("benchmark", res)
        self.assertIn("4PH9", res["benchmark"])
        self.assertIn("poses", res)
        self.assertGreater(len(res["poses"]), 0)
        min_rmsd = min(p["heavy_atom_rmsd"] for p in res["poses"])
        self.assertLess(min_rmsd, 2.0, "Docking search should reproduce experimental crystal pose within 2.0 Å.")
        self.assertIn("conformational_rmsd", res["poses"][0])
        self.assertTrue(Path(res["docked_output_path"]).exists())
        self.assertTrue(Path(res["report_markdown_path"]).exists())

    def test_resistance_panel_summary(self):
        summary = get_resistance_panel_summary()
        self.assertIn("records", summary)
        records = summary["records"]
        self.assertGreaterEqual(len(records), 6, "Panel should contain at least 6 complexes (2 targets x 3 ligands).")

        t790m_gefitinib = next(
            (r for r in records if r["target_key"] == "EGFR_T790M" and "Gefitinib" in r["ligand_name"]),
            None
        )
        self.assertIsNotNone(t790m_gefitinib)
        self.assertIsNotNone(t790m_gefitinib["gatekeeper_distance_A"])
        # Gatekeeper distance in T790M should reflect close steric proximity (< 4.0 Å)
        self.assertLess(t790m_gefitinib["gatekeeper_distance_A"], 4.0)

        # Verify WT gatekeeper residue is checked using 1M17 numbering (766)
        wt_gefitinib = next(
            (r for r in records if r["target_key"] == "EGFR_WT" and "Gefitinib" in r["ligand_name"]),
            None
        )
        self.assertIsNotNone(wt_gefitinib)
        self.assertEqual(wt_gefitinib.get("gatekeeper_resnum"), 766)



if __name__ == "__main__":
    unittest.main()
