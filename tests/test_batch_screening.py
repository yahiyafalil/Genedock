"""
Unit Tests for GeneDock Batch Library Screening & Leaderboard Module
Verifies parsing of SMILES libraries, curated panels, PDBQT preparation,
Vina execution, ranking logic, and CSV/JSON manifest generation.
"""

import unittest
from pathlib import Path
import pandas as pd

from analysis.batch_screener import (
    CURATED_LIBRARIES,
    SCREENING_TARGET_PRESETS,
    parse_custom_smiles_library,
    ensure_compound_pdbqt,
    run_batch_screening
)


class TestBatchScreening(unittest.TestCase):

    def test_curated_libraries_structure(self):
        """Verify standard drug discovery libraries contain expected compounds and metadata."""
        self.assertIn("EGFR_KINASE", CURATED_LIBRARIES)
        self.assertIn("COX_NSAIDS", CURATED_LIBRARIES)
        self.assertIn("ABL_KINASE", CURATED_LIBRARIES)
        self.assertIn("DIABETES_GLP1", CURATED_LIBRARIES)

        egfr_compounds = [c["name"] for c in CURATED_LIBRARIES["EGFR_KINASE"]["compounds"]]
        self.assertIn("Gefitinib", egfr_compounds)
        self.assertIn("Osimertinib", egfr_compounds)

        cox_compounds = [c["name"] for c in CURATED_LIBRARIES["COX_NSAIDS"]["compounds"]]
        self.assertIn("Ibuprofen", cox_compounds)

        diab_compounds = [c["name"] for c in CURATED_LIBRARIES["DIABETES_GLP1"]["compounds"]]
        self.assertIn("Sitagliptin", diab_compounds)
        self.assertIn("Metformin_Negative_Control", diab_compounds)

    def test_target_presets_structure(self):
        """Verify standard target presets have complete coordinate grids and files."""
        self.assertIn("DPP4", SCREENING_TARGET_PRESETS)
        for key, target in SCREENING_TARGET_PRESETS.items():
            self.assertIn("target_name", target)
            self.assertIn("receptor_pdbqt", target)
            self.assertIn("receptor_clean", target)
            self.assertEqual(len(target["center"]), 3)
            self.assertEqual(len(target["size"]), 3)

    def test_parse_custom_smiles_library(self):
        """Test parsing of various custom text formats."""
        raw_text = """
        # Test Library Header
        Aspirin, CC(=O)Oc1ccccc1C(=O)O
        CC(C)Cc1ccc(cc1)C(C)C(=O)O, Ibuprofen
        c1ccccc1
        """
        parsed = parse_custom_smiles_library(raw_text)
        self.assertEqual(len(parsed), 3)

        self.assertEqual(parsed[0]["name"], "Aspirin")
        self.assertIn("C(=O)O", parsed[0]["smiles"])

        # Reversed format check
        self.assertEqual(parsed[1]["name"], "Ibuprofen")
        self.assertIn("CC(C)Cc1ccc", parsed[1]["smiles"])

        # Bare smiles auto-name check
        self.assertEqual(parsed[2]["name"], "Compound_3")
        self.assertEqual(parsed[2]["smiles"], "c1ccccc1")

    def test_ensure_compound_pdbqt_generation(self):
        """Test automatic 3D embedding and PDBQT creation from SMILES."""
        test_comp = {
            "name": "Acetaminophen",
            "smiles": "CC(=O)Nc1ccc(O)cc1",
            "pdbqt_path": None
        }
        out_pdbqt = ensure_compound_pdbqt(test_comp)
        self.assertTrue(Path(out_pdbqt).exists())
        self.assertGreater(Path(out_pdbqt).stat().st_size, 200)

    def test_run_batch_screening_execution(self):
        """Test running an actual fast batch docking calculation with 2 compounds."""
        target = SCREENING_TARGET_PRESETS["CABL"]

        # Run with 2 lightweight compounds at exhaustiveness=1 for test speed
        mini_library = [
            {
                "name": "Imatinib",
                "smiles": "Cc1ccc(cc1Nc2nccc(n2)c3cccnc3)NC(=O)c4ccc(cc4)CN5CCN(CC5)C",
                "pdbqt_path": target["receptor_pdbqt"].replace("1IEP_receptor.pdbqt", "imatinib.pdbqt"),
                "generation": "1st-Gen TKI"
            },
            {
                "name": "Aspirin_Probe",
                "smiles": "CC(=O)Oc1ccccc1C(=O)O",
                "pdbqt_path": None,
                "generation": "Control"
            }
        ]

        progress_calls = []
        def track_progress(cur, total, name):
            progress_calls.append((cur, total, name))

        result = run_batch_screening(
            receptor_pdbqt=target["receptor_pdbqt"],
            receptor_clean=target["receptor_clean"],
            target_name=target["target_name"],
            center=target["center"],
            size=(18.0, 18.0, 18.0),
            library=mini_library,
            exhaustiveness=1,
            num_modes=2,
            target_gatekeeper="Thr 315",
            progress_callback=track_progress
        )

        self.assertIn("job_id", result)
        self.assertIn("leaderboard_df", result)
        df = result["leaderboard_df"]
        self.assertEqual(len(df), 2)

        # Ensure leaderboard is sorted by predicted score (ascending / more negative first)
        scores = df["Predicted Score (kcal/mol)"].tolist()
        self.assertLessEqual(scores[0], scores[1])

        # Verify progress tracking
        self.assertEqual(len(progress_calls), 2)
        self.assertEqual(progress_calls[0][0], 1)
        self.assertEqual(progress_calls[1][0], 2)

        # Verify manifest files created on disk
        self.assertTrue(Path(result["csv_path"]).exists())
        self.assertTrue(Path(result["manifest_path"]).exists())


if __name__ == "__main__":
    unittest.main()
