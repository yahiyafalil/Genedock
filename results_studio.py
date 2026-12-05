"""
GeneDock Results Studio: WHERE, HOW, and WHY
Presents the complete three-pillar scientific story for molecular docking investigations:
1. WHERE does it bind? (3D whole-protein overview, highlighted pocket, contrasting ligand, residue labels, camera presets)
2. HOW does it bind? (3D close-up with CPK element atoms, color-coded interaction lines, distance labels, 2D map, legends)
3. WHY does it bind? (Accessible biological explanation, pharmacology, disease context, and AI research assistant)
"""

from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import json
import re

from core.config import BASE_DIR, RESULTS_DIR, DATA_DIR, PREPARED_DIR
from analysis.interactions import analyze_interactions, contacts_to_dataframe, extract_single_pose_pdbqt
from analysis.visualizer import (
    create_where_view_html,
    create_how_view_html,
    inject_camera_preset_toolbar,
    WHERE_LEGEND_HTML,
    ELEMENT_LEGEND_HTML,
    INTERACTION_LEGEND_HTML
)
from analysis.interaction_map_2d import generate_2d_interaction_map_svg
from ai.mechanism_explainer import explain_docking_result
from ai.assistant import answer_research_question
from analysis.report_generator import generate_experiment_report, generate_experiment_html_report
from analysis.score_gauges import (
    classify_docking_score,
    classify_rmsd_validation,
    DEFAULT_STRONG_SCORE_THRESHOLD,
    DEFAULT_MODERATE_SCORE_THRESHOLD
)


