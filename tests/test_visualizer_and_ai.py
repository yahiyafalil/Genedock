"""
Unit tests for 3D visualizers, 2D interaction map, report generator, and mechanism explainer.
"""

import unittest
from pathlib import Path

from analysis.visualizer import create_where_view_html, create_how_view_html, create_search_box_preview_html, inject_camera_preset_toolbar
from analysis.interaction_map_2d import generate_2d_interaction_map_svg
from analysis.report_generator import generate_experiment_report
from ai.mechanism_explainer import explain_docking_result
from ai.assistant import answer_research_question
from core.models import ResidueContact


class TestVisualizerAndAI(unittest.TestCase):

    def setUp(self):
        self.sample_contacts = [
            ResidueContact(
                chain="A", residue="ASP", number=381, minimum_distance=2.84,
                interaction_type="Hydrogen Bond Candidate",
                closest_protein_atom="N", closest_ligand_atom="O",
                p_atom_coord=(15.2, 52.8, 14.9), l_atom_coord=(15.6, 53.4, 15.5),
                color_hex="#00E676"
            ),
            ResidueContact(
                chain="A", residue="THR", number=315, minimum_distance=3.17,
                interaction_type="Hydrogen Bond Candidate",
                closest_protein_atom="OG1", closest_ligand_atom="N",
                p_atom_coord=(16.8, 54.2, 16.1), l_atom_coord=(15.6, 53.4, 15.5),
                color_hex="#00E676"
            )
        ]

    def test_2d_interaction_map_svg(self):
        """Verify SVG generation for 2D interaction map."""
        svg = generate_2d_interaction_map_svg(
            contacts=self.sample_contacts,
            ligand_name="Imatinib",
            target_name="c-Abl"
        )
        self.assertIn("<svg", svg)
        self.assertIn("ASP 381", svg)
        self.assertIn("THR 315", svg)
        self.assertIn("2.84Å", svg)

    def test_mechanism_explainer_cabl(self):
        """Verify scientific explanation connects THR 315 gatekeeper and ASP 381."""
        data = explain_docking_result(
            target_name="c-Abl Kinase Domain",
            ligand_name="Imatinib",
            best_score=-12.97,
            contacts=self.sample_contacts,
            pdb_id="1IEP"
        )
        self.assertIn("c-Abl", data["target_name"])
        self.assertIn("Chronic Myeloid Leukemia", data["disease_context"])
        # Check that gatekeeper THR 315 was matched
        matched_res_names = [r["residue"] for r in data["matched_key_residues"]]
        self.assertIn("THR 315", matched_res_names)

    def test_ai_assistant_answers(self):
        """Verify AI assistant answers domain-specific questions accurately."""
        from ai.assistant import get_assistant_capabilities
        caps = get_assistant_capabilities()
        self.assertFalse(caps["has_external_generative_api"])
        self.assertIn("capabilities", caps)

        ans_arch = answer_research_question("Who are you and what model are you?")
        self.assertIn("Provenance-Grounded", ans_arch)
        self.assertIn("No cloud generative API", ans_arch)

        ans_contacts = answer_research_question("What residues does it interact with?", active_contacts=self.sample_contacts)
        self.assertIn("ASP 381", ans_contacts)
        self.assertIn("THR 315", ans_contacts)
        self.assertIn("2.84", ans_contacts)

        ans_score = answer_research_question("What does a score of -12.97 kcal/mol mean?", active_run={"best_affinity": -12.97})
        self.assertIn("kcal/mol", ans_score)
        self.assertIn("-12.97", ans_score)
        self.assertIn("NOT an experimental binding affinity", ans_score)

        ans_t315 = answer_research_question("Why is THR 315 critical?")
        self.assertIn("gatekeeper", ans_t315.lower())
        self.assertIn("T315I", ans_t315)

        ans_t790m = answer_research_question("Explain EGFR T790M resistance")
        self.assertIn("Heightened ATP Affinity", ans_t790m)
        self.assertIn("Steric Crowding", ans_t790m)

        ans_color = answer_research_question("What is the difference between element colors and interaction colors?")
        self.assertIn("Element Colors", ans_color)
        self.assertIn("Interaction Colors", ans_color)


    def test_report_generator(self):
        """Verify full experiment report generation."""
        report = generate_experiment_report(
            run_id="test_run_1",
            target_name="c-Abl Kinase",
            ligand_name="Imatinib",
            pdb_id="1IEP",
            ligand_id="5291",
            disease_context="Chronic Myeloid Leukemia",
            organism="Homo sapiens",
            docking_score=-12.97,
            all_scores=[-12.97, -11.13, -10.98],
            contacts=self.sample_contacts,
            box_center=(15.614, 53.380, 15.455),
            box_size=(22.0, 22.0, 22.0),
            exhaustiveness=8
        )
        self.assertIn("WHERE it binds", report["markdown_content"])
        self.assertIn("HOW it interacts", report["markdown_content"])
        self.assertIn("WHY it matters", report["markdown_content"])
        self.assertTrue(Path(report["file_path"]).exists())

    def test_camera_preset_toolbar_injection(self):
        """Verify that 3D visualizers inject camera preset buttons and JS handlers."""
        dummy_pdb = "ATOM      1  N   ASP A 381      15.200  52.800  14.900  1.00 20.00           N\nTER\nEND"
        dummy_pdbqt = "ATOM      1  C1  STI     1      15.600  53.400  15.500  1.00  0.00    +0.05 C\nEND"

        where_html = create_where_view_html(dummy_pdb, dummy_pdbqt, [381])
        self.assertIn("3D Camera Presets:", where_html)
        self.assertIn("🎯 Zoom to Pocket", where_html)
        self.assertIn("🔭 Whole Protein", where_html)
        self.assertIn("🔄 Reset View", where_html)
        self.assertIn("window.gd_zoomPocket_", where_html)

        how_html = create_how_view_html(dummy_pdb, dummy_pdbqt, self.sample_contacts)
        self.assertIn("3D Camera Presets:", how_html)
        self.assertIn("🔍 Focus Interactions", how_html)
        self.assertIn("window.gd_focusHBonds_", how_html)

        box_html = create_search_box_preview_html(dummy_pdb, (15.0, 53.0, 15.0), (20.0, 20.0, 20.0))
        self.assertIn("3D Camera Presets:", box_html)
        self.assertIn("window.gd_wholeProtein_", box_html)


if __name__ == "__main__":
    unittest.main()
