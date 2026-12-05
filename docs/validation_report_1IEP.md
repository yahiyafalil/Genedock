# GeneDock — Scientific Validation Report: PDB 1IEP / Imatinib

**Execution Timestamp**: `2026-11-15T01:43:39.484926`  
**Validation Status**: **`PASS`**  
**Summary**: Best in-place RMSD across poses is 0.41 Å. Top ranked pose affinity: -12.97 kcal/mol with in-place RMSD 0.41 Å. Benchmark reproduced (< 2.0 Å).

---

## 1. Experimental Benchmark Details
- **Macromolecular Target**: c-Abl kinase domain (Chain A, PDB `1IEP`, resolution 2.10 Å)
- **Ligand**: Imatinib (STI-571, PubChem CID 5291)
- **Docking Engine**: AutoDock Vina v1.2.7
- **Search Space**: Center `(15.614, 53.380, 15.455)`, Size `(22.0, 22.0, 22.0) Å`
- **Exhaustiveness**: `16` | **Modes**: `9`
- **Receptor Coordinate Frame**: `Aligned (Max CA deviation: 0.0 Å)`
- **RMSD Method**: In-place Cartesian heavy-atom RMSD with graph automorphism symmetry mapping (No independent ligand spatial translation/rotation).

---

## 2. Pose Reproduction & RMSD Evaluation Table

| Pose # | Predicted Score (kcal/mol) | In-Place Redocking RMSD (Å) | Superimposed Conf RMSD (Å) | Symmetry Matches | Benchmark Status (≤ 2.0 Å) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | -12.97 | 0.41 | 0.28 | 4 | PASS |
| 2 | -11.13 | 12.04 | 2.63 | 4 | POSE > 2.0 Å |
| 3 | -10.99 | 12.53 | 1.67 | 4 | POSE > 2.0 Å |
| 4 | -10.54 | 12.07 | 2.32 | 4 | POSE > 2.0 Å |
| 5 | -10.02 | 12.17 | 2.70 | 4 | POSE > 2.0 Å |

---

## 3. Binding Pocket Interactions (Top Predicted Pose)
Nearby residues within 4.0 Å: `20` residues.

| Residue | Min Distance (Å) | Interaction Classification | Contacting Atoms |
| :---: | :---: | :---: | :---: |
| ASP 381 | 2.83 | Hydrogen Bond Candidate | N - O |
| MET 318 | 2.91 | Hydrogen Bond Candidate | N - N |
| MET 290 | 3.11 | Van der Waals Contact | SD - N |
| THR 315 | 3.14 | Hydrogen Bond Candidate | OG1 - N |
| GLU 286 | 3.18 | Salt Bridge / Electrostatic | OE2 - N |
| VAL 289 | 3.25 | Hydrophobic Contact | CG1 - C |
| ILE 360 | 3.31 | Hydrogen Bond Candidate | O - N |
| HIS 361 | 3.35 | Van der Waals Contact | O - C |
| ALA 380 | 3.37 | Van der Waals Contact | CB - O |
| LYS 271 | 3.43 | Van der Waals Contact | N - C |
| ILE 313 | 3.50 | Van der Waals Contact | CG2 - C |
| VAL 256 | 3.53 | Van der Waals Contact | CG1 - C |

---

## 4. Scientific Limitations & Conclusion
1. Docking scores are computational ranking approximations, not experimental binding free energies.
2. An RMSD benchmark validates that the search space and forcefield are able to recover the crystallographic conformation within the rigid receptor framework.
3. Protein flexibility, water-mediated hydrogen bonds, and entropy changes are simplified in standard rigid-receptor docking.
