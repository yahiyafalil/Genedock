"""
GeneDock Core Configuration
Central definitions of paths, constants, and default scientific parameters.
"""

from pathlib import Path
import sys

# Base project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Data storage directories
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

PROTEINS_DIR = DATA_DIR / "proteins"
PROTEINS_DIR.mkdir(exist_ok=True)

LIGANDS_DIR = DATA_DIR / "ligands"
LIGANDS_DIR.mkdir(exist_ok=True)

PREPARED_DIR = DATA_DIR / "prepared"
PREPARED_DIR.mkdir(exist_ok=True)

RESULTS_DIR = DATA_DIR / "results"
RESULTS_DIR.mkdir(exist_ok=True)

# Database directory & file
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)
DB_PATH = DATABASE_DIR / "genedock.db"

# AutoDock Vina Executable search locations
VINA_CANDIDATE_PATHS = [
    Path(r"C:\Vina\vina_1.2.7_win.exe"),
    Path(r"C:\Vina\vina.exe"),
    Path(r"C:\Program Files (x86)\The Scripps Research Institute\Vina\vina.exe"),
    Path("/usr/local/bin/vina"),
    Path("/usr/bin/vina"),
]

# Default docking search parameters
DEFAULT_EXHAUSTIVENESS = 8
DEFAULT_NUM_MODES = 9
DEFAULT_ENERGY_RANGE = 3.0
DEFAULT_BOX_SIZE = (22.0, 22.0, 22.0)
