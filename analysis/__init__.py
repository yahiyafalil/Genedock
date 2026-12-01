"""
GeneDock Analysis Package
"""
from analysis.interactions import (
    analyze_interactions,
    contacts_to_dataframe,
    extract_protein_heavy_atoms,
    extract_pdbqt_ligand_atoms,
    extract_single_pose_pdbqt,
    INTERACTION_COLORS,
)
from analysis.rmsd import (
    load_reference_molecule,
    calculate_rmsd_between_mols,
    evaluate_docking_poses_rmsd,
)
from analysis.visualizer import (
    create_where_view_html,
    create_how_view_html,
    create_search_box_preview_html,
    inject_camera_preset_toolbar,
    ELEMENT_LEGEND_HTML,
    INTERACTION_LEGEND_HTML,
    WHERE_LEGEND_HTML,
)
from analysis.interaction_map_2d import generate_2d_interaction_map_svg
from analysis.report_generator import generate_experiment_report, generate_experiment_html_report
from analysis.workflow_benchmark import (
    run_pipeline_timing_benchmark,
    get_conventional_workflow_audit,
    get_benchmark_comparison_summary,
)
from analysis.score_gauges import (
    classify_docking_score,
    classify_rmsd_validation,
    classify_egfr_gatekeeper_steric_overlap,
    DEFAULT_STRONG_SCORE_THRESHOLD,
    DEFAULT_MODERATE_SCORE_THRESHOLD,
)

__all__ = [
    "analyze_interactions",
    "contacts_to_dataframe",
    "extract_protein_heavy_atoms",
    "extract_pdbqt_ligand_atoms",
    "extract_single_pose_pdbqt",
    "load_reference_molecule",
    "calculate_rmsd_between_mols",
    "evaluate_docking_poses_rmsd",
    "create_where_view_html",
    "create_how_view_html",
    "create_search_box_preview_html",
    "ELEMENT_LEGEND_HTML",
    "INTERACTION_LEGEND_HTML",
    "WHERE_LEGEND_HTML",
    "generate_2d_interaction_map_svg",
    "generate_experiment_report",
    "generate_experiment_html_report",
    "run_pipeline_timing_benchmark",
    "get_conventional_workflow_audit",
    "get_benchmark_comparison_summary",
    "classify_docking_score",
    "classify_rmsd_validation",
    "classify_egfr_gatekeeper_steric_overlap",
    "DEFAULT_STRONG_SCORE_THRESHOLD",
    "DEFAULT_MODERATE_SCORE_THRESHOLD",
    "INTERACTION_COLORS",
]
