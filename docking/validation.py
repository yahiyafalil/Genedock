"""
GeneDock Scientific Validation Module: PDB 1IEP / Imatinib Redocking Benchmark
Orchestrates the scientific redocking protocol and evaluates heavy-atom RMSD against the experimental crystallographic complex.
"""

from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
import json

from core.config import DATA_DIR, PREPARED_DIR, RESULTS_DIR, PROTEINS_DIR, LIGANDS_DIR, BASE_DIR
from connectors.rcsb import fetch_structure
from connectors.pubchem import fetch_compound
from docking.protein_prep import clean_protein_pdb, extract_crystallographic_ligand, prepare_receptor_pdbqt
from docking.ligand_prep import prepare_ligand_from_sdf
from docking.docking_runner import execute_docking_job
from analysis.rmsd import evaluate_docking_poses_rmsd, verify_receptor_coordinate_alignment
from analysis.interactions import analyze_interactions


def run_1iep_validation_benchmark(
    exhaustiveness: int = 16,
    num_modes: int = 9,
    energy_range: float = 3.0
) -> Dict[str, Any]:
    """
    Execute the primary scientific validation protocol:
    Redocking Imatinib (STI-571) into c-Abl kinase domain (PDB: 1IEP).
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 1. Ensure 1IEP structure is retrieved
    pdb_file = PROTEINS_DIR / "1IEP.pdb"
    if not pdb_file.exists():
        fetch_structure("1IEP", save_local=True)

    # 2. Extract crystallographic reference ligand STI from Chain A
    cryst_ligand_pdb = extract_crystallographic_ligand(
        str(pdb_file),
        ligand_resname="STI",
        target_chain="A",
        output_path=str(PREPARED_DIR / "1IEP_STI_cryst.pdb")
    )
    if not cryst_ligand_pdb or not cryst_ligand_pdb.exists():
        raise RuntimeError("Failed to extract crystallographic STI ligand from 1IEP Chain A.")

    # 3. Clean receptor Chain A
    clean_receptor_pdb = clean_protein_pdb(
        str(pdb_file),
        target_chain="A",
        output_path=str(PREPARED_DIR / "1IEP_receptor_clean.pdb")
    )

    # 4. Prepare Receptor PDBQT
    receptor_pdbqt = PREPARED_DIR / "1IEP_receptor.pdbqt"
    if not receptor_pdbqt.exists():
        receptor_pdbqt = prepare_receptor_pdbqt(
            str(clean_receptor_pdb),
            output_pdbqt_path=str(receptor_pdbqt)
        )

    # 5. Ensure Imatinib 3D SDF and PDBQT are prepared
    imatinib_sdf = LIGANDS_DIR / "imatinib.sdf"
    if not imatinib_sdf.exists():
        fetch_compound("Imatinib", save_local=True)

    imatinib_pdbqt = PREPARED_DIR / "imatinib.pdbqt"
    if not imatinib_pdbqt.exists():
        imatinib_pdbqt, _ = prepare_ligand_from_sdf(
            str(imatinib_sdf),
            output_pdbqt_path=str(imatinib_pdbqt)
        )

    # 6. Search space coordinates for 1IEP Chain A binding pocket
    center = (15.614, 53.380, 15.455)
    size = (22.0, 22.0, 22.0)

    # 7. Execute docking run
    docking_res = execute_docking_job(
        receptor_path=str(receptor_pdbqt),
        ligand_path=str(imatinib_pdbqt),
        center=center,
        size=size,
        exhaustiveness=exhaustiveness,
        num_modes=num_modes,
        energy_range=energy_range,
        target_name="c-Abl Kinase Domain (1IEP)",
        ligand_name="Imatinib (STI-571)",
        notes="Automated Scientific Validation Protocol 1IEP / Imatinib"
    )

    docked_output_file = docking_res["output_file"]

    # 8. Verify receptor coordinate frame alignment
    frame_check = verify_receptor_coordinate_alignment(
        ref_protein_path=str(clean_receptor_pdb),
        dock_protein_path=str(receptor_pdbqt)
    )

    # 9. Evaluate heavy-atom RMSD against crystallographic pose
    poses_evaluation = evaluate_docking_poses_rmsd(
        docked_pdbqt_path=docked_output_file,
        reference_path=str(cryst_ligand_pdb),
        template_path=str(imatinib_sdf)
    )

    # 10. Analyze residue interactions of top predicted pose
    interaction_res = analyze_interactions(
        protein_pdb_path=str(clean_receptor_pdb),
        ligand_pdbqt_path=docked_output_file,
        cutoff_distance=4.0,
        pose_index=1,
        target_name="c-Abl Kinase Domain (1IEP)",
        ligand_name="Imatinib (Docked Pose 1)"
    )

    # 11. Assess benchmark pass/fail
    min_rmsd = min(p["heavy_atom_rmsd"] for p in poses_evaluation) if poses_evaluation else 999.0
    top_pose_rmsd = poses_evaluation[0]["heavy_atom_rmsd"] if poses_evaluation else 999.0
    top_pose_score = poses_evaluation[0]["score_kcal_mol"] if poses_evaluation else 0.0

    passed_benchmark = any(p["is_reproduced"] for p in poses_evaluation)

    report = {
        "benchmark": "PDB 1IEP / Imatinib Redocking Validation",
        "timestamp": datetime.now().isoformat(),
        "status": "PASS" if passed_benchmark else "INVESTIGATE",
        "summary": (
            f"Best in-place RMSD across poses is {min_rmsd:.2f} Å. "
            f"Top ranked pose affinity: {top_pose_score:.2f} kcal/mol with in-place RMSD {top_pose_rmsd:.2f} Å. "
            f"Benchmark {'reproduced (< 2.0 Å)' if passed_benchmark else 'did not meet < 2.0 Å threshold'}."
        ),
        "protocol": {
            "receptor": "c-Abl kinase domain Chain A (PDB: 1IEP)",
            "ligand": "Imatinib / STI-571 (PubChem CID 5291)",
            "experimental_resolution": 2.10,
            "engine": "AutoDock Vina v1.2.7",
            "exhaustiveness": exhaustiveness,
            "num_modes": num_modes,
            "grid_center": center,
            "grid_size": size,
            "coordinate_frame_aligned": frame_check["aligned"],
            "max_ca_deviation_A": frame_check.get("max_ca_deviation_A")
        },
        "poses": poses_evaluation,
        "key_contacts_count": interaction_res.total_nearby_residues,
        "contacts": [
            {
                "residue": f"{c.residue} {c.number}",
                "distance": c.minimum_distance,
                "type": c.interaction_type,
                "atoms": f"{c.closest_protein_atom} - {c.closest_ligand_atom}"
            }
            for c in interaction_res.contacts[:10]  # top 10 closest
        ],
        "manifest_path": docking_res["manifest_file"],
        "docked_output_path": docked_output_file
    }

    # Save validation report JSON
    report_json = RESULTS_DIR / f"validation_1iep_report_{timestamp}.json"
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Generate Markdown report
    md_content = f"""# GeneDock — Scientific Validation Report: PDB 1IEP / Imatinib