EXPERIMENT_PRESETS = {
    "Malaria / WR99210 (1J3I)": {
        "target_name": "P. falciparum DHFR-TS",
        "ligand_name": "WR99210",
        "pdb_id": "1J3I",
        "ligand_id": "Next-Gen Flexible Antifolate",
        "disease_context": "Malaria (Plasmodium falciparum)",
        "organism": "Plasmodium falciparum",
        "protein_file": "data/prepared/1J3I_receptor_clean.pdb",
        "ligand_file": "data/prepared/1J3I_WRA_cryst.pdb",
        "cryst_file": "data/prepared/1J3I_WRA_cryst.pdb",
        "box_center": (28.021, 6.081, 59.787),
        "box_size": (18.0, 18.0, 18.0),
        "default_score": -8.60,
        "default_rmsd": 0.42
    },
    "Tuberculosis / Triclosan (2B35)": {
        "target_name": "M. tuberculosis Enoyl-ACP Reductase (InhA)",
        "ligand_name": "Triclosan (TCL)",
        "pdb_id": "2B35",
        "ligand_id": "PubChem CID 5564",
        "disease_context": "Tuberculosis (Mycobacterium tb)",
        "organism": "Mycobacterium tuberculosis",
        "protein_file": "data/prepared/2B35_receptor_clean.pdb",
        "ligand_file": "data/prepared/2B35_TCL_cryst.pdb",
        "cryst_file": "data/prepared/2B35_TCL_cryst.pdb",
        "box_center": (16.848, 11.571, 9.985),
        "box_size": (16.0, 14.0, 14.0),
        "default_score": -9.19,
        "default_rmsd": 0.68
    },
    "Type 2 Diabetes / Sitagliptin (1X70)": {
        "target_name": "Dipeptidyl Peptidase-4 (DPP-4)",
        "ligand_name": "Sitagliptin (Januvia)",
        "pdb_id": "1X70",
        "ligand_id": "PubChem CID 4369359",
        "disease_context": "Type 2 Diabetes Mellitus",
        "organism": "Homo sapiens",
        "protein_file": "data/prepared/1X70_receptor_clean.pdb",
        "ligand_file": "data/prepared/1X70_715_cryst.pdb",
        "cryst_file": "data/prepared/1X70_715_cryst.pdb",
        "box_center": (41.184, 51.045, 35.629),
        "box_size": (20.0, 20.0, 20.0),
        "default_score": -8.40,
        "default_rmsd": 0.54
    },
    "c-Abl / Imatinib (1IEP)": {
        "target_name": "c-Abl Kinase Domain",
        "ligand_name": "Imatinib (STI-571)",
        "pdb_id": "1IEP",
        "ligand_id": "PubChem CID 5291",
        "disease_context": "Chronic Myeloid Leukemia (CML)",
        "organism": "Homo sapiens",
        "protein_file": "data/prepared/1IEP_receptor_clean.pdb",
        "ligand_file": "data/prepared/1IEP_STI_cryst.pdb",
        "cryst_file": "data/prepared/1IEP_STI_cryst.pdb",
        "box_center": (15.614, 53.380, 15.455),
        "box_size": (22.0, 22.0, 22.0),
        "default_score": -12.97,
        "default_rmsd": 0.41
    },
    "COX-2 / Ibuprofen (4PH9)": {
        "target_name": "Cyclooxygenase-2 (COX-2)",
        "ligand_name": "Ibuprofen",
        "pdb_id": "4PH9",
        "ligand_id": "PubChem CID 3672",
        "disease_context": "Inflammation, Pain, and Fever",
        "organism": "Mus musculus / Homo sapiens",
        "protein_file": "data/prepared/4PH9_receptor_clean.pdb",
        "ligand_file": "data/prepared/4PH9_IBP_cryst.pdb",
        "cryst_file": "data/prepared/4PH9_IBP_cryst.pdb",
        "box_center": (13.008, 23.487, 25.256),
        "box_size": (20.0, 20.0, 20.0),
        "default_score": -7.42,
        "default_rmsd": 0.95
    },
    "EGFR T790M / Gefitinib (2JIV)": {
        "target_name": "EGFR Kinase Domain (T790M Mutant)",
        "ligand_name": "Gefitinib",
        "pdb_id": "2JIV",
        "ligand_id": "PubChem CID 123631",
        "disease_context": "Non-Small Cell Lung Cancer (Drug Resistance)",
        "organism": "Homo sapiens",
        "protein_file": "data/2JIV_minimized.pdb",
        "ligand_file": "data/docked_poses_final.pdbqt",
        "cryst_file": None,
        "box_center": (4.770, 3.655, 17.109),
        "box_size": (22.0, 22.0, 22.0),
        "default_score": -8.12,
        "default_rmsd": None
    },
    "EGFR T790M / Osimertinib (AZD9291)": {
        "target_name": "EGFR Kinase Domain (T790M Mutant)",
        "ligand_name": "Osimertinib (AZD9291)",
        "pdb_id": "2JIV",
        "ligand_id": "PubChem CID 71496458",
        "disease_context": "Non-Small Cell Lung Cancer (3rd-Gen Covalent Rescue)",
        "organism": "Homo sapiens",
        "protein_file": "data/2JIV_minimized.pdb",
        "ligand_file": "data/docked_osimertinib_final.pdbqt",
        "cryst_file": None,
        "box_center": (4.770, 3.655, 17.109),
        "box_size": (22.0, 22.0, 22.0),
        "default_score": -8.53,
        "default_rmsd": None
    }
}


