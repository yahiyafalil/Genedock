"""
AutoDock Vina Engine Adapter
Modular, robust interface for running AutoDock Vina calculations.
"""

import subprocess
import re
import os
import shutil
from pathlib import Path
from typing import Tuple, List, Dict, Any, Optional

from core.config import VINA_CANDIDATE_PATHS, BASE_DIR
from core.models import DockingConfig, DockingResult


def find_vina_executable(custom_path: Optional[str] = None) -> Path:
    """
    Locate the AutoDock Vina executable.
    Checks custom path, environment variables, known system locations, and system PATH.
    """
    if custom_path:
        p = Path(custom_path)
        if p.is_file():
            return p
        if p.is_dir():
            exes = list(p.glob("*.exe"))
            if exes:
                return exes[0]

    # Check environment variables
    env_vina = os.environ.get("VINA_PATH") or os.environ.get("VINA_EXECUTABLE")
    if env_vina:
        p = Path(env_vina)
        if p.is_file():
            return p
        if p.is_dir():
            exes = list(p.glob("*.exe"))
            if exes:
                return exes[0]

    for candidate in VINA_CANDIDATE_PATHS:
        if candidate.is_file():
            return candidate

    # Check C:\Vina directory for any .exe
    vina_dir = Path(r"C:\Vina")
    if vina_dir.is_dir():
        exes = list(vina_dir.glob("*.exe"))
        if exes:
            return exes[0]

    # Check system PATH
    which_vina = shutil.which("vina") or shutil.which("vina.exe")
    if which_vina:
        return Path(which_vina)

    raise FileNotFoundError(
        "AutoDock Vina executable was not found. Please install AutoDock Vina into C:\\Vina\\ "
        "or configure the VINA_PATH environment variable."
    )


def parse_vina_scores(pdbqt_content: str) -> List[float]:
    """
    Parse binding affinities from Vina output PDBQT text.
    Extracts float values from 'REMARK VINA RESULT: <score>'
    """
    matches = re.findall(
        r"REMARK VINA RESULT:\s+(-?\d+(?:\.\d+)?)",
        pdbqt_content
    )
    return [float(score) for score in matches]


def run_docking(
    receptor: str,
    ligand: str,
    output: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float] = (22.0, 22.0, 22.0),
    exhaustiveness: int = 8,
    num_modes: int = 9,
    energy_range: float = 3.0,
    cpu: int = 0,
    seed: int = 0,
    vina_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Run an AutoDock Vina calculation synchronously.
    
    Returns a dictionary with:
      - success (bool)
      - output_file (str)
      - scores (List[float])
      - best_affinity (float)
      - poses_generated (int)
      - stdout (str)
      - stderr (str)
    """
    receptor_p = Path(receptor)
    ligand_p = Path(ligand)
    output_p = Path(output)

    if not receptor_p.is_absolute():
        receptor_p = BASE_DIR / receptor_p
    if not ligand_p.is_absolute():
        ligand_p = BASE_DIR / ligand_p
    if not output_p.is_absolute():
        output_p = BASE_DIR / output_p

    if not receptor_p.exists():
        raise FileNotFoundError(f"Receptor file not found: {receptor_p}")
    if not ligand_p.exists():
        raise FileNotFoundError(f"Ligand file not found: {ligand_p}")

    if exhaustiveness < 1:
        raise ValueError("Exhaustiveness must be at least 1.")
    if num_modes < 1:
        raise ValueError("Number of modes must be at least 1.")

    vina_exe = find_vina_executable(vina_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)

    command = [
        str(vina_exe),
        "--receptor", str(receptor_p),
        "--ligand", str(ligand_p),
        "--center_x", f"{center[0]:.3f}",
        "--center_y", f"{center[1]:.3f}",
        "--center_z", f"{center[2]:.3f}",
        "--size_x", f"{size[0]:.3f}",
        "--size_y", f"{size[1]:.3f}",
        "--size_z", f"{size[2]:.3f}",
        "--exhaustiveness", str(exhaustiveness),
        "--num_modes", str(num_modes),
        "--energy_range", f"{energy_range:.1f}",
        "--out", str(output_p)
    ]

    if cpu > 0:
        command.extend(["--cpu", str(cpu)])
    if seed > 0:
        command.extend(["--seed", str(seed)])

    try:
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            f"Vina docking failed with exit code {error.returncode}:\n"
            f"STDERR: {error.stderr}\nSTDOUT: {error.stdout}"
        ) from error

    if not output_p.exists() or output_p.stat().st_size == 0:
        raise RuntimeError(
            "AutoDock Vina terminated but no valid output file was produced."
        )

    output_text = output_p.read_text(errors="replace")
    scores = parse_vina_scores(output_text)

    if not scores:
        raise RuntimeError(
            "Vina calculation completed but no binding scores could be parsed from output PDBQT."
        )

    return {
        "success": True,
        "output_file": str(output_p),
        "scores": scores,
        "best_affinity": scores[0],
        "poses_generated": len(scores),
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
