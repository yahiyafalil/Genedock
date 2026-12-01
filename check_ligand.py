from rdkit import Chem

file_path = "data/gefitinib.sdf"

molecules = Chem.SDMolSupplier(
    file_path,
    removeHs=False
)

mol = molecules[0]

if mol is None:
    raise ValueError("Could not read Gefitinib structure.")

print("Ligand verification successful!")
print("Molecule: Gefitinib")
print("Number of atoms:", mol.GetNumAtoms())
print("3D conformers:", mol.GetNumConformers())