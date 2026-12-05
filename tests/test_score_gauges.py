"""
Unit Tests for Score Gauges & Scientific Interpretation Module
"""

import unittest
from analysis.score_gauges import (
    classify_docking_score,
    classify_rmsd_validation,
    classify_egfr_gatekeeper_steric_overlap,
    get_vdw_radius,
    DEFAULT_STRONG_SCORE_THRESHOLD,
    DEFAULT_MODERATE_SCORE_THRESHOLD
)


class TestScoreGauges(unittest.TestCase):

    def test_classify_docking_score_strong(self):
        res = classify_docking_score(-12.97, mode="beginner")
        self.assertEqual(res["status"], "STRONG")
        self.assertEqual(res["color_hex"], "#10b981")
        self.assertIn("simulation", res["explanation"].lower())
        self.assertIn("kd", res["disclaimer"].lower())

    def test_classify_docking_score_moderate(self):
        res = classify_docking_score(-7.30, mode="advanced")
        self.assertEqual(res["status"], "MODERATE")
        self.assertEqual(res["color_hex"], "#f59e0b")
        self.assertIn("empirical", res["explanation"].lower())

    def test_classify_docking_score_weak(self):
        res = classify_docking_score(-5.10, mode="beginner")
        self.assertEqual(res["status"], "WEAK")
        self.assertEqual(res["color_hex"], "#ef4444")

    def test_classify_docking_score_boundaries(self):
        # Exact strong threshold (-8.5)
        res_strong = classify_docking_score(-8.5)
        self.assertEqual(res_strong["status"], "STRONG")

        # Just above strong threshold (-8.49)
        res_mod = classify_docking_score(-8.49)
        self.assertEqual(res_mod["status"], "MODERATE")

        # Exact moderate threshold (-6.5)
        res_mod_exact = classify_docking_score(-6.5)
        self.assertEqual(res_mod_exact["status"], "MODERATE")

        # Just above moderate threshold (-6.49)
        res_weak = classify_docking_score(-6.49)
        self.assertEqual(res_weak["status"], "WEAK")

    def test_classify_docking_score_invalid_inputs(self):
        with self.assertRaises(TypeError):
            classify_docking_score("not_a_number")  # type: ignore

        with self.assertRaises(ValueError):
            # Strong threshold must be more negative than moderate
            classify_docking_score(-7.0, strong_threshold=-5.0, moderate_threshold=-6.0)

    def test_classify_rmsd_unavailable(self):
        # When reference is unavailable
        res_no_ref = classify_rmsd_validation(0.5, reference_available=False)
        self.assertEqual(res_no_ref["status"], "UNAVAILABLE")
        self.assertEqual(res_no_ref["category"], "Experimental validation unavailable")
        self.assertEqual(res_no_ref["color_hex"], "#6b7280")

        # When rmsd is None
        res_none = classify_rmsd_validation(None, reference_available=True)
        self.assertEqual(res_none["status"], "UNAVAILABLE")
        self.assertEqual(res_none["category"], "Experimental validation unavailable")

    def test_classify_rmsd_categories_and_boundaries(self):
        # High fidelity (<= 1.0)
        res_high = classify_rmsd_validation(0.30)
        self.assertEqual(res_high["status"], "HIGH_FIDELITY")
        self.assertEqual(res_high["color_hex"], "#10b981")
        self.assertTrue(res_high["benchmark_passed"])

        # Exact 1.0 Å boundary
        res_boundary_1 = classify_rmsd_validation(1.00)
        self.assertEqual(res_boundary_1["status"], "HIGH_FIDELITY")

        # Benchmark pass (1.0 < rmsd <= 2.0)
        res_pass = classify_rmsd_validation(1.01)
        self.assertEqual(res_pass["status"], "BENCHMARK_PASS")
        self.assertEqual(res_pass["color_hex"], "#f59e0b")
        self.assertTrue(res_pass["benchmark_passed"])

        # Exact 2.0 Å boundary
        res_boundary_2 = classify_rmsd_validation(2.00)
        self.assertEqual(res_boundary_2["status"], "BENCHMARK_PASS")

        # Divergent (> 2.0)
        res_div = classify_rmsd_validation(2.01)
        self.assertEqual(res_div["status"], "DIVERGENT")
        self.assertEqual(res_div["color_hex"], "#ef4444")
        self.assertFalse(res_div["benchmark_passed"])

    def test_classify_egfr_gatekeeper_steric_overlap(self):
        # Missing proximity
        res_none = classify_egfr_gatekeeper_steric_overlap(None)
        self.assertEqual(res_none["status"], "NO_PROXIMITY")

        # Carbon-Carbon (vdW sum = 1.70 + 1.70 = 3.40 Å)
        # Severe overlap: distance 2.80 Å -> overlap 0.60 Å > tolerance 0.35 Å
        res_clash = classify_egfr_gatekeeper_steric_overlap(2.80, "C", "C")
        self.assertEqual(res_clash["status"], "STERIC_OVERLAP")
        self.assertEqual(res_clash["color_hex"], "#ef4444")
        self.assertEqual(res_clash["vdw_sum"], 3.40)

        # Close vdW contact: distance 3.30 Å -> overlap 0.10 Å <= 0.35 Å
        res_contact = classify_egfr_gatekeeper_steric_overlap(3.30, "C", "C")
        self.assertEqual(res_contact["status"], "CLOSE_CONTACT")
        self.assertEqual(res_contact["color_hex"], "#f59e0b")

        # Clear distance: distance 4.20 Å -> overlap -0.80 Å
        res_clear = classify_egfr_gatekeeper_steric_overlap(4.20, "C", "C")
        self.assertEqual(res_clear["status"], "CLEARANCE")
        self.assertEqual(res_clear["color_hex"], "#10b981")


if __name__ == "__main__":
    unittest.main()
