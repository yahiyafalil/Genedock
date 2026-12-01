import os
import requests
from Bio.PDB import PDBParser
from Bio.PDB.Polypeptide import is_aa

def download_protein(pdb_id="2JIV"):
    os.makedirs("data", exist_ok=True)

    url = f"https://files.rcsb.org/download/{pdb_id}.pdb"
    file_path = f"data/{pdb_id}.pdb"

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    with open(file_path, "w") as file:
        file.write(response.text)

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure(pdb_id, file_path)

    chains = []

    for chain in structure[0]:
        residues = [
            residue for residue in chain
            if is_aa(residue, standard=False)
        ]

        if residues:
            chains.append({
                "chain": chain.id,
                "residues": len(residues)
            })

    return file_path, chains


if __name__ == "__main__":
    path, chains = download_protein()

    print("Protein downloaded successfully!")
    print("File:", path)
    print("Protein chains:", chains)