from Bio.PDB import PDBParser, PDBIO, Select
from Bio.PDB.Polypeptide import is_aa

class ProteinChainA(Select):
    def accept_chain(self, chain):
        return chain.id == "A"

    def accept_residue(self, residue):
        return (
            is_aa(residue, standard=True)
            and residue.id[1] not in [804, 805, 809]
        )

structure = PDBParser(QUIET=True).get_structure(
    "EGFR", "data/2JIV_repaired.pdb"
)

writer = PDBIO()
writer.set_structure(structure)
writer.save("data/2JIV_receptor_test.pdb", ProteinChainA())

print("Test receptor created.")