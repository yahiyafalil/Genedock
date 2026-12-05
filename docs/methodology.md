# GeneDock: Comprehensive Computational Methodology & Protocol

## 1. Macromolecular Docking Engine & Scoring Potential

GeneDock employs **AutoDock Vina (v1.2.7)** for structure-based molecular docking. The Vina scoring function is an empirical scoring potential calibrated against the PDBbind core benchmark set.

The binding free energy approximation is formulated as:

$$c = \sum_{i < j} f_{t_i t_j} (r_{ij})$$

where each pairwise interaction function $f_{t_i t_j}$ is a summation of steric, hydrophobic, and hydrogen bonding interaction terms dependent on interatomic distance $r_{ij}$ and atom types $t_i, t_j$:

1. **Steric / Attractive Dispersion**:
   $$f_{attr}(r_{ij}) = -e^{-\left(\frac{r_{ij} - d_{ij}}{0.5}\right)^2}$$
2. **Steric Repulsion**:
   $$f_{rep}(r_{ij}) = \begin{cases} (r_{ij} - d_{ij})^2 & \text{if } r_{ij} < d_{ij} \\ 0 & \text{if } r_{ij} \ge d_{ij} \end{cases}$$
   where $d_{ij} = R_i + R_j$ denotes the sum of van der Waals radii.
3. **Hydrogen Bonding Potential**:
   $$f_{hbond}(r_{ij}) = \begin{cases} 1 & \text{if } r_{ij} - d_{ij} < -0.7 \text{ Å} \\ 0 & \text{if } r_{ij} - d_{ij} > 0.0 \text{ Å} \\ \text{linearly interpolated} & \text{otherwise} \end{cases}$$
4. **Hydrophobic Contact**:
   $$f_{hydrophobic}(r_{ij}) = \begin{cases} 1 & \text{if } r_{ij} - d_{ij} < 0.5 \text{ Å} \\ 0 & \text{if } r_{ij} - d_{ij} > 1.5 \text{ Å} \\ \text{linearly interpolated} & \text{otherwise} \end{cases}$$

Conformational sampling employs the **Iterated Local Search** algorithm, integrating Monte Carlo perturbational jumps with Broyden-Fletcher-Goldfarb-Shanno (BFGS) gradient-based local optimization.

---

## 2. Symmetry-Corrected Heavy-Atom RMSD Formulation

To evaluate pose reproduction against crystallographic ground truth, GeneDock implements symmetry-corrected heavy-atom Root Mean Square Deviation (RMSD):

$$\text{RMSD}_{symm} = \min_{\pi \in \Pi} \sqrt{ \frac{1}{N} \sum_{k=1}^N \| \mathbf{x}_k - \mathbf{y}_{\pi(k)} \|^2 }$$

where:
- $N$ is the total count of non-hydrogen (heavy) atoms.
- $\mathbf{x}_k$ is the Cartesian coordinate vector of atom $k$ in the predicted docking pose.
- $\mathbf{y}_{\pi(k)}$ is the Cartesian coordinate vector in the experimental crystallographic reference pose under topological automorphism $\pi$.
- $\Pi$ denotes the set of symmetry-equivalent topological atom mappings computed via RDKit graph isomorphism.

An RMSD $\le 2.0\text{ \AA}$ satisfies the accepted threshold for successful crystallographic pose reproduction in computer-aided drug design.

---

## 3. Active-Site Interaction Distance Matrix & Classification

Receptor-ligand contacts are determined through Euclidean distance matrix calculation via SciPy:

$$D_{ij} = \| \mathbf{p}_i - \mathbf{l}_j \|_2 = \sqrt{(p_{ix} - l_{jx})^2 + (p_{iy} - l_{jy})^2 + (p_{iz} - l_{jz})^2}$$

where $\mathbf{p}_i$ represents receptor heavy atom $i$ and $\mathbf{l}_j$ represents docked ligand heavy atom $j$.

Contacts within a spatial cutoff of $r \le 4.0\text{ \AA}$ are classified into four biophysical categories:

| Interaction Type | Biophysical Criteria | Atom Pair Types | Representation Color |
| :--- | :--- | :--- | :--- |
| **Hydrogen Bond** | $r \le 3.5\text{ \AA}$ | Donor (N, O) $\leftrightarrow$ Acceptor (N, O, S) | `#00E5FF` (Cyan) |
| **Salt Bridge** | $r \le 4.0\text{ \AA}$ | Basic (Arg, Lys, His) $\leftrightarrow$ Acidic (Asp, Glu) | `#FF4081` (Pink) |
| **Aromatic / $\pi$-Stacking** | $r \le 4.5\text{ \AA}$ | Phenyl/Aromatic Carbons | `#FFD700` (Gold) |
| **Hydrophobic Packing** | $r \le 4.0\text{ \AA}$ | Aliphatic/Aromatic Carbons | `#76FF03` (Lime Green) |

---

## 4. Receptor and Ligand Preparation Protocols

### 4.1 Receptor Preparation (Biopython + Meeko)
1. **Biological Assembly & Monomer Isolation**: Biopython `PDBParser` selects target Chain A, resolving alternate locations (`--default_altloc A`).
2. **Solvent & Heteroatom Stripping**: Non-structural waters (`HOH`), salts, and buffers are removed; structural catalytic cofactors are selectively retained.
3. **Protonation & Atom Typing**: Meeko `mk_prepare_receptor` assigns AutoDock 4 atom types (`AD4`) and calculates Gasteiger partial atomic charges at physiological pH 7.4.

### 4.2 Ligand Preparation (RDKit + Meeko)
1. **3D Conformer Embedding**: RDKit ETKDGv3 distance geometry generates realistic 3D coordinates from SMILES or 2D SDF.
2. **Force-Field Optimization**: Conformers are energy-minimized using the MMFF94 force field.
3. **Torsion Tree Construction**: Meeko `MoleculePreparation` identifies rotatable bonds, defines rigid cores, immobilizes amides and conjugated bonds, and formats PDBQT output via `PDBQTWriterLegacy`.

---

## 5. Automated Data Provenance & Reproducibility Architecture

Every calculation performed in GeneDock logs a tamper-evident audit record:
- **SQLite Database** (`database/genedock.db`): Relational schema recording timestamp, target PDB, ligand SMILES, grid center/size coordinates, Vina exhaustiveness, docking scores, and contact counts.
- **JSON Scientific Manifest** (`data/results/manifest_<run_id>.json`): Self-contained, portable record with absolute file references and computational parameters.
- **Standalone HTML Report** (`data/results/report_<run_id>.html`): Publication-grade report embedding all vector graphics, tables, and references without external dependencies.
