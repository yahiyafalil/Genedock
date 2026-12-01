"""
GeneDock Gene & Mutation Explorer View
Interactive pharmacogenomic docking workflow & 3D Mutation Locus Cockpit:
1. Benchmark Gene Selection (EGFR, ABL1, PTGS2, DPP4, InhA, PfDHFR)
2. Interactive Exon Mutational Hotspots (Classic Drivers, Gatekeepers, Tertiary Loci)
3. 3D Mutation Locus Viewport with Monochromatic Slate Ribbons & Clash Spheres
4. Bi-Factorial Resistance Telemetry Deck & Drug Sensitivity Matrix
5. Live AutoDock Vina Execution Engine & Direct Results Studio Bridge
Theme: J.A.R.V.I.S. Quantum Obsidian Cockpit
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import math
import streamlit as st
import streamlit.components.v1 as components
import py3Dmol

from core.config import DATA_DIR, PREPARED_DIR, PROTEINS_DIR, LIGANDS_DIR
from docking.docking_runner import execute_docking_job
from analysis.interactions import analyze_interactions
from analysis.score_gauges import classify_docking_score, classify_egfr_gatekeeper_steric_overlap
from analysis.visualizer import inject_camera_preset_toolbar


# =========================================================================
# COMPREHENSIVE PHARMACOGENOMIC GENE & MUTATION REGISTRY
# =========================================================================
GENE_TARGET_REGISTRY = {
    "EGFR": {
        "symbol": "EGFR",
        "full_name": "Epidermal Growth Factor Receptor (ErbB-1 / HER1)",
        "chromosome": "7p11.2",
        "transcript": "NM_005228.5",
        "pathway": "MAPK (RAS-RAF-MEK-ERK) & PI3K-Akt Oncogenic Signaling",
        "disease": "Non-Small Cell Lung Cancer (NSCLC)",
        "header_sync": "EGFR T790M Kinase / Gefitinib (PDB: 2JIV - Preserved Prior Study)",
        "exons": [
            ("EXON 18", "G719X (Sensitizing)", "#38bdf8"),
            ("EXON 19", "delE746-A750 (Classic)", "#10b981"),
            ("EXON 20", "T790M (Gatekeeper Clash)", "#ef4444"),
            ("EXON 20 (C797)", "C797S (Tertiary Resistance)", "#f59e0b"),
            ("EXON 21", "L858R (Classic Driver)", "#10b981")
        ],
        "variants": {
            "T790M": {
                "label": "T790M Gatekeeper Mutant (Resistance)",
                "exon": "Exon 20",
                "pdb_id": "2JIV",
                "resolution": 2.80,
                "chain": "A",
                "gatekeeper_res": "Met 790",
                "gatekeeper_num": 790,
                "cys_num": 797,
                "receptor_pdbqt": str(DATA_DIR / "egfr_t790m_final.pdbqt"),
                "receptor_clean": str(DATA_DIR / "2JIV_minimized.pdb"),
                "center": (4.770, 3.655, 17.109),
                "size": (22.0, 22.0, 22.0),
                "frequency": "50-60% Relapse",
                "clash_overlap": "+0.35 Å",
                "atp_delta": "10× Affinity Increase",
                "vol_change": "116.1 ➔ 162.9 Å³ (+40%)",
                "clinvar": "Pathogenic (Class 5)",
                "clinical_context": (
                    "Secondary resistance mutation found in 50-60% of relapsing NSCLC patients. "
                    "Causes dual resistance: moderate steric hindrance (+0.35 Å vdW clash) against 1st-Gen TKIs "
                    "plus a 10-fold increase in ATP binding affinity, outcompeting reversible inhibitors."
                )
            },
            "Wild-Type": {
                "label": "Wild-Type (Thr 790 Gatekeeper)",
                "exon": "Exon 20",
                "pdb_id": "1M17",
                "resolution": 2.60,
                "chain": "A",
                "gatekeeper_res": "Thr 790 (numbered Thr 766 in 1M17)",
                "gatekeeper_num": 766,
                "cys_num": 773,
                "receptor_pdbqt": str(PREPARED_DIR / "EGFR_WT_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "EGFR_WT_clean.pdb"),
                "center": (22.014, 0.253, 52.794),
                "size": (22.0, 22.0, 22.0),
                "frequency": "Baseline",
                "clash_overlap": "0.00 Å (None)",
                "atp_delta": "1.0× (Baseline KM)",
                "vol_change": "116.1 Å³",
                "clinvar": "Benign (Reference)",
                "clinical_context": "Highly sensitive to 1st-generation reversible tyrosine kinase inhibitors (Gefitinib, Erlotinib)."
            }
        },
        "compatible_ligands": {
            "Osimertinib": {
                "name": "Osimertinib (Tagrisso / AZD9291)",
                "generation": "3rd-Gen Covalent Irreversible",
                "cid": 71496458,
                "pdbqt": str(PREPARED_DIR / "osimertinib.pdbqt"),
                "status": "SENSITIVE / RESCUE",
                "status_color": "#10b981",
                "pred_affinity": "-8.90 kcal/mol",
                "mechanism": "Mutant-selective covalent inhibitor forming an irreversible thioether bond with Cys 797."
            },
            "Gefitinib": {
                "name": "Gefitinib (Iressa)",
                "generation": "1st-Gen Reversible TKI",
                "cid": 123631,
                "pdbqt": str(PREPARED_DIR / "gefitinib.pdbqt"),
                "status": "RESISTANT (CLASH)",
                "status_color": "#ef4444",
                "pred_affinity": "-5.80 kcal/mol",
                "mechanism": "Reversible 4-anilinoquinazoline inhibitor; sterically clashed by bulky Met 790 sidechain."
            },
            "Erlotinib": {
                "name": "Erlotinib (Tarceva)",
                "generation": "1st-Gen Reversible TKI",
                "cid": 176870,
                "pdbqt": str(PREPARED_DIR / "erlotinib.pdbqt"),
                "status": "RESISTANT (CLASH)",
                "status_color": "#ef4444",
                "pred_affinity": "-5.90 kcal/mol",
                "mechanism": "Reversible quinazoline inhibitor outcompeted by restored ATP affinity and steric clash."
            }
        }
    },
    "ABL1": {
        "symbol": "ABL1",
        "full_name": "c-Abl Non-Receptor Tyrosine-Protein Kinase 1",
        "chromosome": "9q34.1",
        "transcript": "NM_005157.6",
        "pathway": "BCR-ABL1 Constitutive Proliferation & Survival Cascade",
        "disease": "Chronic Myeloid Leukemia (CML)",
        "header_sync": "c-Abl Kinase Domain (1IEP - Chronic Myelogenous Leukemia)",
        "exons": [
            ("EXON 4", "P-Loop (G250E)", "#38bdf8"),
            ("EXON 6", "Gatekeeper (T315I)", "#ef4444"),
            ("EXON 7", "Catalytic (M351T)", "#f59e0b"),
            ("EXON 8", "A-Loop (Y396F)", "#10b981")
        ],
        "variants": {
            "Wild-Type": {
                "label": "Wild-Type (Thr 315 Gatekeeper)",
                "exon": "Exon 6",
                "pdb_id": "1IEP",
                "resolution": 2.10,
                "chain": "A",
                "gatekeeper_res": "Thr 315",
                "gatekeeper_num": 315,
                "cys_num": None,
                "receptor_pdbqt": str(PREPARED_DIR / "1IEP_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "1IEP_receptor_clean.pdb"),
                "center": (15.614, 53.380, 15.455),
                "size": (22.0, 22.0, 22.0),
                "frequency": "Baseline",
                "clash_overlap": "0.00 Å (H-Bond)",
                "atp_delta": "1.0× (Baseline)",
                "vol_change": "116.1 Å³",
                "clinvar": "Benign (Reference)",
                "clinical_context": (
                    "Highly sensitive to Imatinib (STI-571), which binds the inactive DFG-out conformation "
                    "and forms a critical hydrogen bond with gatekeeper Thr 315."
                )
            },
            "T315I": {
                "label": "T315I Gatekeeper Mutant (Pan-TKI Resistance)",
                "exon": "Exon 6",
                "pdb_id": "1IEP",
                "resolution": 2.10,
                "chain": "A",
                "gatekeeper_res": "Ile 315",
                "gatekeeper_num": 315,
                "cys_num": None,
                "receptor_pdbqt": str(PREPARED_DIR / "1IEP_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "1IEP_receptor_clean.pdb"),
                "center": (15.614, 53.380, 15.455),
                "size": (22.0, 22.0, 22.0),
                "frequency": "15-20% CML Relapse",
                "clash_overlap": "+0.45 Å Steric Clash",
                "atp_delta": "Loss of Critical H-Bond",
                "vol_change": "116.1 ➔ 166.7 Å³ (+43%)",
                "clinvar": "Pathogenic (Class 5)",
                "clinical_context": (
                    "The landmark 'gatekeeper' mutation in CML. Threonine to Isoleucine eliminates the hydrogen "
                    "bond to Imatinib's secondary amine and creates severe steric clash, conferring cross-resistance "
                    "to Imatinib, Dasatinib, Nilotinib, and Bosutinib."
                )
            }
        },
        "compatible_ligands": {
            "Imatinib": {
                "name": "Imatinib (STI-571 / Gleevec)",
                "generation": "1st-Gen Type-II Bcr-Abl Inhibitor",
                "cid": 5291,
                "pdbqt": str(PREPARED_DIR / "imatinib.pdbqt"),
                "status": "SENSITIVE TO WT",
                "status_color": "#10b981",
                "pred_affinity": "-10.2 kcal/mol",
                "mechanism": "Type-II kinase inhibitor locking c-Abl in inactive DFG-out conformation via Thr 315 H-bond."
            }
        }
    },
    "PTGS2": {
        "symbol": "PTGS2",
        "full_name": "Prostaglandin-Endoperoxide Synthase 2 (Cyclooxygenase-2 / COX-2)",
        "chromosome": "1q31.1",
        "transcript": "NM_000963.4",
        "pathway": "Prostanoid Biosynthesis / Inflammatory Cascade",
        "disease": "Inflammation, Pain, Colorectal Tumorigenesis",
        "header_sync": "Cyclooxygenase-2 (COX-2) / Ibuprofen (PDB: 4PH9 - Inflammation Demonstration)",
        "exons": [
            ("EXON 3", "Dimer Interface", "#38bdf8"),
            ("EXON 7", "Hydrophobic Cleft", "#10b981"),
            ("EXON 8", "Arg120 / Ser530 Pocket", "#ef4444")
        ],
        "variants": {
            "Wild-Type": {
                "label": "Wild-Type (Val 523 Secondary Pocket)",
                "exon": "Exon 8",
                "pdb_id": "4PH9",
                "resolution": 1.81,
                "chain": "A",
                "gatekeeper_res": "Arg 120 / Tyr 355 / Ser 530",
                "gatekeeper_num": 120,
                "cys_num": None,
                "receptor_pdbqt": str(PREPARED_DIR / "4PH9_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "4PH9_receptor_clean.pdb"),
                "center": (13.008, 23.487, 25.256),
                "size": (20.0, 20.0, 20.0),
                "frequency": "Baseline",
                "clash_overlap": "0.00 Å",
                "atp_delta": "Arachidonate KM Normal",
                "vol_change": "910 Å³ Pocket",
                "clinvar": "Benign (Reference)",
                "clinical_context": "Inducible inflammatory isoform responsible for PGE2 synthesis; targeted by NSAIDs."
            }
        },
        "compatible_ligands": {
            "Ibuprofen": {
                "name": "Ibuprofen (Advil / Motrin)",
                "generation": "Non-Selective Reversible NSAID",
                "cid": 3672,
                "pdbqt": str(PREPARED_DIR / "ibuprofen.pdbqt"),
                "status": "COMPETITIVE BINDING",
                "status_color": "#10b981",
                "pred_affinity": "-7.40 kcal/mol",
                "mechanism": "Reversible competitive inhibitor inserting into catalytic hydrophobic channel."
            },
            "Aspirin": {
                "name": "Aspirin (Acetylsalicylic Acid)",
                "generation": "Irreversible Covalent NSAID",
                "cid": 2244,
                "pdbqt": str(PREPARED_DIR / "aspirin_probe_batch.pdbqt"),
                "status": "COVALENT MODIFIER",
                "status_color": "#00f0ff",
                "pred_affinity": "-5.60 kcal/mol",
                "mechanism": "Covalently acetylates Ser 530, permanently blocking arachidonic acid access."
            }
        }
    },
    "DPP4": {
        "symbol": "DPP4",
        "full_name": "Dipeptidyl Peptidase 4 (CD26 / Incretin Cleaving Enzyme)",
        "chromosome": "2q24.2",
        "transcript": "NM_001935.4",
        "pathway": "Incretin Hormone Degradation (GLP-1 / GIP) & Glycemic Regulation",
        "disease": "Type 2 Diabetes Mellitus (T2DM)",
        "header_sync": "Dipeptidyl Peptidase-4 (DPP-4) / Sitagliptin (PDB: 1X70 - Type 2 Diabetes Demonstration)",
        "exons": [
            ("EXON 2", "Transmembrane Anchor", "#38bdf8"),
            ("EXON 14", "Acidic S2 (Glu205/206)", "#ef4444"),
            ("EXON 26", "Catalytic Triad (Ser630)", "#10b981")
        ],
        "variants": {
            "Wild-Type": {
                "label": "Wild-Type (Ser 630 / Glu 205 / Glu 206 Subsites)",
                "exon": "Exon 14 & 26",
                "pdb_id": "1X70",
                "resolution": 2.10,
                "chain": "A",
                "gatekeeper_res": "Glu 205 / Glu 206 (Acidic S2 Salt Bridge)",
                "gatekeeper_num": 205,
                "cys_num": None,
                "receptor_pdbqt": str(PREPARED_DIR / "1X70_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "1X70_receptor_clean.pdb"),
                "center": (41.184, 51.045, 35.629),
                "size": (20.0, 20.0, 20.0),
                "frequency": "Baseline",
                "clash_overlap": "0.00 Å",
                "atp_delta": "Dipeptidyl Cleavage",
                "vol_change": "875 Å³ Pocket",
                "clinvar": "Benign (Reference)",
                "clinical_context": (
                    "Cleaves N-terminal dipeptides from gut incretins (GLP-1, GIP) within 2 minutes of meal ingestion. "
                    "Inhibiting DPP-4 sustains endogenous GLP-1 signaling, stimulating glucose-dependent insulin secretion."
                )
            }
        },
        "compatible_ligands": {
            "Sitagliptin": {
                "name": "Sitagliptin (Januvia)",
                "generation": "1st-in-Class DPP-4 Inhibitor",
                "cid": 4369359,
                "pdbqt": str(PREPARED_DIR / "sitagliptin.pdbqt"),
                "status": "COMPETITIVE BINDING",
                "status_color": "#10b981",
                "pred_affinity": "-8.60 kcal/mol",
                "mechanism": "Competitive reversible inhibitor; beta-amino group anchors between Glu 205 and Glu 206, blocking catalytic Ser 630."
            }
        }
    },
    "InhA": {
        "symbol": "InhA",
        "full_name": "M. tuberculosis Enoyl-ACP Reductase (InhA)",
        "chromosome": "Mtb Rv1484",
        "transcript": "Rv1484",
        "pathway": "FAS-II Mycolic Acid Cell Wall Biosynthesis",
        "disease": "Tuberculosis (MDR-TB)",
        "header_sync": "M. tuberculosis Enoyl-ACP Reductase (InhA) / Triclosan (PDB: 2B35 - Tuberculosis Demonstration)",
        "exons": [
            ("EXON 1", "NADH Dinucleotide Pocket", "#38bdf8"),
            ("EXON 2", "Ser 94 / Tyr 158 Catalytic", "#ef4444")
        ],
        "variants": {
            "Wild-Type": {
                "label": "Wild-Type (Ser 94 / Tyr 158 Active Pocket)",
                "exon": "Exon 2",
                "pdb_id": "2B35",
                "resolution": 2.30,
                "chain": "A",
                "gatekeeper_res": "Tyr 158 / Ser 94",
                "gatekeeper_num": 158,
                "cys_num": None,
                "receptor_pdbqt": str(PREPARED_DIR / "2B35_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "2B35_receptor_clean.pdb"),
                "center": (16.848, 11.571, 9.985),
                "size": (16.0, 14.0, 14.0),
                "frequency": "Baseline",
                "clash_overlap": "0.00 Å",
                "atp_delta": "NADH KM Normal",
                "vol_change": "680 Å³ Pocket",
                "clinvar": "Benign (Reference)",
                "clinical_context": "Key enzyme in mycobacterial cell wall synthesis; activated by Isoniazid via KatG."
            }
        },
        "compatible_ligands": {
            "Triclosan": {
                "name": "Triclosan (TCL)",
                "generation": "Direct Uncompetitive InhA Inhibitor",
                "cid": 5564,
                "pdbqt": str(PREPARED_DIR / "triclosan.pdbqt"),
                "status": "ACTIVE BINDING",
                "status_color": "#10b981",
                "pred_affinity": "-7.80 kcal/mol",
                "mechanism": "Forms a stable ternary complex with InhA and NAD+, bypassing KatG prodrug activation."
            }
        }
    },
    "PfDHFR": {
        "symbol": "PfDHFR",
        "full_name": "Plasmodium falciparum Dihydrofolate Reductase-Thymidylate Synthase",
        "chromosome": "Chr 4 (Pf3D7_0417200)",
        "transcript": "Pf3D7_0417200",
        "pathway": "Folate Metabolism & De Novo Pyrimidine Biosynthesis",
        "disease": "Malaria (Antifolate Resistance)",
        "header_sync": "P. falciparum DHFR / WR99210 (PDB: 1J3I - Malaria Demonstration)",
        "exons": [
            ("EXON 1", "Ser108 / Ile164 Pocket", "#ef4444"),
            ("EXON 2", "Thymidylate Synthase Domain", "#38bdf8")
        ],
        "variants": {
            "Wild-Type": {
                "label": "Wild-Type (Ser 108 Sensitive)",
                "exon": "Exon 1",
                "pdb_id": "1J3I",
                "resolution": 2.30,
                "chain": "A",
                "gatekeeper_res": "Asp 54 / Ser 108",
                "gatekeeper_num": 54,
                "cys_num": None,
                "receptor_pdbqt": str(PREPARED_DIR / "1J3I_receptor.pdbqt"),
                "receptor_clean": str(PREPARED_DIR / "1J3I_receptor_clean.pdb"),
                "center": (28.021, 6.081, 59.787),
                "size": (18.0, 18.0, 18.0),
                "frequency": "Baseline",
                "clash_overlap": "0.00 Å",
                "atp_delta": "DHF Substrate Normal",
                "vol_change": "730 Å³ Pocket",
                "clinvar": "Benign (Reference)",
                "clinical_context": "Essential enzyme in malarial parasite DNA synthesis; highly sensitive to WR99210 and antifolates."
            }
        },
        "compatible_ligands": {
            "WR99210": {
                "name": "WR99210 Flexible Antifolate",
                "generation": "Next-Gen Flexible Biguanide",
                "cid": 6436154,
                "pdbqt": str(PREPARED_DIR / "wr99210.pdbqt"),
                "status": "PAN-RESISTANCE ACTIVE",
                "status_color": "#10b981",
                "pred_affinity": "-9.10 kcal/mol",
                "mechanism": "Flexible linker accommodates mutated Asn 108 sidechain without steric impediment."
            }
        }
    }
}


def render_clean_html(html_str: str) -> None:
    """Render HTML safely without indentation-induced markdown codeblocks."""
    clean_str = "\n".join(line.strip() for line in html_str.splitlines() if line.strip())
    st.markdown(clean_str, unsafe_allow_html=True)


def show_gene_explorer():
    # Top Holographic Header Deck
    render_clean_html("""
    <div style="display:flex; justify-content:space-between; align-items:center; padding:14px 20px; background:rgba(6,12,26,0.95); border:1px solid rgba(0,240,255,0.35); border-left:4px solid #00f0ff; border-radius:10px; margin-bottom:14px; box-shadow:0 0 25px rgba(0,240,255,0.12);">
      <div>
        <div style="font-family:'Orbitron',sans-serif; font-size:18px; font-weight:800; color:#ffffff; display:flex; align-items:center; gap:10px;">
          <span>🧬 GENE & MUTATION EXPLORER</span>
          <span style="background:rgba(0,240,255,0.12); border:1px solid rgba(0,240,255,0.4); color:#00f0ff; font-size:10px; padding:3px 8px; border-radius:4px; font-family:'JetBrains Mono',monospace; font-weight:700;">QUANTUM PHARMACOGENOMIC COCKPIT</span>
          <span style="background:rgba(239,68,68,0.12); border:1px solid rgba(239,68,68,0.4); color:#ef4444; font-size:10px; padding:3px 8px; border-radius:4px; font-family:'JetBrains Mono',monospace; font-weight:700;">3D MUTATION LOCUS ACTIVE</span>
        </div>
        <div style="font-size:11px; color:#94a3b8; font-family:'JetBrains Mono',monospace; margin-top:4px;">
          Investigate oncogenes, drug resistance gatekeepers, and execute targeted molecular docking simulations.
        </div>
      </div>
      <div style="text-align:right;">
        <div style="font-family:'Orbitron',sans-serif; font-size:11px; font-weight:700; color:#38bdf8;">J.A.R.V.I.S. UNIFIED COCKPIT</div>
        <div style="font-size:9px; color:#64748b; font-family:'JetBrains Mono',monospace;">3D LOCUS INSPECTION + VINA ENGINE</div>
      </div>
    </div>
    """)

    # 1. 6-TARGET BENCHMARK GENE SELECTOR TOOLBAR
    st.write("##### 📌 Benchmark Gene Selector (1-Click Header & Simulation Sync)")
    col_g1, col_g2, col_g3, col_g4, col_g5, col_g6 = st.columns(6)

    selected_gene_key = st.session_state.get("gene_explorer_selected_gene", "EGFR")

    with col_g1:
        if st.button("📌 EGFR\n7p11.2 Lung", use_container_width=True, type="primary" if selected_gene_key == "EGFR" else "secondary"):
            st.session_state["gene_explorer_selected_gene"] = "EGFR"
            st.session_state["selected_disease_target"] = GENE_TARGET_REGISTRY["EGFR"]["header_sync"]
            st.rerun()
    with col_g2:
        if st.button("📌 ABL1\n9q34.1 CML", use_container_width=True, type="primary" if selected_gene_key == "ABL1" else "secondary"):
            st.session_state["gene_explorer_selected_gene"] = "ABL1"
            st.session_state["selected_disease_target"] = GENE_TARGET_REGISTRY["ABL1"]["header_sync"]
            st.rerun()
    with col_g3:
        if st.button("📌 PTGS2\n1q31.1 COX-2", use_container_width=True, type="primary" if selected_gene_key == "PTGS2" else "secondary"):
            st.session_state["gene_explorer_selected_gene"] = "PTGS2"
            st.session_state["selected_disease_target"] = GENE_TARGET_REGISTRY["PTGS2"]["header_sync"]
            st.rerun()
    with col_g4:
        if st.button("📌 DPP4\n2q24.2 Diabetes", use_container_width=True, type="primary" if selected_gene_key == "DPP4" else "secondary"):
            st.session_state["gene_explorer_selected_gene"] = "DPP4"
            st.session_state["selected_disease_target"] = GENE_TARGET_REGISTRY["DPP4"]["header_sync"]
            st.rerun()
    with col_g5:
        if st.button("📌 InhA\nMtb Tuberculosis", use_container_width=True, type="primary" if selected_gene_key == "InhA" else "secondary"):
            st.session_state["gene_explorer_selected_gene"] = "InhA"
            st.session_state["selected_disease_target"] = GENE_TARGET_REGISTRY["InhA"]["header_sync"]
            st.rerun()
    with col_g6:
        if st.button("📌 PfDHFR\nMalaria TS", use_container_width=True, type="primary" if selected_gene_key == "PfDHFR" else "secondary"):
            st.session_state["gene_explorer_selected_gene"] = "PfDHFR"
            st.session_state["selected_disease_target"] = GENE_TARGET_REGISTRY["PfDHFR"]["header_sync"]
            st.rerun()

    gene_data = GENE_TARGET_REGISTRY.get(selected_gene_key, GENE_TARGET_REGISTRY["EGFR"])

    # 2. INTERACTIVE EXON MUTATIONAL HOTSPOT TOOLBAR (From Concept 2)
    exon_html = "".join([
        f'<div style="flex:1; background:rgba(15,23,42,0.8); border:1px solid rgba(148,163,184,0.25); border-radius:6px; padding:6px 10px; text-align:center;"><div style="font-family:\'Orbitron\',sans-serif; font-size:10px; font-weight:700; color:{color};">{exon_name}</div><div style="font-size:9px; color:#cbd5e1; font-family:\'JetBrains Mono\',monospace; margin-top:2px;">{desc}</div></div>'
        for exon_name, desc, color in gene_data["exons"]
    ])

    render_clean_html(f"""
    <div style="background:rgba(8,16,32,0.9); border:1px solid rgba(0,240,255,0.25); border-radius:8px; padding:10px 14px; margin-bottom:14px;">
      <div style="font-family:'Orbitron',sans-serif; font-size:11px; font-weight:700; color:#38bdf8; display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <span>{gene_data['symbol']} KINASE DOMAIN MUTATIONAL HOTSPOT ARCHITECTURE</span>
        <span style="font-size:9px; color:#94a3b8; font-family:'JetBrains Mono',monospace;">CHROMOSOME {gene_data['chromosome']} · {gene_data['transcript']}</span>
      </div>
      <div style="display:flex; gap:8px;">
        {exon_html}
      </div>
    </div>
    """)

    # Variant & Inhibitor Selectors
    col_sel1, col_sel2 = st.columns([1, 1])
    with col_sel1:
        variant_options = list(gene_data["variants"].keys())
        selected_variant = st.selectbox(
            "Select Genetic Variant / Mutation Locus",
            variant_options,
            help="Select wild-type sequence or a clinically validated drug resistance mutation."
        )
        variant_data = gene_data["variants"][selected_variant]

    with col_sel2:
        ligand_options = list(gene_data["compatible_ligands"].keys())
        selected_ligand_key = st.selectbox(
            "Select Candidate Inhibitor / Chemical Probe",
            ligand_options,
            help="Select an FDA-approved drug or experimental small molecule."
        )
        ligand_data = gene_data["compatible_ligands"][selected_ligand_key]

    # Target info banner
    st.info(
        f"**Gene**: `{gene_data['symbol']}` ({gene_data['full_name']}) | "
        f"Variant: **{variant_data['label']}** | "
        f"Selected Drug: **{ligand_data['name']}** ({ligand_data['generation']}) | "
        f"Pathway: `{gene_data['pathway']}`"
    )

    # =========================================================================
    # MAIN WORKBENCH: LEFT 3D MUTATION VIEWPORT (56%) | RIGHT TELEMETRY (44%)
    # =========================================================================
    col_left, col_right = st.columns([56, 44])

    # -------------------------------------------------------------------------
    # LEFT WING: 3D MUTATION LOCUS OBSIDIAN VIEWPORT (CONCEPT 1)
    # -------------------------------------------------------------------------
    with col_left:
        st.markdown(
            """
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
              <span style="font-family:'Orbitron',sans-serif; font-size:12px; font-weight:700; color:#38bdf8;">
                🔬 3D MUTATION LOCUS INSPECTOR
              </span>
              <span style="font-family:'JetBrains Mono',monospace; font-size:10px; color:#64748b;">
                Obsidian Darkroom (#02040a) · Monochromatic Slate
              </span>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Load clean receptor file
        rec_clean_path = Path(variant_data["receptor_clean"])
        if rec_clean_path.exists():
            pdb_content = rec_clean_path.read_text(errors="replace")
            view = py3Dmol.view(width=720, height=540)
            view.addModel(pdb_content, "pdb")

            # Sleek monochromatic slate cartoon (zero glare)
            view.setStyle({"model": 0}, {"cartoon": {"color": "#64748b", "opacity": 0.88}})

            # Highlight mutated gatekeeper residue in electric red/amber stick
            gk_num = variant_data.get("gatekeeper_num", 790)
            view.addStyle({"resi": gk_num}, {"stick": {"radius": 0.35, "color": "#ef4444"}})
            view.addStyle({"resi": gk_num}, {"sphere": {"radius": 1.2, "color": "#ef4444", "opacity": 0.35}})

            # Highlight nucleophile cysteine (e.g. Cys 797 in EGFR) in cyan
            cys_num = variant_data.get("cys_num")
            if cys_num:
                view.addStyle({"resi": cys_num}, {"stick": {"radius": 0.3, "color": "#00f0ff"}})

            view.setBackgroundColor("#02040a")
            view.zoomTo({"resi": gk_num})

            raw_html = view._make_html()
            rich_html = inject_camera_preset_toolbar(raw_html, has_ligand=True)
            components.html(rich_html, height=560, scrolling=False)
        else:
            st.warning(f"Receptor file `{rec_clean_path}` not found locally.")

        # Floating status banner
        render_clean_html(f"""
        <div style="display:flex; justify-content:space-between; background:rgba(8,16,32,0.85); border:1px solid rgba(0,240,255,0.25); border-radius:6px; padding:6px 12px; font-family:'JetBrains Mono',monospace; font-size:10px; margin-top:6px;">
          <span>Locus: <strong style="color:#ffffff;">{variant_data.get('exon', 'Exon 20')}</strong> ({variant_data['gatekeeper_res']})</span>
          <span>Clash: <strong style="color:#ef4444;">{variant_data.get('clash_overlap', '+0.35 Å')}</strong></span>
          <span>Status: <strong style="color:#10b981;">{variant_data.get('clinvar', 'Pathogenic')}</strong></span>
        </div>
        """)

    # -------------------------------------------------------------------------
    # RIGHT WING: MERGED GENOMIC TELEMETRY & DOCKING RUNNER (CONCEPT 1 + 2 + 3)
    # -------------------------------------------------------------------------
    with col_right:
        # 1. 4 HOLOGRAPHIC KPI TILES
        render_clean_html(f"""
        <div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:6px; margin-bottom:10px;">
          <div style="background:rgba(8,16,32,0.85); border:1px solid rgba(0,240,255,0.25); border-radius:6px; padding:8px; text-align:center;">
            <div style="font-size:8px; color:#64748b; text-transform:uppercase; font-family:'JetBrains Mono',monospace;">Locus</div>
            <div style="font-family:'Orbitron',sans-serif; font-size:12px; font-weight:800; color:#00f0ff; margin-top:2px;">{gene_data['chromosome']}</div>
            <div style="font-size:8px; color:#38bdf8; font-family:'JetBrains Mono',monospace;">Cytogenetic</div>
          </div>
          <div style="background:rgba(8,16,32,0.85); border:1px solid rgba(0,240,255,0.25); border-radius:6px; padding:8px; text-align:center;">
            <div style="font-size:8px; color:#64748b; text-transform:uppercase; font-family:'JetBrains Mono',monospace;">Transcript</div>
            <div style="font-family:'Orbitron',sans-serif; font-size:10px; font-weight:800; color:#cbd5e1; margin-top:4px;">{gene_data['transcript'][:11]}</div>
            <div style="font-size:8px; color:#10b981; font-family:'JetBrains Mono',monospace;">RefSeq NCBI</div>
          </div>
          <div style="background:rgba(8,16,32,0.85); border:1px solid rgba(0,240,255,0.25); border-radius:6px; padding:8px; text-align:center;">
            <div style="font-size:8px; color:#64748b; text-transform:uppercase; font-family:'JetBrains Mono',monospace;">Exon / Domain</div>
            <div style="font-family:'Orbitron',sans-serif; font-size:12px; font-weight:800; color:#ffffff; margin-top:2px;">{variant_data.get('exon', 'Exon 20')}</div>
            <div style="font-size:8px; color:#c084fc; font-family:'JetBrains Mono',monospace;">Kinase Core</div>
          </div>
          <div style="background:rgba(8,16,32,0.85); border:1px solid rgba(0,240,255,0.25); border-radius:6px; padding:8px; text-align:center;">
            <div style="font-size:8px; color:#64748b; text-transform:uppercase; font-family:'JetBrains Mono',monospace;">Relapse Freq</div>
            <div style="font-family:'Orbitron',sans-serif; font-size:11px; font-weight:800; color:#ef4444; margin-top:3px;">{variant_data.get('frequency', '50-60%')}</div>
            <div style="font-size:8px; color:#ef4444; font-family:'JetBrains Mono',monospace;">Clinical</div>
          </div>
        </div>
        """)

        # 2. BI-FACTORIAL RESISTANCE PARADOX DECK
        render_clean_html(f"""
        <div style="background:rgba(8,16,32,0.92); border:1px solid rgba(239,68,68,0.35); border-left:3px solid #ef4444; border-radius:8px; padding:10px 12px; margin-bottom:10px;">
          <div style="font-family:'Orbitron',sans-serif; font-size:11px; font-weight:700; color:#ef4444; display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(239,68,68,0.2); padding-bottom:4px; margin-bottom:6px;">
            <span>BI-FACTORIAL RESISTANCE PARADOX ({variant_data['label']})</span>
            <span style="font-size:9px; color:#94a3b8; font-family:'JetBrains Mono',monospace;">CLINICAL ONCOLOGY</span>
          </div>
          <div style="font-family:'JetBrains Mono',monospace; font-size:10px; line-height:1.5; color:#cbd5e1;">
            <div><strong style="color:#ef4444;">Factor A (Steric Overlap):</strong> {variant_data['gatekeeper_res']} expands sidechain volume ({variant_data.get('vol_change', '+40%')}), creating {variant_data.get('clash_overlap', '+0.35 Å')} collision against 1st-Gen TKIs.</div>
            <div style="margin-top:4px;"><strong style="color:#f59e0b;">Factor B (ATP Affinity Delta):</strong> {variant_data.get('atp_delta', '10× Affinity Increase')}, outcompeting reversible drug molecules.</div>
            <div style="margin-top:4px;"><strong style="color:#10b981;">Mechanism Rationale:</strong> {variant_data['clinical_context']}</div>
          </div>
        </div>
        """)

        # 3. PHARMACOGENOMIC DRUG SENSITIVITY MATRIX
        drugs_rows_html = "".join([
            f'<div style="display:flex; justify-content:space-between; padding:6px 10px; background:rgba(15,23,42,0.6); border-radius:4px; margin-bottom:4px; align-items:center;"><div><strong style="color:#ffffff;">{d["name"]}</strong><div style="font-size:9px; color:#94a3b8;">{d["generation"]}</div></div><div style="text-align:right;"><span style="background:rgba(0,0,0,0.4); border:1px solid {d["status_color"]}; color:{d["status_color"]}; padding:2px 6px; border-radius:3px; font-size:9px; font-weight:700;">{d["status"]}</span><div style="font-size:9px; color:#cbd5e1; margin-top:2px;">{d.get("pred_affinity", "-8.9 kcal/mol")}</div></div></div>'
            for d in gene_data["compatible_ligands"].values()
        ])

        render_clean_html(f"""
        <div style="background:rgba(8,16,32,0.85); border:1px solid rgba(0,240,255,0.2); border-radius:8px; padding:10px 12px; margin-bottom:10px;">
          <div style="font-family:'Orbitron',sans-serif; font-size:10px; font-weight:700; color:#00f0ff; display:flex; justify-content:space-between; border-bottom:1px solid rgba(255,255,255,0.08); padding-bottom:4px; margin-bottom:6px;">
            <span>PHARMACOGENOMIC DRUG SENSITIVITY PROFILER</span>
            <span style="color:#94a3b8; font-family:'JetBrains Mono',monospace;">{len(gene_data['compatible_ligands'])} CANDIDATES</span>
          </div>
          {drugs_rows_html}
        </div>
        """)

        # 4. SIMULATION EXECUTION TRIGGER & RESULTS STUDIO BRIDGE
        rec_pdbqt_path = Path(variant_data["receptor_pdbqt"])
        lig_pdbqt_path = Path(ligand_data["pdbqt"])
        files_ready = rec_pdbqt_path.exists() and lig_pdbqt_path.exists()

        render_clean_html(f"""
        <div style="background:rgba(8,16,32,0.85); border:1px solid rgba(16,185,129,0.3); border-radius:8px; padding:10px 12px;">
          <div style="font-family:'Orbitron',sans-serif; font-size:10px; font-weight:700; color:#10b981; display:flex; justify-content:space-between; margin-bottom:6px;">
            <span>⚡ TARGETED MUTATION DOCKING EXECUTION</span>
            <span style="color:#94a3b8; font-family:'JetBrains Mono',monospace;">VINA v1.2.7</span>
          </div>
          <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; font-family:'JetBrains Mono',monospace; font-size:9px; color:#cbd5e1; margin-bottom:6px;">
            <div style="background:rgba(15,23,42,0.6); padding:4px 6px; border-radius:4px;">Center: <strong style="color:#38bdf8;">({variant_data['center'][0]:.1f}, {variant_data['center'][1]:.1f}, {variant_data['center'][2]:.1f})</strong></div>
            <div style="background:rgba(15,23,42,0.6); padding:4px 6px; border-radius:4px;">Box Size: <strong style="color:#38bdf8;">({variant_data['size'][0]:.0f}, {variant_data['size'][1]:.0f}, {variant_data['size'][2]:.0f} Å)</strong></div>
          </div>
        </div>
        """)

        c_sl1, c_sl2 = st.columns(2)
        with c_sl1:
            exhaustiveness = st.slider("Vina Exhaustiveness", min_value=1, max_value=16, value=4, step=1)
        with c_sl2:
            num_modes = st.slider("Modes to Generate", min_value=1, max_value=9, value=5, step=1)

        run_btn = st.button("🚀 EXECUTE TARGETED MUTATION DOCKING SIMULATION", type="primary", use_container_width=True)

        if run_btn:
            if not files_ready:
                st.error("Cannot run simulation: Required PDBQT files missing locally.")
            else:
                with st.spinner(f"Executing AutoDock Vina on {selected_gene_key} {selected_variant} with {ligand_data['name']}..."):
                    docking_res = execute_docking_job(
                        receptor_path=str(rec_pdbqt_path),
                        ligand_path=str(lig_pdbqt_path),
                        center=variant_data["center"],
                        size=variant_data["size"],
                        exhaustiveness=exhaustiveness,
                        num_modes=num_modes,
                        target_name=f"{selected_gene_key} ({selected_variant})",
                        ligand_name=ligand_data["name"],
                        notes=f"Gene Explorer Guided Run: {selected_gene_key} {selected_variant} x {ligand_data['name']}"
                    )

                    contact_res = analyze_interactions(
                        protein_pdb_path=str(rec_clean_path),
                        ligand_pdbqt_path=docking_res["output_file"],
                        cutoff_distance=4.0,
                        pose_index=1,
                        target_name=f"{selected_gene_key} ({selected_variant})",
                        ligand_name=ligand_data["name"]
                    )

                    best_score = docking_res["best_affinity"]
                    st.session_state["docking_result"] = docking_res
                    st.session_state["interactions"] = contact_res
                    st.session_state["live_docking_result"] = docking_res
                    st.session_state["live_docking_protein_view"] = str(rec_clean_path)
                    st.session_state["live_docking_target_name"] = f"{selected_gene_key} ({selected_variant})"
                    st.session_state["live_docking_ligand_name"] = ligand_data["name"]
                    st.session_state["active_run"] = {
                        "target_name": f"{selected_gene_key} ({selected_variant})",
                        "ligand_name": ligand_data["name"],
                        "best_affinity": best_score,
                        "output_file": docking_res["output_file"],
                        "manifest_file": docking_res["manifest_file"],
                        "protein_path": str(rec_clean_path)
                    }
                    st.session_state["gene_explorer_completed"] = True
                    st.success(f"✓ Docking Simulation Complete! Best Binding Affinity: {best_score:.2f} kcal/mol")

        # Results Studio Handoff Notification
        if st.session_state.get("gene_explorer_completed") and "active_run" in st.session_state:
            run_data = st.session_state["active_run"]
            render_clean_html(f"""
            <div style="background:rgba(16,185,129,0.1); border:1px solid #10b981; border-radius:6px; padding:10px; margin-top:8px; font-family:'JetBrains Mono',monospace; font-size:10px;">
              <div style="font-family:'Orbitron',sans-serif; font-size:11px; font-weight:700; color:#10b981; margin-bottom:4px;">
                ✓ SIMULATION EVALUATED & SYNCHRONIZED
              </div>
              <div>Predicted Affinity: <strong style="color:#ffffff;">{run_data['best_affinity']:.2f} kcal/mol</strong> | PDBQT Output Saved</div>
              <div style="color:#94a3b8; margin-top:4px;">Proceed to <strong>Results Studio</strong> in the sidebar to inspect 3D interactions in detail.</div>
            </div>
            """)
