"""
GeneDock Score Gauges & Scientific Interpretation Module
Provides calibrated, educational classifications for AutoDock Vina predicted scores,
crystallographic RMSD benchmarks, and EGFR gatekeeper van der Waals steric overlap.

Adheres strictly to scientific rigor:
1. Relative predicted docking-score classifications are clearly labeled as educational interpretation
   thresholds, not universal physical constants or direct thermodynamic free energy / Kd measurements.
2. RMSD validation requires an experimentally verified reference ligand with topological correspondence;
   otherwise explicitly reports 'Experimental validation unavailable'.
3. EGFR Gatekeeper steric analysis computes atom-pair van der Waals radii overlap rather than arbitrary distance cutoffs.
4. Beginner and Advanced modes are maintained with honest scientific disclaimers on what docking can and cannot prove.
"""

from typing import Dict, Any, Optional

# Standard van der Waals radii in Angstroms (Bondi, 1964; Rowland & Taylor, 1996)
VDW_RADII: Dict[str, float] = {
    "C": 1.70,
    "N": 1.55,
    "O": 1.52,
    "S": 1.80,
    "H": 1.20,
    "F": 1.47,
    "CL": 1.75,
    "BR": 1.85,
    "I": 1.98,
    "P": 1.80,
}

# Configurable educational score thresholds (kcal/mol)
DEFAULT_STRONG_SCORE_THRESHOLD = -8.5
DEFAULT_MODERATE_SCORE_THRESHOLD = -6.5


def get_vdw_radius(element: str) -> float:
    """Retrieve van der Waals radius for an element symbol with default fallback."""
    clean = element.strip().upper()
    return VDW_RADII.get(clean, 1.70)


def classify_docking_score(
    score: float,
    strong_threshold: float = DEFAULT_STRONG_SCORE_THRESHOLD,
    moderate_threshold: float = DEFAULT_MODERATE_SCORE_THRESHOLD,
    mode: str = "beginner"
) -> Dict[str, Any]:
    """
    Classify an AutoDock Vina predicted docking score into a relative ranking category.
    
    IMPORTANT: This is an educational interpretation threshold for relative computed ranking,
    NOT a physical measurement of binding affinity, experimental free energy (ΔG), or Kd.
    """
    if not isinstance(score, (int, float)):
        raise TypeError(f"Docking score must be numeric, got {type(score)}")

    # Ensure strong threshold is more negative than moderate threshold
    if strong_threshold >= moderate_threshold:
        raise ValueError(
            f"Strong threshold ({strong_threshold}) must be more negative than moderate threshold ({moderate_threshold})."
        )

    if score <= strong_threshold:
        status = "STRONG"
        category = "Strong Relative Predicted Fit"
        color_hex = "#10b981"  # Emerald green
        progress_pct = 95
        beginner_desc = (
            "Favorable computed fit. In this simulation, the molecule exhibits strong geometric "
            "and electrostatic complementarity with the binding cavity."
        )
        advanced_desc = (
            f"Vina empirical score ({score:.2f} kcal/mol) satisfies the high-affinity educational bracket "
            f"(≤ {strong_threshold:.1f} kcal/mol). Reflects extensive non-covalent contact density inside "
            "the simulated pocket."
        )
    elif score <= moderate_threshold:
        status = "MODERATE"
        category = "Moderate Relative Predicted Fit"
        color_hex = "#f59e0b"  # Amber
        progress_pct = 60
        beginner_desc = (
            "Intermediate computed fit. Typical for smaller drug molecules, initial screening hits, "
            "or compounds with partial cavity occupancy."
        )
        advanced_desc = (
            f"Vina empirical score ({score:.2f} kcal/mol) falls in the intermediate educational bracket "
            f"({strong_threshold:.1f} to {moderate_threshold:.1f} kcal/mol). Typical for fragment-sized or "
            "rigid reversible inhibitors."
        )
    else:
        status = "WEAK"
        category = "Weak Relative Predicted Fit"
        color_hex = "#ef4444"  # Red
        progress_pct = 25
        beginner_desc = (
            "Lower computed fit. The simulation found fewer stabilizing contacts in this pocket orientation."
        )
        advanced_desc = (
            f"Vina empirical score ({score:.2f} kcal/mol) is above the moderate threshold "
            f"(> {moderate_threshold:.1f} kcal/mol). Suggests limited electrostatic or shape complementarity."
        )

    disclaimer = (
        "Docking scores are empirical computational rankings, NOT direct laboratory measurements of "
        "equilibrium dissociation constant (Kd), IC50, or clinical drug potency."
    )

    return {
        "status": status,
        "category": category,
        "score": float(score),
        "color_hex": color_hex,
        "progress_pct": progress_pct,
        "strong_threshold": strong_threshold,
        "moderate_threshold": moderate_threshold,
        "explanation": beginner_desc if mode.lower() == "beginner" else advanced_desc,
        "disclaimer": disclaimer,
        "what_it_proves": "Predicts favorable geometric fit inside a rigid pocket model.",
        "what_it_cannot_prove": "Does NOT prove cellular efficacy, target selectivity, or clinical safety."
    }


