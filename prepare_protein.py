from pathlib import Path
from Bio.PDB import PDBParser, PDBIO, Select
from Bio.PDB.Polypeptide import is_aa


class ProteinOnly(Select):
    def accept_chain(self, chain):
        return chain.id == "A"

    def accept_residue(self, residue):
        return is_aa(residue, standard=True)

    def accept_atom(self, atom):
        return True


input_file = Path("data/2JIV.pdb")
output_file = Path("data/2JIV_clean.pdb")

parser = PDBParser(QUIET=True)
structure = parser.get_structure("EGFR_T790M", str(input_file))

io = PDBIO()
io.set_structure(structure)
io.save(str(output_file), ProteinOnly())

print("Protein preparation completed!")
print("Clean protein saved at:", output_file)