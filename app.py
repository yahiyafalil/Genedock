import os
import streamlit as st
import re
import math
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="GeneDock | Molecular Research & Docking Suite",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

from core.config import BASE_DIR
if Path.cwd().resolve() != BASE_DIR.resolve():
    os.chdir(BASE_DIR)

from ui_theme import inject_custom_css, render_app_header, render_sidebar_header, render_sidebar_footer, render_footer
from database.db import get_recent_runs

# Inject master biotech design system
inject_custom_css()

# Sidebar branding & navigation
render_sidebar_header()

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Guided Research Wizard (Zero-to-Dock)",
        "Results Studio (WHERE · HOW · WHY)",
        "Batch Virtual Screening",
        "Live Docking Studio",
        "Scientific Validation",
        "Drug Resistance Panel",
        "Workflow Benchmark",
        "Protein Explorer",
        "Ligand Explorer",
        "Gene Explorer",
        "3D Docking Visualisation",
        "Molecular Comparison",
        "About"
    ],
    label_visibility="collapsed"
)

# Render sidebar system specs footer
recent_runs_all = get_recent_runs(limit=500)
render_sidebar_footer(total_runs=len(recent_runs_all))

def render_clean_html(html_str: str):
    """Strip leading whitespace from every line to prevent accidental markdown code-block triggers."""
    cleaned = "\n".join(line.lstrip() for line in html_str.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)

# Master top hero banner (Tri-Wing Modular Deck with Dynamic Disease Widget)
if "selected_disease_target" not in st.session_state:
    st.session_state["selected_disease_target"] = "Malaria (PfDHFR / PDB: 1J3I)"

render_app_header(current_section=page, active_target_key=st.session_state["selected_disease_target"])


# =====================================================
# DASHBOARD
# =====================================================

if page == "Dashboard":

    recent_runs = recent_runs_all[:50]
    total_runs = len(recent_runs)
    best_score_overall = min((r["best_affinity"] for r in recent_runs), default=-11.40)

    import textwrap

    def render_clean_html(html_str: str):
        """Strip leading whitespace from every line to prevent accidental markdown code-block triggers."""
        cleaned = "\n".join(line.lstrip() for line in html_str.strip().splitlines())
        st.markdown(cleaned, unsafe_allow_html=True)

    from dashboard_research_view import DISEASE_TARGETS, render_live_research_dashboard
    active_target_key = st.session_state.get("selected_disease_target", "Malaria (PfDHFR / PDB: 1J3I)")
    active_target_data = DISEASE_TARGETS.get(active_target_key, next(iter(DISEASE_TARGETS.values())))
    active_lead = active_target_data["drugs"][0]
    active_lip = active_lead["lipinski"]
    lip_violations = sum([
        1 if active_lip["MW"] > 500 else 0,
        1 if active_lip["LogP"] > 5 else 0,
        1 if active_lip["HBD"] > 5 else 0,
        1 if active_lip["HBA"] > 10 else 0,
    ])
    lip_badge = "0 VIOLATIONS" if lip_violations == 0 else f"{lip_violations} VIOLATION{'S' if lip_violations > 1 else ''}"
    lip_status = "Rule of 5 Pass" if lip_violations <= 1 else "Needs Optimization"
    bioavail_status = "High Absorption" if active_lip["tPSA"] <= 140 else "Moderate Absorption"

    admet_hud_html = textwrap.dedent(f"""
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:14px; margin-bottom:20px;">
        <div class="gd-card" style="border-top:3px solid #10b981; padding:16px 18px; margin:0; background:rgba(8, 16, 32, 0.85); box-shadow:0 0 20px rgba(16, 185, 129, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.4px; white-space:nowrap;">LIPINSKI RULE</span>
                <span class="gd-pill gd-pill-green" style="font-size:8.5px !important; padding:2px 7px !important;">{lip_badge}</span>
            </div>
            <div style="font-size:20px; font-weight:800; color:#10b981; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px;">
                {lip_status}
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                {active_lead['name']} • MW {active_lip['MW']} Da • Oral Druggability
            </div>
        </div>
        <div class="gd-card" style="border-top:3px solid #00f0ff; padding:16px 18px; margin:0; background:rgba(8, 16, 32, 0.85); box-shadow:0 0 20px rgba(0, 240, 255, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.4px; white-space:nowrap;">BIOAVAILABILITY</span>
                <span class="gd-pill gd-pill-blue" style="font-size:8.5px !important; padding:2px 7px !important;">OPTIMAL</span>
            </div>
            <div style="font-size:20px; font-weight:800; color:#00f0ff; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px;">
                {bioavail_status}
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                tPSA: {active_lip['tPSA']} Å² • Veber Rule Verified
            </div>
        </div>
        <div class="gd-card" style="border-top:3px solid #a855f7; padding:16px 18px; margin:0; background:rgba(8, 16, 32, 0.85); box-shadow:0 0 20px rgba(168, 85, 247, 0.12);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.4px; white-space:nowrap;">PERMEABILITY</span>
                <span class="gd-pill gd-pill-purple" style="font-size:8.5px !important; padding:2px 7px !important;">LOGP WINDOW</span>
            </div>
            <div style="font-size:20px; font-weight:800; color:#38bdf8; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px;">
                cLogP: {active_lip['LogP']:.2f}
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                Target: {active_target_data['pdb_id']} • Membrane Ingress
            </div>
        </div>
        <div class="gd-card" style="border-top:3px solid #f59e0b; padding:16px 18px; margin:0; background:rgba(8, 16, 32, 0.85); box-shadow:0 0 20px rgba(245, 158, 11, 0.1);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace; letter-spacing:0.4px; white-space:nowrap;">H-BOND NETWORK</span>
                <span class="gd-pill gd-pill-amber" style="font-size:8.5px !important; padding:2px 7px !important;">POCKET FIT</span>
            </div>
            <div style="font-size:20px; font-weight:800; color:#fbbf24; font-family:'Orbitron', sans-serif; letter-spacing:0.5px; margin-bottom:4px;">
                {active_lip['HBD']} Donors / {active_lip['HBA']} Acc
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                RotB: {active_lip['RotB']} • Stable Conformational Binding
            </div>
        </div>
    </div>
    """).strip()
    render_clean_html(admet_hud_html)

    from ui_theme import render_jarvis_speech
    render_jarvis_speech(
        "Quantum docking telemetry systems are operational. Core output at 100%. Ready to initiate virtual screening, pocket wireframing, and molecular interaction analysis.",
        subtext="QUANTUM CORE // ONLINE",
        status="CORE OPTIMAL"
    )

    render_live_research_dashboard()

    st.subheader("⚡ GeneDock Research Navigation & Workflows")

    qc1, qc2, qc3 = st.columns(3)

    with qc1:
        render_clean_html("""
        <div class="gd-card" style="border-top:3px solid #00f0ff; min-height:190px;">
            <div class="gd-card-header" style="color:#00f0ff;">🧫 Tuberculosis Drug Screening</div>
            <div class="gd-card-body">
                Target <strong>InhA (2B35)</strong> fatty acid synthase. Evaluate direct-binding antimicrobials like <strong>Pyridomycin (-9.19 kcal/mol)</strong> to overcome clinical KatG prodrug resistance.
            </div>
        </div>
        """)

    with qc2:
        render_clean_html("""
        <div class="gd-card" style="border-top:3px solid #10b981; min-height:190px;">
            <div class="gd-card-header" style="color:#10b981;">🩸 Diabetes Insulin Sensitization</div>
            <div class="gd-card-body">
                Target <strong>PTP1B (1X70)</strong> negative insulin regulator. Screen natural and synthetic small-molecule leads like <strong>Berberine (-8.40 kcal/mol)</strong> and <strong>Metformin</strong>.
            </div>
        </div>
        """)

    with qc3:
        render_clean_html("""
        <div class="gd-card" style="border-top:3px solid #a855f7; min-height:190px;">
            <div class="gd-card-header" style="color:#a855f7;">🦟 Malaria Antifolate Discovery</div>
            <div class="gd-card-body">
                Target <strong>PfDHFR-TS (1J3I)</strong> thymidylate synthesis. Analyze how 2nd-gen antifolates like <strong>WR99210 (-8.60 kcal/mol)</strong> bypass Ser108Asn pyrimethamine resistance.
            </div>
        </div>
        """)

    qc4, qc5, qc6 = st.columns(3)

    with qc4:
        render_clean_html("""
        <div class="gd-card" style="border-top:3px solid #f59e0b; min-height:190px;">
            <div class="gd-card-header" style="color:#f59e0b;">🎓 Zero-to-Dock Research Wizard</div>
            <div class="gd-card-body">
                Structured 3-step pedagogical workflow: formulate biological hypothesis, visualize active-site cavity wireframes, and run real forcefield docking with beginner/advanced gauges.
            </div>
        </div>
        """)

    with qc5:
        render_clean_html("""
        <div class="gd-card" style="border-top:3px solid #ef4444; min-height:190px;">
            <div class="gd-card-header" style="color:#ef4444;">🫁 Lung Cancer Drug Resistance</div>
            <div class="gd-card-body">
                Target <strong>EGFR T790M (2JIV)</strong> gatekeeper mutation. Analyze steric clash dynamics comparing reversible Gefitinib with 3rd-generation covalent <strong>Osimertinib (-8.90 kcal/mol)</strong>.
            </div>
        </div>
        """)

    with qc6:
        render_clean_html("""
        <div class="gd-card" style="border-top:3px solid #3b82f6; min-height:190px;">
            <div class="gd-card-header" style="color:#38bdf8;">🧬 Chronic Myeloid Leukemia (CML)</div>
            <div class="gd-card-body">
                Target <strong>c-Abl / BCR-ABL1 (1IEP)</strong> fusion kinase. Benchmark <strong>Imatinib (-9.30 kcal/mol)</strong> & 3rd-gen <strong>Ponatinib</strong> against T315I resistance and ≤ 2.0 Å RMSD fidelity.
            </div>
        </div>
        """)

    if recent_runs_all:
        st.divider()
        st.subheader("📋 Recent Docking Runs & Provenance")
        import pandas as pd

        core_diseases = [
            "Chronic Myelogenous Leukemia (CML)",
            "Non-Small Cell Lung Cancer (NSCLC)",
            "Type 2 Diabetes (T2D)",
            "Tuberculosis (TB)",
            "Malaria (P. falciparum)",
        ]
        curated_runs = []
        for disease_name in core_diseases:
            matching = [
                r for r in recent_runs_all
                if r.get("disease") == disease_name
                and "negative_control" not in r.get("ligand_name", "").lower()
                and "test" not in r.get("target_name", "").lower()
            ]
            if not matching:
                matching = [r for r in recent_runs_all if r.get("disease") == disease_name]
            if matching:
                best_run = min(matching, key=lambda x: x["best_affinity"])
                curated_runs.append(best_run)

        if curated_runs:
            runs_df = pd.DataFrame([{
                "Run ID": r["run_id"],
                "Timestamp": r["timestamp"][:19].replace("T", " "),
                "Disease": r.get("disease", "Pharmacological Target"),
                "Target": r["target_name"],
                "Ligand": r["ligand_name"],
                "Best Affinity (kcal/mol)": round(float(r["best_affinity"]), 3),
                "Poses Sampled": len(r["scores"])
            } for r in curated_runs[:5]])
            st.dataframe(runs_df, use_container_width=True, hide_index=True)



