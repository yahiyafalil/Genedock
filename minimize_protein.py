from openmm import unit, LocalEnergyMinimizer
from openmm.app import (
    PDBFile, ForceField, Modeller,
    NoCutoff, HBonds
)

input_file = "data/2JIV_repaired_chainA.pdb"
output_file = "data/2JIV_minimized.pdb"

print("Loading protein...")

pdb = PDBFile(input_file)

forcefield = ForceField(
    "amber14-all.xml",
    "implicit/obc2.xml"
)

modeller = Modeller(pdb.topology, pdb.positions)

print("Adding hydrogens...")
modeller.addHydrogens(forcefield)

system = forcefield.createSystem(
    modeller.topology,
    nonbondedMethod=NoCutoff,
    constraints=HBonds
)

from openmm import LangevinMiddleIntegrator
from openmm import Platform

integrator = LangevinMiddleIntegrator(
    300 * unit.kelvin,
    1 / unit.picosecond,
    0.002 * unit.picoseconds
)

platform = Platform.getPlatformByName("CPU")

from openmm import Context

context = Context(system, integrator, platform)
context.setPositions(modeller.positions)

print("Minimising structure...")

LocalEnergyMinimizer.minimize(
    context,
    tolerance=10 * unit.kilojoules_per_mole / unit.nanometer,
    maxIterations=1000
)

positions = context.getState(
    getPositions=True
).getPositions()

with open(output_file, "w") as f:
    PDBFile.writeFile(
        modeller.topology,
        positions,
        f,
        keepIds=True
    )

print("Minimised protein saved:", output_file)