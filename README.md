# GeneDock 🧬
### Genetics Meets Molecular Docking: An Educational & Research Platform

**GeneDock** is an integrated computational biophysics and molecular pharmacology research platform connecting biological and chemical information retrieval, automated structural preparation, molecular docking via **AutoDock Vina v1.2.7**, spatial interaction analysis, and pedagogical protocol generation.

---

## 🌟 Key Research Capabilities

### 1. Zero-to-Dock 3-Step Guided Research Wizard
- **Step 1 (Formulate Hypothesis)**: Curated biological hypotheses spanning Oncology (c-Abl/Imatinib `1IEP`, EGFR/Gefitinib `2JIV`) and Inflammation (COX-2/Ibuprofen `4PH9`).
- **Step 2 (Active Pocket Grid Inspection)**: Synchronized 3D active pocket view highlighting catalytic residues and cyan Cartesian search box wireframes.
- **Step 3 (Execute Docking & Guided Learning)**: Live Vina docking execution, traffic light score gauge interpretations, 2D interaction maps, and 1-click bridge to Results Studio.

### 2. Results Studio (WHERE · HOW · WHY)
- **WHERE Does the Ligand Bind?**: 3D Py3Dmol binding cavity representation with **3D Camera Preset Bookmarks** (`🎯 Zoom to Pocket`, `🔍 Focus Interactions`, `🔭 Whole Protein`, `🔄 Reset View`).
- **HOW Does It Interact?**: Live 2D Circular Intermolecular Interaction SVG map and atomic contact tables (Hydrogen bonds, Hydrophobic contacts, Salt bridges).
- **WHY Does It Matter Biologically?**: AI Scientific Research Assistant grounded in biophysical provenance, literature citations, and genetic mechanisms.
- **Dual Interpretation Modes**:
  - **Beginner Mode**: Traffic light status cards explaining what computational docking proves and what it *cannot* prove.
  - **Advanced Mode**: Raw Vina scores, conformational pose variations, score differences ($\Delta \text{score}$), and atomic distance breakdowns.

### 3. Batch Library Screening & Leaderboard
- High-throughput virtual screening across multi-compound chemical libraries.
- Pre-curated panels:
  - **EGFR Kinase Panel**: Gefitinib, Erlotinib, Osimertinib, Afatinib, Lapatinib.
  - **COX NSAID Panel**: Ibuprofen, Aspirin, Naproxen, Celecoxib, Diclofenac.
  - **BCR-ABL Kinase Panel**: Imatinib, Nilotinib, Dasatinib.
- Custom SMILES and CSV library parsing with automatic 3D embedding and Meeko PDBQT preparation.
- Ranked interactive **Leaderboard Table** with 1-click CSV and JSON manifest export.
- Integrated **Compound Inspector** with 3D pose viewer and 2D interaction maps.

### 4. Crystallographic Validation Benchmarks
- Rigorous crystallographic redocking benchmarks testing pose reproduction against experimental structures:
  - **c-Abl / Imatinib (`PDB: 1IEP`)**: $\text{RMSD} = 0.30\text{ \AA}$ (heavy-atom symmetry corrected).
  - **COX-2 / Ibuprofen (`PDB: 4PH9`)**: $\text{RMSD} = 0.49\text{ \AA}$, $\text{Score} = -7.30\text{ kcal/mol}$.
- Standard $\le 2.0\text{ \AA}$ crystallographic pose reproduction threshold.

### 5. EGFR Drug Resistance Panel (WT vs T790M Gatekeeper)
- Evaluates the structural basis of clinical resistance to 1st-generation quinazolines (Gefitinib, Erlotinib) versus 3rd-generation covalent pyrimidines (Osimertinib).
- Calculates physical atom-pair van der Waals overlap:
  $$\text{Overlap} = (r_{protein} + r_{ligand}) - d_{measured}$$
- Highlights the dual biophysical mechanism: steric clash against Met 790 and heightened ATP binding affinity.

### 6. Coursework Protocol & Student Lab Report Export
- Standalone printable HTML laboratory notebooks featuring:
  - Student identification and academic institution header.
  - Biological hypothesis formulation.
  - Structural preparation protocol checklist (solvent removal, protonation, torsion tree).
  - Experimental computational results and 2D SVG interaction diagram.
  - Target-specific guided scientific discussion questions with model answer keys.
  - Formal 3-tier academic coursework grading rubric (Unsatisfactory, Competent, Mastery).