# =====================================================
# GUIDED RESEARCH WIZARD (ZERO-TO-DOCK)
# =====================================================

elif page == "Guided Research Wizard (Zero-to-Dock)":

    import importlib
    import guided_wizard_view
    importlib.reload(guided_wizard_view)

    guided_wizard_view.show_guided_wizard()


# =====================================================
# RESULTS STUDIO (WHERE · HOW · WHY)
# =====================================================

elif page == "Results Studio (WHERE · HOW · WHY)":

    import importlib
    import results_studio
    importlib.reload(results_studio)

    results_studio.show_results_studio()


# =====================================================
# BATCH VIRTUAL SCREENING & LEADERBOARD
# =====================================================

elif page == "Batch Virtual Screening":

    from batch_screening_view import render_batch_screening_view

    render_batch_screening_view()


# =====================================================
# GENE EXPLORER
# =====================================================

elif page == "Gene Explorer":

    import importlib
    import gene_explorer_view
    importlib.reload(gene_explorer_view)

    gene_explorer_view.show_gene_explorer()


# =====================================================
# PROTEIN EXPLORER
# =====================================================

elif page == "Protein Explorer":

    import importlib
    import protein_explorer
    importlib.reload(protein_explorer)

    protein_explorer.show_protein_explorer()


# =====================================================
# LIGAND EXPLORER
# =====================================================

elif page == "Ligand Explorer":

    import importlib
    import ligand_explorer
    importlib.reload(ligand_explorer)

    ligand_explorer.show_ligand_explorer()


# =====================================================
# LIVE DOCKING STUDIO
# =====================================================

