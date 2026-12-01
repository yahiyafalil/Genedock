"""
GeneDock Batch Library Screening & Leaderboard Module
Enables high-throughput in silico virtual screening of multi-compound libraries
against biological drug targets using AutoDock Vina v1.2.7 and dynamic interaction analysis.

Supports:
- Pre-curated drug discovery panels (EGFR Kinase, COX NSAIDs, BCR-ABL TKIs).
- Custom SMILES / CSV compound libraries with automatic 3D conformer & PDBQT generation.
- Real computational docking execution with progress callbacks.
- Relative predicted fit categorization (traffic light badges).
- Gatekeeper clash/overlap calculations for resistance targets.
- Exportable CSV and JSON screening manifests.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Callable
from datetime import datetime
import json
import pandas as pd
import numpy as np

from core.config import RESULTS_DIR, PREPARED_DIR, DATA_DIR
from docking.docking_runner import execute_docking_job
from docking.ligand_prep import prepare_ligand_from_smiles
from analysis.interactions import analyze_interactions
from analysis.score_gauges import (
    classify_docking_score,
    classify_egfr_gatekeeper_steric_overlap
)


# =============================================================================
# CURATED STANDARD SCREENING LIBRARIES
# =============================================================================

CURATED_LIBRARIES = {
    "EGFR_KINASE": {
        "title": "EGFR Kinase Inhibitor Panel (1st, 2nd & 3rd Gen)",
        "description": "Clinical tyrosine kinase inhibitors spanning reversible quinazolines, irreversible acrylamides, and mutant-selective scaffolds.",
        "compounds": [
            {
                "name": "Gefitinib",
                "generation": "1st-Generation",
                "smiles": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1",
                "pdbqt_path": str(PREPARED_DIR / "gefitinib.pdbqt"),
                "notes": "Reversible 4-anilinoquinazoline"
            },
            {
                "name": "Erlotinib",
                "generation": "1st-Generation",
                "smiles": "COCCOC1=C(C=C2C(=C1)C(=NC=N2)NC3=CC=CC(=C3)C#C)OCCOC",
                "pdbqt_path": str(PREPARED_DIR / "erlotinib.pdbqt"),
                "notes": "Reversible 4-anilinoquinazoline with ethynyl group"
            },
            {
                "name": "Osimertinib",
                "generation": "3rd-Generation",
                "smiles": "C=CC(=O)Nc1cc(Nc2nccc(-c3cn(C)c4ccccc34)n2)c(OC)cc1N(C)CCN(C)C",
                "pdbqt_path": str(PREPARED_DIR / "osimertinib.pdbqt"),
                "notes": "3rd-gen covalent mutant-selective inhibitor"
            },
            {
                "name": "Afatinib",
                "generation": "2nd-Generation",
                "smiles": "CN(C)C/C=C/C(=O)Nc1cc2c(nc1)c(c(cn2)Oc3cc(c(cc3)Cl)F)N",
                "pdbqt_path": None,
                "notes": "Irreversible 2nd-gen dual EGFR/HER2 inhibitor"
            },
            {
                "name": "Lapatinib",
                "generation": "Dual EGFR/HER2",
                "smiles": "CS(=O)(=O)CCNCc1ccc(o1)c2ccc3c(c2)c(c(cn3)Nc4ccc(c(c4)Cl)OCc5cccc(c5)F)N",
                "pdbqt_path": None,
                "notes": "Bulky dual EGFR/ErbB2 inhibitor"
            }
        ]
    },
    "COX_NSAIDS": {
        "title": "Cyclooxygenase NSAID Screening Panel",
        "description": "Non-steroidal anti-inflammatory drugs across classic non-selective and coxib-selective chemical classes.",
        "compounds": [
            {
                "name": "Ibuprofen",
                "generation": "Non-Selective NSAID",
                "smiles": "CC(C)Cc1ccc(cc1)C(C)C(=O)O",
                "pdbqt_path": str(PREPARED_DIR / "ibuprofen.pdbqt"),
                "notes": "Reversible competitive portal-anchored inhibitor"
            },
            {
                "name": "Aspirin",
                "generation": "Irreversible NSAID",
                "smiles": "CC(=O)Oc1ccccc1C(=O)O",
                "pdbqt_path": str(PREPARED_DIR / "aspirin_test.pdbqt") if (PREPARED_DIR / "aspirin_test.pdbqt").exists() else None,
                "notes": "Acetylsalicylic acid (covalent Ser 530 modifier)"
            },
            {
                "name": "Naproxen",
                "generation": "Non-Selective NSAID",
                "smiles": "CC(C(=O)O)c1ccc2cc(ccc2c1)OC",
                "pdbqt_path": None,
                "notes": "Propionic acid derivative with methoxynaphthalene core"
            },
            {
                "name": "Celecoxib",
                "generation": "COX-2 Selective Coxib",
                "smiles": "Cc1ccc(cc1)c2cc(nn2c3ccc(cc3)S(=O)(=O)N)C(F)(F)F",
                "pdbqt_path": None,
                "notes": "Bulky sulfonamide designed for COX-2 side-pocket"
            },
            {
                "name": "Diclofenac",
                "generation": "Potent Reversible NSAID",
                "smiles": "O=C(O)Cc1ccccc1Nc2c(Cl)cccc2Cl",
                "pdbqt_path": None,
                "notes": "Dichlorophenyl acetic acid NSAID"
            }
        ]
    },
    "ABL_KINASE": {
        "title": "c-Abl / BCR-ABL Kinase Inhibitor Panel",
        "description": "Benchmark therapeutic agents used in targeted Chronic Myeloid Leukemia therapy across 1st, 2nd, 3rd, and 4th generations.",
        "compounds": [
            {
                "name": "Imatinib",
                "generation": "1st-Generation",
                "smiles": "Cc1ccc(cc1Nc2nccc(n2)c3cccnc3)NC(=O)c4ccc(cc4)CN5CCN(CC5)C",
                "pdbqt_path": str(PREPARED_DIR / "imatinib.pdbqt"),
                "notes": "DFG-out allosteric pocket kinase inhibitor (blocked by T315I)"
            },
            {
                "name": "Nilotinib",
                "generation": "2nd-Generation",
                "smiles": "Cc1ccc(cc1Nc2nccc(n2)c3cccnc3)NC(=O)c4ccc(cc4)n5cc(nc5)C(F)(F)F",
                "pdbqt_path": None,
                "notes": "Engineered for 20-50x higher affinity than imatinib"
            },
            {
                "name": "Dasatinib",
                "generation": "2nd-Generation Dual Src/Abl",
                "smiles": "CC1=C(C(=CC=C1)Cl)NC(=O)C2=CN=C(S2)NC3=NC(=NC(=C3)N4CCN(CC4)CCO)C",
                "pdbqt_path": None,
                "notes": "Binds active DFG-in conformation with sub-nanomolar potency"
            },
            {
                "name": "Ponatinib",
                "generation": "3rd-Generation (T315I Rescue)",
                "smiles": "CC1=C(C=C(C=C1)C#CC2=CN=C3N2N=C(C=C3)C)C(=O)NC4=CC(=C(C=C4)CN5CCN(CC5)C)C(F)(F)F",
                "pdbqt_path": None,
                "notes": "Linear ethynyl triple bond (-C#C-) circumvents bulky Ile 315 gatekeeper clash"
            },
            {
                "name": "Asciminib",
                "generation": "4th-Gen (STAMP Allosteric)",
                "smiles": "C1CN(CCC1(C(=O)O)O)C2=NC=C(C(=C2)Cl)NC(=O)C3=CC(=C(C=C3)OC(F)(F)Cl)N",
                "pdbqt_path": None,
                "notes": "Specifically targets ABL myristoyl pocket; bypasses ATP site mutations entirely"
            }
        ]
    },
    "DIABETES_GLP1": {
        "title": "Type 2 Diabetes DPP-4 Gliptin Panel (Januvia, Galvus, Onglyza)",
        "description": "Clinical incretin-enhancer antidiabetic agents (DPP-4 inhibitors) that prolong GLP-1 hormone half-life and stimulate insulin.",
        "compounds": [
            {
                "name": "Sitagliptin",
                "generation": "Januvia (FDA 2006)",
                "smiles": "C1CN2C(=NN=C2C(F)(F)F)CN1C(=O)C[C@@H](CC3=CC(=C(C=C3F)F)F)N",
                "pdbqt_path": str(PREPARED_DIR / "sitagliptin.pdbqt"),
                "notes": "Potent competitive inhibitor; double salt bridge with Glu 205/206"
            },
            {
                "name": "Vildagliptin",
                "generation": "Galvus (EMA 2007)",
                "smiles": "C1CC(NC1C#N)C(=O)NC23CC4CC(C2)CC(C3)(C4)O",
                "pdbqt_path": None,
                "notes": "Cyanopyrrolidine covalent-slow-binding inhibitor"
            },
            {
                "name": "Saxagliptin",
                "generation": "Onglyza (FDA 2009)",
                "smiles": "C1C2C(C1(C#N)NC(=O)C(C34CC5CC(C3)CC(C4)(C5)O)N)N2",
                "pdbqt_path": None,
                "notes": "Methanoprolinenitrile reversible inhibitor"
            },
            {
                "name": "Alogliptin",
                "generation": "Nesina (FDA 2013)",
                "smiles": "CC1=C(C(=O)N(C(=O)N1CC2=CC=CC=C2C#N)C3CCCN3)N",
                "pdbqt_path": None,
                "notes": "Uracil-based non-peptidomimetic inhibitor"
            },
            {
                "name": "Metformin_Negative_Control",
                "generation": "Biguanide (Negative Control)",
                "smiles": "CN(C)C(=N)NC(=N)N",
                "pdbqt_path": None,
                "notes": "Works in liver via AMPK, not DPP-4 active site; serves as negative control"
            }
        ]
    },
    "MALARIA_ANTIFOLATES": {
        "title": "Malaria Antifolate & Folate Pathway Panel",
        "description": "Screening panel testing next-generation flexible antifolates (WR99210) against rigid frontline agents (Pyrimethamine) and negative controls.",
        "compounds": [
            {
                "name": "WR99210",
                "generation": "Next-Gen Flexible Antifolate",
                "smiles": "Clc1ccc(OCCCOc2nc(N)nc(N)n2)c(Cl)c1",
                "pdbqt_path": str(PREPARED_DIR / "wr99210.pdbqt"),
                "notes": "Flexible propyl linker bends past Ser108Asn resistance mutation; salt-bridge with Asp 54"
            },
            {
                "name": "Pyrimethamine",
                "generation": "WHO Frontline Antifolate",
                "smiles": "CCc1c(nc(nc1N)N)c2ccc(cc2)Cl",
                "pdbqt_path": str(PREPARED_DIR / "pyrimethamine.pdbqt"),
                "notes": "Historic frontline antimalarial; steric clash against bulky Asn 108 sidechain"
            },
            {
                "name": "Cycloguanil",
                "generation": "Active Proguanil Metabolite",
                "smiles": "CC1(C)N=C(N)N=C(N)N1c2ccc(Cl)cc2",
                "pdbqt_path": None,
                "notes": "Potent dihydrotriazine DHFR inhibitor; susceptible to Ala16Val and Ser108Thr mutations"
            },
            {
                "name": "Chloroquine",
                "generation": "4-Aminoquinoline Benchmark",
                "smiles": "CCN(CC)CCCC(C)Nc1ccnc2cc(Cl)ccc12",
                "pdbqt_path": None,
                "notes": "Targets heme crystallization in food vacuole rather than PfDHFR active site"
            },
            {
                "name": "Aspirin_Negative_Control",
                "generation": "Non-Antimalarial Control",
                "smiles": "CC(=O)Oc1ccccc1C(=O)O",
                "pdbqt_path": None,
                "notes": "NSAID analgesic lacking folate pocket binding pharmacophore"
            }
        ]
    },
    "TB_ANTIBIOTICS": {
        "title": "Tuberculosis Antibiotics & Direct InhA Inhibitors",
        "description": "Screening panel comparing direct InhA inhibitors against prodrug antimycobacterials.",
        "compounds": [
            {
                "name": "Triclosan",
                "generation": "Direct InhA Inhibitor",
                "smiles": "Oc1ccc(Cl)cc1Oc2ccc(Cl)cc2Cl",
                "pdbqt_path": str(PREPARED_DIR / "triclosan.pdbqt"),
                "notes": "Direct InhA inhibitor; bypasses KatG activation and forms ternary complex with NAD+"
            },
            {
                "name": "PT70",
                "generation": "Substituted Triclosan Analog",
                "smiles": "CCCCCCCOc1ccc(Cl)cc1Oc2ccc(Cl)cc2Cl",
                "pdbqt_path": None,
                "notes": "Slow-onset tight-binding direct InhA inhibitor with hydrophobic heptyl tail"
            },
            {
                "name": "Isoniazid",
                "generation": "Frontline Prodrug (Needs KatG)",
                "smiles": "c1cnccc1C(=O)NN",
                "pdbqt_path": None,
                "notes": "Inactive until oxidized by KatG into isonicotinic-acyl-NAD adduct"
            },
            {
                "name": "Ethionamide",
                "generation": "2nd-Line Prodrug (Needs EthA)",
                "smiles": "CCc1cc(ccn1)C(=S)N",
                "pdbqt_path": None,
                "notes": "Thioamide prodrug activated by monooxygenase EthA into NAD adduct"
            },
            {
                "name": "Aspirin_Negative_Control",
                "generation": "Non-Mycobacterial Control",
                "smiles": "CC(=O)Oc1ccccc1C(=O)O",
                "pdbqt_path": None,
                "notes": "Anti-inflammatory drug lacking InhA binding determinants"
            }
        ]
    }
}


# =============================================================================
# CURATED SCREENING TARGET PRESETS
# =============================================================================

SCREENING_TARGET_PRESETS = {
    "MALARIA": {
        "target_name": "P. falciparum Dihydrofolate Reductase (PfDHFR)",
        "pdb_id": "1J3I",
        "receptor_pdbqt": str(PREPARED_DIR / "1J3I_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "1J3I_receptor_clean.pdb"),
        "center": (28.021, 6.081, 59.787),
        "size": (18.0, 18.0, 18.0),
        "gatekeeper": "Ser 108 / Asn 108",
        "recommended_library": "MALARIA_ANTIFOLATES"
    },
    "DPP4": {
        "target_name": "Dipeptidyl Peptidase-4 (DPP-4)",
        "pdb_id": "1X70",
        "receptor_pdbqt": str(PREPARED_DIR / "1X70_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "1X70_receptor_clean.pdb"),
        "center": (41.184, 51.045, 35.629),
        "size": (20.0, 20.0, 20.0),
        "gatekeeper": None,
        "recommended_library": "DIABETES_GLP1"
    },
    "INHA": {
        "target_name": "M. tuberculosis Enoyl-ACP Reductase (InhA)",
        "pdb_id": "2B35",
        "receptor_pdbqt": str(PREPARED_DIR / "2B35_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "2B35_receptor_clean.pdb"),
        "center": (16.848, 11.571, 9.985),
        "size": (16.0, 14.0, 14.0),
        "gatekeeper": None,
        "recommended_library": "TB_ANTIBIOTICS"
    },
    "EGFR_WT": {
        "target_name": "EGFR Kinase Domain (Wild-Type)",
        "pdb_id": "1M17",
        "receptor_pdbqt": str(PREPARED_DIR / "EGFR_WT_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "EGFR_WT_clean.pdb"),
        "center": (22.014, 0.253, 52.794),
        "size": (22.0, 22.0, 22.0),
        "gatekeeper": "Thr 790",
        "recommended_library": "EGFR_KINASE"
    },
    "EGFR_T790M": {
        "target_name": "EGFR Kinase Domain (T790M Mutant)",
        "pdb_id": "2JIV",
        "receptor_pdbqt": str(DATA_DIR / "egfr_t790m_final.pdbqt"),
        "receptor_clean": str(DATA_DIR / "2JIV_minimized.pdb"),
        "center": (4.770, 3.655, 17.109),
        "size": (22.0, 22.0, 22.0),
        "gatekeeper": "Met 790",
        "recommended_library": "EGFR_KINASE"
    },
    "COX2": {
        "target_name": "Cyclooxygenase-2 (COX-2)",
        "pdb_id": "4PH9",
        "receptor_pdbqt": str(PREPARED_DIR / "4PH9_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "4PH9_receptor_clean.pdb"),
        "center": (42.062, 24.321, 15.632),
        "size": (18.0, 18.0, 18.0),
        "gatekeeper": None,
        "recommended_library": "COX_NSAIDS"
    },
    "CABL": {
        "target_name": "c-Abl Kinase Domain",
        "pdb_id": "1IEP",
        "receptor_pdbqt": str(PREPARED_DIR / "1IEP_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "1IEP_receptor_clean.pdb"),
        "center": (10.512, 20.245, 30.118),
        "size": (20.0, 20.0, 20.0),
        "gatekeeper": "Thr 315",
        "recommended_library": "ABL_KINASE"
    }
}


# =============================================================================
# LIBRARY PARSING & PREPARATION UTILITIES
# =============================================================================

def parse_custom_smiles_library(raw_text: str) -> List[Dict[str, str]]:
    """
    Parse a custom library provided as CSV or newline-delimited text.
    Supported formats:
      1. CompoundName, SMILES
      2. SMILES, CompoundName
      3. Bare SMILES (auto-generates Compound_1, Compound_2, ...)
    """
    compounds = []
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip() and not ln.strip().startswith("#")]

    for idx, line in enumerate(lines, 1):
        parts = [p.strip() for p in line.split(",") if p.strip()]
        if len(parts) >= 2:
            name, smiles = parts[0], parts[1]
            # Detect if order was inverted (smiles first)
            if ("=" in name or "#" in name or "(" in name) and not ("=" in smiles or "#" in smiles or "(" in smiles):
                name, smiles = smiles, name
            compounds.append({"name": name, "smiles": smiles, "pdbqt_path": None})
        elif len(parts) == 1:
            compounds.append({"name": f"Compound_{idx}", "smiles": parts[0], "pdbqt_path": None})

    return compounds


def ensure_compound_pdbqt(compound: Dict[str, Any]) -> str:
    """
    Ensure a compound has a valid 3D PDBQT file on disk.
    If pdbqt_path exists and is valid, returns it; otherwise generates from SMILES.
    """
    pdbqt_path = compound.get("pdbqt_path")
    if pdbqt_path and Path(pdbqt_path).exists() and Path(pdbqt_path).stat().st_size > 100:
        return str(pdbqt_path)

    smiles = compound.get("smiles")
    if not smiles:
        raise ValueError(f"Compound '{compound.get('name')}' lacks both valid PDBQT and SMILES string.")

    safe_name = "".join(c for c in compound.get("name", "compound") if c.isalnum() or c in "_-").lower()
    target_pdbqt = PREPARED_DIR / f"{safe_name}_batch.pdbqt"

    if target_pdbqt.exists() and target_pdbqt.stat().st_size > 100:
        return str(target_pdbqt)

    out_file, _ = prepare_ligand_from_smiles(
        smiles=smiles,
        name=f"{safe_name}_batch",
        output_pdbqt_path=str(target_pdbqt)
    )
    return str(out_file)


# =============================================================================
# BATCH SCREENING ORCHESTRATOR
# =============================================================================

def run_batch_screening(
    receptor_pdbqt: str,
    receptor_clean: str,
    target_name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    library: List[Dict[str, Any]],
    exhaustiveness: int = 4,
    num_modes: int = 3,
    target_gatekeeper: Optional[str] = None,
    progress_callback: Optional[Callable[[int, int, str], None]] = None
) -> Dict[str, Any]:
    """
    Execute high-throughput virtual screening for a library of compounds against a receptor.

    Returns:
    {
        "job_id": str,
        "timestamp": str,
        "target_name": str,
        "leaderboard_df": pd.DataFrame,
        "manifest_path": str,
        "csv_path": str,
        "compound_details": dict
    }
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    job_id = f"batch_{timestamp}"
    total_compounds = len(library)

    results_list = []
    compound_details = {}

    for idx, comp in enumerate(library, 1):
        c_name = comp.get("name", f"Compound_{idx}")

        if progress_callback:
            progress_callback(idx, total_compounds, c_name)

        try:
            # 1. Ensure PDBQT exists
            pdbqt_file = ensure_compound_pdbqt(comp)

            # 2. Execute Vina docking
            dock_res = execute_docking_job(
                receptor_path=receptor_pdbqt,
                ligand_path=pdbqt_file,
                center=center,
                size=size,
                exhaustiveness=exhaustiveness,
                num_modes=num_modes,
                target_name=target_name,
                ligand_name=c_name,
                notes=f"Batch Virtual Screening: {job_id}"
            )

            best_score = float(dock_res["best_affinity"])
            all_scores = dock_res.get("scores", [best_score])
            output_file = dock_res["output_file"]

            # 3. Analyze contacts
            contacts_res = analyze_interactions(
                protein_pdb_path=receptor_clean,
                ligand_pdbqt_path=output_file,
                cutoff_distance=4.0,
                pose_index=1,
                target_name=target_name,
                ligand_name=c_name
            )
            contacts = contacts_res.contacts

            # 4. Traffic light classification
            score_class = classify_docking_score(best_score, mode="beginner")

            # 5. Check Gatekeeper Steric Overlap if applicable
            gatekeeper_status = "N/A"
            if target_gatekeeper:
                gatekeeper_res_num = 790 if "790" in target_gatekeeper else (315 if "315" in target_gatekeeper else None)
                if gatekeeper_res_num:
                    gk_contact = next((c for c in contacts if c.number == gatekeeper_res_num), None)
                    if gk_contact:
                        gk_dist = gk_contact.minimum_distance
                        p_elem = gk_contact.closest_protein_atom[0] if gk_contact.closest_protein_atom else "C"
                        l_elem = gk_contact.closest_ligand_atom[0] if gk_contact.closest_ligand_atom else "C"
                        gk_eval = classify_egfr_gatekeeper_steric_overlap(
                            gk_dist,
                            protein_atom_element=p_elem,
                            ligand_atom_element=l_elem
                        )
                        gatekeeper_status = f"{gk_eval['category']} ({gk_dist:.2f} Å)"
                    else:
                        gatekeeper_status = "Clear (> 4.0 Å)"

            # Contact summary string (top 3 contacts)
            top_contacts = ", ".join(f"{c.residue}{c.number} ({c.minimum_distance:.2f}Å)" for c in contacts[:3])

            row = {
                "Compound Name": c_name,
                "Predicted Score (kcal/mol)": round(best_score, 2),
                "Relative Fit Rating": score_class["status"],
                "Category Badge": score_class["category"],
                "Color Hex": score_class["color_hex"],
                "Active Contacts (≤ 4.0 Å)": len(contacts),
                "Key Interacting Residues": top_contacts or "None within 4.0 Å",
                "Gatekeeper Overlap": gatekeeper_status,
                "Generation / Notes": comp.get("generation", comp.get("notes", "-"))
            }

            results_list.append(row)
            compound_details[c_name] = {
                "docking": dock_res,
                "interactions": contacts_res,
                "score_class": score_class,
                "all_scores": all_scores,
                "output_file": output_file,
                "compound_info": comp
            }

        except Exception as e:
            # Robust error handling for individual compound failures
            results_list.append({
                "Compound Name": c_name,
                "Predicted Score (kcal/mol)": float("nan"),
                "Relative Fit Rating": "ERROR",
                "Category Badge": f"Execution Error: {str(e)[:30]}",
                "Color Hex": "#ef4444",
                "Active Contacts (≤ 4.0 Å)": 0,
                "Key Interacting Residues": "N/A",
                "Gatekeeper Overlap": "N/A",
                "Generation / Notes": "Failed"
            })

    # Compile Leaderboard DataFrame and rank by predicted score (ascending / more negative is better)
    df_leaderboard = pd.DataFrame(results_list)
    df_leaderboard = df_leaderboard.sort_values(by="Predicted Score (kcal/mol)", ascending=True, na_position="last").reset_index(drop=True)
    df_leaderboard.index = df_leaderboard.index + 1
    df_leaderboard.index.name = "Rank"

    # Save CSV
    csv_file = RESULTS_DIR / f"leaderboard_{job_id}.csv"
    df_leaderboard.to_csv(csv_file)

    # Save JSON Manifest
    manifest = {
        "job_id": job_id,
        "timestamp": timestamp,
        "target_name": target_name,
        "receptor_pdbqt": receptor_pdbqt,
        "receptor_clean": receptor_clean,
        "search_center": center,
        "search_size": size,
        "exhaustiveness": exhaustiveness,
        "num_modes": num_modes,
        "total_screened": total_compounds,
        "leaderboard_summary": df_leaderboard.to_dict(orient="records"),
        "csv_path": str(csv_file)
    }
    manifest_file = RESULTS_DIR / f"batch_screening_{job_id}.json"
    manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return {
        "job_id": job_id,
        "timestamp": timestamp,
        "target_name": target_name,
        "receptor_clean": receptor_clean,
        "receptor_pdbqt": receptor_pdbqt,
        "leaderboard_df": df_leaderboard,
        "manifest_path": str(manifest_file),
        "csv_path": str(csv_file),
        "compound_details": compound_details
    }
