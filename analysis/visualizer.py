"""
GeneDock 3D and 2D Molecular Visualization Engine
Renders the 'WHERE does it bind?' and 'HOW does it bind?' pillars using py3Dmol and SVG.
Strictly distinguishes element identities from non-covalent interaction types.
"""

from typing import List, Dict, Any, Optional, Tuple
import py3Dmol
from core.models import ResidueContact


ELEMENT_LEGEND_HTML = """
<div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:10px; padding:12px 16px; background:rgba(8, 16, 32, 0.85); backdrop-filter:blur(14px); border-radius:10px; font-size:12px; border:1px solid rgba(0, 240, 255, 0.25); box-shadow:0 0 15px rgba(0,240,255,0.08); font-family:'Rajdhani', sans-serif; align-items:center; color:#e2e8f0;">
  <span style="font-weight:700; color:#00f0ff; letter-spacing:0.5px; margin-right:4px;">⚡ ATOM IDENTIFIERS (CPK):</span>
  <span style="background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.1); padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:10px; height:10px; background:#10b981; border-radius:50%; margin-right:6px;"></span>Carbon (C)</span>
  <span style="background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.1); padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:10px; height:10px; background:#ef4444; border-radius:50%; margin-right:6px;"></span>Oxygen (O)</span>
  <span style="background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.1); padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:10px; height:10px; background:#3b82f6; border-radius:50%; margin-right:6px;"></span>Nitrogen (N)</span>
  <span style="background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.1); padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:10px; height:10px; background:#eab308; border-radius:50%; margin-right:6px;"></span>Sulfur (S)</span>
  <span style="background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.1); padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:10px; height:10px; background:#06b6d4; border-radius:50%; margin-right:6px;"></span>Halogen (Cl/F)</span>
</div>
"""

INTERACTION_LEGEND_HTML = """
<div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:10px; padding:12px 16px; background:rgba(8, 16, 32, 0.85); backdrop-filter:blur(14px); border-radius:10px; font-size:12px; border:1px solid rgba(0, 240, 255, 0.25); box-shadow:0 0 15px rgba(0,240,255,0.08); font-family:'Rajdhani', sans-serif; align-items:center; color:#e2e8f0;">
  <span style="font-weight:700; color:#00f0ff; letter-spacing:0.5px; margin-right:4px;">🎯 LASER INTERACTION VECTORS:</span>
  <span style="background:rgba(16,185,129,0.15); border:1px solid rgba(16,185,129,0.4); color:#34d399; padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:16px; height:3px; background:#00E676; margin-right:6px; border-top:2px dashed #00E676;"></span>H-Bond (≤ 3.5 Å)</span>
  <span style="background:rgba(255,183,3,0.15); border:1px solid rgba(255,183,3,0.4); color:#fbbf24; padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:16px; height:3px; background:#FF9100; margin-right:6px;"></span>Hydrophobic Contact</span>
  <span style="background:rgba(217,70,239,0.15); border:1px solid rgba(217,70,239,0.4); color:#e879f9; padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:16px; height:3px; background:#D500F9; margin-right:6px;"></span>Salt Bridge</span>
  <span style="background:rgba(0,240,255,0.15); border:1px solid rgba(0,240,255,0.4); color:#38bdf8; padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:16px; height:3px; background:#00E5FF; margin-right:6px;"></span>van der Waals (≤ 4.0 Å)</span>
</div>
"""

WHERE_LEGEND_HTML = """
<div style="display:flex; flex-wrap:wrap; gap:12px; margin-top:10px; padding:12px 16px; background:rgba(8, 16, 32, 0.85); backdrop-filter:blur(14px); border-radius:10px; font-size:12px; border:1px solid rgba(0, 240, 255, 0.25); box-shadow:0 0 15px rgba(0,240,255,0.08); font-family:'Rajdhani', sans-serif; align-items:center; color:#e2e8f0;">
  <span style="font-weight:700; color:#00f0ff; letter-spacing:0.5px; margin-right:4px;">🧬 HOLOGRAPHIC LAYERS:</span>
  <span style="background:rgba(15,23,42,0.7); border:1px solid rgba(255,255,255,0.15); padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:12px; height:12px; background:#64748b; border-radius:3px; margin-right:6px;"></span>Target Protein Ribbons</span>
  <span style="background:rgba(255,183,3,0.15); border:1px solid rgba(255,183,3,0.4); color:#fbbf24; padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:12px; height:12px; background:#FFA726; border-radius:3px; margin-right:6px;"></span>Pocket Residues (≤ 4 Å)</span>
  <span style="background:rgba(0,240,255,0.2); border:1px solid #00f0ff; color:#00f0ff; padding:3px 8px; border-radius:6px; display:inline-flex; align-items:center;"><span style="display:inline-block; width:12px; height:12px; background:#00E5FF; border-radius:3px; margin-right:6px; box-shadow:0 0 8px #00f0ff;"></span>Candidate Ligand (Cyan Sticks)</span>
</div>
"""


