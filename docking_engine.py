"""
GeneDock Root Docking Engine Bridge
Maintains backwards compatibility with existing app imports while delegating to docking.vina_engine.
"""

from pathlib import Path
from core.config import BASE_DIR, DATA_DIR
from docking.vina_engine import run_docking as _run_docking, find_vina_executable

PROJECT_DIR = BASE_DIR
DEFAULT_RECEPTOR = DATA_DIR / "egfr_t790m_final.pdbqt"
DEFAULT_LIGAND = DATA_DIR / "gefitinib.pdbqt"
DEFAULT_OUTPUT = DATA_DIR / "docked_poses_live.pdbqt"
VINA_DIRECTORY = Path(r"C:\Vina")


def find_vina():
    """Find the AutoDock Vina executable."""
    return find_vina_executable()


def run_docking(
    receptor=DEFAULT_RECEPTOR,
    ligand=DEFAULT_LIGAND,
    output=DEFAULT_OUTPUT,
    center=(4.770, 3.655, 17.109),
    size=(22, 22, 22),
    exhaustiveness=8,
    num_modes=9
):
    """Run an actual AutoDock Vina calculation."""
    return _run_docking(
        receptor=str(receptor),
        ligand=str(ligand),
        output=str(output),
        center=center,
        size=size,
        exhaustiveness=exhaustiveness,
        num_modes=num_modes
    )


if __name__ == "__main__":
    print("Testing Vina Engine Bridge...")
    vina = find_vina()
    print("Found Vina executable:", vina)
