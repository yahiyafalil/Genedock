# GeneDock — Scientific Validation Protocol: PDB 1IEP / Imatinib

## 1. Case Study Definition
- **Target**: c-Abl kinase domain.
- **Complex Structure**: RCSB PDB `1IEP` (crystallographic complex of c-Abl kinase domain with STI-571 / imatinib).
- **Disease Context**: Chronic Myeloid Leukemia (CML). Note: PDB 1IEP is the c-Abl kinase domain, not the full BCR-ABL1 fusion oncoprotein.
- **Ligand**: Imatinib (STI-571 / PubChem CID 5291).
- **Benchmark Goal**: Redock extracted imatinib into the apo/prepared kinase binding site using AutoDock Vina, then evaluate heavy-atom RMSD between the docked pose and the experimental crystallographic pose.
- **Acceptance Criterion**: Heavy-atom RMSD near or below 2.0 Å is the standard pose-reproduction benchmark.

## 2. Protocol Steps
1. **Structure Retrieval**: Fetch PDB 1IEP from RCSB PDB with full experimental metadata (resolution, chain, expression system).
2. **Crystallographic Ligand Extraction**: Separate STI-571 (resname `STI`) from chain A; save as reference experimental pose.
3. **Receptor Preparation**: Retain chain A kinase domain; remove waters and crystallographic artifacts; repair missing sidechains; add polar hydrogens; assign Gasteiger or partial charges; export to PDBQT.
4. **Ligand Preparation**: Prepare imatinib using RDKit and Meeko; establish correct protonation/tautomeric state; generate rotatable bonds; export to PDBQT.
5. **Search Space Definition**: Centered at the centroid of the crystallographic STI-571 ligand in 1IEP; box size approximately 22 Å × 22 Å × 22 Å.
6. **Docking Execution**: Run AutoDock Vina v1.2.7 (exhaustiveness >= 8, modes >= 9).
7. **RMSD Calculation**: Perform heavy-atom RMSD with chemically correct atom matching (accounting for molecular symmetry).
8. **Provenance & Reporting**: Record all stochastic seeds, box parameters, scores, and calculated RMSD values.