def inject_camera_preset_toolbar(html: str, has_ligand: bool = True) -> str:
    """
    Injects 1-click 3D camera preset buttons (Zoom to Pocket, Focus Interactions, Whole Protein, Reset)
    and synchronized JavaScript callbacks into a py3Dmol-generated HTML string with Quantum HUD styling.
    """
    import re
    match = re.search(r"viewer_(\d+)", html)
    if not match:
        return html

    viewer_var = match.group(0)
    viewer_id = match.group(1)

    pocket_target = "{model: 1}" if has_ligand else "{model: 0}"
    focus_target = "{model: 1}" if has_ligand else "{model: 0}"

    toolbar_html = f"""
<div class="genedock-camera-toolbar" style="display:flex; gap:8px; margin-bottom:10px; align-items:center; flex-wrap:wrap; background:rgba(8, 16, 32, 0.85); backdrop-filter:blur(14px); padding:8px 14px; border-radius:10px; border:1px solid rgba(0, 240, 255, 0.25); box-shadow:0 0 20px rgba(0,240,255,0.1); font-family:'Rajdhani', sans-serif;">
  <span style="font-size:11.5px; font-weight:800; color:#00f0ff; letter-spacing:1px; margin-right:4px;">🎯 3D Camera Presets:</span>
  <button type="button" onclick="if(window.gd_zoomPocket_{viewer_id})window.gd_zoomPocket_{viewer_id}();" style="background:linear-gradient(135deg, #00f0ff 0%, #0088ff 100%); color:#050811; border:none; padding:5px 12px; border-radius:6px; font-size:11px; font-weight:800; cursor:pointer; box-shadow:0 0 10px rgba(0,240,255,0.4); text-transform:uppercase; letter-spacing:0.5px;">🎯 Zoom to Pocket</button>
  <button type="button" onclick="if(window.gd_focusHBonds_{viewer_id})window.gd_focusHBonds_{viewer_id}();" style="background:rgba(0, 240, 255, 0.15); color:#00f0ff; border:1px solid rgba(0, 240, 255, 0.4); padding:5px 12px; border-radius:6px; font-size:11px; font-weight:700; cursor:pointer; text-transform:uppercase;">🔍 Focus Interactions</button>
  <button type="button" onclick="if(window.gd_wholeProtein_{viewer_id})window.gd_wholeProtein_{viewer_id}();" style="background:rgba(15, 23, 42, 0.7); color:#94a3b8; border:1px solid rgba(255, 255, 255, 0.15); padding:5px 12px; border-radius:6px; font-size:11px; font-weight:600; cursor:pointer;">🔭 Whole Protein</button>
  <button type="button" onclick="if(window.gd_resetCamera_{viewer_id})window.gd_resetCamera_{viewer_id}();" style="background:rgba(15, 23, 42, 0.7); color:#94a3b8; border:1px solid rgba(255, 255, 255, 0.15); padding:5px 12px; border-radius:6px; font-size:11px; font-weight:600; cursor:pointer;">🔄 Reset View</button>
</div>
<script>
window.gd_zoomPocket_{viewer_id} = function() {{
    if (typeof {viewer_var} !== 'undefined') {{
        {viewer_var}.zoomTo({pocket_target}, 600);
    }}
}};
window.gd_focusHBonds_{viewer_id} = function() {{
    if (typeof {viewer_var} !== 'undefined') {{
        {viewer_var}.zoomTo({focus_target}, 500);
        {viewer_var}.rotate(20, 'y');
    }}
}};
window.gd_wholeProtein_{viewer_id} = function() {{
    if (typeof {viewer_var} !== 'undefined') {{
        {viewer_var}.zoomTo({{model: 0}}, 600);
    }}
}};
window.gd_resetCamera_{viewer_id} = function() {{
    if (typeof {viewer_var} !== 'undefined') {{
        {viewer_var}.zoomTo();
        {viewer_var}.render();
    }}
}};
</script>
"""
    return toolbar_html + html


def create_search_box_preview_html(
    protein_pdb_text: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    target_name: str = "Protein",
    width: int = 900,
    height: int = 480
) -> str:
    """
    Renders 3D protein cartoon and an interactive 3D translucent wireframe bounding box
    synchronized with numerical center and dimension coordinates.
    """
    view = py3Dmol.view(width=width, height=height)
    view.addModel(protein_pdb_text, "pdb")
    view.setStyle({"model": 0}, {"cartoon": {"color": "#90A4AE", "opacity": 0.85}})

    # Add 3D docking search box wireframe and translucent fill
    view.addBox({
        "center": {"x": float(center[0]), "y": float(center[1]), "z": float(center[2])},
        "dimensions": {"w": float(size[0]), "h": float(size[1]), "d": float(size[2])},
        "color": "#00BCD4",
        "opacity": 0.22,
        "wireframe": True
    })

    # Add center marker label
    view.addLabel(
        f"Box Center ({center[0]:.2f}, {center[1]:.2f}, {center[2]:.2f})",
        {
            "position": {"x": float(center[0]), "y": float(center[1]), "z": float(center[2])},
            "backgroundColor": "rgba(0, 150, 166, 0.85)",
            "fontColor": "white",
            "fontSize": 10,
            "showBackground": True
        }
    )

    view.setBackgroundColor("#081020")
    view.zoomTo()
    return inject_camera_preset_toolbar(view._make_html(), has_ligand=False)


