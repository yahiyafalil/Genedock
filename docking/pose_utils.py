"""
GeneDock Multi-Pose Parser & Quantum Simulation Cockpit Utilities
Supports AutoDock Vina multi-model extraction, RMSD telemetry,
trajectory interpolation, and high-contrast obsidian 3D rendering.
"""

import re
import math
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
import py3Dmol
from analysis.visualizer import inject_camera_preset_toolbar, ELEMENT_LEGEND_HTML, INTERACTION_LEGEND_HTML


ELEMENT_MAP = {
    "A": "C", "C": "C", "N": "N", "NA": "N", "O": "O", "OA": "O",
    "S": "S", "SA": "S", "P": "P", "F": "F", "CL": "Cl", "BR": "Br", "HD": "H", "I": "I"
}


def parse_vina_multi_poses(pdbqt_path_or_content: str) -> List[Dict[str, Any]]:
    """
    Parse all docked models from an AutoDock Vina output PDBQT file or raw string.
    
    Returns a list of dictionaries with:
      - pose_index (int: 1-indexed)
      - affinity (float: kcal/mol)
      - rmsd_lb (float: lower bound relative to pose 1)
      - rmsd_ub (float: upper bound relative to pose 1)
      - model_pdbqt (str: full PDBQT text of the model)
      - atom_lines (List[str]: ATOM and HETATM lines)
      - atom_coords (List[Tuple[str, float, float, float, str]]: (name, x, y, z, element))
    """
    p = Path(pdbqt_path_or_content)
    if p.exists() and p.is_file():
        content = p.read_text(errors="replace")
    else:
        content = pdbqt_path_or_content

    # Extract all VINA RESULT scores and RMSDs
    vina_results = re.findall(
        r"REMARK VINA RESULT:\s+(-?\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)",
        content
    )

    models_raw = []
    current_lines = []
    in_model = False

    for line in content.splitlines():
        if line.startswith("MODEL"):
            in_model = True
            current_lines = [line]
            continue
        elif line.startswith("ENDMDL"):
            in_model = False
            current_lines.append(line)
            models_raw.append(current_lines)
            current_lines = []
            continue

        if in_model:
            current_lines.append(line)
        elif line.startswith(("ATOM  ", "HETATM")):
            current_lines.append(line)

    if not models_raw and current_lines:
        models_raw.append(current_lines)

    poses = []
    for idx, m_lines in enumerate(models_raw):
        pose_idx = idx + 1
        affinity = None
        rmsd_lb = 0.0
        rmsd_ub = 0.0

        if idx < len(vina_results):
            try:
                affinity = float(vina_results[idx][0])
                rmsd_lb = float(vina_results[idx][1])
                rmsd_ub = float(vina_results[idx][2])
            except (ValueError, IndexError):
                pass
        else:
            # Fallback search within the model lines
            m_text = "\n".join(m_lines)
            match = re.search(r"REMARK VINA RESULT:\s+(-?\d+(?:\.\d+)?)", m_text)
            if match:
                affinity = float(match.group(1))

        # Parse atom coordinates
        atom_lines = []
        atom_coords = []
        for line in m_lines:
            if line.startswith(("ATOM  ", "HETATM")):
                atom_lines.append(line)
                try:
                    atom_name = line[12:16].strip()
                    x = float(line[30:38])
                    y = float(line[38:46])
                    z = float(line[46:54])
                    atom_type = line.split()[-1].upper()
                    elem = ELEMENT_MAP.get(atom_type, atom_type[:1])
                    atom_coords.append((atom_name, x, y, z, elem))
                except (ValueError, IndexError):
                    continue

        poses.append({
            "pose_index": pose_idx,
            "affinity": affinity if affinity is not None else 0.0,
            "rmsd_lb": rmsd_lb,
            "rmsd_ub": rmsd_ub,
            "model_pdbqt": "\n".join(m_lines),
            "atom_lines": atom_lines,
            "atom_coords": atom_coords
        })

    return poses