---

## 🏗️ Architecture Overview

```
GeneDock/
├── app.py                          # Streamlit application entrypoint & routing
├── guided_wizard_view.py           # Zero-to-Dock 3-step beginner research wizard
├── results_studio.py               # WHERE · HOW · WHY deep-dive results studio
├── batch_screening_view.py         # Batch virtual screening & leaderboard UI
├── resistance_view.py              # EGFR WT vs T790M gatekeeper panel
├── workflow_benchmark_view.py      # Live workflow execution benchmarks
│
├── core/                           # Configuration, data models, and paths
│   ├── config.py
│   └── models.py
│
├── docking/                        # AutoDock Vina engine, prep & runner
│   ├── vina_engine.py
│   ├── docking_runner.py
│   ├── ligand_prep.py
│   ├── protein_prep.py
│   ├── box_calculator.py
│   └── validation.py
│
├── analysis/                       # Analytical biophysics, scoring & reports
│   ├── score_gauges.py             # Traffic light gauges & vdW clash calculations
│   ├── batch_screener.py           # High-throughput batch screening engine
│   ├── md_export.py                # Molecular Dynamics OpenMM & GROMACS export
│   ├── student_report_generator.py # Pedagogical student lab notebook generator
│   ├── report_generator.py         # Publication-grade research report generator
│   ├── visualizer.py               # 3D Py3Dmol views & camera preset toolbar
│   ├── interaction_map_2d.py       # 2D circular SVG contact diagrams
│   ├── interactions.py             # Spatial contact distance & type analysis
│   └── rmsd.py                     # Symmetry-corrected heavy-atom RMSD
│
├── database/                       # SQLite provenance database
│   └── db.py
│
├── data/                           # Protein structures, ligands, and results
│   ├── prepared/                   # Cleaned PDBs and PDBQT receptor/ligands
│   └── results/                    # Docked PDBQT poses, JSON manifests, and HTML reports
│
├── docs/                           # Academic manuscripts and methodology
│   ├── GeneDock_Scientific_Paper_Draft.md
│   ├── methodology.md
│   ├── architecture.md
│   └── validation_report_*.md
│
└── tests/                          # 50 passing automated unit & integration tests
    ├── test_batch_screening.py
    ├── test_student_report.py
    ├── test_md_export.py
    ├── test_score_gauges.py
    ├── test_guided_wizard.py
    ├── test_visualizer_and_ai.py
    ├── test_validation_benchmarks.py
    ├── test_workflow_benchmark.py
    ├── test_rmsd.py
    ├── test_interactions.py
    ├── test_docking_runner.py
    ├── test_vina_engine.py
    ├── test_preparation.py
    └── test_connectors.py
```

---

## 🚀 Quickstart

### Option A: Local Python (Windows PowerShell)
```powershell
Set-Location C:\Users\Yahiya\GeneDock
.\.venv\Scripts\streamlit.exe run app.py
```

### Option B: Docker Container Deployment (Linux / Cloud / Server)
```bash
docker compose up --build
```
Access the application at `http://localhost:8501`.

### Run the Full Unit Test Suite (50 Tests)
```powershell
Set-Location C:\Users\Yahiya\GeneDock
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

---

## 🔬 Core Scientific Principles

1. **Docking is an Empirical Ranking Method**: AutoDock Vina scores approximate relative geometric and electrostatic complementarity in a rigid receptor pocket. They do not represent experimental thermodynamic equilibrium constants ($K_d$), inhibition constants ($IC_{50}$), or clinical efficacy.
2. **Strict Ground-Truth Validation**: RMSD is calculated strictly when an experimentally resolved crystallographic reference structure is present; otherwise, GeneDock displays *"Experimental validation unavailable"*.
3. **Physical Biophysics**: Resistance analysis uses atomic coordinates and van der Waals radii overlap rather than arbitrary distance cutoffs.
4. **Complete Provenance**: Every run is logged in SQLite (`database/genedock.db`) with timestamps, exact grid coordinates, random seeds, and raw engine outputs.
