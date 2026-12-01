"""
GeneDock Report Generator
Produces exportable, reproducible scientific investigation reports in Markdown and JSON.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

from core.config import RESULTS_DIR
from ai.mechanism_explainer import explain_docking_result
from core.models import ResidueContact
from analysis.interaction_map_2d import generate_2d_interaction_map_svg


def generate_experiment_report(
    run_id: str,
    target_name: str,
    ligand_name: str,
    pdb_id: str,
    ligand_id: str,
    disease_context: str,
    organism: str,
    docking_score: float,
    all_scores: List[float],
    contacts: List[ResidueContact],
    box_center: tuple,
    box_size: tuple,
    exhaustiveness: int,
    vina_version: str = "1.2.7",
    notes: str = ""
) -> Dict[str, Any]:
    """
    Generate structured report data and exportable Markdown text for a complete investigation.
    """
    timestamp = datetime.now().isoformat()
    why_explanation = explain_docking_result(
        target_name=target_name,
        ligand_name=ligand_name,
        best_score=docking_score,
        contacts=contacts,
        pdb_id=pdb_id
    )

    md = f"""# GeneDock Investigation Report: {ligand_name} & {target_name}

**Run Identifier**: `{run_id}`  
**Report Generated**: `{timestamp[:19].replace('T', ' ')}`  
**Software**: `AutoDock Vina {vina_version}`  
**Target Structure**: `{pdb_id}` ({organism})  
**Candidate Compound**: `{ligand_name}` (Source ID: `{ligand_id}`)  
**Disease Context**: {disease_context}

---

## Executive Scientific Summary
Every docking result tells a three-part scientific story:
1. **WHERE it binds**: Localized inside the target cavity centered at `({box_center[0]:.2f}, {box_center[1]:.2f}, {box_center[2]:.2f}) Å`.
2. **HOW it interacts**: Stabilized by `{len(contacts)}` non-covalent contacts (<= 4.0 Å), including directional hydrogen bonds and hydrophobic packing.
3. **WHY it matters**: {why_explanation['mechanism_of_action']}

---

## 1. Docking Results & Metrics

- **Best Predicted Score**: **`{docking_score:.2f} kcal/mol`**
- **Poses Generated**: `{len(all_scores)}`
- **Exhaustiveness**: `{exhaustiveness}`
- **Search Grid Center**: `({box_center[0]:.3f}, {box_center[1]:.3f}, {box_center[2]:.3f})`
- **Search Grid Dimensions**: `({box_size[0]:.1f} × {box_size[1]:.1f} × {box_size[2]:.1f}) Å`

### Score Table
| Pose Rank | Binding Score (kcal/mol) | Relative Affinity |
| :---: | :---: | :---: |
"""
    for idx, sc in enumerate(all_scores, 1):
        md += f"| Pose {idx} | {sc:.2f} | {'Most Favourable' if idx == 1 else f'+{sc - docking_score:.2f} kcal/mol'} |\n"

    md += f"""
> [!NOTE]
> {why_explanation['score_interpretation']}

---

## 2. Molecular Interaction Analysis (HOW it binds)

Total residues measured within 4.0 Å: `{len(contacts)}` residues.

| Target Residue | Measured Distance (Å) | Interaction Classification | Contacting Atoms |
| :--- | :---: | :--- | :---: |
"""
    for c in contacts[:15]:
        md += f"| **{c.residue} {c.number}** (Chain {c.chain}) | **{c.minimum_distance:.2f}** | {c.interaction_type} | `{c.closest_protein_atom} - {c.closest_ligand_atom}` |\n"

    md += f"""
---

## 3. Biological & Pharmacological Mechanism (WHY it binds)

### Target Physiology
{why_explanation['normal_function']}

### Pathology & Disease Context
{why_explanation['disease_context']}

### Drug Mechanism of Action
{why_explanation['mechanism_of_action']}

### Key Functional Residue Roles
"""
    if why_explanation["matched_key_residues"]:
        for kr in why_explanation["matched_key_residues"]:
            md += f"- **{kr['residue']}** (measured at `{kr['measured_distance']}`, {kr['interaction_type']}): {kr['biological_significance']}\n"
    else:
        md += "- Target residues establish shape and electrostatic complementarity with the candidate ligand.\n"

    if why_explanation["references"]:
        md += "\n### Authoritative Literature References\n"
        for ref in why_explanation["references"]:
            md += f"- {ref['citation']} [Link]({ref['url']})\n"

    md += """
---

