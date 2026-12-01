"""
GeneDock Data Models
Dataclasses representing scientific entities, configurations, and run outputs.
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional
from datetime import datetime


@dataclass
class DockingConfig:
    receptor_path: str
    ligand_path: str
    output_path: str
    center: Tuple[float, float, float]
    size: Tuple[float, float, float] = (22.0, 22.0, 22.0)
    exhaustiveness: int = 8
    num_modes: int = 9
    energy_range: float = 3.0
    cpu: int = 0
    seed: int = 0


@dataclass
class DockingResult:
    success: bool
    output_file: str
    scores: List[float] = field(default_factory=list)
    best_affinity: float = 0.0
    poses_generated: int = 0
    stdout: str = ""
    stderr: str = ""
    run_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    config: Optional[DockingConfig] = None
    error_message: Optional[str] = None


@dataclass
class ResidueContact:
    chain: str
    residue: str
    number: int
    minimum_distance: float
    interaction_type: str = "proximity"  # "Hydrogen Bond Candidate", "Hydrophobic Contact", "Salt Bridge", "Van der Waals Contact"
    closest_protein_atom: str = ""
    closest_ligand_atom: str = ""
    p_atom_coord: Optional[Tuple[float, float, float]] = None
    l_atom_coord: Optional[Tuple[float, float, float]] = None
    color_hex: str = "#00E5FF"


@dataclass
class InteractionAnalysisResult:
    target_name: str
    ligand_name: str
    cutoff: float
    total_nearby_residues: int
    contacts: List[ResidueContact] = field(default_factory=list)


@dataclass
class RMSDResult:
    reference_name: str
    docked_name: str
    heavy_atom_rmsd: float
    atoms_matched: int
    is_valid_pose: bool  # typically <= 2.0 Å
    details: Dict[str, Any] = field(default_factory=dict)