**Execution Timestamp**: `{report['timestamp']}`  
**Validation Status**: **`{report['status']}`**  
**Summary**: {report['summary']}

---

## 1. Experimental Benchmark Details
- **Macromolecular Target**: c-Abl kinase domain (Chain A, PDB `1IEP`, resolution 2.10 Å)
- **Ligand**: Imatinib (STI-571, PubChem CID 5291)
- **Docking Engine**: AutoDock Vina v1.2.7
- **Search Space**: Center `(15.614, 53.380, 15.455)`, Size `(22.0, 22.0, 22.0) Å`
- **Exhaustiveness**: `{exhaustiveness}` | **Modes**: `{num_modes}`
- **Receptor Coordinate Frame**: `{"Aligned (Max CA deviation: " + str(frame_check.get('max_ca_deviation_A')) + " Å)" if frame_check['aligned'] else "MISALIGNED"}`
- **RMSD Method**: In-place Cartesian heavy-atom RMSD with graph automorphism symmetry mapping (No independent ligand spatial translation/rotation).

---

## 2. Pose Reproduction & RMSD Evaluation Table

| Pose # | Predicted Score (kcal/mol) | In-Place Redocking RMSD (Å) | Superimposed Conf RMSD (Å) | Symmetry Matches | Benchmark Status (≤ 2.0 Å) |
| :---: | :---: | :---: | :---: | :---: | :---: |
"""
    for p in poses_evaluation:
        status_icon = "PASS" if p["is_reproduced"] else "POSE > 2.0 Å"
        conf_rmsd_str = f"{p.get('conformational_rmsd', 0.0):.2f}"
        sym_str = str(p.get("symmetry_matches", 1))
        md_content += f"| {p['pose_index']} | {p['score_kcal_mol']:.2f} | {p['heavy_atom_rmsd']:.2f} | {conf_rmsd_str} | {sym_str} | {status_icon} |\n"


    md_content += f"""
