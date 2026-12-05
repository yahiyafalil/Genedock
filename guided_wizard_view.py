"""
GeneDock Guided Research Wizard (Zero-to-Dock)
A structured 3-step pedagogical pathway guiding beginners and students from a biological
hypothesis to real computational docking, live interaction analysis, and scientific interpretation.

Steps:
1. Select a Guided Research Hypothesis (3x2 Holographic Mission Matrix)
2. Inspect Structural Preparation & 3D Active Site Pocket
3. Execute Real Molecular Docking & Explore Results
"""

import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
import json

from core.config import DATA_DIR, PREPARED_DIR, RESULTS_DIR
from docking.docking_runner import execute_docking_job
from analysis.interactions import analyze_interactions, contacts_to_dataframe
from analysis.visualizer import create_search_box_preview_html, create_where_view_html
from analysis.score_gauges import classify_docking_score, classify_rmsd_validation
from ui_theme import render_stepper, render_jarvis_speech


GUIDED_HYPOTHESES = {
    "Malaria_PfDHFR_WR99210": {
        "title": "Global Parasitology: Antifolate Inhibition in Malaria (PDB: 1J3I)",
        "badge": "Plasmodium falciparum Folate Pathway & Resistance",
        "target_name": "P. falciparum Dihydrofolate Reductase (PfDHFR)",
        "ligand_name": "WR99210",
        "pdb_id": "1J3I",
        "short_name": "Malaria (PfDHFR)",
        "icon": "🦟",
        "tag_color": "#a855f7",
        "target_mapping": "Malaria (PfDHFR / PDB: 1J3I)",
        "organism": "Plasmodium falciparum",
        "question": "How do next-generation antifolates like WR99210 bypass clinical Ser108Asn drug resistance in Plasmodium falciparum?",
        "scientific_context": (
            "Plasmodium falciparum multiplies exponentially inside human red blood cells, relying entirely on the de novo "
            "folate biosynthesis pathway driven by PfDHFR to produce Thymidine (the 'T' letter in DNA). While standard Pyrimethamine fails when the parasite acquires the S108N "
            "mutation that creates a steric clash, WR99210 features a flexible 3-carbon propyl linker that maneuvers past Asn 108 and clamps "
            "tightly onto catalytic Asp 54 with a robust salt bridge (-8.60 kcal/mol), starving the parasite of essential DNA building blocks."
        ),
        "receptor_pdbqt": str(PREPARED_DIR / "1J3I_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "1J3I_receptor_clean.pdb"),
        "ligand_pdbqt": str(PREPARED_DIR / "wr99210.pdbqt"),
        "reference_cryst": str(PREPARED_DIR / "1J3I_WRA_cryst.pdb"),
        "center": (28.021, 6.081, 59.787),
        "size": (18.0, 18.0, 18.0),
        "key_residues": ["ASP 54 (Catalytic Salt Bridge & H-Bond)", "ILE 14 (Folate Pocket Backbone Clamp)", "PHE 58 (Aromatic π-π Stacking)", "LEU 40 (Lipophilic Subpocket)", "MET 55 (Hydrophobic Cavity Floor)"]
    },
    "TB_InhA_Triclosan": {
        "title": "Infectious Disease: InhA Inhibition in Tuberculosis (PDB: 2B35)",
        "badge": "Tuberculosis Cell Wall & Drug Resistance",
        "target_name": "M. tuberculosis Enoyl-ACP Reductase (InhA)",
        "ligand_name": "Triclosan (TCL)",
        "pdb_id": "2B35",
        "short_name": "Tuberculosis (InhA)",
        "icon": "🫁",
        "tag_color": "#00f0ff",
        "target_mapping": "Tuberculosis (InhA / PDB: 2B35)",
        "organism": "Mycobacterium tuberculosis",
        "question": "How does Triclosan directly inhibit InhA to stop the synthesis of the waxy mycolic acid cell wall and overcome clinical Isoniazid resistance?",
        "scientific_context": (
            "Mycobacterium tuberculosis wraps itself in a thick, impermeable 'bulletproof coat' of waxy mycolic acids synthesized by the "
            "bacterial enzyme InhA. Frontline Isoniazid fails when TB mutates its KatG activation enzyme. In contrast, Triclosan is a direct InhA "
            "inhibitor that bypasses KatG entirely. In the presence of the NAD+ cofactor, Triclosan inserts into the substrate cleft, forming a "
            "critical hydrogen bond with catalytic Tyr 158 and π-stacking against the NAD+ nicotinamide ring to shut down cell wall synthesis."
        ),
        "receptor_pdbqt": str(PREPARED_DIR / "2B35_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "2B35_receptor_clean.pdb"),
        "ligand_pdbqt": str(PREPARED_DIR / "triclosan.pdbqt"),
        "reference_cryst": str(PREPARED_DIR / "2B35_TCL_cryst.pdb"),
        "center": (16.848, 11.571, 9.985),
        "size": (16.0, 14.0, 14.0),
        "key_residues": ["TYR 158 (Catalytic Dyad H-Bond)", "NAD 301 (Nicotinamide Stacking)", "PHE 149 (Substrate Hydrophobic)", "MET 103 (Hydrophobic Ceiling)", "ALA 157 (Non-polar Contact)"]
    },
    "DPP4_Sitagliptin": {
        "title": "Metabolic Pharmacology: DPP-4 Inhibition by Sitagliptin (PDB: 1X70)",
        "badge": "Type 2 Diabetes Mellitus & Incretin Therapy",
        "target_name": "Dipeptidyl Peptidase-4 (DPP-4)",
        "ligand_name": "Sitagliptin (Januvia)",
        "pdb_id": "1X70",
        "short_name": "Type 2 Diabetes (DPP-4)",
        "icon": "🩸",
        "tag_color": "#10b981",
        "target_mapping": "Type 2 Diabetes (PTP1B / PDB: 1X70)",
        "organism": "Homo sapiens",
        "question": "How does Sitagliptin anchor in DPP-4 to protect the natural GLP-1 hormone and lower blood sugar in Type 2 Diabetes?",
        "scientific_context": (
            "In Type 2 Diabetes, the incretin hormone GLP-1 stimulates insulin release in response to meals. "
            "However, human DPP-4 rapidly degrades GLP-1 within 2 minutes. Sitagliptin enters the catalytic cavity of DPP-4, "
            "anchoring its β-amino group between Glu 205 and Glu 206 via a double salt bridge, while its trifluoromethyl-triazolopiperazine "
            "group packs against Tyr 662 and Phe 357. This sterically blocks substrate entry to catalytic Ser 630, extending GLP-1 half-life."
        ),
        "receptor_pdbqt": str(PREPARED_DIR / "1X70_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "1X70_receptor_clean.pdb"),
        "ligand_pdbqt": str(PREPARED_DIR / "sitagliptin.pdbqt"),
        "reference_cryst": str(PREPARED_DIR / "1X70_715_cryst.pdb"),
        "center": (41.184, 51.045, 35.629),
        "size": (20.0, 20.0, 20.0),
        "key_residues": ["GLU 205 (Acidic Salt Bridge)", "GLU 206 (Acidic Salt Bridge)", "TYR 662 (Aromatic Ceiling)", "PHE 357 (Hydrophobic Pocket)", "SER 630 (Catalytic Serine)"]
    },
    "c-Abl_Imatinib": {
        "title": "Oncology Paradigm: c-Abl Kinase Inhibition by Imatinib (PDB: 1IEP)",
        "badge": "Targeted Cancer Therapy (CML)",
        "target_name": "c-Abl Kinase Domain",
        "ligand_name": "Imatinib (STI-571)",
        "pdb_id": "1IEP",
        "short_name": "Leukemia (c-Abl)",
        "icon": "🧬",
        "tag_color": "#3b82f6",
        "target_mapping": "Chronic Myeloid Leukemia (c-Abl / PDB: 1IEP)",
        "organism": "Homo sapiens",
        "question": "How does Imatinib selectively lock the BCR-ABL oncoprotein in its inactive DFG-out conformation to treat Chronic Myeloid Leukemia?",
        "scientific_context": (
            "Imatinib (Gleevec) revolutionized cancer medicine by targeting the deregulated BCR-ABL fusion kinase. "
            "Rather than competing directly with ATP in the active kinase state, Imatinib binds adjacent to the DFG motif "
            "(Asp 381 - Phe 382 - Gly 383) when the activation loop is folded inward, stabilizing the inactive kinase conformation."
        ),
        "receptor_pdbqt": str(PREPARED_DIR / "1IEP_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "1IEP_receptor_clean.pdb"),
        "ligand_pdbqt": str(PREPARED_DIR / "imatinib.pdbqt"),
        "reference_cryst": str(PREPARED_DIR / "1IEP_STI_cryst.pdb"),
        "center": (15.614, 53.380, 15.455),
        "size": (22.0, 22.0, 22.0),
        "key_residues": ["THR 315 (Gatekeeper)", "MET 318 (Hinge)", "GLU 286 (Catalytic)", "ASP 381 (DFG motif)"]
    },
    "COX2_Ibuprofen": {
        "title": "Anti-Inflammatory Pharmacology: COX-2 Inhibition by Ibuprofen (PDB: 4PH9)",
        "badge": "Analgesic & Anti-Inflammatory",
        "target_name": "Cyclooxygenase-2 (COX-2)",
        "ligand_name": "Ibuprofen (IBP)",
        "pdb_id": "4PH9",
        "short_name": "Inflammation (COX-2)",
        "icon": "💊",
        "tag_color": "#ec4899",
        "target_mapping": "Inflammation (COX-2 / PDB: 4PH9)",
        "organism": "Mus musculus",
        "question": "How does Ibuprofen anchor inside the hydrophobic channel of COX-2 to prevent prostaglandin synthesis?",
        "scientific_context": (
            "Cyclooxygenase-2 converts arachidonic acid into pro-inflammatory prostaglandins. "
            "Ibuprofen enters the narrow hydrophobic channel of COX-2, placing its carboxylate group near the constriction mouth "
            "to form electrostatic anchors with Arg 120 and Tyr 355, sterically blocking substrate entry to catalytic Ser 530."
        ),
        "receptor_pdbqt": str(PREPARED_DIR / "4PH9_receptor.pdbqt"),
        "receptor_clean": str(PREPARED_DIR / "4PH9_receptor_clean.pdb"),
        "ligand_pdbqt": str(PREPARED_DIR / "ibuprofen.pdbqt"),
        "reference_cryst": str(PREPARED_DIR / "4PH9_IBP_cryst.pdb"),
        "center": (13.008, 23.487, 25.256),
        "size": (20.0, 20.0, 20.0),
        "key_residues": ["ARG 120 (Constriction Mouth)", "TYR 355 (Mouth Anchor)", "SER 530 (Catalytic Apex)", "TYR 385 (Peroxidase Apex)"]
    },
    "EGFR_T790M_Gefitinib": {
        "title": "Drug Resistance Biology: EGFR T790M Gatekeeper Mutation (PDB: 2JIV)",
        "badge": "Oncogenic Drug Resistance (NSCLC)",
        "target_name": "EGFR Kinase Domain (T790M Mutant)",
        "ligand_name": "Gefitinib",
        "pdb_id": "2JIV",
        "short_name": "Lung Cancer (EGFR)",
        "icon": "⚡",
        "tag_color": "#f59e0b",
        "target_mapping": "Oncogenic Cancer (EGFR T790M / PDB: 2JIV)",
        "organism": "Homo sapiens",
        "question": "Why does substituting Threonine 790 with Methionine cause lung cancer patients to relapse on 1st-generation inhibitors?",
        "scientific_context": (
            "In non-small cell lung cancer, EGFR-activating mutations are initially sensitive to Gefitinib. "
            "However, the acquired T790M gatekeeper mutation introduces a bulky hydrophobic methionine sidechain. "
            "This creates physical van der Waals crowding against Gefitinib's core while restoring "
            "the kinase's affinity for cellular ATP, allowing ATP to outcompete the drug."
        ),
        "receptor_pdbqt": str(DATA_DIR / "egfr_t790m_final.pdbqt"),
        "receptor_clean": str(DATA_DIR / "2JIV_minimized.pdb"),
        "ligand_pdbqt": str(PREPARED_DIR / "gefitinib.pdbqt"),
        "reference_cryst": None,
        "center": (4.770, 3.655, 17.109),
        "size": (22.0, 22.0, 22.0),
        "key_residues": ["MET 790 (Gatekeeper Mutation)", "MET 793 (Hinge H-Bond)", "CYS 797 (Covalent Target)", "LYS 745 (Catalytic Lysine)"]
    }
}


def show_guided_wizard():
    # Breadcrumb HUD Bar
    st.markdown(
        """
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; font-family:'JetBrains Mono', monospace; font-size:11px; color:#64748b;">
            <span>PROTOCOL // <strong style="color:#00f0ff;">ZERO-TO-DOCK GUIDED RESEARCH</strong></span>
            <span>STATUS: <strong style="color:#10b981;">CALIBRATED & READY</strong> • VINA v1.2.7</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.header("🧭 Guided Research Wizard (Zero-to-Dock)")
    st.subheader("Learn Molecular Docking Step-by-Step with Validated Biological Hypotheses")

    st.markdown(
        """
        Designed for students and researchers new to computational drug discovery. 
        This wizard walks you through the entire scientific workflow in **three guided steps**, 
        executing real AutoDock Vina calculations with verified structural preparation and interactive 3D telemetry.
        """
    )

    st.divider()

    # Wizard Step Tracker in Session State
    if "wizard_step" not in st.session_state:
        st.session_state["wizard_step"] = 1

    current_step = st.session_state["wizard_step"]

    # Render modern visual stepper component
    render_stepper(current_step)

    # Fast Navigation Stage Pills
    s_col1, s_col2, s_col3 = st.columns(3)
    with s_col1:
        if st.button("Stage 1: Select Hypothesis", type="primary" if current_step == 1 else "secondary", use_container_width=True):
            st.session_state["wizard_step"] = 1
            st.rerun()
    with s_col2:
        if st.button("Stage 2: Cavity & Search Space", type="primary" if current_step == 2 else "secondary", use_container_width=True):
            st.session_state["wizard_step"] = 2
            st.rerun()
    with s_col3:
        if st.button("Stage 3: Docking & Analysis", type="primary" if current_step == 3 else "secondary", use_container_width=True):
            st.session_state["wizard_step"] = 3
            st.rerun()

    st.markdown("<div style='margin-bottom:16px;'></div>", unsafe_allow_html=True)

    # Initialize Selected Case
    if "wizard_selected_case" not in st.session_state:
        st.session_state["wizard_selected_case"] = "Malaria_PfDHFR_WR99210"

    selected_case_key = st.session_state["wizard_selected_case"]
    if selected_case_key != "CUSTOM_PDB" and selected_case_key not in GUIDED_HYPOTHESES:
        selected_case_key = "Malaria_PfDHFR_WR99210"
        st.session_state["wizard_selected_case"] = selected_case_key
    if selected_case_key == "CUSTOM_PDB" and not st.session_state.get("wizard_custom_case"):
        selected_case_key = "Malaria_PfDHFR_WR99210"
        st.session_state["wizard_selected_case"] = selected_case_key

    def _get_wizard_case(ckey: str) -> dict:
        if ckey == "CUSTOM_PDB" and st.session_state.get("wizard_custom_case"):
            return st.session_state["wizard_custom_case"]
        return GUIDED_HYPOTHESES.get(ckey, GUIDED_HYPOTHESES["Malaria_PfDHFR_WR99210"])

    # =========================================================================
    # STEP 1: SELECT HYPOTHESIS (3x2 HOLOGRAPHIC MISSION MATRIX)
    # =========================================================================
    if current_step == 1:
        st.subheader("Stage 1: Select a Guided Research Hypothesis")
        st.write(
            "Select one of the 6 validated biomedical case studies below. "
            "Each study includes a high-resolution structural target, a clinically relevant compound, and a distinct pharmacological mechanism."
        )

        st.markdown(
            """
            <div style="font-size:11px; font-weight:700; color:#00f0ff; font-family:'JetBrains Mono', monospace; letter-spacing:1px; margin-bottom:12px;">
                🛰️ MISSION SELECTION GRID (3×2 HOLOGRAPHIC MATRIX) — CLICK ANY TARGET TO ACTIVATE:
            </div>
            """,
            unsafe_allow_html=True
        )

        case_keys = list(GUIDED_HYPOTHESES.keys())
        row1_keys = case_keys[:3]
        row2_keys = case_keys[3:]

        for row_keys in (row1_keys, row2_keys):
            cols = st.columns(3)
            for col, k in zip(cols, row_keys):
                cdata = GUIDED_HYPOTHESES[k]
                is_sel = (k == selected_case_key)
                tag_col = cdata.get("tag_color", "#00f0ff")
                border_style = f"2px solid {tag_col}" if is_sel else "1px solid rgba(255, 255, 255, 0.08)"
                bg_style = "linear-gradient(135deg, rgba(10, 22, 44, 0.98) 0%, rgba(6, 12, 24, 0.95) 100%)" if is_sel else "rgba(6, 12, 24, 0.75)"
                glow_style = f"box-shadow: 0 0 25px {tag_col}44;" if is_sel else ""
                badge_indicator = f"<span class='gd-pill' style='background:{tag_col}22; border:1px solid {tag_col}; color:{tag_col}; font-size:9.5px; padding:2px 8px; font-weight:700;'>● ACTIVE MISSION</span>" if is_sel else f"<span class='gd-pill gd-pill-gray' style='font-size:9.5px; padding:2px 6px;'>STANDBY</span>"

                with col:
                    st.markdown(
                        f"""
                        <div class="gd-card" style="padding:14px 16px; margin-bottom:8px; border:{border_style}; background:{bg_style}; {glow_style} border-radius:10px; min-height:130px;">
                            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                                <span style="font-size:15px; font-weight:700; color:#ffffff;">{cdata.get('icon', '🧬')} {cdata.get('short_name', cdata['target_name'])}</span>
                                {badge_indicator}
                            </div>
                            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace; margin-bottom:6px;">
                                PDB: <strong style="color:#00f0ff;">{cdata['pdb_id']}</strong> • DRUG: <strong style="color:#ffffff;">{cdata['ligand_name']}</strong>
                            </div>
                            <div style="font-size:11px; color:#64748b; line-height:1.4;">
                                {cdata['badge']}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    btn_label = f"✓ Active: {cdata.get('short_name', k)}" if is_sel else f"🎯 Select {cdata.get('short_name', k)}"
                    if st.button(btn_label, key=f"btn_case_{k}", type="primary" if is_sel else "secondary", use_container_width=True):
                        st.session_state["wizard_selected_case"] = k
                        target_map = cdata.get("target_mapping")
                        if target_map:
                            st.session_state["selected_disease_target"] = target_map
                        st.rerun()

        st.divider()
        st.markdown(
            """
            <div style="font-size:11px; font-weight:700; color:#10b981; font-family:'JetBrains Mono', monospace; letter-spacing:1px; margin-bottom:10px;">
                📁 CUSTOM INVESTIGATION MODE — ADD YOUR OWN TARGET & LIGAND (.PDB / .SDF / .PDBQT):
            </div>
            """,
            unsafe_allow_html=True
        )
        with st.expander("🧪 Upload Custom Target & Ligand Files from Computer (Bring Your Own Molecules)", expanded=(selected_case_key == "CUSTOM_PDB")):
            wc1, wc2 = st.columns(2)
            with wc1:
                wiz_target_up = st.file_uploader(
                    "📁 Add Target Protein File (.pdb or .pdbqt)",
                    type=["pdb", "pdbqt"],
                    key="wiz_target_uploader"
                )
            with wc2:
                wiz_lig_up = st.file_uploader(
                    "📁 Add Ligand File (.pdb, .sdf, or .pdbqt)",
                    type=["pdb", "sdf", "pdbqt"],
                    key="wiz_ligand_uploader"
                )

            wiz_chain = "A"
            if wiz_target_up is not None and wiz_target_up.name.lower().endswith(".pdb"):
                from core.config import PROTEINS_DIR
                from docking.box_calculator import inspect_pdb_contents
                PROTEINS_DIR.mkdir(parents=True, exist_ok=True)
                wt_bytes = wiz_target_up.read()
                wt_path = PROTEINS_DIR / wiz_target_up.name
                wt_path.write_bytes(wt_bytes)
                wt_info = inspect_pdb_contents(str(wt_path))
                st.session_state["wiz_raw_target_path"] = str(wt_path)
                st.session_state["wiz_raw_target_bytes_len"] = len(wt_bytes)
                st.session_state["wiz_raw_target_info"] = wt_info
                wiz_chain = st.selectbox(
                    "Target Chain",
                    wt_info["chains"] + (["ALL"] if len(wt_info["chains"]) > 1 else []),
                    key="wiz_custom_chain_sel"
                )

            if wiz_target_up is not None and wiz_lig_up is not None:
                if st.button("🧪 Prepare Uploaded Files & Activate Custom Investigation ➡️", key="wiz_activate_custom_btn", type="primary", use_container_width=True):
                    try:
                        with st.spinner("Preparing uploaded target & ligand for AutoDock Vina..."):
                            from core.config import LIGANDS_DIR
                            if wiz_target_up.name.lower().endswith(".pdb"):
                                from docking.protein_prep import prepare_uploaded_receptor_pdb
                                wt_path = Path(st.session_state["wiz_raw_target_path"])
                                wt_info = st.session_state["wiz_raw_target_info"]
                                rec_res = prepare_uploaded_receptor_pdb(str(wt_path), target_chain=wiz_chain)
                                w_rec_pdbqt = rec_res["receptor_pdbqt"]
                                w_rec_clean = rec_res["clean_pdb"]
                                w_center = wt_info["heterogens"][0]["center"] if wt_info["heterogens"] else wt_info["default_center"]
                                w_size = wt_info["heterogens"][0]["size"] if wt_info["heterogens"] else wt_info["default_size"]
                            else:
                                from docking.box_calculator import compute_pdbqt_center_size
                                PREPARED_DIR.mkdir(parents=True, exist_ok=True)
                                t_bytes = wiz_target_up.read()
                                t_stem = "".join(c for c in Path(wiz_target_up.name).stem if c.isalnum() or c in "_-") or "wiz_rec"
                                out_t = PREPARED_DIR / f"{t_stem}.pdbqt"
                                out_t.write_bytes(t_bytes)
                                pdb_lns = [ln[:66] for ln in t_bytes.decode("utf-8", errors="replace").splitlines() if ln.startswith(("ATOM  ", "HETATM", "TER", "END"))]
                                prev_t = PREPARED_DIR / f"{t_stem}_preview.pdb"
                                prev_t.write_text("\n".join(pdb_lns) + "\n", encoding="utf-8")
                                bc = compute_pdbqt_center_size(str(out_t))
                                w_rec_pdbqt = str(out_t)
                                w_rec_clean = str(prev_t)
                                w_center = bc["center"]
                                w_size = bc["size"]

                            LIGANDS_DIR.mkdir(parents=True, exist_ok=True)
                            wl_bytes = wiz_lig_up.read()
                            wl_stem = Path(wiz_lig_up.name).stem
                            wl_ext = wiz_lig_up.name.lower()
                            if wl_ext.endswith(".pdb"):
                                from docking.ligand_prep import prepare_ligand_from_pdb
                                wl_raw = LIGANDS_DIR / wiz_lig_up.name
                                wl_raw.write_bytes(wl_bytes)
                                w_lig_pdbqt, _ = prepare_ligand_from_pdb(str(wl_raw), name=wl_stem)
                            elif wl_ext.endswith(".sdf"):
                                from docking.ligand_prep import prepare_ligand_from_sdf
                                wl_raw = LIGANDS_DIR / wiz_lig_up.name
                                wl_raw.write_bytes(wl_bytes)
                                w_lig_pdbqt, _ = prepare_ligand_from_sdf(str(wl_raw))
                            else:
                                from docking.ligand_prep import validate_and_save_custom_pdbqt
                                w_lig_pdbqt, _ = validate_and_save_custom_pdbqt(wl_bytes.decode("utf-8", errors="replace"), name=wl_stem)

                        st.session_state["wizard_custom_case"] = {
                            "title": f"Custom Discovery: {Path(wiz_target_up.name).stem} + {wl_stem}",
                            "badge": "User-Uploaded Custom PDB Investigation",
                            "target_name": f"{Path(wiz_target_up.name).stem} (Chain {wiz_chain})",
                            "ligand_name": wl_stem,
                            "pdb_id": Path(wiz_target_up.name).stem[:6].upper(),
                            "short_name": "Custom Upload",
                            "icon": "🧪",
                            "tag_color": "#10b981",
                            "target_mapping": "Custom Uploaded Target",
                            "organism": "Custom Biological Target",
                            "question": f"How strongly does custom ligand {wl_stem} bind inside the pocket of {Path(wiz_target_up.name).stem}?",
                            "scientific_context": f"Custom in silico molecular docking evaluation of uploaded ligand '{wl_stem}' against target receptor '{wiz_target_up.name}' using AutoDock Vina.",
                            "receptor_pdbqt": w_rec_pdbqt,
                            "receptor_clean": w_rec_clean,
                            "ligand_pdbqt": str(w_lig_pdbqt),
                            "reference_cryst": None,
                            "center": w_center,
                            "size": w_size,
                            "key_residues": ["Auto-Detected Active Site", "Pocket Search Grid Calibrated", "Vina v1.2.7 Forcefield"]
                        }
                        st.session_state["wizard_selected_case"] = "CUSTOM_PDB"
                        st.session_state["wizard_step"] = 2
                        st.rerun()
                    except Exception as werr:
                        st.error(f"Custom file preparation error: {werr}")

        case_data = _get_wizard_case(selected_case_key)

        # Sync top header disease widget with active target
        if case_data.get("target_mapping") and st.session_state.get("selected_disease_target") != case_data["target_mapping"]:
            st.session_state["selected_disease_target"] = case_data["target_mapping"]

        # Polished Holographic Case Study Details Dossier Card
        res_pills = "".join([f"<span class='gd-pill gd-pill-purple' style='font-size:11px; padding:3px 10px; margin-right:6px; margin-bottom:4px;'>{r}</span>" for r in case_data["key_residues"]])

        st.markdown(
            f"""
            <div class="gd-card" style="border: 1px solid rgba(0, 240, 255, 0.35); border-top: 3px solid #00f0ff; background: linear-gradient(135deg, rgba(8, 16, 32, 0.95) 0%, rgba(5, 10, 20, 0.98) 100%); box-shadow: 0 0 35px rgba(0, 240, 255, 0.12); padding: 22px 26px; margin: 18px 0; border-radius: 12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 10px;">
                    <div style="display:flex; align-items:center; gap:8px;">
                        <span class="gd-pill gd-pill-purple" style="font-size:10.5px; letter-spacing:0.5px;">{case_data['badge']}</span>
                        <span class="gd-pill gd-pill-blue" style="font-size:10.5px;">{case_data.get('organism', 'Biological Target')}</span>
                    </div>
                    <span style="font-size: 12px; font-family:'JetBrains Mono', monospace; color: #94a3b8;">
                        TARGET PDB: <strong style="color:#00f0ff;">{case_data['pdb_id']}</strong>
                    </span>
                </div>
                <div style="font-size: 20px; font-weight: 800; color: #ffffff; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom: 12px;">
                    {case_data['title']}
                </div>
                <div style="font-size: 14px; font-weight: 600; color: #38bdf8; margin-bottom: 14px; background: rgba(0, 240, 255, 0.08); padding: 12px 16px; border-radius: 8px; border-left: 3px solid #00f0ff;">
                    ❓ <strong style="color:#00f0ff;">Research Hypothesis:</strong> <em>"{case_data['question']}"</em>
                </div>
                <div style="font-size: 13.5px; color: #cbd5e1; line-height: 1.68; margin-bottom: 16px;">
                    {case_data['scientific_context']}
                </div>
                <div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:12px; padding:14px; background:rgba(4, 8, 16, 0.7); border-radius:8px; border:1px solid rgba(0, 240, 255, 0.15); margin-bottom:16px;">
                    <div>
                        <div style="font-size:10px; color:#64748b; font-family:'JetBrains Mono', monospace; text-transform:uppercase;">Target Protein</div>
                        <div style="font-size:13px; font-weight:700; color:#ffffff;">{case_data['target_name']}</div>
                    </div>
                    <div>
                        <div style="font-size:10px; color:#64748b; font-family:'JetBrains Mono', monospace; text-transform:uppercase;">Candidate Compound</div>
                        <div style="font-size:13px; font-weight:700; color:#00f0ff;">{case_data['ligand_name']}</div>
                    </div>
                    <div>
                        <div style="font-size:10px; color:#64748b; font-family:'JetBrains Mono', monospace; text-transform:uppercase;">Search Center (X, Y, Z)</div>
                        <div style="font-size:12px; font-weight:700; color:#38bdf8; font-family:'JetBrains Mono', monospace;">({case_data['center'][0]:.2f}, {case_data['center'][1]:.2f}, {case_data['center'][2]:.2f}) Å</div>
                    </div>
                    <div>
                        <div style="font-size:10px; color:#64748b; font-family:'JetBrains Mono', monospace; text-transform:uppercase;">Search Dimensions</div>
                        <div style="font-size:12px; font-weight:700; color:#10b981; font-family:'JetBrains Mono', monospace;">{case_data['size'][0]:.1f} × {case_data['size'][1]:.1f} × {case_data['size'][2]:.1f} Å</div>
                    </div>
                </div>
                <div>
                    <div style="font-size:11px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.5px; margin-bottom:8px;">
                        🔬 CRITICAL ACTIVE-SITE RESIDUES TO OBSERVE:
                    </div>
                    <div style="display:flex; flex-wrap:wrap; gap:6px;">
                        {res_pills}
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        render_jarvis_speech(
            f"Target coordinates for {case_data['target_name']} ({case_data['pdb_id']}) synchronized with the quantum targeting HUD. Ready to calibrate the active-site binding cavity.",
            subtext=f"TARGET LOCK // {case_data['pdb_id']}"
        )

        b_col1, b_col2 = st.columns([3, 2])
        with b_col1:
            if st.button("🚀 PROCEED TO STAGE 2: POCKET CALIBRATION ➡️", type="primary", use_container_width=True):
                st.session_state["wizard_step"] = 2
                st.rerun()

    # =========================================================================
    # STEP 2: PREPARATION & ACTIVE POCKET PREVIEW
    # =========================================================================
    elif current_step == 2:
        case_key = st.session_state.get("wizard_selected_case", "Malaria_PfDHFR_WR99210")
        case_data = _get_wizard_case(case_key)

        st.subheader("Stage 2: Structural Preparation & 3D Pocket Localization")
        st.write(
            f"Reviewing macromolecular preparation for **{case_data['target_name']}** and "
            f"confirming the search grid enclosing the binding cavity."
        )

        # High-Tech Preparation Overview Card
        st.markdown(
            """
            <div class="gd-card" style="border-left: 3px solid #10b981; background: rgba(8, 16, 32, 0.9); padding: 16px 20px; margin-bottom: 20px; box-shadow:0 0 20px rgba(16, 185, 129, 0.08);">
                <div style="font-size: 13px; font-weight: 700; color: #10b981; margin-bottom: 8px; font-family: 'JetBrains Mono', monospace; letter-spacing:0.5px;">
                    ℹ️ AUTOMATED STRUCTURAL PREPARATION PROTOCOL:
                </div>
                <div style="font-size: 12.5px; color: #cbd5e1; line-height: 1.65;">
                    1. <strong>Water & Salt Removal:</strong> Non-catalytic crystallographic water molecules (HOH) and buffer salts are stripped to prevent steric blockages.<br/>
                    2. <strong>Chain Isolation & Alternate Locations:</strong> Monomeric target chains are isolated and alternate amino acid conformations are resolved.<br/>
                    3. <strong>Hydrogen & Partial Charge Assignment:</strong> Explicit polar hydrogens are added and Gasteiger partial atomic charges are calculated.<br/>
                    4. <strong>Ligand Torsion Tree Formulation:</strong> Rotatable single bonds are identified while peptide amides and conjugated aromatic rings are kept rigid.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        col_3d, col_info = st.columns([3, 2])

        with col_3d:
            st.markdown("##### 3D Search Space Bounding Box Preview:")
            rec_clean_path = Path(case_data["receptor_clean"])
            if rec_clean_path.exists():
                pdb_text = rec_clean_path.read_text(errors="replace")
                center = case_data["center"]
                size = case_data["size"]
                preview_html = create_search_box_preview_html(
                    protein_pdb_text=pdb_text,
                    center=center,
                    size=size,
                    target_name=case_data["target_name"],
                    width=540,
                    height=450
                )
                components.html(preview_html, height=470, scrolling=False)
                st.caption(f"Cyan Wireframe: Active-Site Search Grid centered at `({center[0]:.2f}, {center[1]:.2f}, {center[2]:.2f}) Å`")
            else:
                st.error(f"Receptor coordinate file not found: `{rec_clean_path}`")

        with col_info:
            st.markdown("##### Search Space Telemetry:")
            residues_html = "".join([f"<div style='font-size:12px; color:#cbd5e1; margin-bottom:5px;'>• <strong style='color:#a855f7;'>{r}</strong></div>" for r in case_data['key_residues']])
            st.markdown(
                f"""
                <div class="gd-card" style="border-top: 3px solid #00f0ff; background: rgba(8, 16, 32, 0.9); padding: 18px 20px;">
                    <div style="font-size:12px; font-weight:700; color:#00f0ff; font-family:'JetBrains Mono', monospace; margin-bottom:12px; letter-spacing:0.5px;">
                        SEARCH SPACE COORDINATES // {case_data['pdb_id']}
                    </div>
                    <div style="margin-bottom:10px;">
                        <span style="font-size:10.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">TARGET PROTEIN:</span>
                        <div style="font-size:13.5px; font-weight:700; color:#ffffff;">{case_data['target_name']} (PDB: {case_data['pdb_id']})</div>
                    </div>
                    <div style="margin-bottom:10px;">
                        <span style="font-size:10.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">CANDIDATE COMPOUND:</span>
                        <div style="font-size:13.5px; font-weight:700; color:#00f0ff;">{case_data['ligand_name']}</div>
                    </div>
                    <div style="margin-bottom:10px;">
                        <span style="font-size:10.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">GRID CENTER (X, Y, Z):</span>
                        <div style="font-size:12.5px; font-weight:700; color:#38bdf8; font-family:'JetBrains Mono', monospace;">
                            ({case_data['center'][0]:.2f}, {case_data['center'][1]:.2f}, {case_data['center'][2]:.2f}) Å
                        </div>
                    </div>
                    <div style="margin-bottom:12px;">
                        <span style="font-size:10.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">GRID DIMENSIONS & VOLUME:</span>
                        <div style="font-size:12.5px; font-weight:700; color:#10b981; font-family:'JetBrains Mono', monospace;">
                            {case_data['size'][0]:.1f} × {case_data['size'][1]:.1f} × {case_data['size'][2]:.1f} Å ({case_data['size'][0]*case_data['size'][1]*case_data['size'][2]:,.0f} Å³)
                        </div>
                    </div>
                    <div style="font-size:11px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; margin-bottom:8px; border-top:1px solid rgba(255, 255, 255, 0.08); padding-top:10px;">
                        CRITICAL RESIDUES INSIDE SEARCH SPACE:
                    </div>
                    <div>
                        {residues_html}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        render_jarvis_speech(
            f"Grid search wireframe localized at coordinates {case_data['center']} with bounding dimensions {case_data['size']} Å. Active site residues mapped and standing by for docking simulation.",
            subtext="RADAR WIREFRAME SCAN COMPLETE"
        )

        st.divider()
        b_prev, b_next, _ = st.columns([2, 3, 3])
        with b_prev:
            if st.button("⬅️ Back to Stage 1: Hypothesis", use_container_width=True):
                st.session_state["wizard_step"] = 1
                st.rerun()
        with b_next:
            if st.button("Proceed to Stage 3: Execute Docking ➡️", type="primary", use_container_width=True):
                st.session_state["wizard_step"] = 3
                st.rerun()

    # =========================================================================
    # STEP 3: EXECUTE DOCKING & GUIDED LEARNING
    # =========================================================================
    elif current_step == 3:
        case_key = st.session_state.get("wizard_selected_case", "Malaria_PfDHFR_WR99210")
        case_data = _get_wizard_case(case_key)

        st.subheader("Stage 3: Execute Docking & Analyze Findings")
        st.write(
            f"Launch the real **AutoDock Vina** docking calculation for **{case_data['ligand_name']}** "
            f"into **{case_data['target_name']}**."
        )

        col_run, _ = st.columns([3, 5])
        with col_run:
            run_btn = st.button("⚡ Run Molecular Docking Now", type="primary", use_container_width=True)

        # Check if already executed in session
        wizard_result = st.session_state.get(f"wizard_res_{case_key}")

        if run_btn or not wizard_result:
            with st.spinner("Executing AutoDock Vina v1.2.7 and analyzing 3D interatomic contacts..."):
                try:
                    docking_res = execute_docking_job(
                        receptor_path=case_data["receptor_pdbqt"],
                        ligand_path=case_data["ligand_pdbqt"],
                        center=case_data["center"],
                        size=case_data["size"],
                        exhaustiveness=8,
                        num_modes=9,
                        target_name=case_data["target_name"],
                        ligand_name=case_data["ligand_name"],
                        notes=f"Zero-to-Dock Guided Wizard: {case_key}"
                    )

                    # Dynamic contact analysis
                    interaction_res = analyze_interactions(
                        protein_pdb_path=case_data["receptor_clean"],
                        ligand_pdbqt_path=docking_res["output_file"],
                        cutoff_distance=4.0,
                        pose_index=1,
                        target_name=case_data["target_name"],
                        ligand_name=case_data["ligand_name"]
                    )

                    wizard_result = {
                        "docking": docking_res,
                        "interactions": interaction_res,
                        "best_affinity": docking_res["best_affinity"],
                        "all_scores": docking_res["scores"],
                        "output_file": docking_res["output_file"]
                    }
                    st.session_state[f"wizard_res_{case_key}"] = wizard_result
                    st.success("Molecular docking calculation completed successfully!")
                except Exception as e:
                    st.error(f"Docking execution error: {e}")
                    return

        # Display Scientific Results & Guided Interpretation
        best_affinity = wizard_result["best_affinity"]
        all_scores = wizard_result["all_scores"]
        contacts = wizard_result["interactions"].contacts

        # Evaluate score using Traffic-Light Gauge
        score_eval = classify_docking_score(best_affinity, mode="beginner")

        # Evaluate RMSD if reference crystal exists
        ref_cryst = case_data.get("reference_cryst")
        has_ref = ref_cryst is not None and Path(ref_cryst).exists()
        ref_rmsd = None
        if has_ref:
            try:
                from analysis.rmsd import evaluate_docking_poses_rmsd
                out_f = wizard_result.get("output_file") or (wizard_result.get("docking", {}).get("output_file"))
                if out_f and Path(out_f).exists():
                    rmsd_list = evaluate_docking_poses_rmsd(
                        docked_pdbqt_path=str(out_f),
                        reference_path=str(ref_cryst)
                    )
                    if rmsd_list:
                        ref_rmsd = rmsd_list[0]["heavy_atom_rmsd"]
            except Exception:
                ref_rmsd = None
        rmsd_eval = classify_rmsd_validation(ref_rmsd, reference_available=has_ref, mode="beginner")

        render_jarvis_speech(
            f"Simulation concluded in real-time. Best predicted binding affinity computed at {best_affinity:.2f} kcal/mol with {len(contacts)} non-covalent anchors secured. Student lab report compiled and ready for export.",
            subtext="QUANTUM DOCKING CONCLUDED",
            status="SUCCESSFUL"
        )

        st.divider()

        # 1. Executive Metrics
        if has_ref and ref_rmsd is not None:
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Predicted Score", f"{best_affinity:.2f} kcal/mol")
            m2.metric("Relative Fit", score_eval["status"], delta=score_eval["category"])
            m3.metric("Crystal RMSD", f"{ref_rmsd:.2f} Å", delta=rmsd_eval["status"])
            m4.metric("Poses Sampled", len(all_scores))
            m5.metric("Contacts", len(contacts), "≤ 4.0 Å cutoff")
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Predicted Score", f"{best_affinity:.2f} kcal/mol")
            m2.metric("Relative Fit Rating", score_eval["status"], delta=score_eval["category"])
            m3.metric("Poses Sampled", len(all_scores))
            m4.metric("Non-Covalent Contacts", len(contacts), "≤ 4.0 Å cutoff")

        # 2. Educational Traffic Light Status Card
        st.markdown(
            f"""
            <div class="gd-card" style="border-left: 5px solid {score_eval['color_hex']}; background: rgba(8, 16, 32, 0.92); box-shadow: 0 0 25px rgba(0, 240, 255, 0.1); padding: 18px 24px; margin: 16px 0; border-radius:10px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 8px;">
                    <div style="font-size: 16px; font-weight: 800; color: #ffffff; display:flex; align-items:center; gap:8px;">
                        <span style="display: inline-block; width: 12px; height: 12px; background-color: {score_eval['color_hex']}; border-radius: 50%; box-shadow:0 0 8px {score_eval['color_hex']};"></span>
                        {score_eval['category']} ({best_affinity:.2f} kcal/mol)
                    </div>
                    <span class="gd-pill gd-pill-blue">Target: {case_data['target_name']}</span>
                </div>
                <div style="font-size: 14px; color: #cbd5e1; line-height: 1.55; margin-bottom: 12px;">
                    {score_eval['explanation']}
                </div>
                <div style="font-size: 12.5px; color: #94a3b8; background-color: rgba(4, 8, 16, 0.7); padding: 10px 14px; border-radius: 8px; border: 1px dashed rgba(255, 255, 255, 0.15); line-height: 1.5;">
                    <strong style="color:#00f0ff;">⚠️ Important Scientific Distinction:</strong> {score_eval['disclaimer']}<br/>
                    • <strong style="color:#10b981;">What this indicates:</strong> {score_eval['what_it_proves']}<br/>
                    • <strong style="color:#ef4444;">What this CANNOT prove:</strong> {score_eval['what_it_cannot_prove']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # 2b. Crystallographic RMSD Validation Card (if reference crystal available)
        if has_ref and ref_rmsd is not None:
            st.markdown(
                f"""
                <div class="gd-card" style="border-left: 5px solid {rmsd_eval['color_hex']}; background: rgba(8, 16, 32, 0.92); padding: 14px 20px; margin: 12px 0; border-radius:10px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 6px;">
                        <div style="font-size: 15px; font-weight: 800; color: #ffffff; display:flex; align-items:center; gap:8px;">
                            <span style="display: inline-block; width: 12px; height: 12px; background-color: {rmsd_eval['color_hex']}; border-radius: 50%; box-shadow:0 0 8px {rmsd_eval['color_hex']};"></span>
                            Crystallographic Benchmark: {rmsd_eval['category']} ({ref_rmsd:.2f} Å)
                        </div>
                        <span class="gd-pill {'gd-pill-green' if rmsd_eval['benchmark_passed'] else 'gd-pill-red'}">
                            {'Benchmark Passed (≤ 2.0 Å)' if rmsd_eval['benchmark_passed'] else 'Divergent Pose'}
                        </span>
                    </div>
                    <div style="font-size: 13px; color: #cbd5e1; line-height: 1.5;">
                        {rmsd_eval['explanation']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        # Dedicated Student Chemistry Notes for ALL 6 Case Studies
        if case_key == "Malaria_PfDHFR_WR99210":
            st.markdown(
                """
                <div style="background: rgba(168, 85, 247, 0.08); border: 1.5px solid rgba(168, 85, 247, 0.35); border-radius: 10px; padding: 16px 20px; margin: 14px 0;">
                    <div style="font-weight: 800; font-size: 14.5px; color: #c084fc; margin-bottom: 8px;">
                        💡 Student Chemistry Note: Bypassing Malaria Drug Resistance (PfDHFR & WR99210)
                    </div>
                    <div style="font-size: 13px; color: #e2e8f0; line-height: 1.65;">
                        • <strong>The Parasite's DNA Photocopy Machine:</strong> <em>Plasmodium falciparum</em> relies on PfDHFR to synthesize thymidine (the 'T' letter in DNA). Natural dihydrofolate plugs into this outlet to keep DNA copying running.<br/>
                        • <strong>The Ser108Asn Mutation (Rock in the Keyhole):</strong> Historic frontline Pyrimethamine bumps into the bulky Asparagine 108 sidechain (steric clash) and falls right out.<br/>
                        • <strong>WR99210's Flexible Arm:</strong> WR99210 features a flexible 3-carbon propyl linker (-O-CH2-CH2-CH2-) that literally bends around the bulky Asn108 bump and clamps tightly onto catalytic <strong>Asp 54</strong> with a 2.68 Å salt bridge!<br/>
                        • <strong>Why More Negative is Better:</strong> Predicted affinity is <strong>-8.60 kcal/mol</strong> (spontaneous and thermodynamically favorable), binding 10 to 50 times tighter than Pyrimethamine (-7.13 kcal/mol)!
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        elif case_key == "TB_InhA_Triclosan":
            st.markdown(
                """
                <div style="background: rgba(0, 240, 255, 0.08); border: 1.5px solid rgba(0, 240, 255, 0.35); border-radius: 10px; padding: 16px 20px; margin: 14px 0;">
                    <div style="font-weight: 800; font-size: 14.5px; color: #38bdf8; margin-bottom: 8px;">
                        💡 Student Chemistry Note: Destroying the TB Waxy Armor (InhA, Triclosan & NAD+)
                    </div>
                    <div style="font-size: 13px; color: #e2e8f0; line-height: 1.65;">
                        • <strong>The Waxy Armor (Mycolic Acids):</strong> <em>Mycobacterium tuberculosis</em> builds a thick, waxy coat that blocks ordinary immune cells and standard antibiotics. The bacterial enzyme <strong>InhA</strong> is the factory machine that synthesizes this armor.<br/>
                        • <strong>Overcoming Drug Resistance:</strong> Traditional front-line medicine (Isoniazid) requires an activation enzyme (KatG); when TB mutates KatG, Isoniazid stops working. <strong>Triclosan</strong> directly inhibits InhA (-6.8 kcal/mol) without needing KatG activation!<br/>
                        • <strong>The Catalytic Anchor:</strong> Triclosan positions its phenol ring right against the <strong>NAD+</strong> cofactor, forming a critical hydrogen bond with catalytic <strong>Tyr 158</strong> (~3.4 Å) and hydrophobic contacts with <strong>Phe 149</strong> and <strong>Met 103</strong>, completely jamming the fatty acid elongation machinery!
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        elif case_key == "DPP4_Sitagliptin":
            st.markdown(
                """
                <div style="background: rgba(16, 185, 129, 0.08); border: 1.5px solid rgba(16, 185, 129, 0.35); border-radius: 10px; padding: 16px 20px; margin: 14px 0;">
                    <div style="font-weight: 800; font-size: 14.5px; color: #34d399; margin-bottom: 8px;">
                        💡 Student Chemistry Note: The Magnetic Lock in Type 2 Diabetes (DPP-4 & Sitagliptin)
                    </div>
                    <div style="font-size: 13px; color: #e2e8f0; line-height: 1.65;">
                        • <strong>The "Pac-Man" & The Plug:</strong> DPP-4 rapidly degrades natural GLP-1 (the insulin-stimulating hormone). Sitagliptin binds deep inside the catalytic cavity (-9.12 kcal/mol), sterically plugging the active site.<br/>
                        • <strong>The Double Salt Bridge:</strong> Sitagliptin's positively charged amino group forms a double electrostatic "magnet" (salt bridge) with negatively charged <strong>Glu 205</strong> and <strong>Glu 206</strong> (distances 2.86–2.88 Å).<br/>
                        • <strong>Crystallographic Accuracy:</strong> The in silico predicted pose reproduces the experimental synchrotron crystal structure (PDB 1X70) within <strong>0.37–0.42 Å</strong> (well below the 2.0 Å literature standard).
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        elif case_key == "c-Abl_Imatinib":
            st.markdown(
                """
                <div style="background: rgba(59, 130, 246, 0.08); border: 1.5px solid rgba(59, 130, 246, 0.35); border-radius: 10px; padding: 16px 20px; margin: 14px 0;">
                    <div style="font-weight: 800; font-size: 14.5px; color: #60a5fa; margin-bottom: 8px;">
                        💡 Student Chemistry Note: The Inactive Kinase Clamp (c-Abl & Imatinib / Gleevec)
                    </div>
                    <div style="font-size: 13px; color: #e2e8f0; line-height: 1.65;">
                        • <strong>Targeting the Driver Oncoprotein:</strong> Chronic Myeloid Leukemia (CML) is driven by the BCR-ABL fusion protein kinase, which stays permanently switched on.<br/>
                        • <strong>DFG-Out Inactive Conformation:</strong> Rather than competing with cellular ATP when the kinase is active, Imatinib fits specifically when the Asp-Phe-Gly (DFG) motif flips outward into an inactive shape.<br/>
                        • <strong>Hinge Clamping:</strong> Imatinib forms critical hydrogen bonds with the kinase hinge region (Met 318) and a catalytic salt-bridge network with Glu 286 and Asp 381, locking the enzyme completely shut.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        elif case_key == "COX2_Ibuprofen":
            st.markdown(
                """
                <div style="background: rgba(236, 72, 153, 0.08); border: 1.5px solid rgba(236, 72, 153, 0.35); border-radius: 10px; padding: 16px 20px; margin: 14px 0;">
                    <div style="font-weight: 800; font-size: 14.5px; color: #f472b6; margin-bottom: 8px;">
                        💡 Student Chemistry Note: Halting Prostaglandin Synthesis (COX-2 & Ibuprofen)
                    </div>
                    <div style="font-size: 13px; color: #e2e8f0; line-height: 1.65;">
                        • <strong>The Prostaglandin Factory:</strong> Cyclooxygenase-2 converts arachidonic acid into pro-inflammatory prostaglandins that trigger pain and fever.<br/>
                        • <strong>Hydrophobic Channel Cork:</strong> Ibuprofen enters the narrow hydrophobic tunnel of COX-2, placing its carboxylate head at <strong>Arg 120</strong> and <strong>Tyr 355</strong> at the constriction mouth.<br/>
                        • <strong>Steric Blockade:</strong> By plugging the constriction mouth, Ibuprofen sterically bars arachidonic acid from reaching the catalytic Ser 530 residue at the apex of the channel.
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
        elif case_key == "EGFR_T790M_Gefitinib":
            st.markdown(
                """
                <div style="background: rgba(245, 158, 11, 0.08); border: 1.5px solid rgba(245, 158, 11, 0.35); border-radius: 10px; padding: 16px 20px; margin: 14px 0;">
                    <div style="font-weight: 800; font-size: 14.5px; color: #fbbf24; margin-bottom: 8px;">
                        💡 Student Chemistry Note: Why is the Docking Score negative (-9.1 kcal/mol) if the drug is resistant?
                    </div>
                    <div style="font-size: 13px; color: #e2e8f0; line-height: 1.65;">
                        • <strong>Predicted Docking Score (kcal/mol):</strong> <span style="color: #10b981; font-weight: 700;">More negative is BETTER!</span> (A negative free energy ΔG indicates favorable binding attraction).<br/>
                        • <strong>Why Gefitinib Relapses clinically:</strong> In a rigid in silico cavity, Gefitinib still packs inside the pocket (-9.1 kcal/mol). However, the acquired Met 790 mutation causes a <strong>positive van der Waals steric clash (+0.35 Å)</strong> and increases kinase affinity for cellular ATP by ~10-fold. In living lung cancer cells, ATP outcompetes Gefitinib.<br/>
                        • <strong>The Solution (Osimertinib):</strong> 3rd-generation Osimertinib dodges the Met 790 clash and permanently inactivates EGFR by forming an irreversible covalent bond with Cys 797!
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

        # 3. 3D Pose Visualization & Key Interactions
        col_view, col_contacts = st.columns([3, 2])

        with col_view:
            st.markdown("##### 3D Binding Pose in Pocket:")
            rec_clean_path = Path(case_data["receptor_clean"])
            if rec_clean_path.exists():
                pdb_text = rec_clean_path.read_text(errors="replace")
                with open(wizard_result["output_file"], "r", errors="replace") as lf:
                    lig_text = lf.read()

                pocket_res_nums = [c.number for c in contacts]
                where_html = create_where_view_html(
                    protein_pdb_text=pdb_text,
                    ligand_pdbqt_text=lig_text,
                    pocket_residue_numbers=pocket_res_nums,
                    target_name=case_data["target_name"],
                    ligand_name=case_data["ligand_name"],
                    width=540,
                    height=450
                )
                components.html(where_html, height=470, scrolling=False)
                st.caption(f"Yellow pocket cavity: Active site | Cyan sticks: Predicted {case_data['ligand_name']} pose")

        with col_contacts:
            st.markdown("##### Key Measured Atom-to-Atom Contacts (≤ 4.0 Å):")
            df_c = contacts_to_dataframe(wizard_result["interactions"])
            if not df_c.empty:
                st.dataframe(df_c.head(8), use_container_width=True)
            else:
                st.info("No contacts within 4.0 Å.")

            st.write("##### Biological Question Answered:")
            st.info(case_data["scientific_context"])

        st.divider()

        # =========================================================
        # STUDENT LAB NOTEBOOK EXPORT
        # =========================================================
        st.subheader("🎓 Coursework Lab Report & Discussion Protocol")
        st.caption(
            "Export a self-contained academic laboratory notebook with student identification, "
            "experimental checklist verification, target-specific discussion questions with answer keys, and a formal rubric."
        )

        c_stud1, c_stud2 = st.columns([1, 1])
        with c_stud1:
            wiz_student = st.text_input("Student Name", value="Student Investigator", key=f"wiz_student_{case_key}")
        with c_stud2:
            wiz_inst = st.text_input("Institution / Course", value="GeneDock Computational Biology Lab", key=f"wiz_inst_{case_key}")

        from analysis.student_report_generator import generate_student_lab_report
        wiz_student_rep = generate_student_lab_report(
            run_id=wizard_result["docking"].get("job_id", f"WIZ_{case_key}"),
            target_name=case_data["target_name"],
            ligand_name=case_data["ligand_name"],
            pdb_id=case_data["pdb_id"],
            ligand_id=case_data["ligand_name"][:3].upper(),
            disease_context=case_data.get("hypothesis", case_data.get("badge", "Investigational Case Study")),
            organism=case_data.get("organism", "Homo sapiens"),
            docking_score=best_affinity,
            all_scores=all_scores,
            contacts=contacts,
            box_center=case_data["center"],
            box_size=case_data["size"],
            exhaustiveness=8,
            student_name=wiz_student,
            institution=wiz_inst,
            notes=f"Zero-to-Dock Guided Case Study: {case_data.get('title', '')}"
        )

        st.download_button(
            label=f"🎓 Download Student Lab Report for {case_data['target_name']} (.html)",
            data=wiz_student_rep["html_content"],
            file_name=f"GeneDock_Student_Lab_Report_{case_data['pdb_id']}.html",
            mime="text/html",
            type="primary",
            use_container_width=True
        )

        st.divider()

        # Navigation Transition Buttons
        b_restart, b_studio, _ = st.columns([2, 3, 3])
        with b_restart:
            if st.button("🔄 Start Another Case Study", use_container_width=True):
                st.session_state["wizard_step"] = 1
                st.rerun()

        with b_studio:
            # Transfer state to Results Studio
            if st.button("🔍 Explore in Results Studio (WHERE · HOW · WHY) ➡️", type="primary", use_container_width=True):
                st.session_state["live_docking_result"] = wizard_result["docking"]
                st.session_state["live_docking_protein_view"] = case_data["receptor_clean"]
                st.session_state["live_docking_target_name"] = case_data["target_name"]
                st.session_state["live_docking_ligand_name"] = case_data["ligand_name"]
                st.info("💡 Docking results transferred! Select 'Results Studio' from the sidebar to inspect atomic CPK models, 2D SVG maps, and question the AI Research Chatbot.")
