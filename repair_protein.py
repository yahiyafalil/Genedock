from pdbfixer import PDBFixer
from openmm.app import PDBFile

fixer = PDBFixer(filename="data/2JIV.pdb")

fixer.findMissingResidues()
fixer.missingResidues = {}

fixer.findNonstandardResidues()
fixer.replaceNonstandardResidues()

fixer.findMissingAtoms()
print("Missing atoms:", fixer.missingAtoms)

fixer.addMissingAtoms()

with open("data/2JIV_repaired.pdb", "w") as output:
    PDBFile.writeFile(
        fixer.topology,
        fixer.positions,
        output,
        keepIds=True
    )

print("Repaired protein saved!")