"""
Unit Tests for GeneDock Molecular Dynamics Export Module
Verifies PDB extraction from PDBQT, merged complex assembly,
OpenMM script generation, and GROMACS protocol creation.
"""

import unittest
from pathlib import Path

from core.config import PREPARED_DIR
from analysis.md_export import (
    extract_ligand_pdb_from_pdbqt,
    create_merged_complex_pdb,
    generate_openmm_script,
    generate_gromacs_script,
    export_md_package
)


class TestMDExport(unittest.TestCase):

    def setUp(self):
        self.sample_receptor = str(PREPARED_DIR / "1IEP_receptor_clean.pdb")
        self.sample_ligand = str(PREPARED_DIR / "imatinib.pdbqt")

    def test_extract_ligand_pdb(self):
        """Test conversion of ligand PDBQT to standard PDB format."""
        out_pdb = extract_ligand_pdb_from_pdbqt(self.sample_ligand)
        self.assertTrue(Path(out_pdb).exists())
        content = Path(out_pdb).read_text(encoding="utf-8")
        self.assertIn("HETATM", content)
        self.assertIn("END", content)

    def test_create_merged_complex(self):
        """Test merging receptor and ligand with TER separation."""
        complex_pdb = create_merged_complex_pdb(
            protein_pdb_path=self.sample_receptor,
            ligand_pdbqt_path=self.sample_ligand,
            run_id="test_md_unit"
        )
        self.assertTrue(Path(complex_pdb).exists())
        lines = Path(complex_pdb).read_text(encoding="utf-8").splitlines()
        self.assertTrue(any(ln.startswith("TER") for ln in lines))
        self.assertTrue(any("GeneDock Simulation Preparation" in ln for ln in lines))

    def test_openmm_script_generation(self):
        """Test OpenMM script contains force field and solvent commands."""
        script = generate_openmm_script("complex_test.pdb", "run_123")
        self.assertIn("openmm", script)
        self.assertIn("amber14-all.xml", script)
        self.assertIn("tip3p", script)
        self.assertIn("LangevinMiddleIntegrator", script)
        self.assertIn("MonteCarloBarostat", script)

    def test_gromacs_script_generation(self):
        """Test GROMACS shell script contains standard workflow commands."""
        sh = generate_gromacs_script("complex_test.pdb", "run_123")
        self.assertIn("gmx pdb2gmx", sh)
        self.assertIn("gmx solvate", sh)
        self.assertIn("gmx genion", sh)
        self.assertIn("amber99sb-ildn", sh)

    def test_export_md_package(self):
        """Test high-level package export function."""
        pkg = export_md_package(
            protein_pdb_path=self.sample_receptor,
            ligand_pdbqt_path=self.sample_ligand,
            run_id="test_md_pkg"
        )
        self.assertIn("complex_pdb_path", pkg)
        self.assertIn("openmm_script_content", pkg)
        self.assertIn("gromacs_script_content", pkg)
        self.assertTrue(Path(pkg["complex_pdb_path"]).exists())
        self.assertTrue(Path(pkg["openmm_script_path"]).exists())
        self.assertTrue(Path(pkg["gromacs_script_path"]).exists())


if __name__ == "__main__":
    unittest.main()
