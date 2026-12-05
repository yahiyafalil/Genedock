"""
GeneDock Compound / Ligand Explorer
Interactive exploration and retrieval of chemical compounds using PubChem and RDKit.
Features dark transparent 2D RDKit depictions, Lipinski Rule of 5 druglikeness validation,
interactive 3D WebGL conformer inspection, and direct docking pipeline integration.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import streamlit as st
import streamlit.components.v1 as components
import py3Dmol
from rdkit import Chem
from rdkit.Chem import Descriptors, Lipinski, Crippen, rdMolDescriptors
from rdkit.Chem.Draw import rdMolDraw2D

from core.config import LIGANDS_DIR, DATA_DIR, PREPARED_DIR
from connectors.pubchem import fetch_compound
from database.db import save_entity


def render_clean_html(html_str: str):
    """
    Strips leading/trailing indentation from each line so Streamlit's CommonMark
    parser does not misinterpret lines with 4+ spaces as code blocks.
    """
    lines = [line.strip() for line in html_str.splitlines() if line.strip()]
    cleaned_html = " ".join(lines)
    st.markdown(cleaned_html, unsafe_allow_html=True)


def _pdb_or_pdbqt_to_mol(text_content: str, is_pdbqt: bool = False):
    """Parse PDB or PDBQT text into an RDKit Mol without AutoDock element-type errors."""
    if not is_pdbqt:
        mol = Chem.MolFromPDBBlock(text_content, sanitize=True, removeHs=True)
        if mol is None:
            mol = Chem.MolFromPDBBlock(text_content, sanitize=False, removeHs=True)
        return mol

    ad_elem_map = {"A": "C", "OA": "O", "NA": "N", "SA": "S", "HD": "H", "CL": "Cl", "BR": "Br"}
    clean_lines = []
    for ln in text_content.splitlines():
        if ln.startswith(("ATOM  ", "HETATM")):
            ad_type = ln[76:79].strip().upper() if len(ln) > 76 else ""
            elem = ad_elem_map.get(ad_type)
            if not elem:
                raw_name = ln[12:16].strip()
                alpha = "".join(c for c in raw_name if c.isalpha())
                elem = alpha[:2].capitalize() if alpha.upper().startswith(("CL", "BR")) else (alpha[:1].upper() or "C")
            padded = ln[:66].ljust(76) + elem.rjust(2)
            clean_lines.append(padded)
        elif ln.startswith(("CONECT", "END")):
            clean_lines.append(ln)
    pdb_block = "\n".join(clean_lines) + "\n"
    mol = Chem.MolFromPDBBlock(pdb_block, sanitize=True, removeHs=True)
    if mol is None:
        mol = Chem.MolFromPDBBlock(pdb_block, sanitize=False, removeHs=True)
    return mol


def render_2d_mol_svg(mol, width: int = 480, height: int = 340) -> str:
    """
    Renders an RDKit Mol object as a dark-theme SVG with glowing cyan/silver bonds,
    high-contrast heteroatom labels, and transparent background.
    """
    drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
    opts = drawer.drawOptions()
    opts.clearBackground = False
    opts.padding = 0.15

    try:
        drawer.DrawMolecule(mol)
        drawer.FinishDrawing()
        svg = drawer.GetDrawingText()

        # Adapt black strokes & fills to dark theme neon aesthetics
        svg = svg.replace("stroke:#000000", "stroke:#00f0ff")
        svg = svg.replace("stroke: #000000", "stroke: #00f0ff")
        svg = svg.replace("fill:#000000", "fill:#ffffff")
        svg = svg.replace("fill: #000000", "fill: #ffffff")
        svg = svg.replace("<svg", f'<svg style="width: 100%; height: 100%; max-height: {height}px; background: transparent;"')
        return svg
    except Exception as e:
        return f"<div style='color:#f43f5e; font-family:monospace; padding:10px;'>2D Render Error: {e}</div>"


def render_3d_conformer_view(structure_content: str, format_type: str = "sdf", width: int = 480, height: int = 340):
    """
    Renders an interactive 3D WebGL viewer using py3Dmol on dark obsidian canvas.
    """
    view = py3Dmol.view(width=width, height=height)
    view.addModel(structure_content, format_type)
    view.setStyle({
        "stick": {"colorscheme": "cyanCarbon", "radius": 0.18},
        "sphere": {"scale": 0.22}
    })
    view.setBackgroundColor("#030712")
    view.zoomTo()
    components.html(view._make_html(), height=height + 20)


def evaluate_druglikeness(mol: Optional[Chem.Mol] = None, pubchem_props: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Evaluates Lipinski Rule of 5 and Veber oral bioavailability criteria.
    Supports either RDKit Mol object or PubChem properties dictionary.
    """
    if mol is not None:
        mw = float(Descriptors.MolWt(mol))
        logp = float(Crippen.MolLogP(mol))
        hbd = int(Lipinski.NumHDonors(mol))
        hba = int(Lipinski.NumHAcceptors(mol))
        rotb = int(Lipinski.NumRotatableBonds(mol))
        tpsa = float(rdMolDescriptors.CalcTPSA(mol))
        formula = str(rdMolDescriptors.CalcMolFormula(mol))
        heavy_atoms = int(mol.GetNumHeavyAtoms())
        aromatic_rings = int(rdMolDescriptors.CalcNumAromaticRings(mol))
        formal_charge = int(Chem.GetFormalCharge(mol))
    elif pubchem_props is not None:
        mw = float(pubchem_props.get("molecular_weight", 0.0))
        logp = float(pubchem_props.get("xlogp", 0.0)) if pubchem_props.get("xlogp") is not None else 0.0
        hbd = int(pubchem_props.get("hbd", 0))
        hba = int(pubchem_props.get("hba", 0))
        rotb = int(pubchem_props.get("rotatable_bonds", 0))
        tpsa = float(pubchem_props.get("tpsa", 0.0)) if pubchem_props.get("tpsa") is not None else 0.0
        formula = str(pubchem_props.get("formula", ""))
        heavy_atoms = int(pubchem_props.get("heavy_atoms", 0)) if pubchem_props.get("heavy_atoms") else 0
        aromatic_rings = 0
        formal_charge = 0
    else:
        return {}

    mw_pass = mw <= 500.0
    logp_pass = logp <= 5.0
    hbd_pass = hbd <= 5
    hba_pass = hba <= 10
    violations = sum([not mw_pass, not logp_pass, not hbd_pass, not hba_pass])

    rotb_pass = rotb <= 10
    tpsa_pass = tpsa <= 140.0
    veber_pass = rotb_pass and tpsa_pass

    return {
        "mw": mw, "mw_pass": mw_pass,
        "logp": logp, "logp_pass": logp_pass,
        "hbd": hbd, "hbd_pass": hbd_pass,
        "hba": hba, "hba_pass": hba_pass,
        "rotb": rotb, "rotb_pass": rotb_pass,
        "tpsa": tpsa, "tpsa_pass": tpsa_pass,
        "violations": violations,
        "is_druglike": violations <= 1,
        "veber_pass": veber_pass,
        "formula": formula,
        "heavy_atoms": heavy_atoms,
        "aromatic_rings": aromatic_rings,
        "formal_charge": formal_charge
    }


