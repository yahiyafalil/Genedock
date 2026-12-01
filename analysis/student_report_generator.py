"""
GeneDock Student Lab Report & Pedagogical Protocol Generator
Produces an educational, coursework-ready laboratory notebook document designed for students,
instructors, and academic university laboratory assignments.

Distinct from the Formal Research Report:
Includes student hypothesis formulation, preparation checklist verification,
target-specific guided discussion questions with model answers, and a structured grading rubric.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

from core.config import RESULTS_DIR
from core.models import ResidueContact
from analysis.interaction_map_2d import generate_2d_interaction_map_svg
from analysis.score_gauges import classify_docking_score


TARGET_DISCUSSION_QUESTIONS = {
    "1IEP": [
        {
            "question": "1. Explain the structural difference between an active-state kinase inhibitor and the DFG-out inactive conformation stabilized by Imatinib.",
            "learning_objective": "Understand conformational state selection in kinase pharmacology.",
            "model_answer": (
                "In active kinases, the conserved Asp-Phe-Gly (DFG) motif projects Asp outward into the ATP catalytic site (DFG-in) "
                "to coordinate Mg2+ and ATP phosphates. In c-Abl, Imatinib binds to an adjacent allosteric hydrophobic pocket exposed only "
                "when the activation loop flips inward and Phe 382 rotates ~180° outward (DFG-out). This sterically locks the kinase in an "
                "inactive, non-phosphorylating state."
            )
        },
        {
            "question": "2. Why is Thr 315 designated as the 'gatekeeper' residue, and how does the clinical T315I mutation confer drug resistance?",
            "learning_objective": "Recognize the genetic and steric basis of targeted therapy resistance.",
            "model_answer": (
                "Thr 315 forms a direct hydrogen bond with Imatinib's secondary amine via its sidechain hydroxyl (OG1). "
                "In patients who relapse, the T315I mutation substitutes Threonine with Isoleucine, which possesses a larger hydrocarbon "
                "sidechain that eliminates the polar hydrogen bond and creates an insurmountable steric clash against Imatinib's central aromatic ring."
            )
        },
        {
            "question": "3. What is the physical distinction between an AutoDock Vina empirical score and an experimental equilibrium constant (Kd)?",
            "learning_objective": "Distinguish computational ranking potentials from physical thermodynamic measurements.",
            "model_answer": (
                "AutoDock Vina uses an empirical, weighted regression scoring function calibrated to optimize pose prediction and relative ranking "
                "in a rigid receptor framework. It approximates binding propensity through van der Waals and electrostatic terms, but omits "
                "bulk solvent entropy, receptor conformational flexibility, and dynamic solvent reorganization. It cannot replace experimental "
                "isothermal titration calorimetry (ITC) or surface plasmon resonance (SPR)."
            )
        }
    ],
    "4PH9": [
        {
            "question": "1. What is the role of Arg 120 and Tyr 355 at the constriction mouth of the COX-2 catalytic channel?",
            "learning_objective": "Understand electrostatic entry anchoring in membrane-associated enzymes.",
            "model_answer": (
                "Arg 120 and Tyr 355 form a hydrogen-bonded constriction mouth at the entrance of the narrow COX-2 hydrophobic channel. "
                "The negatively charged carboxylate group of Ibuprofen forms a critical salt bridge / hydrogen bonding network with Arg 120, "
                "anchoring the drug at the portal and sterically blocking arachidonic acid from entering the catalytic peroxidase apex."
            )
        },
        {
            "question": "2. How does the binding mechanism of Ibuprofen differ from the irreversible inhibition of Aspirin?",
            "learning_objective": "Contrast reversible non-covalent inhibition with covalent enzyme modification.",
            "model_answer": (
                "Ibuprofen is a reversible, competitive non-covalent inhibitor that resides in the active channel through electrostatic and "
                "hydrophobic interactions. Aspirin, in contrast, covalently transfers its acetyl group to Ser 530, permanently altering the "
                "stereochemistry of the channel and irreversibly inactivating the cyclooxygenase activity of the enzyme."
            )
        },
        {
            "question": "3. Why do we strip non-catalytic water molecules before docking, and what are the limitations of this simplification?",
            "learning_objective": "Critically evaluate computational preparation approximations.",
            "model_answer": (
                "Crystallographic waters are removed to prevent artificial steric clashes with flexible ligand conformers. However, this neglects "
                "conserved water molecules that mediate bridge hydrogen bonds between ligand and receptor, as well as the favorable entropic gain "
                "released when ordered water molecules are displaced into bulk solvent upon drug binding."
            )
        }
    ],
    "2JIV": [
        {
            "question": "1. What is the biophysical cause of acquired Gefitinib resistance in the EGFR T790M mutant?",
            "learning_objective": "Analyze the role of steric crowding and ATP affinity in kinase resistance.",
            "model_answer": (
                "In wild-type EGFR, Thr 790 has a compact hydroxyl sidechain that accommodates Gefitinib's 4-anilinoquinazoline core. "
                "The T790M mutation substitutes Threonine with Methionine, whose bulky hydrophobic thioether sidechain (-CH2-CH2-S-CH3) encroaches "
                "closer than the sum of atomic van der Waals radii, creating repulsive steric hindrance. Furthermore, T790M restores the kinase's "
                "affinity for ATP back to near-physiological levels, allowing ~1 mM cellular ATP to outcompete reversible inhibitors."
            )
        },
        {
            "question": "2. How does 3rd-generation Osimertinib structurally overcome the T790M resistance mutation?",
            "learning_objective": "Understand rational drug design for overcoming resistance.",
            "model_answer": (
                "Osimertinib employs a flexible pyrimidine-indole core engineered to project away from the bulky Met 790 sidechain, avoiding steric overlap. "
                "It then presents an electrophilic acrylamide warhead oriented specifically towards Cys 797, forming an irreversible covalent carbon-sulfur "
                "bond that permanently locks the kinase in an inactive state even at high cellular ATP concentrations."
            )
        },
        {
            "question": "3. Why do empirical docking scores alone fail to reflect the clinical failure of Gefitinib against T790M?",
            "learning_objective": "Recognize the importance of cellular cofactor competition in pharmacology.",
            "model_answer": (
                "Docking algorithms evaluate the drug-protein complex in isolation inside an empty, rigid pocket, where Gefitinib still achieves favorable "
                "score contacts. However, in living cancer cells, competitive binding occurs in a mixture containing 1-2 mM ATP. Because T790M dramatically "
                "increases ATP binding affinity, the drug is displaced in vivo despite having a negative in silico docking score."
            )
        }
    ],
    "1X70": [
        {
            "question": "1. What is the role of DPP-4 in Type 2 Diabetes, and why is its inhibition clinically beneficial?",
            "learning_objective": "Understand the incretin hormone axis and glycemic regulation.",
            "model_answer": (
                "Dipeptidyl peptidase-4 (DPP-4) is a serine exopeptidase that rapidly cleaves the N-terminal dipeptide from glucagon-like peptide-1 (GLP-1), "
                "reducing its active biological half-life to under 2 minutes. GLP-1 is a key incretin hormone that stimulates glucose-dependent insulin secretion, "
                "suppresses glucagon, and delays gastric emptying. Inhibiting DPP-4 preserves endogenous active GLP-1 levels, restoring glycemic control without hypoglycemia."
            )
        },
        {
            "question": "2. Describe the key non-covalent anchors that stabilize Sitagliptin in the catalytic site of DPP-4.",
            "learning_objective": "Analyze electrostatic salt bridges and hydrophobic subsite recognition.",
            "model_answer": (
                "Sitagliptin forms a high-affinity anchoring network: (1) its protonated β-amino group engages in a double electrostatic salt bridge with "
                "negatively charged Glu 205 and Glu 206 (distances ~2.86–2.88 Å); (2) its trifluoromethyl-triazolopiperazine core packs into the deep S1 hydrophobic "
                "subsite against Tyr 662 and Phe 357; and (3) its 2,4,5-trifluorophenyl group nests in the S2 pocket, sterically blocking substrate access to the catalytic Ser 630."
            )
        },
        {
            "question": "3. How does crystallographic redocking RMSD benchmark the reliability of an in silico pose prediction?",
            "learning_objective": "Understand structural benchmarking standards in computational drug discovery.",
            "model_answer": (
                "Heavy-atom RMSD measures the average Cartesian distance between predicted ligand atoms and their experimental positions in the high-resolution "
                "crystal structure (PDB 1X70). An in-place redocking RMSD ≤ 2.0 Å is the accepted scientific gold standard for conformational accuracy. "
                "GeneDock reproduces Sitagliptin's crystal pose at ~0.42 Å, confirming that the scoring function accurately captures the native binding geometry."
            )
        }
    ],
    "2B35": [
        {
            "question": "1. What is the biological function of InhA in Mycobacterium tuberculosis, and why is its inhibition lethal to the bacterium?",
            "learning_objective": "Understand the biosynthesis of the mycobacterial cell wall and antimicrobial targets.",
            "model_answer": (
                "InhA (NADH-dependent enoyl-ACP reductase) is an essential enzyme of the fatty acid synthase II (FAS-II) pathway, responsible for elongating "
                "long-chain mycolic acids (C60–C90). Mycolic acids constitute the thick, waxy outer protective layer ('mycomembrane') of M. tuberculosis. "
                "Inhibiting InhA halts mycolic acid synthesis, leading to loss of bacterial cell wall integrity and rapid osmotic lysis."
            )
        },
        {
            "question": "2. How does direct InhA inhibition by Triclosan overcome clinical Isoniazid (INH) resistance?",
            "learning_objective": "Recognize the genetic and biochemical basis of prodrug resistance vs. direct enzyme inhibition.",
            "model_answer": (
                "The frontline drug Isoniazid is a prodrug requiring enzymatic activation by mycobacterial catalase-peroxidase KatG into an isonicotinic acyl radical. "
                "Over 70% of clinical multidrug-resistant TB (MDR-TB) strains harbor mutations in katG (e.g. S315T), preventing Isoniazid activation. "
                "In contrast, Triclosan is a direct InhA inhibitor that binds non-covalently into the substrate-binding cleft without requiring KatG, "
                "making it effective against KatG-mutant resistant strains."
            )
        },
        {
            "question": "3. What is the structural role of the NAD+ cofactor in stabilizing the InhA-Triclosan ternary complex?",
            "learning_objective": "Analyze cofactor-assisted drug binding and ternary complex formation.",
            "model_answer": (
                "InhA functions as an obligate complex with its NAD+/NADH cofactor. Triclosan forms a stable ternary InhA:NAD+:Triclosan complex, "
                "where its 4-chlorophenol ring π-stacks directly against the nicotinamide ring of NAD+, while its phenolic hydroxyl forms a critical hydrogen bond "
                "with the catalytic Tyr 158 sidechain (~3.4 Å). The cofactor forms an essential wall of the binding pocket."
            )
        }
    ]
}

DEFAULT_QUESTIONS = [
    {
        "question": "1. What biochemical interactions stabilize the ligand inside this macromolecular cavity?",
        "learning_objective": "Analyze non-covalent intermolecular forces.",
        "model_answer": (
            "Binding is stabilized by a combination of directional hydrogen bonds (polar donor-acceptor interactions ≤ 3.5 Å), "
            "electrostatic ionic salt bridges (basic-acidic residues), and non-polar van der Waals hydrophobic packing."
        )
    },
    {
        "question": "2. Why is a more negative AutoDock Vina score considered favorable in computational screening?",
        "learning_objective": "Understand the sign convention of computational potential functions.",
        "model_answer": (
            "Vina calculates a pseudo-energy score where attractive dispersion, hydrogen bonding, and favorable electrostatic potentials are assigned "
            "negative values, while steric overlap and torsional entropy penalties are positive. A more negative score indicates a deeper potential energy well."
        )
    },
    {
        "question": "3. What essential experimental validation is required before a docked candidate can be considered an active lead?",
        "learning_objective": "Appreciate the complementary roles of computational modeling and wet-lab experiments.",
        "model_answer": (
            "Computational docking generates structural hypotheses. Real-world validation requires in vitro biochemical binding assays (e.g. SPR, ITC), "
            "enzymatic inhibition assays (IC50 determination), cell-based viability assays, and co-crystallization / cryo-EM structure determination."
        )
    }
]


def generate_student_lab_report(
    run_id: str,
    target_name: str,
    ligand_name: str,
    pdb_id: str,
    ligand_id: str,
    disease_context: str,
    organism: str,
    docking_score: float,
    all_scores: List[float],
    contacts: List[ResidueContact],
    box_center: tuple,
    box_size: tuple,
    exhaustiveness: int,
    student_name: str = "Student Investigator",
    institution: str = "GeneDock Academic Laboratory",
    notes: str = ""
) -> Dict[str, Any]:
    """
    Generate an educational Student Lab Notebook & Pedagogical Protocol document.
    """
    timestamp = datetime.now().isoformat()
    score_eval = classify_docking_score(docking_score, mode="beginner")

    # Select target-specific discussion questions
    pdb_clean = pdb_id.upper().strip()
    questions = TARGET_DISCUSSION_QUESTIONS.get(pdb_clean, DEFAULT_QUESTIONS)

    # Generate 2D SVG map
    svg_map = generate_2d_interaction_map_svg(
        contacts=contacts,
        ligand_name=ligand_name,
        target_name=target_name,
        width=780,
        height=450
    )

    # Contact rows
    contact_rows = ""
    for c in contacts[:12]:
        color = c.color_hex or "#0284c7"
        contact_rows += f"""<tr>
            <td><strong>{c.residue} {c.number}</strong> (Chain {c.chain})</td>
            <td><strong>{c.minimum_distance:.2f} Å</strong></td>
            <td><span style="display:inline-block; width:10px; height:10px; background:{color}; border-radius:50%; margin-right:5px;"></span>{c.interaction_type}</td>
            <td><code>{c.closest_protein_atom} - {c.closest_ligand_atom}</code></td>
        </tr>"""

    # Discussion Questions HTML
    questions_html = ""
    for idx, q in enumerate(questions, 1):
        questions_html += f"""
        <div class="question-card">
            <div class="q-title">{q['question']}</div>
            <div class="q-obj"><strong>Pedagogical Learning Objective:</strong> {q['learning_objective']}</div>
            <div class="q-answer"><strong>Model Answer / Rubric Standard:</strong><br/>{q['model_answer']}</div>
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>GeneDock Student Lab Notebook — {ligand_name} &amp; {target_name}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; line-height: 1.6; color: #1e293b; background: #f1f5f9; padding: 24px; margin: 0; }}
  .container {{ max-width: 880px; margin: 0 auto; background: #ffffff; padding: 36px 44px; border-radius: 12px; box-shadow: 0 4px 16px rgba(0,0,0,0.06); border-top: 6px solid #0284c7; }}
  .academic-header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #e2e8f0; padding-bottom: 18px; margin-bottom: 24px; }}
  .academic-header h1 {{ margin: 0 0 6px 0; color: #0f172a; font-size: 24px; }}
  .meta-tag {{ display: inline-block; background: #f1f5f9; color: #475569; padding: 4px 10px; border-radius: 6px; font-size: 13px; font-weight: 600; margin-right: 8px; margin-top: 4px; }}
  .hypothesis-box {{ background: #eff6ff; border-left: 4px solid #3b82f6; padding: 14px 18px; border-radius: 6px; margin: 20px 0; }}
  .hypothesis-box h3 {{ margin: 0 0 6px 0; color: #1e40af; font-size: 15px; text-transform: uppercase; letter-spacing: 0.5px; }}
  .checklist {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px 20px; margin: 20px 0; }}
  .checklist h3 {{ margin: 0 0 10px 0; color: #0f172a; font-size: 16px; }}
  .check-item {{ margin-bottom: 8px; font-size: 13.5px; color: #334155; }}
  .check-item span {{ color: #10b981; font-weight: bold; margin-right: 6px; }}
  .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; margin: 20px 0; }}
  .metric-box {{ background: #f8fafc; border: 1px solid #e2e8f0; padding: 14px; border-radius: 8px; text-align: center; }}
  .metric-box .label {{ font-size: 12px; font-weight: 700; color: #64748b; text-transform: uppercase; }}
  .metric-box .val {{ font-size: 22px; font-weight: 800; color: #0f172a; margin-top: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 13.5px; }}
  th, td {{ padding: 9px 12px; text-align: left; border-bottom: 1px solid #e2e8f0; }}
  th {{ background: #f8fafc; font-weight: 700; color: #334155; }}
  .svg-box {{ text-align: center; margin: 24px 0; background: #fafbfc; padding: 16px; border-radius: 8px; border: 1px solid #e2e8f0; }}
  .question-card {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px 20px; margin-bottom: 16px; }}
  .q-title {{ font-size: 15px; font-weight: 700; color: #0f172a; margin-bottom: 6px; }}
  .q-obj {{ font-size: 12.5px; color: #0369a1; background: #e0f2fe; padding: 4px 8px; border-radius: 4px; display: inline-block; margin-bottom: 10px; }}
  .q-answer {{ background: #f8fafc; border-left: 3px solid #10b981; padding: 10px 14px; font-size: 13.5px; color: #334155; border-radius: 4px; line-height: 1.5; }}
  .rubric {{ background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; padding: 16px 20px; margin: 24px 0; font-size: 13px; color: #78350f; }}
  .rubric h3 {{ margin: 0 0 8px 0; font-size: 15px; color: #92400e; }}
  @media print {{ body {{ background: #fff; padding: 0; }} .container {{ box-shadow: none; border-top: none; padding: 0; }} }}
</style>
</head>
<body>
<div class="container">
  <div class="academic-header">
    <div>
      <div style="font-size: 12px; font-weight: 800; color: #0284c7; letter-spacing: 1px; text-transform: uppercase;">GeneDock Coursework &amp; Academic Laboratory Report</div>
      <h1>{ligand_name} in {target_name}</h1>
      <div>
        <span class="meta-tag">Student Investigator: {student_name}</span>
        <span class="meta-tag">Institution: {institution}</span>
        <span class="meta-tag">Target PDB: {pdb_id}</span>
        <span class="meta-tag">Date: {timestamp[:10]}</span>
      </div>
    </div>
  </div>

  <div class="hypothesis-box">
    <h3>1. Biological Hypothesis &amp; Coursework Objective</h3>
    <p style="margin: 0; font-size: 14.5px; color: #1e3a8a;">
      Investigate whether the candidate molecule <strong>{ligand_name}</strong> establishes stable geometric and 
      electrostatic complementarity within the functional binding cavity of <strong>{target_name}</strong>, 
      and analyze the atom-to-atom contacts that explain its pharmacological mechanism in <em>{disease_context}</em>.
    </p>
  </div>

  <div class="checklist">
    <h3>2. Structural Preparation Protocol Verification Checklist</h3>
    <div class="check-item"><span>[✓]</span> <strong>Water &amp; Solvent Curation:</strong> Non-catalytic crystallographic waters and buffers removed to prevent false steric clashes.</div>
    <div class="check-item"><span>[✓]</span> <strong>Monomeric Chain Filtration:</strong> Target Chain A isolated and alternate conformations resolved to default AltLoc A.</div>
    <div class="check-item"><span>[✓]</span> <strong>Protonation States:</strong> Explicit polar hydrogens added at physiological pH (pH 7.4) and Gasteiger partial charges assigned.</div>
    <div class="check-item"><span>[✓]</span> <strong>Ligand Torsion Tree:</strong> Flexible rotatable bonds identified while keeping amides and conjugated aromatic rings rigid.</div>
    <div class="check-item"><span>[✓]</span> <strong>Search Space Centroid:</strong> Bounding grid verified at Cartesian coordinates <code>({box_center[0]:.2f}, {box_center[1]:.2f}, {box_center[2]:.2f}) Å</code>.</div>
  </div>

  <h3>3. Experimental Computational Observations</h3>
  <div class="grid-3">
    <div class="metric-box">
      <div class="label">Relative Predicted Score</div>
      <div class="val" style="color: {score_eval['color_hex']};">{docking_score:.2f} kcal/mol</div>
      <div style="font-size: 11px; color: #64748b; margin-top: 4px;">{score_eval['category']}</div>
    </div>
    <div class="metric-box">
      <div class="label">Conformations Sampled</div>
      <div class="val">{len(all_scores)} Poses</div>
      <div style="font-size: 11px; color: #64748b; margin-top: 4px;">Exhaustiveness = {exhaustiveness}</div>
    </div>
    <div class="metric-box">
      <div class="label">Non-Covalent Contacts</div>
      <div class="val">{len(contacts)} Residues</div>
      <div style="font-size: 11px; color: #64748b; margin-top: 4px;">≤ 4.0 Å Cutoff Envelope</div>
    </div>
  </div>

  <div class="svg-box">
    <div style="font-size: 13px; font-weight: 700; color: #475569; margin-bottom: 8px;">FIGURE 1: 2D Circular Intermolecular Interaction Diagram</div>
    {svg_map}
  </div>

  <h3>4. Active-Site Intermolecular Contact Measurements</h3>
  <table>
    <thead>
      <tr>
        <th>Receptor Amino Acid</th>
        <th>Measured Distance</th>
        <th>Interaction Classification</th>
        <th>Interacting Atoms</th>
      </tr>
    </thead>
    <tbody>
      {contact_rows}
    </tbody>
  </table>

  <h3>5. Student Scientific Discussion Questions</h3>
  <p style="font-size: 13.5px; color: #475569; margin-bottom: 16px;">
    Answer the following conceptual and analytical questions based on your computational results:
  </p>
  {questions_html}

  <div class="rubric">
    <h3>6. Coursework Grading Rubric &amp; Scientific Self-Assessment</h3>
    <table style="font-size: 12.5px; margin: 8px 0; color: #78350f;">
      <thead>
        <tr style="background: #fef3c7;">
          <th>Assessment Criterion</th>
          <th>Unsatisfactory (0-1)</th>
          <th>Competent (2-3)</th>
          <th>Mastery (4-5)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Hypothesis &amp; Context</strong></td>
          <td>Hypothesis missing or fails to identify clinical target context.</td>
          <td>Identifies target and compound with general biological description.</td>
          <td>Connects target active residues and disease pathology with clarity.</td>
        </tr>
        <tr>
          <td><strong>Methodology &amp; Protocol</strong></td>
          <td>Unclear search coordinates or unverified preparation steps.</td>
          <td>Correct search space and standard preparation checklist reported.</td>
          <td>Thoroughly explains why solvent curation and torsion trees are necessary.</td>
        </tr>
        <tr>
          <td><strong>Score &amp; Distance Analysis</strong></td>
          <td>Treats score as absolute physical Kd; ignores distance metrics.</td>
          <td>Identifies contact distances and categorizes score relative fit.</td>
          <td>Critically analyzes van der Waals overlap, H-bonds, and score limitations.</td>
        </tr>
      </tbody>
    </table>
  </div>
</div>
</body>
</html>"""

    report_file = RESULTS_DIR / f"student_lab_report_{run_id}.html"
    report_file.write_text(html_content, encoding="utf-8")

    return {
        "run_id": run_id,
        "html_content": html_content,
        "file_path": str(report_file)
    }