def build_approach_trajectory(
    protein_lines: List[str],
    ligand_atoms: List[Tuple[str, float, float, float, str]],
    grid_center: Tuple[float, float, float],
    total_frames: int = 60
) -> Optional[str]:
    """
    Generate an interpolated multi-model PDB trajectory of the ligand smoothly
    approaching the active binding site from the calculated vector direction.
    """
    if not protein_lines or not ligand_atoms:
        return None

    # Calculate protein center of geometry
    protein_coords = []
    for line in protein_lines:
        try:
            protein_coords.append((
                float(line[30:38]),
                float(line[38:46]),
                float(line[46:54])
            ))
        except ValueError:
            continue

    if not protein_coords:
        return None

    p_center = tuple(
        sum(p[i] for p in protein_coords) / len(protein_coords)
        for i in range(3)
    )

    # Direction from protein center to docking grid center
    direction = [
        grid_center[0] - p_center[0],
        grid_center[1] - p_center[1],
        grid_center[2] - p_center[2]
    ]
    dir_len = math.sqrt(sum(v * v for v in direction))

    if dir_len < 0.001:
        direction = [0.0, 0.0, 1.0]
    else:
        direction = [v / dir_len for v in direction]

    frames = []
    for frame in range(total_frames):
        progress = frame / max(1, total_frames - 1)
        # Smooth cubic ease-out deceleration
        smooth_progress = progress * progress * (3 - 2 * progress)
        offset = 18.0 * (1.0 - smooth_progress)

        shift_x = direction[0] * offset
        shift_y = direction[1] * offset
        shift_z = direction[2] * offset

        frame_lines = list(protein_lines)
        for serial, atom in enumerate(ligand_atoms, start=1):
            name, x, y, z, element = atom
            frame_lines.append(
                f"HETATM{9000 + serial:5d} "
                f"{name:>4s} LIG A   1    "
                f"{x + shift_x:8.3f}"
                f"{y + shift_y:8.3f}"
                f"{z + shift_z:8.3f}"
                f"{1.00:6.2f}{0.00:6.2f}"
                f"          {element:>2s}"
            )

        frames.append(
            f"MODEL     {frame + 1}\n"
            + "\n".join(frame_lines)
            + "\nENDMDL\n"
        )

    return "\n".join(frames) + "\nEND\n"


def find_pocket_contacts(
    protein_lines: List[str],
    ligand_atoms: List[Tuple[str, float, float, float, str]],
    distance_cutoff: float = 4.2
) -> Tuple[List[int], List[Dict[str, Any]]]:
    """
    Identify pocket residue numbers and potential non-covalent contacts
    (hydrogen bonds and polar bridges) between protein and docked ligand.
    """
    pocket_resis = set()
    contacts = []

    p_atoms = []
    for line in protein_lines:
        if line.startswith(("ATOM  ", "HETATM")):
            try:
                res_name = line[17:20].strip()
                res_num = int(line[22:26].strip())
                atom_name = line[12:16].strip()
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                elem = line[76:78].strip() if len(line) >= 78 else atom_name[:1]
                p_atoms.append((res_name, res_num, atom_name, x, y, z, elem))
            except (ValueError, IndexError):
                continue

    for l_name, lx, ly, lz, l_elem in ligand_atoms:
        for p_res, p_num, p_aname, px, py, pz, p_elem in p_atoms:
            dx = lx - px
            dy = ly - py
            dz = lz - pz
            dist_sq = dx * dx + dy * dy + dz * dz
            if dist_sq <= distance_cutoff * distance_cutoff:
                pocket_resis.add(p_num)
                dist = math.sqrt(dist_sq)

                # Detect potential H-bonds (N/O pairs within 3.5 Å)
                is_hbond = (
                    dist <= 3.5
                    and l_elem.upper() in ("N", "O", "F")
                    and p_elem.upper() in ("N", "O")
                )
                if is_hbond:
                    contacts.append({
                        "residue": p_res,
                        "res_num": p_num,
                        "p_atom": p_aname,
                        "l_atom": l_name,
                        "distance": dist,
                        "p_coord": (px, py, pz),
                        "l_coord": (lx, ly, lz),
                        "type": "H-Bond"
                    })

    # Deduplicate contacts by residue number, taking closest distance
    unique_contacts = {}
    for c in contacts:
        k = (c["res_num"], c["residue"])
        if k not in unique_contacts or c["distance"] < unique_contacts[k]["distance"]:
            unique_contacts[k] = c

    return sorted(list(pocket_resis)), sorted(list(unique_contacts.values()), key=lambda x: x["distance"])


