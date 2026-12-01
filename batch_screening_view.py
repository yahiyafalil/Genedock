"""
GeneDock Batch Virtual Screening & Compound Leaderboard View
UNIFIED CONCEPT 2 + CONCEPT 3 ARCHITECTURE
High-throughput in silico virtual screening dashboard allowing researchers and students
to screen chemical libraries against target proteins using AutoDock Vina v1.2.7.

Combines:
- Concept 3: Multi-Parameter Triage Deck (Affinity Cutoff, Lipinski Filter, Min Contacts, Gatekeeper Overlap)
- Concept 2: Synchronous Split-View Cockpit (Interactive Hit List + Live 3D Pocket Anatomy + Telemetry)
- Concept 3: Comparative Head-to-Head Lead Triage (Delta Delta G & Structural Mechanism)
"""

from pathlib import Path
import time
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

from analysis.batch_screener import (
    CURATED_LIBRARIES,
    SCREENING_TARGET_PRESETS,
    parse_custom_smiles_library,
    run_batch_screening
)
from analysis.visualizer import create_where_view_html, inject_camera_preset_toolbar
from analysis.interaction_map_2d import generate_2d_interaction_map_svg
from analysis.score_gauges import classify_docking_score
from ui_theme import render_jarvis_speech


def render_clean_html(html_str: str):
    """Strip leading whitespace from every line to prevent accidental markdown code-block triggers."""
    cleaned = "\n".join(line.lstrip() for line in html_str.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


TARGET_SYNC_MAP = {
    "MALARIA": "Malaria (PfDHFR / PDB: 1J3I)",
    "DPP4": "Type 2 Diabetes (PTP1B / PDB: 1X70)",
    "INHA": "Tuberculosis (InhA / PDB: 2B35)",
    "EGFR_WT": "Oncogenic Cancer (EGFR T790M / PDB: 2JIV)",
    "EGFR_T790M": "Oncogenic Cancer (EGFR T790M / PDB: 2JIV)",
    "COX2": "Inflammation (COX-2 / PDB: 4PH9)",
    "CABL": "Chronic Myeloid Leukemia (c-Abl / PDB: 1IEP)"
}


def render_batch_screening_view():
    # Breadcrumb HUD Header
    render_clean_html(
        """
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; font-family:'JetBrains Mono', monospace; font-size:11px; color:#64748b;">
            <span>PROTOCOL // <strong style="color:#00f0ff;">HIGH-THROUGHPUT VIRTUAL SCREENING & TRIAGE</strong></span>
            <span>SOLVER: <strong style="color:#10b981;">AUTODOCK VINA v1.2.7</strong> • SYSTEM OPTIMAL</span>
        </div>
        """
    )

    st.header("🧪 Batch Virtual Screening & Compound Leaderboard")
    st.markdown(
        "Screen chemical libraries across macro-molecular target cavities using **AutoDock Vina v1.2.7**. "
        "Filter candidates with **Multi-Parameter Triage**, inspect binding cavities in a **Synchronous 3D Cockpit**, "
        "and compare lead potencies via **Head-to-Head Delta Analysis**."
    )

    # Scientific Integrity Banner (Dark Obsidian Glass)
    render_clean_html(
        """
        <div class="gd-card" style="border-left: 3px solid #00f0ff; background: rgba(8, 16, 32, 0.9); padding: 14px 18px; margin-bottom: 20px;">
            <div style="font-size: 12.5px; color: #cbd5e1; line-height: 1.6;">
                🔬 <strong style="color:#00f0ff;">Virtual Screening Principle:</strong> AutoDock Vina calculates relative predicted docking scores (ΔG in kcal/mol) inside a rigid receptor active pocket. 
                Scores represent empirical thermodynamic rankings, not experimental dissociation constants ($K_d$ or $IC_{50}$). 
                Compounds must be validated through wet-lab in vitro biochemical assays to establish real-world biological activity.
            </div>
        </div>
        """
    )

    # =========================================================================
    # STEP 1: TARGET & LIBRARY SELECTION
    # =========================================================================
    col_target, col_library = st.columns([1, 1])

    with col_target:
        st.subheader("1. Target Macromolecule")
        target_keys = list(SCREENING_TARGET_PRESETS.keys())
        target_labels = [f"{SCREENING_TARGET_PRESETS[k]['target_name']} (PDB {SCREENING_TARGET_PRESETS[k]['pdb_id']})" for k in target_keys]

        selected_target_idx = st.selectbox(
            "Select Biological Target",
            range(len(target_keys)),
            format_func=lambda i: target_labels[i],
            key="batch_target_select"
        )
        target_key = target_keys[selected_target_idx]
        target_data = SCREENING_TARGET_PRESETS[target_key]

        # Sync top header disease target widget
        sync_target = TARGET_SYNC_MAP.get(target_key)
        if sync_target and st.session_state.get("selected_disease_target") != sync_target:
            st.session_state["selected_disease_target"] = sync_target

        c = target_data["center"]
        s = target_data["size"]
        render_clean_html(
            f"""
            <div class="gd-card" style="border-top: 2px solid #00f0ff; background: rgba(8, 16, 32, 0.85); padding: 12px 16px; margin-top: 10px;">
                <div style="font-size: 11px; font-family: 'JetBrains Mono', monospace; color: #94a3b8; margin-bottom: 6px;">
                    ACTIVE TARGET PARAMETERS // <strong style="color:#00f0ff;">PDB: {target_data['pdb_id']}</strong>
                </div>
                <div style="font-size: 12px; color: #cbd5e1; line-height: 1.6;">
                    • <strong>Search Center (X, Y, Z):</strong> <span style="color:#38bdf8; font-family:'JetBrains Mono', monospace;">({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f}) Å</span><br/>
                    • <strong>Grid Dimensions:</strong> <span style="color:#10b981; font-family:'JetBrains Mono', monospace;">{s[0]:.1f} × {s[1]:.1f} × {s[2]:.1f} Å</span> ({s[0]*s[1]*s[2]:,.0f} Å³)<br/>
                    • <strong>Resistance Gatekeeper:</strong> <span style="color:#f59e0b; font-family:'JetBrains Mono', monospace;">{target_data['gatekeeper'] or 'None / Not applicable'}</span>
                </div>
            </div>
            """
        )

    with col_library:
        st.subheader("2. Compound Screening Library")
        library_mode = st.radio(
            "Library Source",
            ["Curated Drug Discovery Panels", "Custom SMILES / CSV Library"],
            horizontal=True,
            key="batch_library_mode"
        )

        active_library = []

        if library_mode == "Curated Drug Discovery Panels":
            curated_keys = list(CURATED_LIBRARIES.keys())
            curated_labels = [CURATED_LIBRARIES[k]["title"] for k in curated_keys]

            # Default to recommended library for the chosen target
            rec_lib = target_data.get("recommended_library", "EGFR_KINASE")
            default_lib_idx = curated_keys.index(rec_lib) if rec_lib in curated_keys else 0

            selected_lib_idx = st.selectbox(
                "Choose Curated Panel",
                range(len(curated_keys)),
                index=default_lib_idx,
                format_func=lambda i: curated_labels[i],
                key="batch_curated_lib_select"
            )
            lib_info = CURATED_LIBRARIES[curated_keys[selected_lib_idx]]
            st.caption(lib_info["description"])
            active_library = lib_info["compounds"]

            st.write(f"**Panel Members ({len(active_library)} Compounds):**")
            comp_badges = "".join([f"<span class='gd-pill gd-pill-blue' style='font-size:10px; padding:2px 8px; margin-right:4px; margin-bottom:4px;'>{c['name']}</span>" for c in active_library])
            st.markdown(f"<div style='display:flex; flex-wrap:wrap; gap:4px;'>{comp_badges}</div>", unsafe_allow_html=True)

        else:
            st.markdown("Paste a list of compounds as `Name, SMILES` (one per line) or upload a CSV:")
            sample_custom = (
                "Aspirin, CC(=O)Oc1ccccc1C(=O)O\n"
                "Acetaminophen, CC(=O)Nc1ccc(O)cc1\n"
                "Ibuprofen, CC(C)Cc1ccc(cc1)C(C)C(=O)O"
            )
            custom_text = st.text_area(
                "Custom Compounds (Name, SMILES)",
                value=sample_custom,
                height=110,
                key="batch_custom_text"
            )
            uploaded_csv = st.file_uploader("Or Upload Compound CSV", type=["csv"], key="batch_csv_upload")
            if uploaded_csv:
                csv_content = uploaded_csv.getvalue().decode("utf-8", errors="replace")
                active_library = parse_custom_smiles_library(csv_content)
            else:
                active_library = parse_custom_smiles_library(custom_text)

            st.caption(f"Parsed **{len(active_library)}** compounds ready for screening.")

    # =========================================================================
    # STEP 2: SCREENING SETTINGS & RUN TRIGGER
    # =========================================================================
    st.divider()
    col_settings, col_btn = st.columns([2, 1])

    with col_settings:
        c_ex, c_mod = st.columns(2)
        with c_ex:
            exhaustiveness = st.slider("Vina Exhaustiveness", min_value=1, max_value=8, value=4, help="Higher values sample more conformers at the cost of runtime.")
        with c_mod:
            num_modes = st.selectbox("Poses to Sample per Compound", [1, 3, 5, 9], index=1)

    with col_btn:
        st.write("")
        st.write("")
        run_screening = st.button("🚀 Launch Batch Virtual Screening", type="primary", use_container_width=True)

    # Screening Execution
    session_batch_key = f"batch_res_{target_key}"

    if run_screening:
        if not active_library:
            st.error("No valid compounds in library. Please select or paste compounds.")
            return

        progress_bar = st.progress(0.0)
        status_text = st.empty()
        t0 = time.time()

        def on_progress(cur, total, name):
            pct = cur / total
            progress_bar.progress(pct)
            status_text.markdown(f"⏳ **Screening {cur}/{total}**: `{name}` via AutoDock Vina v1.2.7...")

        try:
            with st.spinner("Executing high-throughput virtual screening pipeline..."):
                batch_res = run_batch_screening(
                    receptor_pdbqt=target_data["receptor_pdbqt"],
                    receptor_clean=target_data["receptor_clean"],
                    target_name=target_data["target_name"],
                    center=target_data["center"],
                    size=target_data["size"],
                    library=active_library,
                    exhaustiveness=exhaustiveness,
                    num_modes=num_modes,
                    target_gatekeeper=target_data.get("gatekeeper"),
                    progress_callback=on_progress
                )
                elapsed = time.time() - t0
                # Guarantee clean receptor path in result dictionary
                batch_res["receptor_clean"] = target_data["receptor_clean"]
                batch_res["receptor_pdbqt"] = target_data["receptor_pdbqt"]
                st.session_state[session_batch_key] = batch_res
                progress_bar.progress(1.0)
                status_text.success(f"✅ Screened {len(active_library)} compounds in {elapsed:.1f}s!")
        except Exception as e:
            st.error(f"Virtual screening failed: {e}")
            return

    # Check for existing results in session
    batch_res = st.session_state.get(session_batch_key)

    if not batch_res:
        st.info("👈 Select a target and library above, then click **'Launch Batch Virtual Screening'** to compute real docking scores.")
        return

    df_lb = batch_res["leaderboard_df"]
    if df_lb.empty:
        st.warning("Screening completed but no valid poses were generated.")
        return

    # Ensure receptor_clean is populated
    if "receptor_clean" not in batch_res:
        batch_res["receptor_clean"] = target_data.get("receptor_clean", "")

    # =========================================================================
    # TIER 1: MULTI-PARAMETER TRIAGE DECK (Concept 3)
    # =========================================================================
    st.divider()
    st.subheader("🎯 Tier 1: Multi-Parameter Triage Deck")
    st.write(
        "Apply real-time medicinal chemistry filters across the screened library. "
        "Filter by binding free energy cutoff, Lipinski rule compliance, minimum contacts, and steric gatekeeper clash."
    )

    scores = df_lb["Predicted Score (kcal/mol)"].astype(float)
    min_score = float(scores.min())
    max_score = float(scores.max())

    f_col1, f_col2, f_col3, f_col4 = st.columns(4)

    with f_col1:
        # Default cutoff set to -7.5 or min_score + 1.5
        default_cutoff = min(-7.0, round(min_score + 1.5, 1))
        affinity_cutoff = st.slider(
            "1. Affinity Cutoff (ΔG ≤)",
            min_value=round(min_score - 1.0, 1),
            max_value=round(max_score + 0.5, 1),
            value=default_cutoff,
            step=0.1,
            help="Show only compounds binding tighter (more negative) than this threshold."
        )

    with f_col2:
        lipinski_filter = st.selectbox(
            "2. Lipinski Rule of 5",
            ["All Compounds", "Strict Compliance (0 Violations)", "Oral Druggable (≤ 1 Violation)"],
            index=0,
            help="Filter by Lipinski molecular weight, LogP, and H-bond donors/acceptors."
        )

    with f_col3:
        min_contacts = st.slider(
            "3. Min Contacts (≤ 4.0 Å)",
            min_value=0,
            max_value=25,
            value=6,
            step=1,
            help="Require a minimum number of non-covalent atom-to-atom contacts."
        )

    with f_col4:
        clash_filter = st.selectbox(
            "4. Gatekeeper Clash Filter",
            ["All Candidates", "Safe Clearance Only (≤ 0.00 Å)"],
            index=0,
            help="Filter out compounds that have positive steric clash against resistance mutations."
        )

    # Apply Triage Filtering
    df_filtered = df_lb.copy()

    # 1. Filter by Affinity Cutoff
    df_filtered = df_filtered[df_filtered["Predicted Score (kcal/mol)"].astype(float) <= affinity_cutoff]

    # 2. Filter by Minimum Contacts
    if "Active Contacts (≤ 4.0 Å)" in df_filtered.columns:
        df_filtered = df_filtered[df_filtered["Active Contacts (≤ 4.0 Å)"].astype(int) >= min_contacts]

    # 3. Filter by Gatekeeper Clash
    if clash_filter == "Safe Clearance Only (≤ 0.00 Å)" and "Gatekeeper Overlap" in df_filtered.columns:
        def is_safe(val):
            val_str = str(val)
            if "Clash" in val_str or "+" in val_str:
                return False
            return True
        df_filtered = df_filtered[df_filtered["Gatekeeper Overlap"].apply(is_safe)]

    # Triage Status Indicator Banner
    total_screened = len(df_lb)
    passed_count = len(df_filtered)
    pct_passed = (passed_count / total_screened) * 100 if total_screened > 0 else 0

    if passed_count > 0:
        render_clean_html(
            f"""
            <div style="background: rgba(16, 185, 129, 0.1); border: 1.5px solid #10b981; border-radius: 8px; padding: 10px 18px; margin: 10px 0 18px 0; display:flex; justify-content:space-between; align-items:center;">
                <span style="font-family:'JetBrains Mono', monospace; font-size:12.5px; color:#ffffff;">
                    TRIAGE STATUS: <strong style="color:#10b981;">{passed_count} of {total_screened} HITS PASSED ({pct_passed:.1f}%)</strong>
                </span>
                <span style="font-size:11.5px; font-family:'JetBrains Mono', monospace; color:#94a3b8;">
                    CUTOFF: ≤ {affinity_cutoff:.1f} kcal/mol • MIN CONTACTS: ≥ {min_contacts}
                </span>
            </div>
            """
        )
    else:
        st.warning(f"⚠️ 0 compounds meet the strict triage criteria (Cutoff ≤ {affinity_cutoff:.1f} kcal/mol, Min Contacts ≥ {min_contacts}). Showing all screened candidates below so you can inspect them.")
        df_filtered = df_lb.copy()

    # =========================================================================
    # TIER 2: SYNCHRONOUS SPLIT-VIEW COCKPIT (Concept 2)
    # =========================================================================
    st.divider()
    st.subheader("🔬 Tier 2: Synchronous Chemical Intelligence Matrix")
    st.write(
        "Interactive dual-pane cockpit: Select any compound in the left matrix to stream its 3D coordinates, "
        "active site contacts, and 2D interaction diagram into the right viewer in real time."
    )

    col_matrix, col_3d = st.columns([1.05, 1.25])

    available_compounds = df_filtered["Compound Name"].tolist()

    with col_matrix:
        st.markdown("##### 📋 Ranked Candidate Matrix:")

        selected_comp = st.selectbox(
            "Select Compound to Inspect in 3D Cavity",
            options=available_compounds,
            index=0,
            key="split_cockpit_selected_comp"
        )

        # Download Action Buttons
        d1, d2 = st.columns(2)
        with d1:
            csv_data = df_filtered.to_csv().encode("utf-8")
            st.download_button(
                "📥 Download Triaged (.CSV)",
                data=csv_data,
                file_name=f"GeneDock_Triaged_{batch_res['job_id']}.csv",
                mime="text/csv",
                use_container_width=True
            )
        with d2:
            manifest_text = Path(batch_res["manifest_path"]).read_text(encoding="utf-8")
            st.download_button(
                "📄 Download Manifest (.JSON)",
                data=manifest_text,
                file_name=f"GeneDock_Manifest_{batch_res['job_id']}.json",
                mime="application/json",
                use_container_width=True
            )

        # Display Interactive Table
        st.dataframe(
            df_filtered[[
                "Compound Name",
                "Predicted Score (kcal/mol)",
                "Relative Fit Rating",
                "Active Contacts (≤ 4.0 Å)",
                "Gatekeeper Overlap",
                "Generation / Notes"
            ]],
            use_container_width=True,
            height=280
        )

    # Right Pane: Synchronized 3D Viewer & Telemetry
    details = batch_res["compound_details"].get(selected_comp)

    with col_3d:
        if details:
            dock_res = details["docking"]
            inter_res = details["interactions"]
            score_class = details["score_class"]
            contacts = inter_res.contacts

            render_clean_html(
                f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <span style="font-family:'Orbitron', sans-serif; font-size:13.5px; font-weight:700; color:#10b981;">
                        🔬 ACTIVE CAVITY ANATOMY // {selected_comp.upper()}
                    </span>
                    <span class="gd-pill gd-pill-green" style="font-size:10px; padding:2px 8px;">
                        {dock_res['best_affinity']:.2f} kcal/mol • {score_class['status']}
                    </span>
                </div>
                """
            )

            # 3D Viewer
            rec_clean_raw = batch_res.get("receptor_clean") or target_data.get("receptor_clean", "")
            rec_clean_path = Path(rec_clean_raw) if rec_clean_raw else Path("")

            if rec_clean_path.exists() and Path(details["output_file"]).exists():
                pdb_text = rec_clean_path.read_text(errors="replace")
                with open(details["output_file"], "r", errors="replace") as lf:
                    lig_text = lf.read()

                pocket_res_nums = [c.number for c in contacts]
                where_html = create_where_view_html(
                    protein_pdb_text=pdb_text,
                    ligand_pdbqt_text=lig_text,
                    pocket_residue_numbers=pocket_res_nums,
                    target_name=batch_res["target_name"],
                    ligand_name=selected_comp,
                    width=540,
                    height=360
                )
                where_html_toolbar = inject_camera_preset_toolbar(where_html)
                components.html(where_html_toolbar, height=410, scrolling=False)
                st.caption(f"Yellow pocket: Active site | Cyan sticks: Predicted {selected_comp} pose")
            else:
                st.error(f"Receptor coordinates file not found: `{rec_clean_path}`")

            # Telemetry Footer Chips
            render_clean_html(
                f"""
                <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-top:8px;">
                    <div class="gd-card" style="padding:8px 10px; margin:0; background:rgba(6,12,24,0.85); border:1px solid rgba(0,240,255,0.2);">
                        <div style="font-size:9.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">PREDICTED FIT</div>
                        <div style="font-size:12px; font-weight:700; color:#10b981; margin-top:2px;">{score_class['category']}</div>
                    </div>
                    <div class="gd-card" style="padding:8px 10px; margin:0; background:rgba(6,12,24,0.85); border:1px solid rgba(0,240,255,0.2);">
                        <div style="font-size:9.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">CONTACT DENSITY</div>
                        <div style="font-size:12px; font-weight:700; color:#00f0ff; margin-top:2px;">{len(contacts)} Atoms (≤ 4.0 Å)</div>
                    </div>
                    <div class="gd-card" style="padding:8px 10px; margin:0; background:rgba(6,12,24,0.85); border:1px solid rgba(0,240,255,0.2);">
                        <div style="font-size:9.5px; color:#64748b; font-family:'JetBrains Mono', monospace;">GATEKEEPER OVERLAP</div>
                        <div style="font-size:12px; font-weight:700; color:#ffffff; margin-top:2px;">{details.get('gatekeeper_dist', '0.00 Å (Cleared)')}</div>
                    </div>
                </div>
                """
            )

    # 2D Interaction Map & Contact Details Tabs
    with st.expander(f"📊 Detailed Interaction Diagram & Atomic Contacts for {selected_comp}", expanded=False):
        c_2d, c_table = st.columns([1, 1])
        with c_2d:
            st.markdown("##### 2D Interaction Diagram:")
            svg_map = generate_2d_interaction_map_svg(
                contacts=contacts,
                ligand_name=selected_comp,
                target_name=batch_res["target_name"],
                width=500,
                height=380
            )
            components.html(svg_map, height=400, scrolling=False)

        with c_table:
            st.markdown("##### Intermolecular Contact Details (≤ 4.0 Å):")
            if contacts:
                contact_records = []
                for c in contacts:
                    contact_records.append({
                        "Residue": f"{c.residue} {c.number}",
                        "Chain": c.chain,
                        "Distance (Å)": round(c.minimum_distance, 2),
                        "Interaction Type": c.interaction_type,
                        "Protein Atom": c.closest_protein_atom,
                        "Ligand Atom": c.closest_ligand_atom
                    })
                st.dataframe(pd.DataFrame(contact_records), use_container_width=True, height=260)
            else:
                st.info("No atom-to-atom contacts found within 4.0 Å.")

    # Results Studio Handoff Button
    b_col1, _ = st.columns([3, 2])
    with b_col1:
        if st.button(f"🔍 Transfer {selected_comp} to Results Studio (WHERE · HOW · WHY) ➡️", type="primary", use_container_width=True):
            st.session_state["live_docking_result"] = details["docking"]
            st.session_state["live_docking_protein_view"] = batch_res.get("receptor_clean") or target_data.get("receptor_clean", "")
            st.session_state["live_docking_target_name"] = batch_res["target_name"]
            st.session_state["live_docking_ligand_name"] = selected_comp
            st.success(f"Transferred {selected_comp} to Results Studio! Select 'Results Studio' in the sidebar.")

    # =========================================================================
    # TIER 3: COMPARATIVE HEAD-TO-HEAD LEAD TRIAGE (Concept 3)
    # =========================================================================
    st.divider()
    st.subheader("⚖️ Tier 3: Comparative Head-to-Head Lead Triage")
    st.write(
        "Directly compare the top-ranking lead candidate against the benchmark or negative control. "
        "Calculates the differential binding energy (ΔΔG) and structural mechanism."
    )

    all_comps = df_lb["Compound Name"].tolist()
    if len(all_comps) >= 2:
        top_hit_name = all_comps[0]
        control_hit_name = all_comps[-1]

        c_sel_a, c_sel_b = st.columns(2)
        with c_sel_a:
            cmp_a_name = st.selectbox("Candidate A (Lead)", all_comps, index=0, key="cmp_a_select")
        with c_sel_b:
            cmp_b_name = st.selectbox("Candidate B (Benchmark / Control)", all_comps, index=len(all_comps)-1, key="cmp_b_select")

        details_a = batch_res["compound_details"].get(cmp_a_name, {})
        details_b = batch_res["compound_details"].get(cmp_b_name, {})

        score_a = details_a.get("docking", {}).get("best_affinity", 0.0)
        score_b = details_b.get("docking", {}).get("best_affinity", 0.0)
        delta_dg = score_a - score_b

        contacts_a = len(details_a.get("interactions", {}).contacts) if details_a.get("interactions") else 0
        contacts_b = len(details_b.get("interactions", {}).contacts) if details_b.get("interactions") else 0

        render_clean_html(
            f"""
            <div class="gd-card" style="border: 1px solid rgba(0, 240, 255, 0.25); border-top: 3px solid #10b981; background: linear-gradient(135deg, rgba(8, 16, 32, 0.95) 0%, rgba(5, 10, 20, 0.98) 100%); padding: 18px 24px; margin: 12px 0;">
                <div style="display:grid; grid-template-columns: 1fr 140px 1fr; gap: 16px; align-items: center;">
                    <!-- Card A -->
                    <div>
                        <div style="font-size:10.5px; font-family:'JetBrains Mono', monospace; color:#10b981; font-weight:700;">CANDIDATE A // LEAD</div>
                        <div style="font-family:'Orbitron', sans-serif; font-size:20px; font-weight:800; color:#ffffff; margin:4px 0;">{cmp_a_name}</div>
                        <div style="font-family:'Orbitron', sans-serif; font-size:26px; font-weight:900; color:#10b981;">{score_a:.2f} <span style="font-size:13px;">kcal/mol</span></div>
                        <div style="font-size:12px; color:#cbd5e1; margin-top:8px; line-height:1.6;">
                            • <strong>Active Contacts:</strong> <span style="color:#00f0ff;">{contacts_a} atoms</span> (≤ 4.0 Å)<br/>
                            • <strong>Relative Fit:</strong> <span style="color:#10b981;">{details_a.get('score_class', {}).get('status', 'Strong')}</span>
                        </div>
                    </div>

                    <!-- VS Circle & Delta -->
                    <div style="text-align:center;">
                        <div style="font-family:'Orbitron', sans-serif; font-size:20px; font-weight:900; color:#00f0ff; text-shadow:0 0 15px rgba(0,240,255,0.6);">
                            VS
                        </div>
                        <div style="margin-top:8px; background:rgba(16,185,129,0.15); border:1px solid #10b981; color:#10b981; font-size:11px; font-weight:800; font-family:'JetBrains Mono', monospace; padding:3px 8px; border-radius:4px; display:inline-block;">
                            ΔΔG = {delta_dg:+.2f}
                        </div>
                        <div style="font-size:9.5px; color:#64748b; font-family:'JetBrains Mono', monospace; margin-top:4px;">
                            {'Tighter Binding' if delta_dg < 0 else 'Weaker Binding'}
                        </div>
                    </div>

                    <!-- Card B -->
                    <div>
                        <div style="font-size:10.5px; font-family:'JetBrains Mono', monospace; color:#ef4444; font-weight:700;">CANDIDATE B // BENCHMARK</div>
                        <div style="font-family:'Orbitron', sans-serif; font-size:20px; font-weight:800; color:#ffffff; margin:4px 0;">{cmp_b_name}</div>
                        <div style="font-family:'Orbitron', sans-serif; font-size:26px; font-weight:900; color:{'#10b981' if score_b < score_a else '#f87171'};">{score_b:.2f} <span style="font-size:13px;">kcal/mol</span></div>
                        <div style="font-size:12px; color:#cbd5e1; margin-top:8px; line-height:1.6;">
                            • <strong>Active Contacts:</strong> <span style="color:#00f0ff;">{contacts_b} atoms</span> (≤ 4.0 Å)<br/>
                            • <strong>Relative Fit:</strong> <span style="color:#94a3b8;">{details_b.get('score_class', {}).get('status', 'Control')}</span>
                        </div>
                    </div>
                </div>

                <div style="margin-top:14px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.08); font-size:12px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                    💡 <strong>Thermodynamic Significance:</strong> Every <strong>-1.36 kcal/mol</strong> ΔΔG differential corresponds to an order of magnitude (~10-fold) enhancement in equilibrium binding affinity (Kd).
                </div>
            </div>
            """
        )
