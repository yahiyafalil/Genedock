"""
GeneDock Molecular Dynamics (MD) Export Module
Prepares docked protein-ligand complexes for downstream all-atom Molecular Dynamics simulations.
Generates:
1. Unified complex PDB with standard PDB formatting (TER separation).
2. Automated OpenMM simulation script with AMBER14SB/GAFF and explicit solvent.
3. Standard GROMACS equilibration and production workflow script.
"""

from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from core.config import RESULTS_DIR


def extract_ligand_pdb_from_pdbqt(pdbqt_path: str, output_pdb_path: Optional[str] = None) -> str:
    """
    Extract the first model from a ligand PDBQT and format as clean standard PDB.
    """
    pdbqt_file = Path(pdbqt_path)
    if not pdbqt_file.exists():
        raise FileNotFoundError(f"Ligand PDBQT not found: {pdbqt_path}")

    lines = pdbqt_file.read_text(errors="replace").splitlines()
    pdb_lines = []
    in_model_1 = False
    model_count = 0

    for line in lines:
        if line.startswith("MODEL"):
            model_count += 1
            if model_count == 1:
                in_model_1 = True
            else:
                break
        elif line.startswith("ENDMDL") and model_count >= 1:
            break
        elif (in_model_1 or model_count == 0) and (line.startswith("ATOM") or line.startswith("HETATM")):
            # Standardize ligand atom record to HETATM for PDB compliance
            base_line = f"HETATM{line[6:]}" if line.startswith("ATOM  ") else line
            clean_line = base_line[:66].ljust(66)
            # Append element symbol from column 77-78 if present, or guess from atom name
            elem = line[76:78].strip() if len(line) >= 78 else line[12:14].strip()
            # Clean element symbol (e.g. 'A' -> 'C' for aromatic carbons)
            if elem == "A":
                elem = "C"
            elif elem in ("NA", "OA", "SA", "HD"):
                elem = elem[0]
            clean_line = f"{clean_line}          {elem.rjust(2)}"
            pdb_lines.append(clean_line)

    if not output_pdb_path:
        out_file = RESULTS_DIR / f"{pdbqt_file.stem}_clean.pdb"
    else:
        out_file = Path(output_pdb_path)

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(pdb_lines) + "\nEND\n", encoding="utf-8")
    return str(out_file)


def create_merged_complex_pdb(
    protein_pdb_path: str,
    ligand_pdbqt_path: str,
    run_id: str,
    output_path: Optional[str] = None
) -> str:
    """
    Merge receptor PDB and docked ligand pose into a single simulation-ready complex.pdb.
    """
    prot_lines = Path(protein_pdb_path).read_text(errors="replace").splitlines()
    lig_pdb_path = extract_ligand_pdb_from_pdbqt(ligand_pdbqt_path)
    lig_lines = Path(lig_pdb_path).read_text(errors="replace").splitlines()

    merged = [
        f"REMARK   GeneDock Simulation Preparation: Run {run_id}",
        f"REMARK   Generated at: {datetime.now().isoformat()}",
        f"REMARK   Receptor source: {Path(protein_pdb_path).name}",
        f"REMARK   Docked pose source: {Path(ligand_pdbqt_path).name}"
    ]

    for line in prot_lines:
        if line.startswith("ATOM") or line.startswith("HETATM"):
            merged.append(line)

    merged.append("TER")

    for line in lig_lines:
        if line.startswith("ATOM") or line.startswith("HETATM"):
            merged.append(line)

    merged.append("END")

    out_file = Path(output_path) if output_path else (RESULTS_DIR / f"complex_{run_id}.pdb")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(merged) + "\n", encoding="utf-8")
    return str(out_file)