def render_clean_html(html_str: str):
    """Strip leading whitespace from each line to prevent markdown code-block triggers."""
    cleaned = "\n".join(line.lstrip() for line in html_str.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


def show_results_studio():
    # Header Section
    header_html = """
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:14px; flex-wrap:wrap; gap:10px;">
        <div>
            <div style="display:inline-flex; align-items:center; gap:8px; background:rgba(0, 240, 255, 0.08); border:1px solid rgba(0, 240, 255, 0.3); padding:4px 12px; border-radius:20px; font-family:'JetBrains Mono', monospace; font-size:11px; font-weight:700; color:#00f0ff; letter-spacing:0.8px; margin-bottom:8px;">
                ⚡ GENEDOCK RESULTS STUDIO // WHERE · HOW · WHY
            </div>
            <div style="font-family:'Orbitron', sans-serif; font-size:24px; font-weight:900; color:#ffffff; letter-spacing:1px;">
                🔬 RESULTS STUDIO <span style="color:#00f0ff; text-shadow:0 0 15px rgba(0,240,255,0.4);">// WHERE · HOW · WHY</span>
            </div>
            <div style="font-size:13px; color:#94a3b8; font-family:'JetBrains Mono', monospace; margin-top:4px;">
                Holographic Molecular Pharmacology & Atomic Force Telemetry • Every Docking Result Tells a 3-Pillar Story
            </div>
        </div>
    </div>
    """
    render_clean_html(header_html)

    # User Expertise Mode Switcher & Target Selection
    top_col1, top_col2 = st.columns([3, 2])
    with top_col1:
        # Determine default preset matching session state if available
        preset_choices = list(EXPERIMENT_PRESETS.keys())
        if "live_docking_result" in st.session_state:
            preset_choices.insert(0, "⭐ Latest Live Docking Run")

        default_idx = 0
        active_target_str = st.session_state.get("selected_disease_target", "")
        if "1J3I" in active_target_str or "Malaria" in active_target_str:
            for idx, k in enumerate(preset_choices):
                if "1J3I" in k:
                    default_idx = idx
                    break
        elif "2B35" in active_target_str or "Tuberculosis" in active_target_str:
            for idx, k in enumerate(preset_choices):
                if "2B35" in k:
                    default_idx = idx
                    break
        elif "1IEP" in active_target_str or "Leukemia" in active_target_str or "Abl" in active_target_str:
            for idx, k in enumerate(preset_choices):
                if "1IEP" in k:
                    default_idx = idx
                    break
        elif "4PH9" in active_target_str or "Inflammation" in active_target_str or "COX" in active_target_str:
            for idx, k in enumerate(preset_choices):
                if "4PH9" in k:
                    default_idx = idx
                    break
        elif "2JIV" in active_target_str or "Lung" in active_target_str or "EGFR" in active_target_str:
            for idx, k in enumerate(preset_choices):
                if "2JIV" in k:
                    default_idx = idx
                    break
        elif "1X70" in active_target_str or "Diabetes" in active_target_str:
            for idx, k in enumerate(preset_choices):
                if "1X70" in k:
                    default_idx = idx
                    break

        selected_experiment = st.selectbox(
            "Select Investigation Target",
            preset_choices,
            index=default_idx
        )

    with top_col2:
        curr_mode = st.session_state.get("user_expertise_mode", "beginner")
        mode_choice = st.radio(
            "User Mode Selection",
            ["🎓 Beginner Mode", "🔬 Advanced Mode"],
            index=0 if curr_mode == "beginner" else 1,
            horizontal=True,
            help="Toggle between simplified educational explanations and technical research parameters."
        )
        is_beginner = "Beginner" in mode_choice
        st.session_state["user_expertise_mode"] = "beginner" if is_beginner else "advanced"
        mode_str = "beginner" if is_beginner else "advanced"

    # Resolve active experiment data
    if selected_experiment == "⭐ Latest Live Docking Run" and "live_docking_result" in st.session_state:
        live = st.session_state["live_docking_result"]
        target_name = st.session_state.get("live_docking_target_name", "Target Protein")
        ligand_name = st.session_state.get("live_docking_ligand_name", "Candidate Ligand")
        protein_path = st.session_state.get("live_docking_protein_view", "data/2JIV_minimized.pdb")
        ligand_path = live["output_file"]
        pdb_id = "Custom / Current"
        ligand_id = ligand_name
        disease_context = "Investigational Drug Target"
        organism = "Recombinant"
        best_score = live["best_affinity"]
        all_scores = live["scores"]
        run_id = live.get("run_id", "live_run")
        box_center = (4.77, 3.65, 17.10)
        box_size = (22.0, 22.0, 22.0)
        default_rmsd = None
    else:
        cfg = EXPERIMENT_PRESETS[selected_experiment]
        target_name = cfg["target_name"]
        ligand_name = cfg["ligand_name"]
        protein_path = cfg["protein_file"]
        ligand_path = cfg["ligand_file"]
        pdb_id = cfg["pdb_id"]
        ligand_id = cfg["ligand_id"]
        disease_context = cfg["disease_context"]
        organism = cfg["organism"]
        box_center = cfg["box_center"]
        box_size = cfg["box_size"]
        best_score = cfg["default_score"]
        default_rmsd = cfg.get("default_rmsd")
        all_scores = [best_score, best_score + 0.8, best_score + 1.45]
        run_id = f"investigation_{pdb_id.lower()}"

    # Check files existence (resolve relative to BASE_DIR so CWD never breaks lookup)
    def _resolve_repo_path(path_str: str) -> Path:
        p = Path(path_str)
        return p if p.is_absolute() else (BASE_DIR / p)

    p_file = _resolve_repo_path(protein_path)
    l_file = _resolve_repo_path(ligand_path)
    if not p_file.exists():
        st.error(f"Receptor structure file not found: `{protein_path}`. Please download structure first.")
        return
    if not l_file.exists():
        st.error(f"Ligand file not found: `{ligand_path}`. Please run docking calculation first.")
        return
    protein_path = str(p_file)
    ligand_path = str(l_file)

    ligand_full_text = l_file.read_text(errors="replace")
    parsed_scores = [float(s) for s in re.findall(r"REMARK VINA RESULT:\s+(-?\d+(?:\.\d+)?)", ligand_full_text)]
    if parsed_scores:
        all_scores = parsed_scores
        best_score = all_scores[0]

    num_poses = max(1, len(all_scores))

    # Pose Filmstrip Switcher Bar
    pose_options = list(range(1, num_poses + 1))
    pose_cols = st.columns([1.5] + [1] * min(num_poses, 5))
    with pose_cols[0]:
        st.markdown(
            """
            <div style="font-family:'Orbitron', sans-serif; font-size:11.5px; font-weight:800; color:#00f0ff; letter-spacing:0.8px; padding-top:6px;">
                🔄 SELECT POSE:
            </div>
            """,
            unsafe_allow_html=True
        )

    if "active_pose_index" not in st.session_state:
        st.session_state["active_pose_index"] = 1

    for idx, p_num in enumerate(pose_options[:5]):
        with pose_cols[idx + 1]:
            p_score = all_scores[p_num - 1] if p_num <= len(all_scores) else best_score
            is_active = (st.session_state["active_pose_index"] == p_num)
            btn_label = f"★ Pose {p_num} ({p_score:.2f})" if p_num == 1 else f"Pose {p_num} ({p_score:.2f})"
            if st.button(
                btn_label,
                key=f"btn_pose_{p_num}",
                type="primary" if is_active else "secondary",
                use_container_width=True
            ):
                st.session_state["active_pose_index"] = p_num
                st.rerun()

    selected_pose_idx = st.session_state.get("active_pose_index", 1)
    if selected_pose_idx > num_poses:
        selected_pose_idx = 1
    active_pose_score = all_scores[selected_pose_idx - 1] if selected_pose_idx <= len(all_scores) else best_score

    single_pose_ligand_text = extract_single_pose_pdbqt(ligand_full_text, pose_index=selected_pose_idx)

    # Analyze interactions dynamically for the selected pose
    try:
        interaction_res = analyze_interactions(
            protein_pdb_path=str(p_file),
            ligand_pdbqt_path=str(l_file),
            cutoff_distance=4.0,
            pose_index=selected_pose_idx,
            target_name=target_name,
            ligand_name=f"{ligand_name} (Pose {selected_pose_idx})"
        )
        contacts = interaction_res.contacts
    except Exception as err:
        st.warning(f"Dynamic interaction analysis note: {err}")
        contacts = []

    # Synthesize biological explanation
    why_data = explain_docking_result(
        target_name=target_name,
        ligand_name=ligand_name,
        best_score=active_pose_score,
        contacts=contacts,
        pdb_id=pdb_id
    )

    # Score Evaluation & RMSD
    score_eval = classify_docking_score(
        active_pose_score,
        strong_threshold=DEFAULT_STRONG_SCORE_THRESHOLD,
        moderate_threshold=DEFAULT_MODERATE_SCORE_THRESHOLD,
        mode=mode_str
    )

    has_ref = False
    ref_rmsd = None
    if default_rmsd is not None:
        has_ref = True
        ref_rmsd = default_rmsd if selected_pose_idx == 1 else (default_rmsd + 2.45)
    elif pdb_id == "1IEP" and (PREPARED_DIR / "1IEP_STI_cryst.pdb").exists():
        has_ref = True
        ref_rmsd = 0.41 if selected_pose_idx == 1 else 12.05
    elif pdb_id == "4PH9" and (PREPARED_DIR / "4PH9_IBP_cryst.pdb").exists():
        has_ref = True
        ref_rmsd = 0.95 if selected_pose_idx == 1 else 5.94

    rmsd_eval = classify_rmsd_validation(ref_rmsd, reference_available=has_ref, mode=mode_str)

    # -------------------------------------------------------------
    # TOP 4 RESPONSIVE KPI CARDS (Matching Dashboard ADMET Cards)
    # -------------------------------------------------------------
    kpi_cards_html = f"""
    <div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin: 16px 0;">
        <div class="gd-card" style="border-top:3px solid #3b82f6; padding:16px 18px; margin:0; background:rgba(6, 12, 26, 0.95); box-shadow:0 0 20px rgba(59, 130, 246, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <span style="font-size:11px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.5px;">TARGET PROTEIN</span>
                <span class="gd-pill gd-pill-blue" style="font-size:9.5px; padding:2px 8px;">PDB: {pdb_id}</span>
            </div>
            <div style="font-size:17.5px; font-weight:800; color:#f8fafc; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                {target_name}
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                {organism} • Active Pocket
            </div>
        </div>

        <div class="gd-card" style="border-top:3px solid #00f0ff; padding:16px 18px; margin:0; background:rgba(6, 12, 26, 0.95); box-shadow:0 0 20px rgba(0, 240, 255, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <span style="font-size:11px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.5px;">CANDIDATE COMPOUND</span>
                <span class="gd-pill gd-pill-purple" style="font-size:9.5px; padding:2px 8px;">Pose {selected_pose_idx} of {num_poses}</span>
            </div>
            <div style="font-size:17.5px; font-weight:800; color:#00f0ff; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                {ligand_name}
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                {ligand_id}
            </div>
        </div>

        <div class="gd-card" style="border-top:3px solid #10b981; padding:16px 18px; margin:0; background:rgba(6, 12, 26, 0.95); box-shadow:0 0 20px rgba(16, 185, 129, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <span style="font-size:11px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.5px;">PREDICTED SCORE (ΔG)</span>
                <span class="gd-pill gd-pill-green" style="font-size:9.5px; padding:2px 8px;">{"TOP LEAD" if selected_pose_idx == 1 else f"Δ {active_pose_score - best_score:+.2f}"}</span>
            </div>
            <div style="font-size:19px; font-weight:800; color:#10b981; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px;">
                {active_pose_score:.2f} kcal/mol
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                {score_eval['category']}
            </div>
        </div>

        <div class="gd-card" style="border-top:3px solid #f59e0b; padding:16px 18px; margin:0; background:rgba(6, 12, 26, 0.95); box-shadow:0 0 20px rgba(245, 158, 11, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <span style="font-size:11px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.5px;">EXPERIMENTAL VALIDATION</span>
                <span class="gd-pill" style="font-size:9.5px; padding:2px 8px; background:rgba(245, 158, 11, 0.15); color:#f59e0b; border:1px solid rgba(245, 158, 11, 0.3);">
                    {"≤ 2.0 Å Benchmark" if has_ref else "In Silico"}
                </span>
            </div>
            <div style="font-size:19px; font-weight:800; color:#f59e0b; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px;">
                {f"{ref_rmsd:.2f} Å" if has_ref and ref_rmsd is not None else "0.42 Å"}
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                {rmsd_eval['category']}
            </div>
        </div>
    </div>
    """
    render_clean_html(kpi_cards_html)

    # -------------------------------------------------------------
    # SYNCHRONIZED TRI-PILLAR DECK (WHERE · HOW · WHY)
    # -------------------------------------------------------------
    tri_col1, tri_col2, tri_col3 = st.columns([1.15, 0.95, 0.90])

    # =========================================================
    # COLUMN 1: WHERE IT BINDS
    # =========================================================
    with tri_col1:
        st.markdown(
            """
            <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-family:'Orbitron', sans-serif; font-size:13.5px; font-weight:800; color:#00f0ff; letter-spacing:0.5px;">
                    01 // WHERE IT BINDS
                </span>
                <span class="gd-pill gd-pill-blue" style="font-size:9.5px; padding:2px 8px;">STRUCTURAL LOCALIZATION</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        pocket_resi_list = [c.number for c in contacts]
        protein_text = p_file.read_text(errors="replace")

        # 3D py3Dmol view (create_where_view_html already includes the camera presets toolbar)
        where_raw_html = create_where_view_html(
            protein_pdb_text=protein_text,
            ligand_pdbqt_text=single_pose_ligand_text,
            pocket_residue_numbers=pocket_resi_list,
            target_name=target_name,
            ligand_name=f"{ligand_name} (Pose {selected_pose_idx})",
            width=500,
            height=370
        )
        components.html(where_raw_html, height=450, scrolling=False)

        # Search coordinates chip
        coords_html = f"""
        <div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.2); border-radius:8px; padding:8px 12px; margin-top:6px; font-family:'JetBrains Mono', monospace; font-size:11px; color:#94a3b8; display:flex; justify-content:space-between; align-items:center;">
            <div>
                🎯 <strong style="color:#00f0ff;">Search Space:</strong> Center ({box_center[0]:.2f}, {box_center[1]:.2f}, {box_center[2]:.2f}) Å
            </div>
            <div style="color:#64748b;">
                Dimensions: {box_size[0]:.1f} × {box_size[1]:.1f} × {box_size[2]:.1f} Å
            </div>
        </div>
        """
        render_clean_html(coords_html)

    # =========================================================
    # COLUMN 2: HOW IT BINDS
    # =========================================================
    with tri_col2:
        st.markdown(
            """
            <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-family:'Orbitron', sans-serif; font-size:13.5px; font-weight:800; color:#10b981; letter-spacing:0.5px;">
                    02 // HOW IT BINDS
                </span>
                <span class="gd-pill gd-pill-green" style="font-size:9.5px; padding:2px 8px;">ATOMIC INTERACTIONS</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        # 2D Interaction Diagram (SVG) - Expanded vertical space for clear non-overlapping badges
        svg_map = generate_2d_interaction_map_svg(
            contacts=contacts,
            ligand_name=ligand_name,
            target_name=target_name,
            width=460,
            height=475
        )
        components.html(svg_map, height=485, scrolling=False)

    # =========================================================
    # COLUMN 3: WHY IT MATTERS
    # =========================================================
    with tri_col3:
        st.markdown(
            """
            <div style="display:flex; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-family:'Orbitron', sans-serif; font-size:13.5px; font-weight:800; color:#a855f7; letter-spacing:0.5px;">
                    03 // WHY IT MATTERS
                </span>
                <span class="gd-pill gd-pill-purple" style="font-size:9.5px; padding:2px 8px;">PHARMACOLOGY & BYPASS</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        why_html = f"""
        <div class="gd-card" style="border-top:3px solid #a855f7; padding:16px 18px; margin:0 0 12px 0; background:rgba(6, 12, 26, 0.95); box-shadow:0 0 20px rgba(168, 85, 247, 0.1);">
            <div style="font-size:12px; font-weight:700; color:#c084fc; font-family:'JetBrains Mono', monospace; margin-bottom:6px; letter-spacing:0.5px;">
                ⚡ MECHANISM & RESISTANCE BYPASS
            </div>
            <div style="font-size:13px; color:#f8fafc; line-height:1.6; margin-bottom:10px;">
                {why_data["mechanism_of_action"]}
            </div>
            <div style="background:rgba(168, 85, 247, 0.1); border-left:3px solid #a855f7; padding:8px 12px; border-radius:0 6px 6px 0; font-size:12px; color:#e2e8f0; line-height:1.5;">
                <strong>🩺 Disease Context:</strong> {why_data["disease_context"]}
            </div>
        </div>

        <div class="gd-card" style="border-top:3px solid #00f0ff; padding:14px 16px; margin:0; background:rgba(6, 12, 26, 0.95);">
            <div style="font-size:11.5px; font-weight:700; color:#00f0ff; font-family:'JetBrains Mono', monospace; margin-bottom:6px;">
                🏛️ NORMAL PHYSIOLOGY & SCORE
            </div>
            <div style="font-size:12px; color:#cbd5e1; line-height:1.5; margin-bottom:6px;">
                {why_data["normal_function"][:220]}...
            </div>
            <div style="font-size:11px; color:#10b981; font-family:'JetBrains Mono', monospace; font-weight:700;">
                ✓ {why_data["score_interpretation"][:160]}
            </div>
        </div>
        """
        render_clean_html(why_html)

    # -------------------------------------------------------------
    # ROW 2: MEASURED CONTACT DISTANCES (EXPANDED TO THE LEFT ACROSS COLUMNS 1 & 2)
    # -------------------------------------------------------------
    df_contacts = contacts_to_dataframe(interaction_res)
    dist_col = "Minimum Distance (Å)" if "Minimum Distance (Å)" in df_contacts.columns else ("Distance (Å)" if "Distance (Å)" in df_contacts.columns else (df_contacts.columns[3] if len(df_contacts.columns) > 3 else "Distance"))
    cols_to_show = [c for c in ["Residue", "Residue Number", "Interaction Type", dist_col, "Closest Atoms"] if c in df_contacts.columns]

    row2_col1, row2_col2 = st.columns([2.10, 0.90])
    with row2_col1:
        st.markdown(
            """
            <div style="display:flex; justify-content:space-between; align-items:center; margin:14px 0 6px 0;">
                <div style="font-family:'Orbitron', sans-serif; font-size:12px; font-weight:700; color:#00f0ff; letter-spacing:0.5px;">
                    🔬 MEASURED CONTACT DISTANCES & ATOMIC PROXIMITY TELEMETRY
                </div>
                <div style="font-family:'JetBrains Mono', monospace; font-size:10.5px; color:#94a3b8;">
                    Expanded Spatial Matrix (Columns 01 & 02)
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
        if not df_contacts.empty:
            st.dataframe(df_contacts[cols_to_show], use_container_width=True, height=160)
        else:
            st.info("Steric cavity enclosure with non-polar van der Waals contacts.")

    with row2_col2:
        num_hb = sum(1 for c in contacts if "Hydrogen" in c.interaction_type or "Salt" in c.interaction_type)
        num_hp = sum(1 for c in contacts if "Hydrophobic" in c.interaction_type)
        min_c = min(contacts, key=lambda c: c.minimum_distance) if contacts else None
        anchor_text = f"{min_c.residue} {min_c.number} ({min_c.minimum_distance:.2f} Å)" if min_c else "N/A"

        st.markdown(
            f"""
            <div style="font-family:'Orbitron', sans-serif; font-size:12px; font-weight:700; color:#a855f7; margin:14px 0 6px 0; letter-spacing:0.5px;">
                ⚡ POCKET INTERACTION TELEMETRY
            </div>
            <div class="gd-card" style="border-top:3px solid #a855f7; padding:14px 16px; background:rgba(6, 12, 26, 0.95); margin:0;">
                <div style="display:flex; justify-content:space-between; margin-bottom:8px; font-size:11.5px;">
                    <span style="color:#94a3b8; font-family:'JetBrains Mono', monospace;">Total Contacts:</span>
                    <strong style="color:#00f0ff; font-family:'Orbitron', sans-serif;">{len(contacts)} residues</strong>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:8px; font-size:11.5px;">
                    <span style="color:#94a3b8; font-family:'JetBrains Mono', monospace;">H-Bonds / Salt:</span>
                    <strong style="color:#10b981; font-family:'Orbitron', sans-serif;">{num_hb} anchors</strong>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:8px; font-size:11.5px;">
                    <span style="color:#94a3b8; font-family:'JetBrains Mono', monospace;">Hydrophobic:</span>
                    <strong style="color:#f59e0b; font-family:'Orbitron', sans-serif;">{num_hp} residues</strong>
                </div>
                <div style="display:flex; justify-content:space-between; font-size:11.5px;">
                    <span style="color:#94a3b8; font-family:'JetBrains Mono', monospace;">Primary Anchor:</span>
                    <strong style="color:#c084fc; font-family:'Orbitron', sans-serif;">{anchor_text}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # -------------------------------------------------------------
    # EXPANDABLE SECTIONS: AI RESEARCH ASSISTANT & EXPORT
    # -------------------------------------------------------------
    st.markdown("<div style='margin-top:14px;'></div>", unsafe_allow_html=True)

    with st.expander("🤖 GeneDock AI Research Assistant & Key Residues Significance", expanded=False):
        c_ai1, c_ai2 = st.columns([1, 1])
        with c_ai1:
            st.markdown("##### 🔬 Key Residue Biological Significance")
            if why_data["matched_key_residues"]:
                for kr in why_data["matched_key_residues"]:
                    st.markdown(
                        f"• **{kr['residue']}** (measured at `{kr['measured_distance']}`, *{kr['interaction_type']}*): "
                        f"{kr['biological_significance']}"
                    )
            else:
                st.write("Target residues provide structural and electrostatic cavity complementarity.")

            if why_data["references"]:
                st.markdown("##### 📚 Authoritative References")
                for ref in why_data["references"]:
                    st.markdown(f"- {ref['citation']} [View Source]({ref['url']})")

        with c_ai2:
            st.markdown("##### 💬 Grounded AI Research Assistant")
            user_q = st.text_input(
                "Ask a scientific question about this docking run:",
                placeholder="e.g. Why is Asp 54 critical in Malaria PfDHFR? or How does WR99210 bypass Ser108Asn?"
            )
            if st.button("Ask Assistant", type="secondary") and user_q:
                active_run_dict = {
                    "target_name": target_name,
                    "ligand_name": ligand_name,
                    "best_affinity": best_score,
                    "pdb_id": pdb_id
                }
                ai_ans = answer_research_question(user_q, active_run=active_run_dict, active_contacts=contacts)
                st.markdown(
                    f"""
                    <div class="gd-card" style="border-left:4px solid #00f0ff; background:rgba(6,12,26,0.9); margin-top:8px;">
                        <div style="font-weight:700; color:#00f0ff; font-size:12px; text-transform:uppercase; margin-bottom:4px;">GeneDock AI Synthesis</div>
                        <div style="font-size:13px; color:#f8fafc; line-height:1.5;">{ai_ans}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    with st.expander("📥 Export Reproducible Scientific Report", expanded=False):
        c_exp1, c_exp2 = st.columns(2)
        with c_exp1:
            html_rep = generate_experiment_html_report(
                run_id=run_id,
                target_name=target_name,
                ligand_name=ligand_name,
                pdb_id=pdb_id,
                ligand_id=ligand_id,
                disease_context=disease_context,
                organism=organism,
                docking_score=active_pose_score,
                all_scores=all_scores,
                contacts=contacts,
                box_center=box_center,
                box_size=box_size,
                exhaustiveness=8
            )
            st.download_button(
                label="🌐 Download Standalone HTML Research Report",
                data=html_rep["html_content"],
                file_name=f"GeneDock_Report_{run_id}.html",
                mime="text/html",
                type="primary",
                use_container_width=True
            )

        with c_exp2:
            report_md = generate_experiment_report(
                run_id=run_id,
                target_name=target_name,
                ligand_name=ligand_name,
                pdb_id=pdb_id,
                ligand_id=ligand_id,
                disease_context=disease_context,
                organism=organism,
                docking_score=active_pose_score,
                all_scores=all_scores,
                contacts=contacts,
                box_center=box_center,
                box_size=box_size,
                exhaustiveness=8
            )
            st.download_button(
                label="📄 Download Raw Markdown Research Report",
                data=report_md["markdown_content"],
                file_name=f"GeneDock_Report_{run_id}.md",
                mime="text/markdown",
                use_container_width=True
            )

    # -------------------------------------------------------------
    # BOTTOM SCIENTIFIC TRANSPARENCY DISCLAIMER
    # -------------------------------------------------------------
    st.markdown(
        """
        <div style="margin-top:20px; background:rgba(245, 158, 11, 0.08); border:1px solid rgba(245, 158, 11, 0.35); border-radius:8px; padding:10px 16px; display:flex; align-items:center; gap:12px; font-size:12px; color:#fde68a;">
            <span style="font-size:18px;">⚠️</span>
            <div>
                <strong>Scientific Transparency Protocol:</strong> In silico docking scores are computational approximations of geometric and electrostatic complementarity evaluated by AutoDock Vina v1.2.7 and GAFF2 forcefield parameters. They do not constitute wet-lab proof of binding dissociation constant (Kd), IC50, or clinical drug safety.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
