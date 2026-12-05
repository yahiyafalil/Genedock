"""
Unit Tests for GeneDock Student Lab Report & Pedagogical Protocol Generator
Verifies HTML notebook construction, target-specific discussion questions,
model answers, grading rubric, and file output.
"""

import unittest
from pathlib import Path

from core.models import ResidueContact
from analysis.student_report_generator import (
    generate_student_lab_report,
    TARGET_DISCUSSION_QUESTIONS,
    DEFAULT_QUESTIONS
)


class TestStudentReportGenerator(unittest.TestCase):

    def setUp(self):
        self.sample_contacts = [
            ResidueContact(
                residue="THR",
                number=315,
                chain="A",
                minimum_distance=2.85,
                interaction_type="Hydrogen Bond",
                closest_protein_atom="OG1",
                closest_ligand_atom="N3",
                color_hex="#0284c7"
            ),
            ResidueContact(
                residue="MET",
                number=318,
                chain="A",
                minimum_distance=3.42,
                interaction_type="Hydrophobic Contact",
                closest_protein_atom="CE",
                closest_ligand_atom="C12",
                color_hex="#d97706"
            )
        ]

    def test_cabl_1iep_student_report(self):
        """Test report generation for c-Abl / Imatinib (1IEP) with specific pedagogy."""
        rep = generate_student_lab_report(
            run_id="test_student_1iep",
            target_name="c-Abl Kinase",
            ligand_name="Imatinib",
            pdb_id="1IEP",
            ligand_id="STI",
            disease_context="Chronic Myeloid Leukemia (CML)",
            organism="Homo sapiens",
            docking_score=-11.40,
            all_scores=[-11.40, -10.90, -10.50],
            contacts=self.sample_contacts,
            box_center=(10.5, 20.2, 30.1),
            box_size=(20.0, 20.0, 20.0),
            exhaustiveness=8,
            student_name="Marie Curie",
            institution="Sorbonne University",
            notes="Observed strong fit in the DFG-out allosteric pocket."
        )

        self.assertIn("html_content", rep)
        self.assertIn("file_path", rep)
        html = rep["html_content"]

        # Verify Student & Institution headers
        self.assertIn("Marie Curie", html)
        self.assertIn("Sorbonne University", html)

        # Verify Target-specific questions for 1IEP
        self.assertIn("DFG-out inactive conformation", html)
        self.assertIn("Thr 315", html)
        self.assertIn("AutoDock Vina empirical score and an experimental equilibrium constant", html)

        # Verify Grading Rubric
        self.assertIn("Coursework Grading Rubric", html)
        self.assertIn("Hypothesis &amp; Context", html)
        self.assertIn("Methodology &amp; Protocol", html)

        # Verify Score Category
        self.assertIn("-11.40 kcal/mol", html)
        self.assertIn("Strong Relative Predicted Fit", html)

        # Verify physical file existence
        out_file = Path(rep["file_path"])
        self.assertTrue(out_file.exists())
        self.assertGreater(out_file.stat().st_size, 1000)

    def test_cox2_4ph9_student_report(self):
        """Test report generation for COX-2 / Ibuprofen (4PH9)."""
        rep = generate_student_lab_report(
            run_id="test_student_4ph9",
            target_name="Cyclooxygenase-2",
            ligand_name="Ibuprofen",
            pdb_id="4PH9",
            ligand_id="IBP",
            disease_context="Inflammation and Pain Pathway",
            organism="Mus musculus",
            docking_score=-7.30,
            all_scores=[-7.30, -7.10],
            contacts=self.sample_contacts,
            box_center=(42.1, 24.3, 15.6),
            box_size=(18.0, 18.0, 18.0),
            exhaustiveness=8,
            student_name="Alexander Fleming",
            institution="St Mary's Hospital"
        )
        html = rep["html_content"]
        self.assertIn("Arg 120 and Tyr 355", html)
        self.assertIn("irreversible inhibition of Aspirin", html)
        self.assertIn("Moderate Relative Predicted Fit", html)

    def test_egfr_2jiv_student_report(self):
        """Test report generation for EGFR / Gefitinib (2JIV)."""
        rep = generate_student_lab_report(
            run_id="test_student_2jiv",
            target_name="EGFR Kinase Domain",
            ligand_name="Gefitinib",
            pdb_id="2JIV",
            ligand_id="IRE",
            disease_context="Non-Small Cell Lung Cancer (NSCLC)",
            organism="Homo sapiens",
            docking_score=-8.20,
            all_scores=[-8.20, -7.80],
            contacts=self.sample_contacts,
            box_center=(22.0, 0.5, 52.3),
            box_size=(20.0, 20.0, 20.0),
            exhaustiveness=8
        )
        html = rep["html_content"]
        self.assertIn("biophysical cause of acquired Gefitinib resistance in the EGFR T790M mutant", html)
        self.assertIn("Osimertinib structurally overcome", html)
        self.assertIn("1-2 mM ATP", html)

    def test_fallback_target_questions(self):
        """Test fallback questions for generic or unlisted target PDBs."""
        rep = generate_student_lab_report(
            run_id="test_student_unknown",
            target_name="Novel Kinase",
            ligand_name="Inhibitor-X",
            pdb_id="9XYZ",
            ligand_id="INX",
            disease_context="Oncology",
            organism="Homo sapiens",
            docking_score=-6.10,
            all_scores=[-6.10],
            contacts=self.sample_contacts,
            box_center=(0.0, 0.0, 0.0),
            box_size=(15.0, 15.0, 15.0),
            exhaustiveness=8
        )
        html = rep["html_content"]
        self.assertIn("What biochemical interactions stabilize the ligand inside this macromolecular cavity?", html)
        self.assertIn("Weak Relative Predicted Fit", html)
        self.assertIn("Why is a more negative AutoDock Vina score considered favorable", html)


if __name__ == "__main__":
    unittest.main()