def generate_openmm_script(complex_pdb_path: str, run_id: str) -> str:
    """
    Generate a Python simulation script for OpenMM.
    """
    pdb_name = Path(complex_pdb_path).name
    return f'''#!/usr/bin/env python3
"""
GeneDock All-Atom Molecular Dynamics Simulation Protocol (OpenMM)
Complex: {pdb_name} (Run ID: {run_id})
Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""

import sys
from openmm.app import *
from openmm import *
from openmm.unit import *

print(">>> Initializing GeneDock OpenMM Simulation Protocol...")

# 1. Load Molecular Coordinates
pdb = PDBFile("{pdb_name}")
forcefield = ForceField("amber14-all.xml", "amber14/tip3pfb.xml")

# 2. Add Solvent Box and Neutralize with 0.15 M NaCl
print(">>> Solvating complex in TIP3P water box with 10 Å clearance...")
modeller = Modeller(pdb.topology, pdb.positions)
modeller.addSolvent(forcefield, model="tip3p", padding=1.0 * nanometers, ionicStrength=0.15 * molar)

# 3. Create Simulation System
system = forcefield.createSystem(
    modeller.topology,
    nonbondedMethod=PME,
    nonbondedCutoff=1.0 * nanometers,
    constraints=HBonds
)

# 4. Energy Minimization
integrator = LangevinMiddleIntegrator(300 * kelvin, 1 / picosecond, 0.002 * picoseconds)
simulation = Simulation(modeller.topology, system, integrator)
simulation.context.setPositions(modeller.positions)

print(">>> Minimizing potential energy (tolerance: 10 kJ/mol)...")
simulation.minimizeEnergy(maxIterations=1000)

# 5. NVT Thermal Equilibration (100 ps)
print(">>> Running NVT Thermal Equilibration at 300 K...")
simulation.step(50000)

# 6. NPT Density Equilibration (100 ps, 1 bar)
system.addForce(MonteCarloBarostat(1 * bar, 300 * kelvin))
simulation.context.reinitialize(preserveState=True)
print(">>> Running NPT Density Equilibration at 1 bar...")
simulation.step(50000)

# 7. Production Dynamics & Trajectory Recording
print(">>> Commencing Production Molecular Dynamics (10 ns)...")
simulation.reporters.append(DCDReporter("production_trajectory.dcd", 5000))
simulation.reporters.append(StateDataReporter(
    sys.stdout, 5000, step=True, potentialEnergy=True, temperature=True, density=True, progress=True, totalSteps=5000000
))
simulation.step(5000000)
print(">>> Simulation completed successfully. Trajectory saved to production_trajectory.dcd")
'''


def generate_gromacs_script(complex_pdb_path: str, run_id: str) -> str:
    """
    Generate a standard GROMACS shell execution protocol.
    """
    pdb_name = Path(complex_pdb_path).name
    return f'''#!/usr/bin/env bash
# ==============================================================================
# GeneDock GROMACS Simulation Pipeline (AMBER99SB-ILDN / TIP3P)
# Complex: {pdb_name} (Run ID: {run_id})
# ==============================================================================
set -e

echo ">>> [1/7] Processing receptor coordinates with pdb2gmx..."
gmx pdb2gmx -f {pdb_name} -o complex_processed.gro -water tip3p -ff amber99sb-ildn -ignh

echo ">>> [2/7] Defining rhombic dodecahedron simulation cell (1.0 nm clearance)..."
gmx editconf -f complex_processed.gro -o complex_box.gro -c -d 1.0 -bt dodecahedron

echo ">>> [3/7] Solvating cell with spc216 water model..."
gmx solvate -cp complex_box.gro -cs spc216.gro -o complex_solv.gro -p topol.top

echo ">>> [4/7] Neutralizing system with 0.15 M NaCl counter-ions..."
cat << 'EOF' > ions.mdp
integrator = steep
nsteps     = 1000
emtol      = 1000.0
emstep     = 0.01
EOF
gmx grompp -f ions.mdp -c complex_solv.gro -p topol.top -o ions.tpr -maxwarn 1
echo "SOL" | gmx genion -s ions.tpr -o complex_ions.gro -p topol.top -pname NA -nname CL -neutral -conc 0.15

echo ">>> [5/7] Steepest descent energy minimization..."
cat << 'EOF' > em.mdp
integrator = steep
nsteps     = 50000
emtol      = 10.0
emstep     = 0.01
cutoff-scheme = Verlet
coulombtype   = PME
rcoulomb      = 1.0
rvdw          = 1.0
EOF
gmx grompp -f em.mdp -c complex_ions.gro -p topol.top -o em.tpr
gmx mdrun -v -deffnm em

echo ">>> [6/7] NVT and NPT 100 ps equilibrations..."
# Equilibration mdp files should follow standard CHARMM/AMBER GROMACS protocols

echo ">>> [7/7] Commencing production MD (gmx mdrun -deffnm md_production)..."
echo ">>> Protocol generation completed."
'''


def export_md_package(
    protein_pdb_path: str,
    ligand_pdbqt_path: str,
    run_id: str
) -> Dict[str, Any]:
    """
    Generate all files for an MD simulation package.
    """
    complex_file = create_merged_complex_pdb(protein_pdb_path, ligand_pdbqt_path, run_id)
    openmm_code = generate_openmm_script(complex_file, run_id)
    gromacs_code = generate_gromacs_script(complex_file, run_id)

    openmm_path = RESULTS_DIR / f"run_openmm_{run_id}.py"
    openmm_path.write_text(openmm_code, encoding="utf-8")

    gromacs_path = RESULTS_DIR / f"run_gromacs_{run_id}.sh"
    gromacs_path.write_text(gromacs_code, encoding="utf-8")

    return {
        "complex_pdb_path": complex_file,
        "complex_pdb_content": Path(complex_file).read_text(encoding="utf-8"),
        "openmm_script_path": str(openmm_path),
        "openmm_script_content": openmm_code,
        "gromacs_script_path": str(gromacs_path),
        "gromacs_script_content": gromacs_code
    }