def render_quantum_cockpit_view(
    protein_pdb_text: str,
    selected_pose: Dict[str, Any],
    grid_center: Tuple[float, float, float],
    view_mode: str = "trajectory",
    width: int = 950,
    height: int = 580
) -> str:
    """
    Render 3D Quantum Simulation Cockpit in py3Dmol with dark obsidian canvas (#02040a),
    high-contrast neon ligand sticks, and injected camera preset toolbar.
    """
    protein_lines = [
        line for line in protein_pdb_text.splitlines()
        if line.startswith(("ATOM  ", "HETATM"))
    ]
    ligand_atoms = selected_pose.get("atom_coords", [])

    view = py3Dmol.view(width=width, height=height)

    if view_mode == "trajectory":
        trajectory = build_approach_trajectory(
            protein_lines,
            ligand_atoms,
            grid_center,
            total_frames=60
        )
        if trajectory:
            view.addModelsAsFrames(trajectory, "pdb")
            view.setStyle({}, {"cartoon": {"color": "spectrum", "opacity": 0.85}})
            view.addStyle(
                {"resn": "LIG"},
                {"stick": {"radius": 0.28, "colorscheme": "greenCarbon"}}
            )
            view.setBackgroundColor("#02040a")
            view.zoomTo()
            view.animate({"loop": "forward", "reps": 1, "interval": 90})
            raw_html = view._make_html()
            return inject_camera_preset_toolbar(raw_html, has_ligand=True)

    # Static High-Precision Pocket Inspector Mode
    view.addModel(protein_pdb_text, "pdb")
    view.setStyle({"model": 0}, {"cartoon": {"color": "#64748b", "opacity": 0.40}})

    pocket_resis, contacts = find_pocket_contacts(protein_lines, ligand_atoms, distance_cutoff=4.5)

    if pocket_resis:
        view.addStyle(
            {"model": 0, "resi": pocket_resis},
            {
                "cartoon": {"color": "#0284c7", "opacity": 0.85},
                "stick": {"colorscheme": "grayCarbon", "radius": 0.16}
            }
        )

    # Convert ligand atoms to PDB lines for model 1
    lig_pdb_lines = []
    for serial, (aname, x, y, z, elem) in enumerate(ligand_atoms, start=1):
        lig_pdb_lines.append(
            f"HETATM{serial:5d} {aname:>4s} LIG A   1    {x:8.3f}{y:8.3f}{z:8.3f}{1.00:6.2f}{0.00:6.2f}          {elem:>2s}"
        )
    lig_pdb_block = "\n".join(lig_pdb_lines) + "\nEND\n"

    view.addModel(lig_pdb_block, "pdb")
    view.setStyle(
        {"model": 1},
        {"stick": {"colorscheme": "greenCarbon", "radius": 0.28}}
    )

    # Render dashed hydrogen bond interaction lines and distance labels
    for c in contacts[:8]:
        px, py, pz = c["p_coord"]
        lx, ly, lz = c["l_coord"]
        mid_x = (px + lx) / 2.0
        mid_y = (py + ly) / 2.0
        mid_z = (pz + lz) / 2.0

        view.addLine({
            "start": {"x": px, "y": py, "z": pz},
            "end": {"x": lx, "y": ly, "z": lz},
            "color": "#00f0ff",
            "dashed": True
        })
        view.addLabel(
            f"{c['residue']}{c['res_num']} ({c['distance']:.2f} Å)",
            {
                "position": {"x": mid_x, "y": mid_y, "z": mid_z},
                "backgroundColor": "rgba(4, 8, 20, 0.90)",
                "fontColor": "#00f0ff",
                "fontSize": 10,
                "showBackground": True
            }
        )

    view.setBackgroundColor("#02040a")
    view.zoomTo({"model": 1})

    raw_html = view._make_html()
    return inject_camera_preset_toolbar(raw_html, has_ligand=True)