def create_where_view_html(
    protein_pdb_text: str,
    ligand_pdbqt_text: str,
    pocket_residue_numbers: List[int],
    target_name: str = "Protein",
    ligand_name: str = "Ligand",
    width: int = 900,
    height: int = 560
) -> str:
    """
    Pillar 1: WHERE does it bind?
    Whole protein in muted semi-transparent ribbon; binding pocket highlighted in amber;
    ligand rendered in contrasting vibrant cyan stick; labels on key pocket residues.
    """
    view = py3Dmol.view(width=width, height=height)

    # 1. Whole protein in muted cartoon
    view.addModel(protein_pdb_text, "pdb")
    view.setStyle({"model": 0}, {"cartoon": {"color": "#CFD8DC", "opacity": 0.70}})

    # 2. Highlight binding pocket residues
    if pocket_residue_numbers:
        view.addStyle(
            {"model": 0, "resi": pocket_residue_numbers},
            {
                "cartoon": {"color": "#FFA726", "opacity": 0.95},
                "stick": {"radius": 0.18, "color": "#FFA726"}
            }
        )

    # 3. Candidate Ligand in strong contrasting cyan
    view.addModel(ligand_pdbqt_text, "pdbqt")
    view.setStyle(
        {"model": 1},
        {"stick": {"color": "#00E5FF", "radius": 0.28}}
    )

    # 4. Add 3D text labels to top 5 pocket residues
    unique_resis = sorted(list(set(pocket_residue_numbers)))[:5]
    for resi in unique_resis:
        view.addResLabels(
            {"model": 0, "resi": resi},
            {
                "backgroundColor": "rgba(255, 152, 0, 0.85)",
                "fontColor": "white",
                "fontSize": 11,
                "showBackground": True
            }
        )

    view.setBackgroundColor("#081020")
    view.zoomTo({"model": 1})  # center on the pocket

    return inject_camera_preset_toolbar(view._make_html(), has_ligand=True)


def create_how_view_html(
    protein_pdb_text: str,
    ligand_pdbqt_text: str,
    contacts: List[ResidueContact],
    width: int = 900,
    height: int = 580
) -> str:
    """
    Pillar 2: HOW does it bind?
    Close-up binding site view with CPK element-colored ligand atoms, interacting residue sticks,
    color-coded 3D interaction lines/cylinders, and measured distance labels in Ångströms.
    """
    view = py3Dmol.view(width=width, height=height)

    # 1. Protein model
    view.addModel(protein_pdb_text, "pdb")
    view.setStyle({"model": 0}, {"cartoon": {"color": "#EEEEEE", "opacity": 0.35}})

    # 2. Show interacting protein residues in stick representation
    contact_resi_numbers = list(set(c.number for c in contacts))
    if contact_resi_numbers:
        view.addStyle(
            {"model": 0, "resi": contact_resi_numbers},
            {"stick": {"colorscheme": "grayCarbon", "radius": 0.16}}
        )

    # 3. Candidate Ligand with greenCarbon CPK scheme
    view.addModel(ligand_pdbqt_text, "pdbqt")
    view.setStyle(
        {"model": 1},
        {"stick": {"colorscheme": "greenCarbon", "radius": 0.26}}
    )

    # 4. Draw 3D interaction lines and distance labels
    for c in contacts[:12]:  # focus on top 12 primary interactions
        if c.p_atom_coord and c.l_atom_coord:
            p = c.p_atom_coord
            l = c.l_atom_coord
            mid_x = (p[0] + l[0]) / 2.0
            mid_y = (p[1] + l[1]) / 2.0
            mid_z = (p[2] + l[2]) / 2.0

            # Draw interaction line
            view.addLine({
                "start": {"x": p[0], "y": p[1], "z": p[2]},
                "end": {"x": l[0], "y": l[1], "z": l[2]},
                "color": c.color_hex,
                "dashed": True
            })

            # Add floating distance label at midpoint
            label_text = f"{c.residue}{c.number} ({c.minimum_distance:.2f} Å)"
            view.addLabel(
                label_text,
                {
                    "position": {"x": mid_x, "y": mid_y, "z": mid_z},
                    "backgroundColor": "rgba(25, 25, 25, 0.85)",
                    "fontColor": c.color_hex,
                    "fontSize": 10,
                    "showBackground": True
                }
            )

    view.setBackgroundColor("#081020")
    view.zoomTo({"model": 1})  # Zoom in closely to the pocket

    return inject_camera_preset_toolbar(view._make_html(), has_ligand=True)
