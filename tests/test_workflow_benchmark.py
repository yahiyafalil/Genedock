"""
Unit Tests for Workflow Efficiency Benchmark Module
"""

import unittest
from pathlib import Path
from analysis.workflow_benchmark import (
    get_conventional_workflow_audit,
    get_benchmark_comparison_summary,
    run_pipeline_timing_benchmark,
)


class TestWorkflowBenchmark(unittest.TestCase):

    def test_get_conventional_workflow_audit(self):
        steps = get_conventional_workflow_audit()
        self.assertEqual(len(steps), 28, "Conventional workflow audit should contain exactly 28 standardized steps.")
        total_sec = sum(s["estimated_manual_sec"] for s in steps)
        self.assertGreater(total_sec, 2000, "Total manual time should reflect realistic lab protocol (~45 minutes).")

        first_step = steps[0]
        self.assertIn("step", first_step)
        self.assertIn("phase", first_step)
        self.assertIn("software", first_step)
        self.assertIn("action", first_step)
        self.assertIn("genedock_action", first_step)

    def test_get_benchmark_comparison_summary(self):
        summary = get_benchmark_comparison_summary(measured_genedock_time=20.0)
        self.assertIn("metrics", summary)
        m = summary["metrics"]

        self.assertEqual(m["distinct_software_applications"]["conventional"], 7)
        self.assertEqual(m["distinct_software_applications"]["genedock"], 1)
        self.assertEqual(m["manual_file_format_conversions"]["conventional"], 6)
        self.assertEqual(m["manual_file_format_conversions"]["genedock"], 0)
        self.assertEqual(m["manual_operational_touchpoints"]["conventional"], 28)
        self.assertEqual(m["manual_operational_touchpoints"]["genedock"], 3)

        speedup_str = m["total_elapsed_time_seconds"]["speedup_factor"]
        self.assertTrue(speedup_str.endswith("x"))
        self.assertIn("critical_human_error_points_eliminated", summary)
        self.assertGreaterEqual(len(summary["critical_human_error_points_eliminated"]), 5)

    def test_run_pipeline_timing_benchmark_live(self):
        # Run a fast timing benchmark with exhaustiveness=1, num_modes=2
        res = run_pipeline_timing_benchmark(
            target_pdb="1IEP",
            exhaustiveness=1,
            num_modes=2
        )
        self.assertIn("total_elapsed_seconds", res)
        self.assertGreater(res["total_elapsed_seconds"], 0)
        self.assertIn("phase_timings_seconds", res)
        timings = res["phase_timings_seconds"]

        self.assertIn("stage1_target_ingestion_sec", timings)
        self.assertIn("stage2_ligand_processing_sec", timings)
        self.assertIn("stage3_search_box_calc_sec", timings)
        self.assertIn("stage4_vina_docking_sec", timings)
        self.assertIn("stage5_interaction_calc_sec", timings)
        self.assertIn("stage6_svg_map_gen_sec", timings)
        self.assertIn("stage7_report_and_db_sec", timings)

        self.assertLess(res["best_affinity_kcal_mol"], 0)
        self.assertTrue(Path(res["output_pdbqt"]).exists())
        self.assertTrue(Path(res["report_html_path"]).exists())


if __name__ == "__main__":
    unittest.main()