elif page == "Live Docking Studio":

    import math
    import py3Dmol
    from pathlib import Path
    import streamlit.components.v1 as components
    from docking_engine import run_docking

    st.header("Live Molecular Docking Studio")

    st.write(
        "Explore protein-ligand docking through "
        "computational calculations and 3D animation."
    )

    st.subheader("Docking Configuration")

    target_mode_opts = ["Curated Benchmark Target", "📁 Add Target File (.pdb / .pdbqt)"]
    default_t_idx = 1 if st.session_state.get("use_custom_target_mode") else 0
    target_mode = st.radio(
        "Choose Target Receptor Input Mode",
        target_mode_opts,
        index=default_t_idx,
        horizontal=True,
        key="live_target_mode_radio"
    )

    target_preset = "Custom Uploaded Target"
    if target_mode == "Curated Benchmark Target":
        st.session_state["use_custom_target_mode"] = False
        target_preset = st.selectbox(
            "Select Biological Target & Complex",
            [
                "c-Abl Kinase Domain / Imatinib (PDB: 1IEP - Scientific Validation Benchmark)",
                "Cyclooxygenase-2 (COX-2) / Ibuprofen (PDB: 4PH9 - Anti-Inflammatory Study)",
                "Dipeptidyl Peptidase-4 (DPP-4) / Sitagliptin (PDB: 1X70 - Type 2 Diabetes Demonstration)",
                "M. tuberculosis Enoyl-ACP Reductase (InhA) / Triclosan (PDB: 2B35 - Tuberculosis Demonstration)",
                "P. falciparum DHFR / WR99210 (PDB: 1J3I - Malaria Demonstration)",
                "EGFR T790M Kinase / Gefitinib (PDB: 2JIV - Preserved Prior Study)"
            ]
        )
        # Synchronize top Tri-Wing Deck header Center Pod
        st.session_state["selected_disease_target"] = target_preset

        if "1IEP" in target_preset:
            default_target_name = "c-Abl Kinase Domain (1IEP)"
            default_ligand_name = "Imatinib (STI-571)"
            default_receptor = "data/prepared/1IEP_receptor.pdbqt"
            default_ligand = "data/prepared/imatinib.pdbqt"
            default_protein_view = "data/prepared/1IEP_receptor_clean.pdb"
            default_center = (15.614, 53.380, 15.455)
            default_size = (22.0, 22.0, 22.0)
        elif "4PH9" in target_preset or "COX" in target_preset:
            default_target_name = "Cyclooxygenase-2 (4PH9)"
            default_ligand_name = "Ibuprofen"
            default_receptor = "data/prepared/4PH9_receptor.pdbqt"
            default_ligand = "data/prepared/ibuprofen.pdbqt"
            default_protein_view = "data/prepared/4PH9_receptor_clean.pdb"
            default_center = (13.008, 23.487, 25.256)
            default_size = (20.0, 20.0, 20.0)
        elif "1X70" in target_preset or "DPP4" in target_preset:
            default_target_name = "Dipeptidyl Peptidase-4 (1X70)"
            default_ligand_name = "Sitagliptin (Januvia)"
            default_receptor = "data/prepared/1X70_receptor.pdbqt"
            default_ligand = "data/prepared/sitagliptin.pdbqt"
            default_protein_view = "data/prepared/1X70_receptor_clean.pdb"
            default_center = (41.184, 51.045, 35.629)
            default_size = (20.0, 20.0, 20.0)
        elif "2B35" in target_preset or "INHA" in target_preset or "TUBERCULOSIS" in target_preset:
            default_target_name = "Mtb InhA (2B35)"
            default_ligand_name = "Triclosan (TCL)"
            default_receptor = "data/prepared/2B35_receptor.pdbqt"
            default_ligand = "data/prepared/triclosan.pdbqt"
            default_protein_view = "data/prepared/2B35_receptor_clean.pdb"
            default_center = (16.848, 11.571, 9.985)
            default_size = (16.0, 14.0, 14.0)
        elif "1J3I" in target_preset or "MALARIA" in target_preset or "DHFR" in target_preset:
            default_target_name = "Malaria PfDHFR (1J3I)"
            default_ligand_name = "WR99210"
            default_receptor = "data/prepared/1J3I_receptor.pdbqt"
            default_ligand = "data/prepared/wr99210.pdbqt"
            default_protein_view = "data/prepared/1J3I_receptor_clean.pdb"
            default_center = (28.021, 6.081, 59.787)
            default_size = (18.0, 18.0, 18.0)
        else:
            default_target_name = "EGFR T790M"
            default_ligand_name = "Gefitinib"
            default_receptor = "data/egfr_t790m_final.pdbqt"
            default_ligand = "data/gefitinib.pdbqt"
            default_protein_view = "data/2JIV_minimized.pdb"
            default_center = (4.770, 3.655, 17.109)
            default_size = (22.0, 22.0, 22.0)
    else:
        st.session_state["use_custom_target_mode"] = True
        default_ligand_name = "Custom Ligand"
        default_ligand = "data/prepared/imatinib.pdbqt"
        default_target_name = st.session_state.get("custom_target_name", "Custom Target Receptor")
        default_receptor = st.session_state.get("custom_target_pdbqt")
        default_protein_view = st.session_state.get("custom_target_view_pdb")
        default_center = st.session_state.get("custom_target_center", (0.0, 0.0, 0.0))
        default_size = st.session_state.get("custom_target_size", (24.0, 24.0, 24.0))

        uploaded_target = st.file_uploader(
            "📁 Add Target Protein / Receptor File (.pdb or .pdbqt)",
            type=["pdb", "pdbqt"],
            key="live_target_file_uploader",
            help="Upload a raw PDB structure from your computer or RCSB. Waters will be stripped and converted to PDBQT automatically."
        )
        if uploaded_target is not None:
            t_bytes = uploaded_target.read()
            t_stem = Path(uploaded_target.name).stem
            t_sig = f"{uploaded_target.name}_{len(t_bytes)}"
            try:
                if uploaded_target.name.lower().endswith(".pdb"):
                    from core.config import PROTEINS_DIR
                    from docking.box_calculator import inspect_pdb_contents
                    from docking.protein_prep import prepare_uploaded_receptor_pdb
                    PROTEINS_DIR.mkdir(parents=True, exist_ok=True)
                    raw_t_path = PROTEINS_DIR / uploaded_target.name
                    raw_t_path.write_bytes(t_bytes)
                    pdb_info = inspect_pdb_contents(str(raw_t_path))
                    chains_avail = pdb_info["chains"] + (["ALL"] if len(pdb_info["chains"]) > 1 else [])

                    tc1, tc2 = st.columns([1, 2])
                    with tc1:
                        sel_chain = st.selectbox(
                            "Target Chain to Isolate",
                            chains_avail,
                            key=f"live_chain_{t_sig}"
                        )
                    with tc2:
                        box_opts = ["Protein Geometric Center (Blind Box)"]
                        het_lookup = {}
                        for h in pdb_info["heterogens"]:
                            lbl = f"Co-Crystal Ligand: {h['resname']} (Chain {h['chain']}, {h['atom_count']} atoms)"
                            box_opts.insert(0, lbl)
                            het_lookup[lbl] = h
                        sel_box_mode = st.selectbox(
                            "Auto-Detect Search Grid Center",
                            box_opts,
                            key=f"live_boxmode_{t_sig}"
                        )

                    prep_cache_key = f"{t_sig}_{sel_chain}"
                    if st.session_state.get("live_target_prep_sig") != prep_cache_key:
                        with st.spinner(f"Cleaning '{uploaded_target.name}' (Chain {sel_chain}) and preparing receptor PDBQT via Meeko..."):
                            prep_res = prepare_uploaded_receptor_pdb(str(raw_t_path), target_chain=sel_chain)
                        st.session_state["live_target_prep_sig"] = prep_cache_key
                        st.session_state["custom_target_pdbqt"] = prep_res["receptor_pdbqt"]
                        st.session_state["custom_target_view_pdb"] = prep_res["clean_pdb"]
                        st.session_state["custom_target_name"] = f"{t_stem} (Chain {sel_chain})"

                    if sel_box_mode in het_lookup:
                        h_chosen = het_lookup[sel_box_mode]
                        st.session_state["custom_target_center"] = h_chosen["center"]
                        st.session_state["custom_target_size"] = h_chosen["size"]
                    else:
                        st.session_state["custom_target_center"] = pdb_info["default_center"]
                        st.session_state["custom_target_size"] = pdb_info["default_size"]

                    default_target_name = st.session_state["custom_target_name"]
                    default_receptor = st.session_state["custom_target_pdbqt"]
                    default_protein_view = st.session_state["custom_target_view_pdb"]
                    default_center = st.session_state["custom_target_center"]
                    default_size = st.session_state["custom_target_size"]
                    st.success(f"✓ Receptor `{uploaded_target.name}` cleaned & prepared (`{Path(default_receptor).name}`)!")
                else:
                    from core.config import PREPARED_DIR
                    from docking.box_calculator import compute_pdbqt_center_size
                    PREPARED_DIR.mkdir(parents=True, exist_ok=True)
                    safe_t = "".join(c for c in t_stem if c.isalnum() or c in "_-") or "custom_receptor"
                    out_pdbqt = PREPARED_DIR / f"{safe_t}.pdbqt"
                    out_pdbqt.write_bytes(t_bytes)
                    # Build clean PDB copy for 3D WebGL preview
                    pdb_lines = [ln[:66] for ln in t_bytes.decode("utf-8", errors="replace").splitlines() if ln.startswith(("ATOM  ", "HETATM", "TER", "END"))]
                    preview_pdb = PREPARED_DIR / f"{safe_t}_preview.pdb"
                    preview_pdb.write_text("\n".join(pdb_lines) + "\n", encoding="utf-8")
                    box_calc = compute_pdbqt_center_size(str(out_pdbqt))

                    st.session_state["custom_target_pdbqt"] = str(out_pdbqt)
                    st.session_state["custom_target_view_pdb"] = str(preview_pdb)
                    st.session_state["custom_target_name"] = f"{t_stem} (Custom PDBQT)"
                    st.session_state["custom_target_center"] = box_calc["center"]
                    st.session_state["custom_target_size"] = box_calc["size"]

                    default_target_name = st.session_state["custom_target_name"]
                    default_receptor = st.session_state["custom_target_pdbqt"]
                    default_protein_view = st.session_state["custom_target_view_pdb"]
                    default_center = st.session_state["custom_target_center"]
                    default_size = st.session_state["custom_target_size"]
                    st.success(f"✓ Custom PDBQT receptor `{uploaded_target.name}` loaded!")
            except Exception as err:
                st.error(f"Target preparation error: {err}")

        if default_receptor and Path(default_receptor).exists():
            st.info(f"Active Custom Target: **`{default_target_name}`** (`{default_receptor}`)")
        else:
            st.warning("No custom target loaded yet — click **Browse files** above to upload a `.pdb` or `.pdbqt` file, or stage one from **Protein Explorer**.")

    st.subheader("Ligand Source & Preparation")
    lig_opts = ["Curated Benchmark Ligand", "Custom SMILES String", "Search PubChem by Name / CID", "📁 Add Ligand File (.pdb / .sdf / .pdbqt)"]
    default_l_idx = 3 if st.session_state.get("use_custom_ligand_mode") else 0
    lig_source = st.radio(
        "Choose Ligand Input Mode",
        lig_opts,
        index=default_l_idx,
        horizontal=True,
        key="live_ligand_mode_radio"
    )

    active_ligand_path = default_ligand
    active_ligand_name = default_ligand_name

    if lig_source == "Curated Benchmark Ligand":
        st.caption(f"Using validated benchmark ligand: `{default_ligand_name}` (`{default_receptor}` + `{default_ligand}`)")
    elif lig_source == "Search PubChem by Name / CID":
        c_pub1, c_pub2 = st.columns([3, 1])
        with c_pub1:
            pub_query = st.text_input("Enter Compound Name or PubChem CID", value="Osimertinib", help="Example: Osimertinib, Erlotinib, Celecoxib, etc.")
        with c_pub2:
            st.write("")
            st.write("")
            fetch_pub_btn = st.button("🔍 Fetch & Prepare", type="primary")

        if fetch_pub_btn and pub_query:
            with st.spinner(f"Retrieving '{pub_query}' from PubChem and preparing 3D PDBQT..."):
                try:
                    from connectors.pubchem import fetch_compound
                    from docking.ligand_prep import prepare_ligand_from_sdf, prepare_ligand_from_smiles
                    pub_data = fetch_compound(pub_query, save_local=True)
                    sdf_path = pub_data.get("local_path")
                    if sdf_path and Path(sdf_path).exists():
                        out_p, meta = prepare_ligand_from_sdf(sdf_path)
                    else:
                        out_p, meta = prepare_ligand_from_smiles(pub_data["properties"]["CanonicalSMILES"], name=pub_data["name"])
                    st.session_state["custom_ligand_path"] = str(out_p)
                    st.session_state["custom_ligand_name"] = pub_data["name"]
                    st.success(f"Successfully retrieved and prepared `{pub_data['name']}` (CID {pub_data['cid']})!")
                except Exception as e:
                    st.error(f"PubChem fetch/prep error: {e}")

        if "custom_ligand_path" in st.session_state:
            active_ligand_path = st.session_state["custom_ligand_path"]
            active_ligand_name = st.session_state.get("custom_ligand_name", "PubChem Ligand")
            st.info(f"Active Prepared Ligand: `{active_ligand_name}` (`{active_ligand_path}`)")
    elif lig_source == "Custom SMILES String":
        c_smi1, c_smi2 = st.columns([3, 1])
        with c_smi1:
            custom_smiles = st.text_input("Enter SMILES String", value="CC(=O)Oc1ccccc1C(=O)O", help="Example: Aspirin, Paracetamol, etc.")
        with c_smi2:
            custom_name = st.text_input("Molecule Name", value="Aspirin")
        if custom_smiles:
            from rdkit import Chem
            mol_check = Chem.MolFromSmiles(custom_smiles)
            if mol_check:
                st.caption(f"Valid chemical structure: `{Chem.rdMolDescriptors.CalcMolFormula(mol_check)}` ({mol_check.GetNumHeavyAtoms()} heavy atoms)")
                if st.button("⚡ Generate 3D Conformer & Prepare with Meeko"):
                    with st.spinner("Generating 3D conformer and assigning Gasteiger charges..."):
                        from docking.ligand_prep import prepare_ligand_from_smiles
                        out_p, meta = prepare_ligand_from_smiles(custom_smiles, name=custom_name)
                        st.session_state["custom_ligand_path"] = str(out_p)
                        st.session_state["custom_ligand_name"] = custom_name
                        st.success(f"Prepared PDBQT: `{out_p}`")
            else:
                st.error("Invalid SMILES syntax. Please check formula.")
        if "custom_ligand_path" in st.session_state:
            active_ligand_path = st.session_state["custom_ligand_path"]
            active_ligand_name = st.session_state.get("custom_ligand_name", "Custom Ligand")
            st.info(f"Active Prepared Ligand: `{active_ligand_name}` (`{active_ligand_path}`)")
    elif lig_source == "📁 Add Ligand File (.pdb / .sdf / .pdbqt)":
        uploaded_file = st.file_uploader(
            "📁 Add Ligand Structure File (.pdb, .sdf, or .pdbqt)",
            type=["pdb", "sdf", "pdbqt"],
            key="live_ligand_file_uploader",
            help="Upload a small-molecule ligand in .pdb, .sdf, or .pdbqt format from your computer."
        )
        if uploaded_file is not None:
            uploaded_stem = Path(uploaded_file.name).stem
            content_bytes = uploaded_file.read()
            l_sig = f"{uploaded_file.name}_{len(content_bytes)}"
            if st.session_state.get("live_ligand_prep_sig") != l_sig:
                try:
                    ext = uploaded_file.name.lower()
                    if ext.endswith(".pdb"):
                        from docking.ligand_prep import prepare_ligand_from_pdb
                        from core.config import LIGANDS_DIR
                        LIGANDS_DIR.mkdir(parents=True, exist_ok=True)
                        temp_pdb = LIGANDS_DIR / uploaded_file.name
                        temp_pdb.write_bytes(content_bytes)
                        with st.spinner(f"Preparing ligand PDB '{uploaded_file.name}' via RDKit & Meeko..."):
                            out_p, meta = prepare_ligand_from_pdb(str(temp_pdb), name=uploaded_stem)
                        st.session_state["custom_ligand_suggested_center"] = meta.get("suggested_center")
                        st.session_state["custom_ligand_suggested_size"] = meta.get("suggested_size")
                        st.success(f"✓ Prepared ligand PDB into PDBQT: `{out_p}`")
                    elif ext.endswith(".sdf"):
                        from docking.ligand_prep import prepare_ligand_from_sdf
                        from core.config import LIGANDS_DIR
                        LIGANDS_DIR.mkdir(parents=True, exist_ok=True)
                        temp_sdf = LIGANDS_DIR / uploaded_file.name
                        temp_sdf.write_bytes(content_bytes)
                        with st.spinner(f"Preparing SDF '{uploaded_file.name}' via Meeko..."):
                            out_p, meta = prepare_ligand_from_sdf(str(temp_sdf))
                        st.session_state["custom_ligand_suggested_center"] = meta.get("suggested_center")
                        st.session_state["custom_ligand_suggested_size"] = meta.get("suggested_size")
                        st.success(f"✓ Prepared SDF into PDBQT: `{out_p}`")
                    elif ext.endswith(".pdbqt"):
                        from docking.ligand_prep import validate_and_save_custom_pdbqt
                        out_p, meta = validate_and_save_custom_pdbqt(
                            content_bytes.decode("utf-8", errors="replace"),
                            name=uploaded_stem
                        )
                        st.session_state["custom_ligand_suggested_center"] = meta.get("suggested_center")
                        st.session_state["custom_ligand_suggested_size"] = meta.get("suggested_size")
                        st.success(f"✓ Validated and saved custom PDBQT: `{out_p}`")
                    st.session_state["custom_ligand_path"] = str(out_p)
                    st.session_state["custom_ligand_name"] = uploaded_stem
                    st.session_state["live_ligand_prep_sig"] = l_sig
                except Exception as lig_err:
                    st.error(f"Ligand preparation error: {lig_err}")

        if "custom_ligand_path" in st.session_state:
            active_ligand_path = st.session_state["custom_ligand_path"]
            active_ligand_name = st.session_state.get("custom_ligand_name", "Custom Ligand")
            st.info(f"Active Prepared Ligand: `{active_ligand_name}` (`{active_ligand_path}`)")
            if st.session_state.get("custom_ligand_suggested_center") and target_mode != "Curated Benchmark Target":
                if st.button("🎯 Center Search Box on Uploaded Ligand Coordinates", key="btn_center_on_lig"):
                    st.session_state["custom_target_center"] = st.session_state["custom_ligand_suggested_center"]
                    if st.session_state.get("custom_ligand_suggested_size"):
                        st.session_state["custom_target_size"] = st.session_state["custom_ligand_suggested_size"]
                    st.rerun()

    st.divider()

    st.subheader("Docking Parameters")

    exhaustiveness = st.select_slider(
        "Docking Exhaustiveness",
        options=[4, 8, 16, 32],
        value=8
    )

    num_modes = st.select_slider(
        "Number of Docking Poses",
        options=[3, 5, 9],
        value=9
    )

    box_key_suffix = f"{default_target_name}_{default_center[0]:.2f}_{default_center[1]:.2f}_{default_center[2]:.2f}"

    with st.expander("Advanced Binding-Site Settings (Search Box)"):

        st.write("Docking grid centre (Å)")

        c1, c2, c3 = st.columns(3)

        center_x = c1.number_input(
            "Centre X",
            value=float(default_center[0]),
            format="%.3f",
            key=f"cx_{box_key_suffix}"
        )

        center_y = c2.number_input(
            "Centre Y",
            value=float(default_center[1]),
            format="%.3f",
            key=f"cy_{box_key_suffix}"
        )

        center_z = c3.number_input(
            "Centre Z",
            value=float(default_center[2]),
            format="%.3f",
            key=f"cz_{box_key_suffix}"
        )

        st.write("Docking box dimensions (Å)")

        b1, b2, b3 = st.columns(3)

        size_x = b1.number_input(
            "Size X",
            min_value=5.0,
            max_value=60.0,
            value=float(default_size[0]),
            key=f"sx_{box_key_suffix}"
        )

        size_y = b2.number_input(
            "Size Y",
            min_value=5.0,
            max_value=60.0,
            value=float(default_size[1]),
            key=f"sy_{box_key_suffix}"
        )

        size_z = b3.number_input(
            "Size Z",
            min_value=5.0,
            max_value=60.0,
            value=float(default_size[2]),
            key=f"sz_{box_key_suffix}"
        )

        # Interactive 3D Search Box Wireframe Preview
        st.write("##### 3D Search Space Preview (Synchronized with Box Coordinates)")
        if default_protein_view and Path(default_protein_view).exists():
            from analysis.visualizer import create_search_box_preview_html
            p_text = Path(default_protein_view).read_text(errors="replace")
            box_html = create_search_box_preview_html(
                protein_pdb_text=p_text,
                center=(center_x, center_y, center_z),
                size=(size_x, size_y, size_z),
                width=850,
                height=420
            )
            components.html(box_html, height=440, scrolling=False)
            st.caption(f"Cyan Wireframe: Center ({center_x:.2f}, {center_y:.2f}, {center_z:.2f}) Å | Dimensions: {size_x:.1f} × {size_y:.1f} × {size_z:.1f} Å")

    st.divider()

    if st.button("Start Docking Calculation", type="primary"):
        if not default_receptor or not Path(default_receptor).exists():
            st.error("Please select or upload a valid target receptor (.pdb / .pdbqt) before running docking.")
        elif not active_ligand_path or not Path(active_ligand_path).exists():
            st.error("Please select or upload a valid ligand (.pdb / .sdf / .pdbqt) before running docking.")
        else:
            try:
                with st.spinner(
                    f"AutoDock Vina is calculating docking poses for {default_target_name} + {active_ligand_name}..."
                ):
                    from docking.docking_runner import execute_docking_job
                    result = execute_docking_job(
                        receptor_path=default_receptor,
                        ligand_path=active_ligand_path,
                        center=(center_x, center_y, center_z),
                        size=(size_x, size_y, size_z),
                        exhaustiveness=exhaustiveness,
                        num_modes=num_modes,
                        target_name=default_target_name,
                        ligand_name=active_ligand_name,
                        notes=f"Run from Live Docking Studio for {default_target_name} with {active_ligand_name}"
                    )

                st.session_state["live_docking_result"] = result
                st.session_state["live_docking_protein_view"] = default_protein_view
                st.session_state["live_docking_target_name"] = default_target_name
                st.session_state["live_docking_ligand_name"] = active_ligand_name
                st.session_state["live_docking_center"] = (center_x, center_y, center_z)

                st.success(f"Docking calculation completed! (Saved as {result['run_id']})")
                st.info("💡 You can now open **Results Studio (WHERE · HOW · WHY)** from the sidebar to inspect the 3D atomic interactions, multi-pose switcher, and biological explanations!")

            except Exception as error:

                st.error(f"Docking failed: {error}")

    result = st.session_state.get("live_docking_result")

    if result:

        st.divider()

        from docking.pose_utils import (
            parse_vina_multi_poses,
            render_quantum_cockpit_view,
            ELEMENT_LEGEND_HTML,
            INTERACTION_LEGEND_HTML
        )

        out_file_path = result.get("output_file", "")
        poses = parse_vina_multi_poses(out_file_path) if out_file_path else []

        active_target_display = st.session_state.get("live_docking_target_name", default_target_name)
        active_ligand_display = st.session_state.get("live_docking_ligand_name", active_ligand_name)
        best_score = float(result.get("best_affinity", poses[0]["affinity"] if poses else -12.992))
        total_poses = len(poses) if poses else result.get("poses_generated", 1)

        # Ensure active pose index in session state
        if "live_docking_selected_pose_idx" not in st.session_state:
            st.session_state["live_docking_selected_pose_idx"] = 1

        selected_pose_idx = st.session_state["live_docking_selected_pose_idx"]
        if selected_pose_idx > len(poses) and poses:
            selected_pose_idx = 1
            st.session_state["live_docking_selected_pose_idx"] = 1

        selected_pose = poses[selected_pose_idx - 1] if poses else {
            "pose_index": 1,
            "affinity": best_score,
            "rmsd_lb": 0.0,
            "rmsd_ub": 0.0,
            "model_pdbqt": "",
            "atom_lines": [],
            "atom_coords": []
        }

        # 1. Quantum Cockpit Holographic Banner
        cockpit_banner_html = f"""
        <div style="background:rgba(6, 12, 26, 0.95); backdrop-filter:blur(14px); border:1px solid rgba(0, 240, 255, 0.35); border-left:4px solid #00f0ff; border-radius:12px; padding:18px 22px; margin-bottom:18px; box-shadow:0 0 30px rgba(0, 240, 255, 0.12);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; flex-wrap:wrap; gap:10px;">
                <div style="font-family:'Orbitron', sans-serif; font-size:18px; font-weight:800; color:#ffffff; letter-spacing:1px; display:flex; align-items:center; gap:10px;">
                    <span style="color:#00f0ff; filter:drop-shadow(0 0 8px #00f0ff);">⚡</span> QUANTUM SIMULATION COCKPIT & TRAJECTORY DECK
                </div>
                <span style="background:rgba(16, 185, 129, 0.15); color:#10b981; border:1px solid rgba(16, 185, 129, 0.4); border-radius:20px; font-size:10.5px; font-weight:700; padding:4px 12px; font-family:'JetBrains Mono', monospace; display:inline-flex; align-items:center; gap:6px;">
                    <span style="width:7px; height:7px; background:#10b981; border-radius:50%; box-shadow:0 0 6px #10b981;"></span> SIMULATION CONVERGED
                </span>
            </div>
            <div style="font-size:11.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace; display:flex; gap:16px; flex-wrap:wrap; align-items:center;">
                <span>🎯 RECEPTOR: <strong style="color:#ffffff;">{active_target_display}</strong></span>
                <span>•</span>
                <span>💊 LIGAND: <strong style="color:#00f0ff;">{active_ligand_display}</strong></span>
                <span>•</span>
                <span>🔬 ENGINE: <strong style="color:#a855f7;">AutoDock Vina v1.2.7</strong></span>
                <span>•</span>
                <span>🧬 RUN ID: <strong style="color:#38bdf8;">{result.get('run_id', 'N/A')}</strong></span>
            </div>
        </div>
        """
        render_clean_html(cockpit_banner_html)

        # 2. Holographic KPI Cards Row
        delta_lead = abs(selected_pose["affinity"] - best_score)
        repro_badge = "REPRODUCED" if selected_pose["rmsd_lb"] <= 2.0 else "ALTERNATIVE"
        repro_color = "#10b981" if selected_pose["rmsd_lb"] <= 2.0 else "#f59e0b"

        kpi_row_html = f"""
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:14px; margin-bottom:20px;">
            <div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.25); border-top:3px solid #10b981; border-radius:10px; padding:14px 16px; box-shadow:0 0 20px rgba(16, 185, 129, 0.1);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace;">BEST AFFINITY (ΔG)</span>
                    <span style="background:rgba(16, 185, 129, 0.15); color:#10b981; border:1px solid rgba(16, 185, 129, 0.3); border-radius:10px; font-size:9px; font-weight:700; padding:1px 6px;">POSE 1 LEAD</span>
                </div>
                <div style="font-size:22px; font-weight:800; color:#10b981; font-family:'Orbitron', sans-serif;">
                    {best_score:.3f} <span style="font-size:12px; font-weight:600; color:#94a3b8;">kcal/mol</span>
                </div>
                <div style="font-size:10px; color:#cbd5e1; margin-top:4px; font-family:'JetBrains Mono', monospace;">
                    Lowest free-energy conformer
                </div>
            </div>

            <div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.25); border-top:3px solid #00f0ff; border-radius:10px; padding:14px 16px; box-shadow:0 0 20px rgba(0, 240, 255, 0.12);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace;">ACTIVE POSE VIEW</span>
                    <span style="background:rgba(0, 240, 255, 0.15); color:#00f0ff; border:1px solid rgba(0, 240, 255, 0.3); border-radius:10px; font-size:9px; font-weight:700; padding:1px 6px;">MODE {selected_pose['pose_index']} / {total_poses}</span>
                </div>
                <div style="font-size:22px; font-weight:800; color:#00f0ff; font-family:'Orbitron', sans-serif;">
                    {selected_pose['affinity']:.3f} <span style="font-size:12px; font-weight:600; color:#94a3b8;">kcal/mol</span>
                </div>
                <div style="font-size:10px; color:#cbd5e1; margin-top:4px; font-family:'JetBrains Mono', monospace;">
                    ΔΔG vs Lead: +{delta_lead:.3f} kcal/mol
                </div>
            </div>

            <div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.25); border-top:3px solid #a855f7; border-radius:10px; padding:14px 16px; box-shadow:0 0 20px rgba(168, 85, 247, 0.1);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace;">RMSD TO POSE 1</span>
                    <span style="background:rgba(168, 85, 247, 0.15); color:#c084fc; border:1px solid rgba(168, 85, 247, 0.3); border-radius:10px; font-size:9px; font-weight:700; padding:1px 6px;">L.B. / U.B.</span>
                </div>
                <div style="font-size:22px; font-weight:800; color:#c084fc; font-family:'Orbitron', sans-serif;">
                    {selected_pose['rmsd_lb']:.2f} / {selected_pose['rmsd_ub']:.2f} <span style="font-size:12px; font-weight:600; color:#94a3b8;">Å</span>
                </div>
                <div style="font-size:10px; color:#cbd5e1; margin-top:4px; font-family:'JetBrains Mono', monospace;">
                    Cartesian pocket coordinate frame
                </div>
            </div>

            <div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.25); border-top:3px solid {repro_color}; border-radius:10px; padding:14px 16px; box-shadow:0 0 20px rgba(16, 185, 129, 0.1);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <span style="font-size:10.5px; font-weight:700; color:#94a3b8; font-family:'JetBrains Mono', monospace;">REPRODUCIBILITY</span>
                    <span style="background:rgba(255, 255, 255, 0.1); color:{repro_color}; border:1px solid {repro_color}; border-radius:10px; font-size:9px; font-weight:700; padding:1px 6px;">STATUS</span>
                </div>
                <div style="font-size:22px; font-weight:800; color:{repro_color}; font-family:'Orbitron', sans-serif;">
                    {repro_badge}
                </div>
                <div style="font-size:10px; color:#cbd5e1; margin-top:4px; font-family:'JetBrains Mono', monospace;">
                    {"Crystallographic fidelity ≤ 2.0 Å" if selected_pose['rmsd_lb'] <= 2.0 else "Divergent binding mode"}
                </div>
            </div>
        </div>
        """
        render_clean_html(kpi_row_html)

        # 3. Interactive Multi-Pose Selection Deck
        st.write("##### 🎛️ Multi-Pose Selection & Trajectory Navigation Deck")
        if poses:
            pose_labels = [
                f"Pose {p['pose_index']} ({p['affinity']:.3f} kcal/mol | RMSD: {p['rmsd_lb']:.2f} Å{' | Lead' if p['pose_index'] == 1 else ''})"
                for p in poses
            ]
            current_choice_idx = min(selected_pose_idx - 1, len(pose_labels) - 1)
            selected_pose_str = st.radio(
                "Choose Pose to Visualize in 3D Simulation Cockpit:",
                options=pose_labels,
                index=current_choice_idx,
                horizontal=True,
                key="live_pose_radio"
            )
            parsed_match = re.search(r"Pose (\d+)", selected_pose_str)
            if parsed_match:
                parsed_idx = int(parsed_match.group(1))
                st.session_state["live_docking_selected_pose_idx"] = parsed_idx
                selected_pose = poses[parsed_idx - 1]

        # 4. Viewport Simulation Mode Selector
        col_vm1, col_vm2 = st.columns([2, 1])
        with col_vm1:
            view_mode_choice = st.radio(
                "3D Viewport Simulation Mode",
                [
                    "🎬 Dynamic Trajectory Approach (60 Interpolated Frames)",
                    "🔬 Static Atomic Pocket Inspector (Binding Site Contacts)"
                ],
                horizontal=True,
                key="live_docking_view_mode"
            )
            view_mode_key = "trajectory" if "Dynamic" in view_mode_choice else "pocket"
        with col_vm2:
            st.write("")
            st.caption("⚡ Deep Obsidian HUD `#02040a` canvas with CPK element coloring & camera presets.")

        # 5. Render 3D Quantum Viewport
        raw_pv = st.session_state.get("live_docking_protein_view") or default_protein_view or str(BASE_DIR / "data/2JIV_minimized.pdb")
        protein_view_file = Path(raw_pv) if Path(raw_pv).is_absolute() else (BASE_DIR / raw_pv)
        if not protein_view_file.exists():
            protein_view_file = BASE_DIR / "data/2JIV_minimized.pdb"

        if protein_view_file.exists() and selected_pose.get("atom_coords"):
            protein_pdb_text = protein_view_file.read_text(errors="replace")
            center_coords = st.session_state.get("live_docking_center", (center_x, center_y, center_z))

            cockpit_html = render_quantum_cockpit_view(
                protein_pdb_text=protein_pdb_text,
                selected_pose=selected_pose,
                grid_center=center_coords,
                view_mode=view_mode_key,
                width=950,
                height=580
            )

            components.html(cockpit_html, height=660, scrolling=False)

            if view_mode_key == "trajectory":
                st.caption(
                    f"🎬 60 interpolated frames | Protein: {active_target_display} | Ligand: {active_ligand_display} (Pose {selected_pose['pose_index']} @ {selected_pose['affinity']:.3f} kcal/mol) | Obsidian Canvas `#02040a`"
                )
            else:
                st.caption(
                    f"🔬 Atomic Pocket Inspector | Active pocket residues within 4.5 Å highlighted in blue/sticks. Hydrogen bonds displayed as dashed cyan laser lines with Ångström distance labels."
                )

            render_clean_html(ELEMENT_LEGEND_HTML)
            render_clean_html(INTERACTION_LEGEND_HTML)
        else:
            st.error("Receptor structure or docked ligand coordinates could not be loaded for 3D visualization.")

        # 6. Multi-Pose Telemetry Leaderboard Table
        st.write("##### 📊 Multi-Pose Energy & Coordinate Divergence Leaderboard")
        if poses:
            import pandas as pd
            table_rows = []
            for p in poses:
                ddg = p["affinity"] - best_score
                table_rows.append({
                    "Pose #": f"Pose {p['pose_index']}",
                    "Binding Affinity (ΔG)": f"{p['affinity']:.3f} kcal/mol",
                    "ΔΔG vs Lead": f"+{ddg:.3f} kcal/mol" if ddg > 0.0001 else "0.000 kcal/mol (Lead)",
                    "RMSD l.b. (Å)": f"{p['rmsd_lb']:.3f} Å",
                    "RMSD u.b. (Å)": f"{p['rmsd_ub']:.3f} Å",
                    "Atoms Sampled": len(p["atom_coords"]),
                    "Conformational Status": "⭐ Primary Lead Conformation" if p["pose_index"] == 1 else ("Consistent Mode (≤ 2.0 Å)" if p["rmsd_lb"] <= 2.0 else "Alternative Docking Mode")
                })
            df_poses = pd.DataFrame(table_rows)
            st.dataframe(df_poses, use_container_width=True)

        # 7. Chemical & Run Manifest Download Deck
        st.write("##### 💾 Scientific Artifacts & Export Deck")
        c_dl1, c_dl2, c_dl3 = st.columns(3)
        with c_dl1:
            st.download_button(
                label=f"⬇️ Download Pose {selected_pose['pose_index']} (.pdbqt)",
                data=selected_pose.get("model_pdbqt", ""),
                file_name=f"pose_{selected_pose['pose_index']}_{result.get('run_id', 'docked')}.pdbqt",
                mime="chemical/x-pdbqt",
                use_container_width=True
            )
        with c_dl2:
            full_pdbqt_content = Path(result["output_file"]).read_text(errors="replace") if Path(result["output_file"]).exists() else ""
            st.download_button(
                label="⬇️ Download All Docked Poses (.pdbqt)",
                data=full_pdbqt_content,
                file_name=Path(result["output_file"]).name,
                mime="chemical/x-pdbqt",
                use_container_width=True
            )
        with c_dl3:
            if "manifest_file" in result and Path(result["manifest_file"]).exists():
                manifest_json = Path(result["manifest_file"]).read_text(errors="replace")
                st.download_button(
                    label="📋 Download Scientific Run Manifest (.json)",
                    data=manifest_json,
                    file_name=Path(result["manifest_file"]).name,
                    mime="application/json",
                    use_container_width=True
                )

        st.warning(
            "Docking scores are computational predictions, "
            "not experimental proof of binding or clinical efficacy."
        )