def classify_rmsd_validation(
    rmsd: Optional[float],
    reference_available: bool = True,
    mode: str = "beginner"
) -> Dict[str, Any]:
    """
    Classify heavy-atom RMSD against crystallographic ground truth.
    If no experimentally determined reference ligand is present, explicitly marks validation unavailable.
    """
    if not reference_available or rmsd is None or rmsd < 0 or not isinstance(rmsd, (int, float)):
        return {
            "status": "UNAVAILABLE",
            "category": "Experimental validation unavailable",
            "rmsd": None,
            "color_hex": "#6b7280",  # Neutral Gray
            "progress_pct": 0,
            "explanation": (
                "No experimentally resolved crystallographic reference structure is available for direct superposition. "
                "RMSD can only be calculated when verified experimental coordinates are available."
            ),
            "benchmark_passed": False
        }

    rmsd_val = float(rmsd)

    if rmsd_val <= 1.00:
        status = "HIGH_FIDELITY"
        category = "High-Fidelity Match (RMSD ≤ 1.0 Å)"
        color_hex = "#10b981"
        progress_pct = 95
        beginner_desc = (
            f"Close match (RMSD = {rmsd_val:.2f} Å). The computer's predicted shape is nearly identical to "
            "the experimentally resolved crystal structure."
        )
        advanced_desc = (
            f"Heavy-atom RMSD of {rmsd_val:.2f} Å is within the strict 1.0 Å sub-angstrom reproduction boundary. "
            "Recaptures primary orientation and functional core placement."
        )
        passed = True
    elif rmsd_val <= 2.00:
        status = "BENCHMARK_PASS"
        category = "Benchmark Reproduction (RMSD 1.0 - 2.0 Å)"
        color_hex = "#f59e0b"
        progress_pct = 65
        beginner_desc = (
            f"Good match (RMSD = {rmsd_val:.2f} Å). The predicted pose fits the 2.0 Å standard commonly used "
            "in scientific studies to confirm docking accuracy."
        )
        advanced_desc = (
            f"Heavy-atom RMSD of {rmsd_val:.2f} Å satisfies the standard ≤ 2.0 Å pose-reproduction benchmark "
            "commonly cited in computational chemistry literature."
        )
        passed = True
    else:
        status = "DIVERGENT"
        category = "Divergent Pose (RMSD > 2.0 Å)"
        color_hex = "#ef4444"
        progress_pct = 20
        beginner_desc = (
            f"Divergent position (RMSD = {rmsd_val:.2f} Å). The predicted pose deviates from the experimental "
            "crystal position by more than 2.0 Å."
        )
        advanced_desc = (
            f"Heavy-atom RMSD of {rmsd_val:.2f} Å exceeds the 2.0 Å threshold, indicating an alternative binding "
            "mode or misorientation in the search space."
        )
        passed = False

    return {
        "status": status,
        "category": category,
        "rmsd": rmsd_val,
        "color_hex": color_hex,
        "progress_pct": progress_pct,
        "explanation": beginner_desc if mode.lower() == "beginner" else advanced_desc,
        "benchmark_passed": passed
    }