---

## 3. Binding Pocket Interactions (Top Predicted Pose)
Nearby residues within 4.0 Å: `{interaction_res.total_nearby_residues}` residues.

| Residue | Min Distance (Å) | Interaction Classification | Contacting Atoms |
| :---: | :---: | :---: | :---: |
"""
    for c in interaction_res.contacts[:12]:
        md_content += f"| {c.residue} {c.number} | {c.minimum_distance:.2f} | {c.interaction_type} | {c.closest_protein_atom} - {c.closest_ligand_atom} |\n"

    md_content += """
---

## 4. Scientific Limitations & Conclusion
1. Docking scores are computational ranking approximations, not experimental binding free energies.
2. An RMSD benchmark validates that the search space and forcefield are able to recover the crystallographic conformation within the rigid receptor framework.
3. Protein flexibility, water-mediated hydrogen bonds, and entropy changes are simplified in standard rigid-receptor docking.
"""
    md_file = BASE_DIR / "docs" / "validation_report_1IEP.md"
    md_file.write_text(md_content, encoding="utf-8")

    report["report_markdown_path"] = str(md_file)
    return report


def run_4ph9_validation_benchmark(
    exhaustiveness: int = 8,
    num_modes: int = 9,
    energy_range: float = 3.0
) -> Dict[str, Any]:
    """
    Execute the secondary scientific validation protocol:
    Redocking Ibuprofen (IBP) into Cyclooxygenase-2 (COX-2) catalytic channel (PDB: 4PH9).
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 1. Ensure 4PH9 structure is retrieved
    pdb_file = PROTEINS_DIR / "4PH9.pdb"
    if not pdb_file.exists():
        fetch_structure("4PH9", save_local=True)

    # 2. Extract crystallographic reference ligand IBP from Chain A
    cryst_ligand_pdb = PREPARED_DIR / "4PH9_IBP_cryst.pdb"
    if not cryst_ligand_pdb.exists():
        cryst_ligand_pdb = extract_crystallographic_ligand(
            str(pdb_file),
            ligand_resname="IBP",
            target_chain="A",
            output_path=str(cryst_ligand_pdb)
        )
    if not cryst_ligand_pdb or not cryst_ligand_pdb.exists():
        raise RuntimeError("Failed to extract crystallographic IBP ligand from 4PH9 Chain A.")

    # 3. Clean receptor Chain A
    clean_receptor_pdb = PREPARED_DIR / "4PH9_receptor_clean.pdb"
    if not clean_receptor_pdb.exists():
        clean_receptor_pdb = clean_protein_pdb(
            str(pdb_file),
            target_chain="A",
            output_path=str(clean_receptor_pdb)
        )

    # 4. Prepare Receptor PDBQT
    receptor_pdbqt = PREPARED_DIR / "4PH9_receptor.pdbqt"
    if not receptor_pdbqt.exists():
        receptor_pdbqt = prepare_receptor_pdbqt(
            str(clean_receptor_pdb),
            output_pdbqt_path=str(receptor_pdbqt)
        )

    # 5. Ensure Ibuprofen 3D SDF and PDBQT are prepared
    ibuprofen_sdf = LIGANDS_DIR / "ibuprofen.sdf"
    if not ibuprofen_sdf.exists():
        fetch_compound("Ibuprofen", save_local=True)

    ibuprofen_pdbqt = PREPARED_DIR / "ibuprofen.pdbqt"
    if not ibuprofen_pdbqt.exists():
        ibuprofen_pdbqt, _ = prepare_ligand_from_sdf(
            str(ibuprofen_sdf),
            output_pdbqt_path=str(ibuprofen_pdbqt)
        )

    # 6. Search space coordinates for 4PH9 Chain A catalytic channel
    center = (13.008, 23.487, 25.256)
    size = (20.0, 20.0, 20.0)

    # 7. Execute docking run
    docking_res = execute_docking_job(
        receptor_path=str(receptor_pdbqt),
        ligand_path=str(ibuprofen_pdbqt),
        center=center,
        size=size,
        exhaustiveness=exhaustiveness,
        num_modes=num_modes,
        energy_range=energy_range,
        target_name="Cyclooxygenase-2 (4PH9)",
        ligand_name="Ibuprofen (IBP)",
        notes="Automated Scientific Validation Protocol 4PH9 / Ibuprofen"
    )

    docked_output_file = docking_res["output_file"]

    # 8. Verify receptor coordinate frame alignment
    frame_check = verify_receptor_coordinate_alignment(
        ref_protein_path=str(clean_receptor_pdb),
        dock_protein_path=str(receptor_pdbqt)
    )

    # 9. Evaluate heavy-atom RMSD against crystallographic pose
    poses_evaluation = evaluate_docking_poses_rmsd(
        docked_pdbqt_path=docked_output_file,
        reference_path=str(cryst_ligand_pdb),
        template_path=str(ibuprofen_sdf)
    )

    # 10. Analyze residue interactions of top predicted pose
    interaction_res = analyze_interactions(
        protein_pdb_path=str(clean_receptor_pdb),
        ligand_pdbqt_path=docked_output_file,
        cutoff_distance=4.0,
        pose_index=1,
        target_name="Cyclooxygenase-2 (4PH9)",
        ligand_name="Ibuprofen (Docked Pose 1)"
    )

    # 11. Assess benchmark pass/fail
    min_rmsd = min(p["heavy_atom_rmsd"] for p in poses_evaluation) if poses_evaluation else 999.0
    top_pose_rmsd = poses_evaluation[0]["heavy_atom_rmsd"] if poses_evaluation else 999.0
    top_pose_score = poses_evaluation[0]["score_kcal_mol"] if poses_evaluation else 0.0

    passed_benchmark = any(p["is_reproduced"] for p in poses_evaluation)

    report = {
        "benchmark": "PDB 4PH9 / Ibuprofen Redocking Validation",
        "timestamp": datetime.now().isoformat(),
        "status": "PASS" if passed_benchmark else "INVESTIGATE",
        "summary": (
            f"Best in-place RMSD across poses is {min_rmsd:.2f} Å. "
            f"Top ranked pose affinity: {top_pose_score:.2f} kcal/mol with in-place RMSD {top_pose_rmsd:.2f} Å. "
            f"Benchmark {'reproduced (< 2.0 Å)' if passed_benchmark else 'did not meet < 2.0 Å threshold'}."
        ),
        "protocol": {
            "receptor": "Cyclooxygenase-2 Chain A (PDB: 4PH9)",
            "ligand": "Ibuprofen / IBP (PubChem CID 3672)",
            "experimental_resolution": 1.81,
            "engine": "AutoDock Vina v1.2.7",
            "exhaustiveness": exhaustiveness,
            "num_modes": num_modes,
            "grid_center": center,
            "grid_size": size,
            "coordinate_frame_aligned": frame_check["aligned"],
            "max_ca_deviation_A": frame_check.get("max_ca_deviation_A")
        },
        "poses": poses_evaluation,
        "key_contacts_count": interaction_res.total_nearby_residues,
        "contacts": [
            {
                "residue": f"{c.residue} {c.number}",
                "distance": c.minimum_distance,
                "type": c.interaction_type,
                "atoms": f"{c.closest_protein_atom} - {c.closest_ligand_atom}"
            }
            for c in interaction_res.contacts[:10]
        ],
        "manifest_path": docking_res["manifest_file"],
        "docked_output_path": docked_output_file
    }

    # Save validation report JSON
    report_json = RESULTS_DIR / f"validation_4ph9_report_{timestamp}.json"
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Generate Markdown report
    md_content = f"""# GeneDock — Scientific Validation Report: PDB 4PH9 / Ibuprofen

**Execution Timestamp**: `{report['timestamp']}`  
**Validation Status**: **`{report['status']}`**  
**Summary**: {report['summary']}

---

## 1. Experimental Benchmark Details
- **Macromolecular Target**: Cyclooxygenase-2 (Chain A, PDB `4PH9`, resolution 1.81 Å)
- **Ligand**: Ibuprofen (IBP, PubChem CID 3672)
- **Docking Engine**: AutoDock Vina v1.2.7
- **Search Space**: Center `(13.008, 23.487, 25.256)`, Size `(20.0, 20.0, 20.0) Å`
- **Exhaustiveness**: `{exhaustiveness}` | **Modes**: `{num_modes}`
- **Receptor Coordinate Frame**: `{"Aligned (Max CA deviation: " + str(frame_check.get('max_ca_deviation_A')) + " Å)" if frame_check['aligned'] else "MISALIGNED"}`
- **RMSD Method**: In-place Cartesian heavy-atom RMSD with graph automorphism symmetry mapping (No independent ligand spatial translation/rotation).

---

## 2. Pose Reproduction & RMSD Evaluation Table

| Pose # | Predicted Score (kcal/mol) | In-Place Redocking RMSD (Å) | Superimposed Conf RMSD (Å) | Symmetry Matches | Benchmark Status (≤ 2.0 Å) |
| :---: | :---: | :---: | :---: | :---: | :---: |
"""
    for p in poses_evaluation:
        status_icon = "PASS" if p["is_reproduced"] else "POSE > 2.0 Å"
        conf_rmsd_str = f"{p.get('conformational_rmsd', 0.0):.2f}"
        sym_str = str(p.get("symmetry_matches", 1))
        md_content += f"| {p['pose_index']} | {p['score_kcal_mol']:.2f} | {p['heavy_atom_rmsd']:.2f} | {conf_rmsd_str} | {sym_str} | {status_icon} |\n"


    md_content += f"""
---

## 3. Binding Pocket Interactions (Top Predicted Pose)
Nearby residues within 4.0 Å: `{interaction_res.total_nearby_residues}` residues.

| Residue | Min Distance (Å) | Interaction Classification | Contacting Atoms |
| :---: | :---: | :---: | :---: |
"""
    for c in interaction_res.contacts[:12]:
        md_content += f"| {c.residue} {c.number} | {c.minimum_distance:.2f} | {c.interaction_type} | {c.closest_protein_atom} - {c.closest_ligand_atom} |\n"

    md_content += """
---

## 4. Key Catalytic & Hydrophobic Channel Residues
1. **ARG 120 & TYR 355**: Positioned at the constriction mouth of the COX catalytic pocket, establishing electrostatic anchoring with Ibuprofen's carboxylate.
2. **SER 530 & TYR 385**: Situated at the apex of the active-site channel, orchestrating the catalytic oxygenation of arachidonic acid.
3. **VAL 349, LEU 352, TRP 387, PHE 518**: Hydrophobic residues stabilizing the isobutyl and phenyl rings of Ibuprofen.
"""
    md_file = BASE_DIR / "docs" / "validation_report_4PH9.md"
    md_file.write_text(md_content, encoding="utf-8")

    report["report_markdown_path"] = str(md_file)
    return report
