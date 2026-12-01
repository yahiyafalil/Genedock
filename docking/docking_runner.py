"""
GeneDock Docking Runner & Orchestrator
Executes molecular docking jobs, records provenance, generates reproducible run manifests,
and logs records to SQLite.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, Optional, List
from datetime import datetime
import json

from core.config import RESULTS_DIR, BASE_DIR
from core.models import DockingConfig, DockingResult
from docking.vina_engine import run_docking, find_vina_executable
from database.db import record_docking_run


def execute_docking_job(
    receptor_path: str,
    ligand_path: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float] = (22.0, 22.0, 22.0),
    exhaustiveness: int = 8,
    num_modes: int = 9,
    energy_range: float = 3.0,
    target_name: str = "Receptor",
    ligand_name: str = "Ligand",
    custom_output_path: Optional[str] = None,
    notes: str = ""
) -> Dict[str, Any]:
    """
    Execute a reproducible molecular docking calculation using AutoDock Vina.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_target = "".join(c for c in target_name if c.isalnum() or c in "_-").lower()
    safe_ligand = "".join(c for c in ligand_name if c.isalnum() or c in "_-").lower()

    if custom_output_path:
        out_file = Path(custom_output_path)
    else:
        out_file = RESULTS_DIR / f"docked_{safe_target}_{safe_ligand}_{timestamp}.pdbqt"

    out_file.parent.mkdir(parents=True, exist_ok=True)

    vina_exe = find_vina_executable()

    # Run Vina
    raw_result = run_docking(
        receptor=receptor_path,
        ligand=ligand_path,
        output=str(out_file),
        center=center,
        size=size,
        exhaustiveness=exhaustiveness,
        num_modes=num_modes,
        energy_range=energy_range
    )

    run_id = f"run_{timestamp}"

    # Generate reproducible scientific run manifest
    manifest = {
        "run_id": run_id,
        "timestamp": datetime.now().isoformat(),
        "target_name": target_name,
        "ligand_name": ligand_name,
        "software": {
            "engine": "AutoDock Vina",
            "version": "1.2.7",
            "executable": str(vina_exe)
        },
        "inputs": {
            "receptor_path": str(receptor_path),
            "ligand_path": str(ligand_path),
        },
        "search_space": {
            "center": {
                "x": center[0],
                "y": center[1],
                "z": center[2]
            },
            "size": {
                "x": size[0],
                "y": size[1],
                "z": size[2]
            }
        },
        "parameters": {
            "exhaustiveness": exhaustiveness,
            "num_modes": num_modes,
            "energy_range": energy_range
        },
        "results": {
            "output_file": str(out_file),
            "best_affinity_kcal_mol": raw_result["best_affinity"],
            "all_scores": raw_result["scores"],
            "poses_count": raw_result["poses_generated"]
        },
        "notes": notes
    }

    manifest_file = RESULTS_DIR / f"manifest_{run_id}.json"
    manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Record in SQLite database
    db_run_id = record_docking_run(
        target_name=target_name,
        ligand_name=ligand_name,
        receptor_file=str(receptor_path),
        ligand_file=str(ligand_path),
        output_file=str(out_file),
        center=center,
        size=size,
        exhaustiveness=exhaustiveness,
        num_modes=num_modes,
        best_affinity=raw_result["best_affinity"],
        scores=raw_result["scores"],
        notes=notes
    )

    return {
        "success": True,
        "run_id": run_id,
        "db_run_id": db_run_id,
        "output_file": str(out_file),
        "manifest_file": str(manifest_file),
        "best_affinity": raw_result["best_affinity"],
        "scores": raw_result["scores"],
        "poses_generated": raw_result["poses_generated"],
        "stdout": raw_result["stdout"],
        "manifest": manifest
    }