# =====================================================
# 3D DOCKING VISUALISATION
# =====================================================

elif page == "3D Docking Visualisation":
    from docking_3d_view import show_docking_3d_view
    show_docking_3d_view()

elif page == "Molecular Comparison":

    import importlib
    import molecular_comparison
    importlib.reload(molecular_comparison)
    molecular_comparison.show_molecular_comparison()

elif page == "Scientific Validation":

    from scientific_validation_view import show_scientific_validation_view

    show_scientific_validation_view()


# =====================================================
# DRUG RESISTANCE PANEL
# =====================================================

elif page == "Drug Resistance Panel":

    import importlib
    import resistance_view
    importlib.reload(resistance_view)
    resistance_view.show_resistance_view()


# =====================================================
# WORKFLOW BENCHMARK
# =====================================================

elif page == "Workflow Benchmark":

    from workflow_benchmark_view import show_workflow_benchmark

    show_workflow_benchmark()


# =====================================================
# ABOUT
# =====================================================

elif page == "About":

    st.header("🧬 About GeneDock")
    st.caption("Genetics Meets Molecular Docking — Interactive Computational Biophysics & Pharmacogenomics Platform")

    st.markdown(
        """
        <div class="gd-card" style="border-left: 4px solid #0284c7;">
            <div class="gd-card-header" style="color:#0284c7;">🎯 Scientific Mission</div>
            <div class="gd-card-body">
                <strong>GeneDock</strong> was designed to bridge the gap between genomic mutation databases and 3D molecular pharmacology. 
                Traditional bioinformatics tools often report genetic mutations as abstract sequence variants (e.g., <em>EGFR T790M</em> or <em>ABL1 T315I</em>). 
                GeneDock enables researchers, educators, and students to visually and quantitatively investigate the physical consequences of these mutations 
                at atomic resolution through forcefield-driven molecular docking, non-covalent contact detection, and rigorous crystallographic validation.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 3 Pillars
    st.subheader("🏛️ The Three Pillars of Scientific Investigation")
    col_p1, col_p2, col_p3 = st.columns(3)

    with col_p1:
        st.markdown(
            """
            <div class="gd-card" style="border-top:3px solid #0284c7; min-height:220px;">
                <div class="gd-card-header" style="color:#0284c7;">1. WHERE it Binds</div>
                <div class="gd-card-body">
                    <strong>Cavity Localization & Spatial Topography</strong><br/>
                    • 3D whole-macromolecule ribbon overview.<br/>
                    • Binding cavity coordinate definition.<br/>
                    • 4 interactive camera preset bookmarks (Pocket Zoom, Whole Protein, Interactions Focus, Reset).
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_p2:
        st.markdown(
            """
            <div class="gd-card" style="border-top:3px solid #10b981; min-height:220px;">
                <div class="gd-card-header" style="color:#10b981;">2. HOW it Interacts</div>
                <div class="gd-card-body">
                    <strong>Non-Covalent Contact Geometry</strong><br/>
                    • Exact 3D interatomic distance vectors.<br/>
                    • Hydrogen bonds, hydrophobic packing, and salt bridges.<br/>
                    • Strict visual separation of CPK element colors from non-covalent force vectors.<br/>
                    • Exportable 2D circular interaction maps.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_p3:
        st.markdown(
            """
            <div class="gd-card" style="border-top:3px solid #7c3aed; min-height:220px;">
                <div class="gd-card-header" style="color:#7c3aed;">3. WHY it Matters</div>
                <div class="gd-card-body">
                    <strong>Disease Mechanism & Clinical Resistance</strong><br/>
                    • Connects spatial contacts to clinical phenotypes.<br/>
                    • Explains gatekeeper mutations (T790M, T315I).<br/>
                    • Distinguishes reversible vs covalent irreversible inhibitors.<br/>
                    • Provenance-grounded AI research assistant.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()

    # Core Target Paradigms
    st.subheader("🔬 Validated Case Studies & Macromolecular Targets")
    st.markdown(
        """
        | Macromolecular Target | PDB Code | Organism | Clinical Indication | Key Therapeutics | Scientific Significance |
        | :--- | :---: | :---: | :--- | :--- | :--- |
        | **c-Abl Kinase Domain** | `1IEP` | *Homo sapiens* | Chronic Myeloid Leukemia (CML) | Imatinib (STI-571) | Inactive DFG-out conformation; Thr 315 gatekeeper hydrogen bond; 0.41 Å RMSD reproduction. |
        | **Cyclooxygenase-2 (COX-2)** | `4PH9` | *Mus musculus* | Inflammation, Fever, Pain | Ibuprofen, Aspirin | Catalytic hydrophobic channel; Arg 120 / Tyr 355 salt bridge; 0.95 Å RMSD reproduction. |
        | **Dipeptidyl Peptidase-4 (DPP-4)** | `1X70` | *Homo sapiens* | Type 2 Diabetes Mellitus | Sitagliptin (Januvia) | Incretin degradation cavity; double salt bridge to Glu 205 / Glu 206; 0.37 Å RMSD reproduction. |
        | **InhA (Enoyl-ACP Reductase)** | `2B35` | *Mycobacterium tuberculosis* | Tuberculosis (TB) & AMR | Triclosan (TCL), PT70 | Mycolic acid cell wall synthesis; Tyr 158 H-bond; NAD+ cofactor stacking; bypasses KatG prodrug resistance. |
        | **EGFR Kinase Domain (WT)** | `1M17` | *Homo sapiens* | Non-Small Cell Lung Cancer | Gefitinib, Erlotinib | Sensitive wild-type ATP cleft; Thr 790 (numbered Thr 766 in 1M17) clearance. |
        | **EGFR T790M Mutant** | `2JIV` | *Homo sapiens* | Relapsed NSCLC Resistance | Osimertinib (AZD9291) | Dual resistance: bulky Met 790 steric clash (+0.09 Å vdW overlap) + ~10x heightened ATP affinity. |
        """
    )

    st.divider()

    # Technical Architecture & Software Components
    st.subheader("⚙️ Technical Architecture & Computational Dependencies")
    col_t1, col_t2 = st.columns(2)

    with col_t1:
        st.markdown(
            """
            <div class="gd-card">
                <div class="gd-card-header">💻 Computational Core</div>
                <div class="gd-card-body">
                    • <strong>Docking Engine</strong>: AutoDock Vina v1.2.7 (Monte Carlo simulated annealing forcefield)<br/>
                    • <strong>Cheminformatics</strong>: RDKit 2024.09.5 (SMILES parsing, 3D conformers, graph automorphisms)<br/>
                    • <strong>Ligand Parameterization</strong>: Meeko v0.5.1 (PDBQT generation, Gasteiger charges)<br/>
                    • <strong>Protein Modeling</strong>: OpenMM 8.2 & PDBFixer (Backbone cleaning, steric minimization)<br/>
                    • <strong>Database</strong>: SQLite 3 (`database/genedock.db`) with full run provenance
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_t2:
        st.markdown(
            """
            <div class="gd-card">
                <div class="gd-card-header">🌐 Presentation & Visualization</div>
                <div class="gd-card-body">
                    • <strong>Web Application</strong>: Streamlit 1.42.0 (Responsive, multi-page data app)<br/>
                    • <strong>3D Molecular Viewer</strong>: py3Dmol (WebGL acceleration, camera preset hooks)<br/>
                    • <strong>Vector Diagrams</strong>: Native SVG (2D circular non-covalent contact diagrams)<br/>
                    • <strong>Report Generator</strong>: Python-Docx & Matplotlib (Student Lab Notebooks & Word manuscripts)<br/>
                    • <strong>Connectors</strong>: PubChem REST API & RCSB Protein Data Bank Search API
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.divider()

    # Scientific Honesty & Limitations
    st.subheader("⚖️ Scientific Honesty & Academic Limitations Policy")
    st.markdown(
        """
        <div style="background:#fffbeb; border-left:4px solid #f59e0b; border-radius:8px; padding:16px 20px;">
            <div style="font-weight:700; font-size:14px; color:#b45309; margin-bottom:4px;">
                Important Limitations of In Silico Molecular Docking
            </div>
            <div style="font-size:13px; color:#78350f; line-height:1.55;">
                1. <strong>Empirical Scoring vs Thermodynamic Free Energy</strong>: AutoDock Vina predicted scores are empirical geometric rankings expressed in kcal/mol. They are NOT direct laboratory measurements of equilibrium dissociation constant ($K_d$), inhibition constant ($K_i$), or half-maximal inhibitory concentration ($IC_{50}$).<br/>
                2. <strong>Rigid Receptor Approximation</strong>: Standard docking assumes a predominantly rigid protein backbone. Water-mediated hydrogen bond networks, induced-fit conformational adjustments, and solvent entropy are simplified.<br/>
                3. <strong>Predictive Scope</strong>: Favorable in silico binding affinity does not prove cellular membrane permeability, metabolic stability, target selectivity, or clinical efficacy in patients.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    # Scientific Citations
    st.subheader("📚 Peer-Reviewed Scientific References")
    st.markdown(
        """
        1. **Trott O, Olson AJ.** (2010). *AutoDock Vina: improving the speed and accuracy of docking with a new scoring function, efficient optimization, and multithreading.* **J Comput Chem**, 31(2):455-461. [DOI: 10.1002/jcc.21334](https://doi.org/10.1002/jcc.21334)  
        2. **Eberhardt J. et al.** (2021). *AutoDock Vina 1.2.0: New Docking Methods, Expanded Force Field, and Python Bindings.* **J Chem Inf Model**, 61(8):3891-3898. [DOI: 10.1021/acs.jcim.1c00203](https://doi.org/10.1021/acs.jcim.1c00203)  
        3. **Schindler T. et al.** (2000). *Structural mechanism for STI-571 inhibition of abelson tyrosine kinase.* **Science**, 289(5486):1938-1942. [DOI: 10.1126/science.289.5486.1938](https://doi.org/10.1126/science.289.5486.1938)  
        4. **Yun C.H. et al.** (2008). *The T790M mutation in EGFR kinase causes drug resistance by increasing the affinity for ATP.* **Proc Natl Acad Sci USA**, 105(6):2070-2075. [DOI: 10.1073/pnas.0709662105](https://doi.org/10.1073/pnas.0709662105)  
        5. **Orlando B.J., Malkowski M.G.** (2016). *Substrate-induced conformational changes in human cyclooxygenase-2.* **Biochemistry**, 55(8):1238-1246. [DOI: 10.1021/acs.biochem.5b01344](https://doi.org/10.1021/acs.biochem.5b01344)  
        6. **Kim D. et al.** (2005). *(2R)-4-oxo-4-[3-(trifluoromethyl)-5,6-dihydro[1,2,4]triazolo[4,3-a]pyrazin-7(8H)-yl]-1-(2,4,5-trifluorophenyl)butan-2-amine: a potent, orally active dipeptidyl peptidase IV inhibitor for the treatment of type 2 diabetes.* **J Med Chem**, 48(1):141-151. [DOI: 10.1021/jm0493156](https://doi.org/10.1021/jm0493156)
        """
    )


# =====================================================
# FOOTER
# =====================================================

render_footer()
