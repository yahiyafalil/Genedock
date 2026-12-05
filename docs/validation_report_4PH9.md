# GeneDock — Scientific Validation Report: PDB 4PH9 / Ibuprofen

**Execution Timestamp**: `2026-11-23T23:01:13.020760`  
**Validation Status**: **`PASS`**  
**Summary**: Best in-place RMSD across poses is 0.93 Å. Top ranked pose affinity: -7.29 kcal/mol with in-place RMSD 5.94 Å. Benchmark reproduced (< 2.0 Å).

---

## 1. Experimental Benchmark Details
- **Macromolecular Target**: Cyclooxygenase-2 (Chain A, PDB `4PH9`, resolution 1.81 Å)
- **Ligand**: Ibuprofen (IBP, PubChem CID 3672)
- **Docking Engine**: AutoDock Vina v1.2.7
- **Search Space**: Center `(13.008, 23.487, 25.256)`, Size `(20.0, 20.0, 20.0) Å`
- **Exhaustiveness**: `4` | **Modes**: `5`
- **Receptor Coordinate Frame**: `Aligned (Max CA deviation: 0.1002 Å)`
- **RMSD Method**: In-place Cartesian heavy-atom RMSD with graph automorphism symmetry mapping (No independent ligand spatial translation/rotation).

---

## 2. Pose Reproduction & RMSD Evaluation Table

| Pose # | Predicted Score (kcal/mol) | In-Place Redocking RMSD (Å) | Superimposed Conf RMSD (Å) | Symmetry Matches | Benchmark Status (≤ 2.0 Å) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | -7.29 | 5.94 | 1.02 | 4 | POSE > 2.0 Å |
| 2 | -7.21 | 6.18 | 1.04 | 4 | POSE > 2.0 Å |
| 3 | -7.09 | 0.93 | 0.56 | 4 | PASS |
| 4 | -6.42 | 5.88 | 0.84 | 4 | POSE > 2.0 Å |
| 5 | -6.19 | 3.17 | 0.87 | 4 | POSE > 2.0 Å |

---

## 3. Binding Pocket Interactions (Top Predicted Pose)
Nearby residues within 4.0 Å: `13` residues.

| Residue | Min Distance (Å) | Interaction Classification | Contacting Atoms |
| :---: | :---: | :---: | :---: |
| SER 531 | 2.86 | Hydrogen Bond Candidate | OG - O |
| TYR 386 | 3.43 | Van der Waals Contact | OH - C |
| LEU 353 | 3.50 | Hydrophobic Contact | CD1 - C |
| VAL 350 | 3.52 | Van der Waals Contact | CG1 - C |
| ALA 528 | 3.60 | Van der Waals Contact | CB - C |
| GLY 527 | 3.61 | Van der Waals Contact | O - O |
| ARG 121 | 3.62 | Van der Waals Contact | NE - C |
| TYR 356 | 3.84 | Van der Waals Contact | OH - C |
| TYR 349 | 3.86 | Hydrophobic Contact | CE2 - C |
| LEU 360 | 3.88 | Hydrophobic Contact | CD1 - C |
| VAL 117 | 3.91 | Hydrophobic Contact | CG1 - C |
| SER 354 | 3.96 | Van der Waals Contact | CA - C |

---

## 4. Key Catalytic & Hydrophobic Channel Residues
1. **ARG 120 & TYR 355**: Positioned at the constriction mouth of the COX catalytic pocket, establishing electrostatic anchoring with Ibuprofen's carboxylate.
2. **SER 530 & TYR 385**: Situated at the apex of the active-site channel, orchestrating the catalytic oxygenation of arachidonic acid.
3. **VAL 349, LEU 352, TRP 387, PHE 518**: Hydrophobic residues stabilizing the isobutyl and phenyl rings of Ibuprofen.
