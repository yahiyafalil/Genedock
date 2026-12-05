"""
Comprehensive Startup and Page Smoke Tests for GeneDock
Verifies that app.py initializes cleanly and every navigation page renders with 0 exceptions.
"""

import unittest
from streamlit.testing.v1 import AppTest


class TestAppStartupAndNavigation(unittest.TestCase):

    def setUp(self):
        self.at = AppTest.from_file("../app.py", default_timeout=30)
        self.at.run()
        self.assertFalse(self.at.exception, f"App failed to start: {self.at.exception}")

    def test_dashboard_startup(self):
        """Verify Dashboard page loads cleanly."""
        self.assertEqual(len(self.at.sidebar.radio), 1)
        self.assertEqual(self.at.sidebar.radio[0].value, "Dashboard")
        self.assertFalse(self.at.exception)

    def test_all_14_navigation_pages(self):
        """Smoke test navigating through all 14 pages."""
        pages = [
            "Dashboard",
            "Guided Research Wizard (Zero-to-Dock)",
            "Results Studio (WHERE · HOW · WHY)",
            "Batch Virtual Screening",
            "Live Docking Studio",
            "Scientific Validation",
            "Drug Resistance Panel",
            "Workflow Benchmark",
            "Protein Explorer",
            "Ligand Explorer",
            "Gene Explorer",
            "3D Docking Visualisation",
            "Molecular Comparison",
            "About"
        ]

        for p in pages:
            with self.subTest(page=p):
                nav = self.at.sidebar.radio[0]
                nav.set_value(p)
                self.at.run()
                self.assertFalse(
                    self.at.exception,
                    f"Page '{p}' threw an unhandled exception: {self.at.exception}"
                )

    def test_gene_explorer_workflow_elements(self):
        """Verify Gene Explorer has gene, variant, and ligand controls."""
        nav = self.at.sidebar.radio[0]
        nav.set_value("Gene Explorer")
        self.at.run()
        self.assertFalse(self.at.exception)
        
        # Check that selects exist
        self.assertGreaterEqual(len(self.at.selectbox), 3)
        # Selectbox 0: Gene
        self.assertIn("EGFR", self.at.selectbox[0].options)


if __name__ == "__main__":
    unittest.main()
