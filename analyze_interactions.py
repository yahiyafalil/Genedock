"""
GeneDock Root Interaction Analysis Bridge
Maintains backwards compatibility while delegating to analysis.interactions.
"""

from analysis.interactions import analyze_interactions, contacts_to_dataframe

protein_path = "data/2JIV_minimized.pdb"
ligand_path = "data/docked_poses_final.pdbqt"

if __name__ == "__main__":
    result = analyze_interactions(
        protein_pdb_path=protein_path,
        ligand_pdbqt_path=ligand_path,
        cutoff_distance=4.0,
        target_name="EGFR T790M",
        ligand_name="Gefitinib"
    )

    print("\nGENEDOCK - EGFR / GEFITINIB INTERACTION ANALYSIS")
    print("=" * 55)
    print(f"Target: {result.target_name} | Ligand: {result.ligand_name}")
    print(f"Cutoff: {result.cutoff} Å")
    print("\nNearby amino acid residues (within 4 Å):")

    for contact in result.contacts:
        print(
            f"Chain {contact.chain} | {contact.residue} {contact.number} "
            f"| Minimum distance: {contact.minimum_distance:.2f} Å "
            f"| {contact.interaction_type} ({contact.closest_protein_atom} - {contact.closest_ligand_atom})"
        )

    print(f"\nTotal nearby residues: {result.total_nearby_residues}")
    print("\nAnalysis completed.")