## 4. Scientific Honesty & Limitations
1. **Computational Scope**: Molecular docking is a structure-based prioritization and hypothesis-generation tool. It does not measure clinical efficacy, pharmacokinetics, or safety.
2. **Empirical Scoring**: AutoDock Vina scores reflect relative conformational stability within the computational model, not experimental binding free energies ($K_d$/$IC_{50}$).
3. **Rigid Receptor Assumption**: Standard rigid receptor docking holds the protein backbone stationary, omitting induced-fit conformational changes and explicit water networks.
"""

    report_path = RESULTS_DIR / f"report_{run_id}.md"
    report_path.write_text(md, encoding="utf-8")

    return {
        "run_id": run_id,
        "markdown_content": md,
        "file_path": str(report_path),
        "why_data": why_explanation
    }


def generate_experiment_html_report(
    run_id: str,
    target_name: str,
    ligand_name: str,
    pdb_id: str,
    ligand_id: str,
    disease_context: str,
    organism: str,
    docking_score: float,
    all_scores: List[float],
    contacts: List[ResidueContact],
    box_center: tuple,
    box_size: tuple,
    exhaustiveness: int,
    vina_version: str = "1.2.7",
    notes: str = ""
) -> Dict[str, Any]:
    """
    Generate a standalone, publication-ready HTML research report containing actual computational
    scores, embedded SVG interaction diagram, measured interaction table, and biological mechanism.
    """
    timestamp = datetime.now().isoformat()
    why_explanation = explain_docking_result(
        target_name=target_name,
        ligand_name=ligand_name,
        best_score=docking_score,
        contacts=contacts,
        pdb_id=pdb_id
    )

    # Generate embedded 2D SVG map
    svg_map = generate_2d_interaction_map_svg(
        contacts=contacts,
        ligand_name=ligand_name,
        target_name=target_name,
        width=800,
        height=480
    )

    # Score table rows
    score_rows = ""
    for idx, sc in enumerate(all_scores, 1):
        rel = "Most Favourable" if idx == 1 else f"+{sc - docking_score:.2f} kcal/mol"
        score_rows += f"<tr><td>Pose {idx}</td><td><strong>{sc:.2f} kcal/mol</strong></td><td>{rel}</td></tr>"

    # Contact table rows
    contact_rows = ""
    for c in contacts[:16]:
        color = c.color_hex or "#00BCD4"
        contact_rows += f"""<tr>
            <td><strong>{c.residue} {c.number}</strong> (Chain {c.chain})</td>
            <td><strong>{c.minimum_distance:.2f} Å</strong></td>
            <td><span style="display:inline-block; width:10px; height:10px; background:{color}; border-radius:50%; margin-right:5px;"></span>{c.interaction_type}</td>
            <td><code>{c.closest_protein_atom} - {c.closest_ligand_atom}</code></td>
        </tr>"""

    # Key functional residues
    key_res_html = ""
    if why_explanation.get("matched_key_residues"):
        for kr in why_explanation["matched_key_residues"]:
            key_res_html += f"""<div class="res-card">
                <strong>{kr['residue']}</strong> (Measured: <code>{kr['measured_distance']}</code>, <em>{kr['interaction_type']}</em>)<br/>
                <span class="res-desc">{kr['biological_significance']}</span>
            </div>"""
    else:
        key_res_html = "<p>Target residues establish spatial and electrostatic complementarity inside the binding cavity.</p>"

    # References list
    ref_html = ""
    for ref in why_explanation.get("references", []):
        ref_html += f'<li>{ref["citation"]} <a href="{ref["url"]}" target="_blank">[View Record]</a></li>'

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>GeneDock Report — {ligand_name} in {target_name}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; line-height: 1.6; color: #1e293b; background: #f8fafc; padding: 24px; margin: 0; }}
  .container {{ max-width: 900px; margin: 0 auto; background: #ffffff; padding: 40px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); }}
  .header {{ border-bottom: 3px solid #0284c7; padding-bottom: 20px; margin-bottom: 30px; }}
  .header h1 {{ margin: 0 0 8px 0; color: #0f172a; font-size: 26px; }}
  .badge {{ display: inline-block; background: #e0f2fe; color: #0369a1; padding: 4px 10px; border-radius: 6px; font-size: 13px; font-weight: 600; margin-right: 8px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0; }}
  .metric-card {{ background: #f1f5f9; padding: 16px; border-radius: 8px; border-left: 4px solid #0284c7; }}
  .metric-card h4 {{ margin: 0 0 4px 0; color: #475569; font-size: 13px; text-transform: uppercase; }}
  .metric-card p {{ margin: 0; font-size: 20px; font-weight: bold; color: #0f172a; }}
  h2 {{ color: #0f172a; border-bottom: 1px solid #e2e8f0; padding-bottom: 8px; margin-top: 36px; font-size: 20px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px; }}
  th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
  th {{ background: #f8fafc; font-weight: 600; color: #334155; }}
  .svg-box {{ text-align: center; margin: 20px 0; background: #fafbfc; padding: 16px; border-radius: 8px; border: 1px solid #e2e8f0; }}
  .res-card {{ background: #f8fafc; padding: 12px 16px; border-radius: 6px; border: 1px solid #e2e8f0; margin-bottom: 10px; font-size: 14px; }}
  .res-desc {{ color: #334155; font-size: 13px; }}
  .alert {{ background: #fffbeb; border-left: 4px solid #f59e0b; padding: 14px; border-radius: 6px; margin: 20px 0; font-size: 13px; color: #78350f; }}
  @media print {{ body {{ padding: 0; background: #fff; }} .container {{ box-shadow: none; padding: 0; }} }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <div style="font-size: 13px; font-weight: 700; color: #0284c7; letter-spacing: 1px; margin-bottom: 6px;">GENEDOCK MOLECULAR DOCKING RESEARCH REPORT</div>
    <h1>{ligand_name} &amp; {target_name}</h1>
    <div>
      <span class="badge">Run ID: {run_id}</span>
      <span class="badge">Target PDB: {pdb_id}</span>
      <span class="badge">Engine: AutoDock Vina {vina_version}</span>
      <span class="badge">Generated: {timestamp[:19].replace('T', ' ')}</span>
    </div>
  </div>

  <div class="grid-2">
    <div class="metric-card">
      <h4>Top Docking Score</h4>
      <p>{docking_score:.2f} kcal/mol</p>
    </div>
    <div class="metric-card">
      <h4>Non-Covalent Contacts</h4>
      <p>{len(contacts)} residues (≤ 4.0 Å)</p>
    </div>
  </div>

  <h2>1. Investigation Overview &amp; Disease Context</h2>
  <p><strong>Disease / Condition</strong>: {disease_context}</p>
  <p><strong>Organism</strong>: {organism} | <strong>Candidate Ligand Source</strong>: {ligand_id}</p>
  <p><strong>Search Grid Box</strong>: Center <code>({box_center[0]:.2f}, {box_center[1]:.2f}, {box_center[2]:.2f}) Å</code> | Size <code>({box_size[0]:.1f} × {box_size[1]:.1f} × {box_size[2]:.1f}) Å</code></p>
  <p>{why_explanation['score_interpretation']}</p>

  <h2>2. 2D Molecular Interaction Diagram (HOW it binds)</h2>
  <div class="svg-box">
    {svg_map}
  </div>

  <h2>3. Measured Atomic Interactions Table</h2>
  <table>
    <thead>
      <tr><th>Target Residue</th><th>Measured Distance</th><th>Interaction Classification</th><th>Contacting Atoms</th></tr>
    </thead>
    <tbody>
      {contact_rows}
    </tbody>
  </table>

  <h2>4. Docking Scores Table</h2>
  <table>
    <thead>
      <tr><th>Pose Mode</th><th>Binding Affinity Score</th><th>Relative Conformational Energy</th></tr>
    </thead>
    <tbody>
      {score_rows}
    </tbody>
  </table>

  <h2>5. Biological &amp; Pharmacological Mechanism (WHY it binds)</h2>
  <p><strong>Target Physiology</strong>: {why_explanation['normal_function']}</p>
  <p><strong>Pathology in Disease</strong>: {why_explanation['disease_context']}</p>
  <p><strong>Drug Mechanism of Action</strong>: {why_explanation['mechanism_of_action']}</p>

  <h3>Key Binding-Pocket Residue Roles</h3>
  {key_res_html}

  <h3>Scientific Literature Citations</h3>
  <ul>
    {ref_html}
  </ul>

  <div class="alert">
    <strong>Scientific Accuracy &amp; Transparency Notice:</strong> Molecular docking is a structure-based hypothesis generation method. 
    Docking scores are empirical conformational ranking approximations and do not represent experimental free energy of binding (Kd/Ki) 
    or clinical proof of therapeutic efficacy or safety.
  </div>
</div>
</body>
</html>"""

    html_file = RESULTS_DIR / f"report_{run_id}.html"
    html_file.write_text(html_content, encoding="utf-8")

    return {
        "run_id": run_id,
        "html_content": html_content,
        "file_path": str(html_file)
    }