def render_druglikeness_card(admet: Dict[str, Any]):
    """
    Renders a glassmorphic Lipinski Rule of 5 and Veber bioavailability HUD card.
    """
    violations = admet["violations"]
    if violations == 0:
        badge_html = """
        <span style="background: rgba(16,185,129,0.15); border: 1px solid rgba(16,185,129,0.4); border-radius: 20px;
                     padding: 4px 12px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #34d399; font-weight: 700;">
          ✓ 0 VIOLATIONS (FULL COMPLIANCE)
        </span>
        """
    elif violations == 1:
        badge_html = """
        <span style="background: rgba(245,158,11,0.15); border: 1px solid rgba(245,158,11,0.4); border-radius: 20px;
                     padding: 4px 12px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #fbbf24; font-weight: 700;">
          ⚠️ 1 VIOLATION (MODERATE COMPLIANCE)
        </span>
        """
    else:
        badge_html = f"""
        <span style="background: rgba(244,63,94,0.15); border: 1px solid rgba(244,63,94,0.4); border-radius: 20px;
                     padding: 4px 12px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #fb7185; font-weight: 700;">
          ❌ {violations} VIOLATIONS (POOR ORAL BIOAVAILABILITY)
        </span>
        """

    def status_pill(passed: bool, label: str):
        color = "#10b981" if passed else "#f43f5e"
        icon = "✓" if passed else "✗"
        return f"<div style='font-family: \"JetBrains Mono\", monospace; font-size: 10px; color: {color}; font-weight: 700; margin-top: 4px;'>{icon} {label}</div>"

    card_html = f"""
    <div style="background: rgba(8,16,32,0.85); border: 1px solid rgba(0,240,255,0.25); border-radius: 12px; padding: 18px; margin-bottom: 16px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; border-bottom: 1px solid rgba(148,163,184,0.15); padding-bottom: 10px;">
        <span style="font-family: 'Orbitron', sans-serif; font-size: 13px; font-weight: 800; color: #00f0ff; letter-spacing: 0.5px;">
          🛡️ LIPINSKI RULE OF 5 & DRUGLIKENESS EVALUATION
        </span>
        {badge_html}
      </div>

      <!-- 4 Lipinski Criteria Grid -->
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px; margin-bottom: 12px;">
        
        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(0,240,255,0.2); border-radius: 8px; padding: 10px;">
          <div style="font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #94a3b8;">Molecular Weight</div>
          <div style="font-family: 'Orbitron', sans-serif; font-size: 15px; font-weight: 800; color: #ffffff; margin-top: 2px;">
            {admet['mw']:.2f} <span style="font-size: 10px; color: #94a3b8; font-weight: 400;">Da</span>
          </div>
          {status_pill(admet['mw_pass'], "≤ 500 Da")}
        </div>

        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(0,240,255,0.2); border-radius: 8px; padding: 10px;">
          <div style="font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #94a3b8;">Lipophilicity (LogP)</div>
          <div style="font-family: 'Orbitron', sans-serif; font-size: 15px; font-weight: 800; color: #ffffff; margin-top: 2px;">
            {admet['logp']:.2f}
          </div>
          {status_pill(admet['logp_pass'], "≤ 5.0")}
        </div>

        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(0,240,255,0.2); border-radius: 8px; padding: 10px;">
          <div style="font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #94a3b8;">H-Bond Donors</div>
          <div style="font-family: 'Orbitron', sans-serif; font-size: 15px; font-weight: 800; color: #ffffff; margin-top: 2px;">
            {admet['hbd']} <span style="font-size: 10px; color: #94a3b8; font-weight: 400;">groups</span>
          </div>
          {status_pill(admet['hbd_pass'], "≤ 5")}
        </div>

        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(0,240,255,0.2); border-radius: 8px; padding: 10px;">
          <div style="font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #94a3b8;">H-Bond Acceptors</div>
          <div style="font-family: 'Orbitron', sans-serif; font-size: 15px; font-weight: 800; color: #ffffff; margin-top: 2px;">
            {admet['hba']} <span style="font-size: 10px; color: #94a3b8; font-weight: 400;">groups</span>
          </div>
          {status_pill(admet['hba_pass'], "≤ 10")}
        </div>

      </div>

      <!-- Veber Oral Bioavailability Criteria -->
      <div style="background: rgba(10,20,38,0.6); border: 1px dashed rgba(0,240,255,0.25); border-radius: 8px; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; font-family: 'JetBrains Mono', monospace; font-size: 11px;">
        <span style="color: #94a3b8;">Veber Bioavailability Criteria:</span>
        <div style="display: flex; gap: 14px;">
          <span style="color: {'#10b981' if admet['rotb_pass'] else '#f43f5e'};">
            Rotatable Bonds: <strong>{admet['rotb']}</strong> (≤ 10) {'✓' if admet['rotb_pass'] else '✗'}
          </span>
          <span style="color: {'#10b981' if admet['tpsa_pass'] else '#f43f5e'};">
            TPSA: <strong>{admet['tpsa']:.1f} Å²</strong> (≤ 140 Å²) {'✓' if admet['tpsa_pass'] else '✗'}
          </span>
        </div>
      </div>
    </div>
    """
    render_clean_html(card_html)