def classify_egfr_gatekeeper_steric_overlap(
    distance: Optional[float] = None,
    protein_atom_element: str = "C",
    ligand_atom_element: str = "C",
    overlap_tolerance: float = 0.35,
    mode: str = "beginner",
    **kwargs
) -> Dict[str, Any]:
    """
    Evaluate steric overlap with EGFR gatekeeper residue 790 (Thr 790 vs Met 790)
    using interatomic distance and element-specific van der Waals radii sums.
    """
    if distance is None or distance <= 0 or not isinstance(distance, (int, float)):
        return {
            "status": "NO_PROXIMITY",
            "category": "No proximal gatekeeper contact",
            "distance": None,
            "vdw_sum": None,
            "overlap": None,
            "color_hex": "#6b7280",
            "explanation": "No atom-to-atom contact detected with gatekeeper residue 790 within the analyzed sphere."
        }

    dist_val = float(distance)
    r1 = get_vdw_radius(protein_atom_element)
    r2 = get_vdw_radius(ligand_atom_element)
    vdw_sum = r1 + r2
    overlap = vdw_sum - dist_val  # Positive value means atoms encroach closer than their vdW sum

    if overlap > overlap_tolerance:
        status = "STERIC_OVERLAP"
        category = f"Potential Steric Overlap ({dist_val:.2f} Å vs vdW sum {vdw_sum:.2f} Å)"
        color_hex = "#ef4444"
        beginner_desc = (
            f"Crowded contact ({dist_val:.2f} Å). The drug and the gatekeeper residue are closer than their natural "
            f"atomic sizes (vdW sum = {vdw_sum:.2f} Å). In T790M, this crowding pushes the drug out, allowing cellular ATP to bind instead."
        )
        advanced_desc = (
            f"Interatomic distance ({dist_val:.2f} Å) shows significant van der Waals overlap ({overlap:+.2f} Å > {overlap_tolerance:.2f} Å tolerance) "
            f"with gatekeeper Met 790. Explains drug resistance to 1st-generation reversible inhibitors."
        )
    elif overlap >= -0.30:
        status = "CLOSE_CONTACT"
        category = f"Close van der Waals Contact ({dist_val:.2f} Å vs vdW sum {vdw_sum:.2f} Å)"
        color_hex = "#f59e0b"
        beginner_desc = (
            f"Close fit ({dist_val:.2f} Å). The drug sits right against the gatekeeper residue near its atomic surface boundary."
        )
        advanced_desc = (
            f"Distance of {dist_val:.2f} Å is within the contact envelope (vdW sum = {vdw_sum:.2f} Å, overlap {overlap:+.2f} Å). "
            "Indicates tight pocket packing without severe steric clash."
        )
    else:
        status = "CLEARANCE"
        category = f"Steric Clearance ({dist_val:.2f} Å > vdW sum {vdw_sum:.2f} Å)"
        color_hex = "#10b981"
        beginner_desc = (
            f"Adequate clearance ({dist_val:.2f} Å). There is sufficient space around residue 790, allowing the drug to sit comfortably in the pocket."
        )
        advanced_desc = (
            f"Distance of {dist_val:.2f} Å exceeds the van der Waals sum ({vdw_sum:.2f} Å) with negative overlap ({overlap:+.2f} Å). "
            "No steric hindrance with gatekeeper residue."
        )

    return {
        "status": status,
        "category": category,
        "distance": dist_val,
        "vdw_sum": round(vdw_sum, 2),
        "overlap": round(overlap, 2),
        "color_hex": color_hex,
        "explanation": beginner_desc if mode.lower() == "beginner" else advanced_desc
    }
