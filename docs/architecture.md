# GeneDock — Technical Architecture

## 1. System Overview
GeneDock is an integrated computational drug-discovery research platform designed to unify biological data retrieval, molecular preparation, molecular docking, and structural analysis into a reproducible workflow.

## 2. Directory Layout & Module Responsibilities
- `core/`: Application orchestration, state management, and project models.
- `connectors/`: Clients for external scientific databases (PubChem, RCSB PDB, UniProt, NCBI).
- `docking/`: Preparation pipelines and docking engine adapters (AutoDock Vina v1.2.7).
- `analysis/`: Pose comparison (RMSD), dynamic residue contact analysis, and report generation.
- `database/`: Persistence layer (SQLite metadata, run provenance tracking, and file storage).
- `data/`: Local storage for structures, ligands, prepared complexes, and docking results.
- `tests/`: Automated unit and integration tests.
- `docs/`: System documentation, architecture, and scientific validation protocols.

## 3. Scientific Integrity & Provenance Rules
1. Every external biological and chemical fact must retain its source database identifier, URL, and retrieval timestamp.
2. Every docking run must store the exact input files, box parameters, engine version, stdout/stderr, and output poses.
3. Docking scores are computational ranking values, not experimental binding affinities or proof of clinical efficacy.