def show_ligand_explorer():
    # -------------------------------------------------------------------------
    # 1. Quantum HUD Sector Header
    # -------------------------------------------------------------------------
    header_html = """
    <div style="background: linear-gradient(135deg, rgba(8,16,32,0.95), rgba(4,8,18,0.98));
                border: 1px solid rgba(0,240,255,0.3); border-radius: 14px; padding: 18px 24px;
                margin-bottom: 24px; box-shadow: 0 4px 20px rgba(0,0,0,0.5);">
      <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
        <div>
          <span style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00f0ff; letter-spacing: 1.5px; font-weight: 700;">
            SECTOR: COMPOUND & LIGAND EXPLORATION // PUBCHEM API & RDKIT CHEMINFORMATICS
          </span>
          <h1 style="font-family: 'Orbitron', 'Inter', sans-serif; font-size: 24px; font-weight: 900; color: #ffffff; margin: 4px 0 0 0; letter-spacing: 1px;">
            🧪 COMPOUND EXPLORER
          </h1>
          <p style="font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #94a3b8; margin: 4px 0 0 0;">
            PubChem REST Ingestion • Lipinski Rule of 5 Validation • 2D/3D Conformer Inspection • Docking Pipeline Staging
          </p>
        </div>
        <div style="display: flex; gap: 10px; align-items: center;">
          <div style="background: rgba(0,240,255,0.08); border: 1px solid rgba(0,240,255,0.3); border-radius: 8px; padding: 6px 12px; text-align: center;">
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 9px; color: #94a3b8;">CHEMINFORMATICS</div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #00f0ff; font-weight: 700;">RDKit 2024.03</div>
          </div>
          <div style="background: rgba(16,185,129,0.08); border: 1px solid rgba(16,185,129,0.3); border-radius: 8px; padding: 6px 12px; text-align: center;">
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 9px; color: #94a3b8;">DATABASE INTEGRITY</div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 12px; color: #10b981; font-weight: 700;">PubChem Online</div>
          </div>
        </div>
      </div>
    </div>
    """
    render_clean_html(header_html)

    tab_search, tab_upload, tab_local = st.tabs([
        "🔍 Search PubChem Compound",
        "📁 Add Ligand File (.pdb / .sdf / .pdbqt)",
        "📂 Project Ligand Library",
    ])

    # =========================================================================
    # TAB 1: SEARCH PUBCHEM
    # =========================================================================
    with tab_search:
        col_input, col_btn = st.columns([4, 1])
        with col_input:
            search_query = st.text_input(
                "Search Chemical Compound by Common Name or PubChem CID",
                value="Imatinib",
                help="Example: Imatinib, Gefitinib, Osimertinib, Celecoxib, Sitagliptin, Triclosan, WR99210 or PubChem CID (e.g. 5291)"
            )
        with col_btn:
            st.write("")
            st.write("")
            search_submitted = st.button("🔍 Search PubChem", type="primary", use_container_width=True)

        # Quick preset pills
        st.markdown(
            """
            <div style="display: flex; gap: 8px; align-items: center; margin-top: -6px; margin-bottom: 16px; flex-wrap: wrap;">
              <span style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #94a3b8;">Quick Suggestions:</span>
              <span style="background: rgba(0,240,255,0.08); border: 1px solid rgba(0,240,255,0.25); border-radius: 4px; padding: 2px 8px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00f0ff;">Imatinib</span>
              <span style="background: rgba(0,240,255,0.08); border: 1px solid rgba(0,240,255,0.25); border-radius: 4px; padding: 2px 8px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00f0ff;">Gefitinib</span>
              <span style="background: rgba(0,240,255,0.08); border: 1px solid rgba(0,240,255,0.25); border-radius: 4px; padding: 2px 8px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00f0ff;">Sitagliptin</span>
              <span style="background: rgba(0,240,255,0.08); border: 1px solid rgba(0,240,255,0.25); border-radius: 4px; padding: 2px 8px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00f0ff;">Triclosan</span>
              <span style="background: rgba(0,240,255,0.08); border: 1px solid rgba(0,240,255,0.25); border-radius: 4px; padding: 2px 8px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00f0ff;">Osimertinib</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        if search_submitted or ("current_compound_data" in st.session_state and st.session_state.get("last_searched") == search_query):
            if search_submitted:
                with st.spinner(f"Querying PubChem PUG REST API for '{search_query}'..."):
                    try:
                        data = fetch_compound(search_query, save_local=True)
                        st.session_state["current_compound_data"] = data
                        st.session_state["last_searched"] = search_query
                    except Exception as err:
                        st.error(f"PubChem Retrieval Failed: {err}")
                        st.session_state["current_compound_data"] = None

            data = st.session_state.get("current_compound_data")
            if data:
                # Parse structure with RDKit
                mol = Chem.MolFromSmiles(data["smiles"]) if data.get("smiles") else None
                if mol is None and data.get("sdf_content"):
                    mol = Chem.MolFromMolBlock(data["sdf_content"])

                admet = evaluate_druglikeness(mol=mol, pubchem_props=data)

                # Provenance & Action Ribbon
                action_c1, action_c2 = st.columns([3, 2])
                with action_c1:
                    prov_html = f"""
                    <div style="background: rgba(10,20,38,0.7); border-left: 3px solid #00f0ff; border-radius: 0 8px 8px 0; padding: 10px 14px; font-family: 'JetBrains Mono', monospace; font-size: 11px;">
                      <div>
                        Retrieved: <strong style="color: #ffffff;">{data['name'].capitalize()}</strong>
                        (PubChem CID: <a href="{data['source_url']}" target="_blank" style="color:#00f0ff; text-decoration: underline;">{data['cid']}</a>)
                      </div>
                      <div style="color: #94a3b8; font-size: 10px; margin-top: 3px;">
                        Formula: <span style="color:#ffffff;">{data['formula']}</span> |
                        SDF: <span style="color:#38bdf8;">{data['local_path']}</span>
                      </div>
                    </div>
                    """
                    render_clean_html(prov_html)

                with action_c2:
                    btn_load, btn_save = st.columns([1, 1])
                    with btn_load:
                        st.write("")
                        if st.button("⚡ Stage for Docking", key="tab1_stage_btn", use_container_width=True, type="primary"):
                            try:
                                from docking.ligand_prep import prepare_ligand_from_sdf, prepare_ligand_from_smiles
                                sdf_p = Path(data["local_path"])
                                if sdf_p.exists():
                                    out_pdbqt, _ = prepare_ligand_from_sdf(str(sdf_p))
                                elif data.get("smiles"):
                                    out_pdbqt, _ = prepare_ligand_from_smiles(data["smiles"], name=data["name"])
                                else:
                                    out_pdbqt = sdf_p
                                st.session_state["custom_ligand_path"] = str(out_pdbqt)
                                st.session_state["custom_ligand_name"] = data["name"].capitalize()
                                st.session_state["use_custom_ligand_mode"] = True
                                st.toast(f"'{data['name'].capitalize()}' prepared & staged for Live Docking Studio!", icon="⚡")
                                st.success("✓ Prepared PDBQT & staged! Open **Live Docking Studio** in the sidebar.")
                            except Exception as stage_err:
                                st.error(f"Staging error: {stage_err}")

                    with btn_save:
                        st.write("")
                        if st.button("💾 Save to Library", key="tab1_save_btn", use_container_width=True):
                            save_entity(
                                entity_type="compound",
                                identifier=str(data["cid"]),
                                name=data["name"].capitalize(),
                                source_url=data["source_url"],
                                local_path=data["local_path"],
                                metadata={
                                    "formula": data["formula"],
                                    "molecular_weight": data["molecular_weight"],
                                    "smiles": data["smiles"],
                                    "inchikey": data["inchikey"],
                                    "xlogp": data["xlogp"]
                                }
                            )
                            st.toast(f"Saved {data['name'].capitalize()} to GeneDock Library!", icon="💾")

                st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

                left_col, right_col = st.columns([1, 1])

                # ---------------- Left: Visualizer & Identifiers ----------------
                with left_col:
                    viewer_mode = st.radio(
                        "Structure View Mode:",
                        ["2D Topology (Dark SVG)", "3D Conformer (py3Dmol WebGL)"],
                        horizontal=True,
                        key="tab1_viewer_mode"
                    )

                    st.markdown("<div style='background: rgba(3,7,18,0.9); border: 1px solid rgba(0,240,255,0.25); border-radius: 12px; padding: 12px; margin-bottom: 14px;'>", unsafe_allow_html=True)
                    if viewer_mode == "2D Topology (Dark SVG)":
                        if mol:
                            svg_html = render_2d_mol_svg(mol, width=480, height=340)
                            components.html(svg_html, height=360)
                        else:
                            st.warning("2D structure topology unavailable.")
                    else:
                        if data.get("sdf_content"):
                            render_3d_conformer_view(data["sdf_content"], format_type="sdf", width=480, height=340)
                        else:
                            st.info("3D conformer coordinates not present; displaying 2D topology.")
                            if mol:
                                svg_html = render_2d_mol_svg(mol, width=480, height=340)
                                components.html(svg_html, height=360)
                    st.markdown("</div>", unsafe_allow_html=True)

                    # Identifiers box
                    st.markdown(
                        f"""
                        <div style="background: rgba(8,16,32,0.85); border: 1px solid rgba(0,240,255,0.2); border-radius: 10px; padding: 14px; font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #cbd5e1;">
                          <div style="color: #00f0ff; font-weight: 700; margin-bottom: 6px;">IDENTIFIERS & REGISTRY:</div>
                          <div style="margin-bottom: 6px;"><span style="color:#94a3b8;">Molecular Formula:</span> <strong style="color:#ffffff;">{data['formula']}</strong></div>
                          <div style="margin-bottom: 6px;"><span style="color:#94a3b8;">InChIKey:</span> <code style="color:#38bdf8; background:rgba(0,0,0,0.4); padding:2px 4px; border-radius:3px;">{data['inchikey']}</code></div>
                          <div style="margin-bottom: 4px;"><span style="color:#94a3b8;">Canonical SMILES:</span></div>
                          <div style="background: rgba(2,6,15,0.8); border: 1px solid rgba(148,163,184,0.2); border-radius: 6px; padding: 6px 10px; word-break: break-all; color: #e2e8f0; font-size: 10px;">
                            {data['smiles']}
                          </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                # ---------------- Right: Lipinski & Properties ----------------
                with right_col:
                    render_druglikeness_card(admet)

                    # Extended Attributes Card
                    ext_html = f"""
                    <div style="background: rgba(8,16,32,0.85); border: 1px solid rgba(0,240,255,0.22); border-radius: 12px; padding: 16px; font-family: 'JetBrains Mono', monospace; font-size: 11px;">
                      <div style="font-family: 'Orbitron', sans-serif; font-size: 12px; font-weight: 800; color: #00f0ff; margin-bottom: 12px;">
                        📊 EXTENDED CHEMINFORMATIC ATTRIBUTES
                      </div>
                      <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 12px;">
                        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(148,163,184,0.15); border-radius: 6px; padding: 8px;">
                          <div style="color: #94a3b8; font-size: 9px;">Heavy Atoms</div>
                          <div style="color: #ffffff; font-size: 14px; font-weight: 700;">{admet['heavy_atoms']}</div>
                        </div>
                        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(148,163,184,0.15); border-radius: 6px; padding: 8px;">
                          <div style="color: #94a3b8; font-size: 9px;">Formal Charge</div>
                          <div style="color: #ffffff; font-size: 14px; font-weight: 700;">{admet['formal_charge']}</div>
                        </div>
                        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(148,163,184,0.15); border-radius: 6px; padding: 8px;">
                          <div style="color: #94a3b8; font-size: 9px;">Aromatic Rings</div>
                          <div style="color: #ffffff; font-size: 14px; font-weight: 700;">{admet['aromatic_rings']}</div>
                        </div>
                      </div>
                      <div style="border-top: 1px solid rgba(148,163,184,0.15); padding-top: 10px; color: #94a3b8; font-size: 10px;">
                        <div>IUPAC: <span style="color:#cbd5e1;">{data.get('iupac_name', 'N/A')}</span></div>
                      </div>
                    </div>
                    """
                    render_clean_html(ext_html)

    # =========================================================================
    # TAB 2: ADD LIGAND FILE (.PDB / .SDF / .PDBQT)
    # =========================================================================
    with tab_upload:
        st.markdown(
            """
            <div style="font-family: 'Orbitron', sans-serif; font-size: 15px; font-weight: 800; color: #ffffff; margin-bottom: 4px;">
              📁 ADD CUSTOM LIGAND STRUCTURE FROM COMPUTER
            </div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #94a3b8; margin-bottom: 16px;">
              Upload any small-molecule ligand (.pdb, .sdf, or .pdbqt) to inspect Lipinski Rule of 5 properties, view 2D/3D conformers, and prepare for AutoDock Vina
            </div>
            """,
            unsafe_allow_html=True
        )

        uploaded_lig = st.file_uploader(
            "📁 Add Ligand File (.pdb, .sdf, or .pdbqt)",
            type=["pdb", "sdf", "pdbqt"],
            key="ligand_explorer_file_uploader"
        )
        if uploaded_lig is not None:
            l_bytes = uploaded_lig.read()
            l_stem = Path(uploaded_lig.name).stem
            l_ext = uploaded_lig.name.lower()
            l_sig = f"{uploaded_lig.name}_{len(l_bytes)}"
            LIGANDS_DIR.mkdir(parents=True, exist_ok=True)
            text_content = l_bytes.decode("utf-8", errors="replace")

            try:
                if st.session_state.get("le_prep_sig") != l_sig:
                    if l_ext.endswith(".pdb"):
                        from docking.ligand_prep import prepare_ligand_from_pdb
                        saved_l = LIGANDS_DIR / uploaded_lig.name
                        saved_l.write_bytes(l_bytes)
                        out_pdbqt, meta = prepare_ligand_from_pdb(str(saved_l), name=l_stem)
                    elif l_ext.endswith(".sdf"):
                        from docking.ligand_prep import prepare_ligand_from_sdf
                        saved_l = LIGANDS_DIR / uploaded_lig.name
                        saved_l.write_bytes(l_bytes)
                        out_pdbqt, meta = prepare_ligand_from_sdf(str(saved_l))
                    else:
                        from docking.ligand_prep import validate_and_save_custom_pdbqt
                        out_pdbqt, meta = validate_and_save_custom_pdbqt(text_content, name=l_stem)
                    st.session_state["le_prep_sig"] = l_sig
                    st.session_state["le_out_pdbqt"] = str(out_pdbqt)
                    st.session_state["le_meta"] = meta

                out_pdbqt_str = st.session_state["le_out_pdbqt"]
                meta = st.session_state.get("le_meta", {})

                mol_up = None
                if l_ext.endswith(".sdf"):
                    mol_up = Chem.MolFromMolBlock(text_content, removeHs=True)
                else:
                    mol_up = _pdb_or_pdbqt_to_mol(text_content, is_pdbqt=l_ext.endswith(".pdbqt"))

                admet_up = evaluate_druglikeness(mol=mol_up) if mol_up else None

                up_c1, up_c2 = st.columns([3, 2])
                with up_c1:
                    st.success(f"✓ Prepared `{uploaded_lig.name}` ➔ `{Path(out_pdbqt_str).name}`")
                with up_c2:
                    if st.button("⚡ Stage Ligand for Live Docking Studio ➡️", key="le_stage_upload_btn", type="primary", use_container_width=True):
                        st.session_state["custom_ligand_path"] = out_pdbqt_str
                        st.session_state["custom_ligand_name"] = l_stem
                        st.session_state["custom_ligand_suggested_center"] = meta.get("suggested_center")
                        st.session_state["custom_ligand_suggested_size"] = meta.get("suggested_size")
                        st.session_state["use_custom_ligand_mode"] = True
                        st.success(f"✓ `{l_stem}` staged! Select **Live Docking Studio** in the sidebar to dock.")

                up_left, up_right = st.columns([1, 1])
                with up_left:
                    up_view_mode = st.radio(
                        "Structure Preview Mode:",
                        ["3D Conformer (py3Dmol WebGL)", "2D Topology (Dark SVG)"],
                        horizontal=True,
                        key="le_upload_view_mode"
                    )
                    if up_view_mode == "2D Topology (Dark SVG)" and mol_up:
                        components.html(render_2d_mol_svg(mol_up, width=480, height=340), height=360)
                    else:
                        fmt = "sdf" if l_ext.endswith(".sdf") else ("pdbqt" if l_ext.endswith(".pdbqt") else "pdb")
                        render_3d_conformer_view(text_content, format_type=fmt, width=480, height=340)
                with up_right:
                    if admet_up:
                        render_druglikeness_card(admet_up)
                    else:
                        st.info("3D structure prepared for docking. RDKit Lipinski breakdown unavailable for this coordinate formatting.")
            except Exception as up_err:
                st.error(f"Uploaded ligand processing error: {up_err}")

    # =========================================================================
    # TAB 3: LOCAL LIGAND LIBRARY
    # =========================================================================
    with tab_local:
        st.markdown(
            """
            <div style="font-family: 'Orbitron', sans-serif; font-size: 15px; font-weight: 800; color: #ffffff; margin-bottom: 4px;">
              📂 PROJECT LIGAND & CONFORMER REPOSITORY
            </div>
            <div style="font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #94a3b8; margin-bottom: 16px;">
              Inspect, analyze, and stage stored 3D SDF conformers and PDBQT ligands for docking experiments
            </div>
            """,
            unsafe_allow_html=True
        )

        local_files = list(LIGANDS_DIR.glob("*.sdf")) + list(LIGANDS_DIR.glob("*.pdb"))
        prepared_pdbqts = list(PREPARED_DIR.glob("*.pdbqt"))
        all_library_files = sorted(local_files + prepared_pdbqts, key=lambda p: p.name.lower())

        if not all_library_files:
            st.info("No saved structures in library yet. Use Tab 1 to retrieve compounds from PubChem or Tab 2 to upload a file.")
        else:
            sel_col, action_col = st.columns([3, 2])
            with sel_col:
                choice_map = {f"{f.name} ({f.suffix.upper()[1:]})": f for f in all_library_files}
                selected_label = st.selectbox("Select Stored Ligand Structure", list(choice_map.keys()))
                selected_path = choice_map[selected_label]

            with action_col:
                st.write("")
                st.write("")
                if st.button("⚡ Stage Selected Ligand for Docking", key="tab2_stage_btn", type="primary", use_container_width=True):
                    try:
                        suf = selected_path.suffix.lower()
                        if suf == ".pdb":
                            from docking.ligand_prep import prepare_ligand_from_pdb
                            out_p, _ = prepare_ligand_from_pdb(str(selected_path))
                        elif suf == ".sdf":
                            from docking.ligand_prep import prepare_ligand_from_sdf
                            out_p, _ = prepare_ligand_from_sdf(str(selected_path))
                        else:
                            out_p = selected_path
                        st.session_state["custom_ligand_path"] = str(out_p)
                        st.session_state["custom_ligand_name"] = selected_path.stem.capitalize()
                        st.session_state["use_custom_ligand_mode"] = True
                        st.toast(f"Prepared & staged '{selected_path.name}' for Live Docking Studio!", icon="⚡")
                        st.success(f"✓ Staged `{Path(out_p).name}`! Open **Live Docking Studio** in the sidebar.")
                    except Exception as st_err:
                        st.error(f"Could not stage ligand: {st_err}")

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

            # Load molecule content
            content = selected_path.read_text(encoding="utf-8", errors="replace")
            mol = None
            if selected_path.suffix.lower() == ".sdf":
                supplier = Chem.SDMolSupplier(str(selected_path), removeHs=True)
                mol = next((m for m in supplier if m is not None), None)
            elif selected_path.suffix.lower() in (".pdbqt", ".pdb"):
                mol = _pdb_or_pdbqt_to_mol(content, is_pdbqt=(selected_path.suffix.lower() == ".pdbqt"))

            admet = evaluate_druglikeness(mol=mol) if mol else None

            tab2_left, tab2_right = st.columns([1, 1])

            with tab2_left:
                tab2_mode = st.radio(
                    "Conformer Display Mode:",
                    ["2D Topology (Dark SVG)", "3D Conformer (py3Dmol WebGL)"],
                    horizontal=True,
                    key="tab2_viewer_mode"
                )

                st.markdown("<div style='background: rgba(3,7,18,0.9); border: 1px solid rgba(0,240,255,0.25); border-radius: 12px; padding: 12px; margin-bottom: 14px;'>", unsafe_allow_html=True)
                if tab2_mode == "2D Topology (Dark SVG)":
                    if mol:
                        svg_html = render_2d_mol_svg(mol, width=480, height=340)
                        components.html(svg_html, height=360)
                    else:
                        st.warning("2D topology could not be generated from this coordinate file.")
                else:
                    suf_v = selected_path.suffix.lower()
                    fmt = "sdf" if suf_v == ".sdf" else ("pdb" if suf_v == ".pdb" else "pdbqt")
                    render_3d_conformer_view(content, format_type=fmt, width=480, height=340)
                st.markdown("</div>", unsafe_allow_html=True)

                st.markdown(
                    f"""
                    <div style="background: rgba(8,16,32,0.85); border: 1px solid rgba(0,240,255,0.2); border-radius: 10px; padding: 12px; font-family: 'JetBrains Mono', monospace; font-size: 11px;">
                      <div><span style="color:#94a3b8;">File Location:</span> <code style="color:#38bdf8;">{selected_path}</code></div>
                      <div style="margin-top: 4px;"><span style="color:#94a3b8;">File Size:</span> <strong style="color:#ffffff;">{selected_path.stat().st_size:,} bytes</strong></div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with tab2_right:
                if admet:
                    render_druglikeness_card(admet)

                    ext_tab2_html = f"""
                    <div style="background: rgba(8,16,32,0.85); border: 1px solid rgba(0,240,255,0.22); border-radius: 12px; padding: 16px; font-family: 'JetBrains Mono', monospace; font-size: 11px;">
                      <div style="font-family: 'Orbitron', sans-serif; font-size: 12px; font-weight: 800; color: #00f0ff; margin-bottom: 12px;">
                        📊 RDKit COMPUTED PHYSICOCHEMICAL PROFILE
                      </div>
                      <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 12px;">
                        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(148,163,184,0.15); border-radius: 6px; padding: 8px;">
                          <div style="color: #94a3b8; font-size: 9px;">Formula</div>
                          <div style="color: #ffffff; font-size: 13px; font-weight: 700;">{admet['formula']}</div>
                        </div>
                        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(148,163,184,0.15); border-radius: 6px; padding: 8px;">
                          <div style="color: #94a3b8; font-size: 9px;">Heavy Atoms</div>
                          <div style="color: #ffffff; font-size: 13px; font-weight: 700;">{admet['heavy_atoms']}</div>
                        </div>
                        <div style="background: rgba(2,6,15,0.7); border: 1px solid rgba(148,163,184,0.15); border-radius: 6px; padding: 8px;">
                          <div style="color: #94a3b8; font-size: 9px;">Aromatic Rings</div>
                          <div style="color: #ffffff; font-size: 13px; font-weight: 700;">{admet['aromatic_rings']}</div>
                        </div>
                      </div>
                    </div>
                    """
                    render_clean_html(ext_tab2_html)
                else:
                    st.info("Additional physicochemical attributes could not be derived from this coordinate file.")
