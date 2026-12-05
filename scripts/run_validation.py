"""
GeneDock CLI Script: Run PDB 1IEP / Imatinib Validation Benchmark
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docking.validation import run_1iep_validation_benchmark

if __name__ == "__main__":
    print("Starting 1IEP / Imatinib Validation Benchmark...")
    res = run_1iep_validation_benchmark(exhaustiveness=8, num_modes=9)

    print("\n" + "=" * 60)
    print(f"BENCHMARK STATUS: {res['status']}")
    print(f"SUMMARY: {res['summary']}")
    print("=" * 60)
    print("\nPoses Evaluation Table:")
    for p in res['poses']:
        print(f"  Pose {p['pose_index']:2d} | Score: {p['score_kcal_mol']:6.2f} kcal/mol | Heavy-Atom RMSD: {p['heavy_atom_rmsd']:6.2f} Å | Benchmark Pass (<2Å): {p['is_reproduced']}")

    print("\nKey Binding Site Contacts:")
    for c in res['contacts']:
        print(f"  {c['residue']:10s} | {c['distance']:5.2f} Å | {c['type']} | {c['atoms']}")

    print(f"\nReport generated at: {res['report_markdown_path']}")
