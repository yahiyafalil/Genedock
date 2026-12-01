"""
GeneDock Drug Resistance Panel View
Interactive Streamlit interface demonstrating the structural and energetic basis of
EGFR tyrosine kinase inhibitor resistance (Wild-Type vs T790M Gatekeeper Mutation).
"""

import streamlit as st
import pandas as pd
import json
from pathlib import Path
import py3Dmol
import streamlit.components.v1 as components

from analysis.resistance_panel import (
    get_resistance_panel_summary,
    run_resistance_screening_panel,
    RESISTANCE_PANEL_PRESETS
)


def show_resistance_view():
    st.header("🧬 EGFR Drug Resistance Screening Panel")
    st.subheader("Structural Basis of 1st-Gen Resistance (Gefitinib/Erlotinib) & 3rd-Gen Overcoming (Osimertinib)")

    st.markdown(
        """
        In non-small cell lung cancer (NSCLC), patients treated with 1st-generation EGFR tyrosine kinase inhibitors 
        (**Gefitinib**, **Erlotinib**) typically develop acquired drug resistance after 9–14 months. Over 50% of these 
        relapses are driven by the **T790M gatekeeper mutation**, which substitutes Threonine 790 with a bulky Methionine.
        """
    )

    st.divider()

    # Re-run panel button
    col_btn, _ = st.columns([2, 5])
    with col_btn:
        rerun_panel = st.button("⚡ Re-run Resistance Panel Live (All 6 Complexes)", type="primary")

    if rerun_panel:
        with st.spinner("Executing comparative docking panel across EGFR WT & T790M with AutoDock Vina..."):
            panel_data = run_resistance_screening_panel(exhaustiveness=4, num_modes=5)
            st.session_state["resistance_panel_res"] = panel_data
            st.success("Resistance screening matrix completed!")
    elif "resistance_panel_res" in st.session_state:
        panel_data = st.session_state["resistance_panel_res"]
    else:
        panel_data = get_resistance_panel_summary()

    records = panel_data.get("records", [])

    # 1. Comparative Matrix Table
    st.subheader("📊 Comparative Screening Matrix: Predicted Fit & Gatekeeper van der Waals Overlap")

    matrix_rows = []
    for r in records:
        gk_dist_str = f"{r['gatekeeper_distance_A']:.2f} Å" if r.get("gatekeeper_distance_A") is not None else "> 4.5 Å (clear)"
        vdw_sum_str = f"{r['vdw_sum_A']:.2f} Å" if r.get("vdw_sum_A") is not None else "N/A"
        overlap_str = f"{r['vdw_overlap_A']:+.2f} Å" if r.get("vdw_overlap_A") is not None else "Clear"
        cys_dist_str = f"{r['cys797_distance_A']:.2f} Å" if r.get("cys797_distance_A") is not None else "> 4.5 Å"
        matrix_rows.append({
            "Target Variant": r["target_name"],
            "Gatekeeper": r["gatekeeper_variant"],
            "Inhibitor": r["ligand_name"],
            "Generation": r["generation"],
            "Predicted Score (kcal/mol)": r["best_affinity_kcal_mol"],
            "Res 790 Distance": gk_dist_str,
            "vdW Radii Sum": vdw_sum_str,
            "vdW Overlap": overlap_str,
            "Cys 797 Distance": cys_dist_str,
            "Molecular Phenotype": r["steric_status"]
        })

    st.dataframe(pd.DataFrame(matrix_rows), use_container_width=True)

    st.caption(
        "💡 **Biophysical Basis of Steric Overlap**: Rather than relying on arbitrary distance cutoffs, steric crowding "
        "is calculated using the sum of element van der Waals radii ($R_{vdW} = r_{protein} + r_{ligand}$). "
        "Positive overlap indicates interatomic crowding inside the van der Waals envelope, explaining why 1st-generation "
        "inhibitors suffer steric displacement in EGFR T790M."
    )

    st.divider()

    # 2. Key Mechanistic Takeaways
    st.subheader("🔬 Biological & Structural Takeaways")
    col_t1, col_t2 = st.columns(2)

    with col_t1:
        st.markdown(
            """
            ### 1. Gatekeeper Steric Hindrance
            - **Wild-Type (Thr 790)**: Threonine's small sidechain (`-CH(OH)CH3`) provides adequate clearance for 
              the 4-anilinoquinazoline core of Gefitinib and Erlotinib.
            - **T790M Mutation**: Methionine introduces a long, flexible, hydrophobic thioether sidechain (`-CH2-CH2-S-CH3`) 
              that protrudes into the ATP pocket (**3.31 Å** from Gefitinib, **3.71 Å** from Erlotinib), creating steric crowding.
            """
        )

    with col_t2:
        st.markdown(
            """
            ### 2. The 3rd-Gen Solution: Osimertinib
            - **Bypassing the Gatekeeper**: Osimertinib's flexible pyrimidine-indole scaffold is engineered to project 
              away from the Met 790 sidechain.
            - **Irreversible Covalent Attack**: It presents an electrophilic acrylamide warhead directly oriented 
              towards **Cys 797** (nucleophilic thiol), permanently inactivating the kinase even in the presence of cellular ATP.
            """
        )

    st.divider()

    # 3. 3D Gatekeeper Visualizer
    st.subheader("🌐 3D Structural Visualisation of Gatekeeper 790 Interaction")

    sel_complex = st.selectbox(
        "Select Complex to Inspect in 3D",
        [
            "EGFR T790M + Gefitinib (Resistance steric clash)",
            "EGFR T790M + Erlotinib (Resistance steric clash)",
            "EGFR T790M + Osimertinib (3rd-gen bypass)",
            "EGFR Wild-Type + Gefitinib (Sensitive wild-type)"
        ]
    )

    if "T790M" in sel_complex:
        protein_path = Path("data/2JIV_minimized.pdb")
        rec_label = "EGFR T790M"
        gk_num = 790
        gk_name = "MET"
    else:
        protein_path = Path("data/prepared/EGFR_WT_clean.pdb")
        rec_label = "EGFR Wild-Type"
        gk_num = 790
        gk_name = "THR"

    if "Gefitinib" in sel_complex:
        docked_candidates = list(Path("data/results").glob("docked_*gefitinib*.pdbqt"))
        docked_path = docked_candidates[-1] if docked_candidates else Path("data/docked_poses_final.pdbqt")
        lig_label = "Gefitinib"
    elif "Erlotinib" in sel_complex:
        docked_candidates = list(Path("data/results").glob("docked_*erlotinib*.pdbqt"))
        docked_path = docked_candidates[-1] if docked_candidates else Path("data/prepared/erlotinib.pdbqt")
        lig_label = "Erlotinib"
    else:
        docked_candidates = list(Path("data/results").glob("docked_*osimertinib*.pdbqt"))
        docked_path = docked_candidates[-1] if docked_candidates else Path("data/prepared/osimertinib.pdbqt")
        lig_label = "Osimertinib"

    if protein_path.exists() and docked_path.exists():
        prot_txt = protein_path.read_text(errors="replace")
        docked_txt = docked_path.read_text(errors="replace")

        view = py3Dmol.view(width=920, height=560)
        # Add receptor cartoon (soft grey)
        view.addModel(prot_txt, "pdb")
        view.setStyle({"model": 0}, {"cartoon": {"color": "#e2e8f0", "opacity": 0.8}})

        # Highlight Gatekeeper residue 790 (orange stick and sphere)
        view.addStyle(
            {"model": 0, "resi": str(gk_num)},
            {"stick": {"color": "#f97316", "radius": 0.3}, "sphere": {"color": "#f97316", "scale": 0.4}}
        )
        view.addLabel(
            f"Gatekeeper {gk_name} {gk_num}",
            {"fontColor": "white", "backgroundColor": "#ea580c", "fontSize": 12},
            {"model": 0, "resi": str(gk_num)}
        )

        # Highlight Cys 797 (yellow stick)
        view.addStyle(
            {"model": 0, "resi": "797"},
            {"stick": {"color": "#eab308", "radius": 0.25}}
        )
        view.addLabel(
            "CYS 797 (Warhead Target)",
            {"fontColor": "white", "backgroundColor": "#ca8a04", "fontSize": 11},
            {"model": 0, "resi": "797"}
        )

        # Add ligand (cyan stick)
        view.addModel(docked_txt, "pdbqt")
        view.setStyle({"model": 1}, {"stick": {"color": "#00e5ff", "radius": 0.28}})

        view.zoomTo({"model": 0, "resi": str(gk_num)})
        view.setBackgroundColor("white")

        components.html(view._make_html(), height=580, scrolling=False)
        st.caption(
            f"Target: **{rec_label}** | Ligand: **{lig_label}** | Orange: Gatekeeper Residue 790 | Yellow: CYS 797 | Cyan: Docked Inhibitor"
        )
    else:
        st.info("Complex coordinates are ready to be generated by running the resistance panel above.")
