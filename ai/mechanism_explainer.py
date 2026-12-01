"""
GeneDock Pharmacological & Biological Mechanism Explainer
Synthesizes the 'WHY does it bind?' pillar, connecting observed docking poses and contacts
to established biochemistry, pharmacology, and disease mechanisms.
"""

from typing import Dict, Any, List, Optional
from core.models import ResidueContact


KNOWN_TARGET_MECHANISMS = {
    "c-abl": {
        "target_full_name": "c-Abl Tyrosine Kinase Domain",
        "organism": "Homo sapiens",
        "normal_function": (
            "c-Abl is an intracellular non-receptor tyrosine kinase that regulates cell cycle progression, "
            "DNA damage response, and cell morphology. Its catalytic activity is tightly autoinhibited in healthy cells."
        ),
        "disease_context": (
            "In Chronic Myeloid Leukemia (CML), a chromosomal translocation t(9;22) fuses BCR with ABL1, "
            "locking the kinase domain in a constitutively active state that drives malignant white blood cell proliferation."
        ),
        "drug_name": "Imatinib (STI-571 / Gleevec)",
        "drug_class": "Type II Tyrosine Kinase Inhibitor",
        "mechanism_of_action": (
            "Imatinib selectively binds the ATP-binding site of the kinase domain when it adopts the inactive 'DFG-out' conformation. "
            "By locking c-Abl in this inactive state, imatinib prevents ATP binding and blocks the phosphorylation of downstream oncogenic signaling proteins."
        ),
        "key_residue_roles": {
            381: "ASP 381 is the aspartate of the conserved DFG motif (Asp-Phe-Gly). Its flip to the 'out' conformation creates the hydrophobic pocket that accommodates imatinib.",
            315: "THR 315 is the critical 'gatekeeper' residue. Its sidechain hydroxyl forms a crucial hydrogen bond with imatinib's secondary amine. Mutation to bulky Isoleucine (T315I) causes clinical resistance by steric collision and loss of this H-bond.",
            286: "GLU 286 is a conserved catalytic glutamate from the αC-helix that forms a strong hydrogen-bonding network with the ligand's amide group.",
            318: "MET 318 is in the kinase hinge region, forming backbone contacts mimicking the natural adenine ring of ATP."
        },
        "references": [
            {"citation": "Schindler T. et al. Structural mechanism for STI-571 inhibition of abelson tyrosine kinase. Science 2000;289:1938-1942.", "doi": "10.1126/science.289.5486.1938", "url": "https://www.rcsb.org/structure/1IEP"},
            {"citation": "Druker B.J. et al. Efficacy and safety of a specific inhibitor of the BCR-ABL tyrosine kinase in chronic myeloid leukemia. N Engl J Med 2001;344:1031-1037.", "url": "https://pubmed.ncbi.nlm.nih.gov/11287959/"}
        ]
    },
    "egfr": {
        "target_full_name": "Epidermal Growth Factor Receptor (EGFR / ErbB-1)",
        "organism": "Homo sapiens",
        "normal_function": (
            "EGFR is a transmembrane receptor tyrosine kinase activated by growth factors (such as EGF and TGF-alpha). "
            "It activates the MAPK and PI3K/Akt pathways to stimulate cell growth and survival."
        ),
        "disease_context": (
            "Activating kinase domain mutations (such as L858R or exon 19 deletions) in Non-Small Cell Lung Cancer (NSCLC) "
            "drive continuous cell survival. However, prolonged therapy often induces the secondary resistance mutation T790M."
        ),
        "drug_name": "Gefitinib (Iressa)",
        "drug_class": "1st-Generation Reversible EGFR Tyrosine Kinase Inhibitor",
        "mechanism_of_action": (
            "Gefitinib competitively occupies the ATP-binding pocket of EGFR, preventing autophosphorylation and tumor proliferation. "
            "In the presence of the T790M mutation, its binding affinity is severely compromised."
        ),
        "key_residue_roles": {
            790: "MET 790 is the gatekeeper residue in the T790M mutant. Substitution of threonine with bulky methionine creates steric clashes and restores high affinity for cellular ATP, producing drug resistance.",
            745: "LYS 745 is a conserved catalytic lysine that coordinates the ATP alpha/beta phosphates and stabilizes the quinazoline core.",
            855: "ASP 855 is the catalytic aspartate of the DFG motif in the activation loop.",
            797: "CYS 797 is the nucleophilic cysteine lining the ATP cleft. In 3rd-generation inhibitors like Osimertinib, its thiol group undergoes an irreversible covalent Michael addition, permanently locking the kinase inactive."
        },
        "references": [
            {"citation": "Yun C.H. et al. The T790M mutation in EGFR kinase causes drug resistance by increasing the affinity for ATP. Proc Natl Acad Sci USA 2008;105:2070-2075.", "doi": "10.1073/pnas.0709662105", "url": "https://www.rcsb.org/structure/2JIV"},
            {"citation": "Pao W. et al. Acquired resistance of lung adenocarcinomas to gefitinib or erlotinib is associated with a second mutation in the EGFR kinase domain. PLoS Med 2005;2:e73.", "url": "https://pubmed.ncbi.nlm.nih.gov/15737014/"}
        ]
    },
    "cox-2": {
        "target_full_name": "Cyclooxygenase-2 (COX-2 / Prostaglandin G/H Synthase 2)",
        "organism": "Mus musculus / Homo sapiens",
        "normal_function": (
            "COX-2 is an inducible homodimeric hemoprotein that catalyzes the two-step conversion of arachidonic acid to "
            "prostaglandin H2 (PGH2), the metabolic precursor for pro-inflammatory prostanoids."
        ),
        "disease_context": (
            "COX-2 expression is rapidly upregulated in response to inflammatory cytokines, tissue injury, and pain, "
            "leading to excessive prostaglandin E2 (PGE2) synthesis that causes erythema, edema, and hyperalgesia."
        ),
        "drug_name": "Ibuprofen (Advil / Motrin)",
        "drug_class": "Non-Selective Non-Steroidal Anti-Inflammatory Drug (NSAID)",
        "mechanism_of_action": (
            "Ibuprofen enters the hydrophobic substrate channel of the cyclooxygenase active site, competitively blocking "
            "arachidonic acid from reaching the catalytic Tyr385 radical, thereby suppressing prostaglandin biosynthesis."
        ),
        "key_residue_roles": {
            120: "ARG 120 sits at the constriction of the hydrophobic channel entrance, providing a critical positively charged guanidinium group that forms a salt bridge / H-bond with ibuprofen's carboxylate.",
            355: "TYR 355 pairs with Arg120 to form the hydrogen-bonding constriction network that caps the catalytic channel.",
            530: "SER 530 is located near the apex of the hydrophobic channel (the site covalently acetylated by aspirin). Ibuprofen's hydrophobic isobutyl group packs against nearby residues near Ser530."
        },
        "references": [
            {"citation": "Orlando B.J. & Malkowski M.G. Substrate-induced conformational changes in human cyclooxygenase-2. J Biol Chem 2014;289:33869-33882.", "doi": "10.1074/jbc.M114.604629", "url": "https://www.rcsb.org/structure/4PH9"},
            {"citation": "Vane J.R. Inhibition of prostaglandin synthesis as a mechanism of action for aspirin-like drugs. Nat New Biol 1971;231:232-235.", "url": "https://pubmed.ncbi.nlm.nih.gov/5284360/"}
        ]
    },
    "malaria": {
        "target_full_name": "P. falciparum Dihydrofolate Reductase-Thymidylate Synthase (PfDHFR-TS)",
        "organism": "Plasmodium falciparum",
        "normal_function": (
            "PfDHFR-TS is an essential bifunctional enzyme in the parasite's de novo folate biosynthesis pathway. "
            "It reduces 7,8-dihydrofolate to tetrahydrofolate (THF), supplying required one-carbon methyl units for thymidylate (dTMP) synthesis and rapid DNA duplication."
        ),
        "disease_context": (
            "During the intraerythrocytic cycle of Malaria, single-celled Plasmodium falciparum multiplies exponentially inside human red blood cells, "
            "bursting erythrocytes every 48 hours to trigger the cyclical spikes of shivering fever, severe hemolytic anemia, and microvascular occlusion."
        ),
        "drug_name": "WR99210",
        "drug_class": "Next-Generation Flexible Bicyclic Antifolate",
        "mechanism_of_action": (
            "WR99210 competitively occupies the catalytic folate cleft of PfDHFR. While standard Pyrimethamine fails when parasites acquire the Ser108Asn mutation "
            "due to steric clash with the bulky asparagine sidechain, WR99210 possesses a flexible 3-carbon trichlorophenoxypropyl linker that bends around Asn 108. "
            "It anchors tightly into catalytic Asp 54 via a strong ionic salt bridge (2.74 Å) and forms a clamp with Ile 14 (2.98 Å), starving the parasite's DNA engine."
        ),
        "key_residue_roles": {
            54: "ASP 54 is the critical catalytic carboxylate anchor. It forms an unbreakable ionic salt bridge and strong hydrogen bond (2.74 Å) with the protonated triazine ring.",
            14: "ILE 14 forms a vital backbone amide hydrogen bond (2.98 Å) with the diamino heterocycle, acting as the primary folate pocket clamping element.",
            58: "PHE 58 forms an aromatic π-π stacking clamp (3.50 Å) against the central heterocyclic ring, stabilizing the inhibitor within the hydrophobic cavity floor.",
            108: "SER/ASN 108 is the clinical resistance switch. Ser108Asn creates a bulky steric barrier that expels pyrimethamine, but WR99210's flexible propyl linker wraps around it.",
            164: "ILE 164 contributes non-polar hydrophobic packing along the upper cavity wall (3.00 Å).",
            119: "LEU 119 lines the deep lipophilic subpocket, engaging the chlorinated aromatic ring in strong van der Waals contacts."
        },
        "references": [
            {"citation": "Yuvaniyama J. et al. Insights into antifolate resistance from malarial DHFR-TS complexes. Nat Struct Biol 2003;10:357-365.", "doi": "10.1038/nsb921", "url": "https://www.rcsb.org/structure/1J3I"},
            {"citation": "Rastelli G. et al. Docking and 3D-QSAR studies on WR99210 derivatives against PfDHFR. J Med Chem 2000;43:740-749.", "url": "https://pubmed.ncbi.nlm.nih.gov/10691696/"}
        ]
    },
    "tuberculosis": {
        "target_full_name": "Mycobacterium tuberculosis Enoyl-ACP Reductase (InhA)",
        "organism": "Mycobacterium tuberculosis",
        "normal_function": (
            "InhA is an essential NADH-dependent enoyl-[acyl-carrier-protein] reductase in the bacterial Fatty Acid Synthase II (FAS-II) pathway, "
            "catalyzing the reduction of long-chain fatty acids required to synthesize the protective, waxy mycolic acid cell wall coat."
        ),
        "disease_context": (
            "Tuberculosis (TB) is a chronic granulomatous pulmonary infection caused by M. tuberculosis. Frontline Isoniazid (INH) is a prodrug requiring "
            "activation by the bacterial KatG catalase-peroxidase enzyme; KatG mutations (e.g. S315T) cause high-level clinical resistance and treatment failure."
        ),
        "drug_name": "Triclosan (TCL) / Direct InhA Inhibitors",
        "drug_class": "Direct Non-Prodrug InhA Inhibitor",
        "mechanism_of_action": (
            "Triclosan is a direct InhA inhibitor that completely bypasses the need for KatG prodrug activation. In the presence of the bound NAD+ cofactor, "
            "Triclosan inserts directly into the fatty acid substrate cleft, forming a crucial hydrogen bond with catalytic Tyr 158 (2.34 Å) and π-stacking with "
            "the NAD+ nicotinamide ring (2.66 Å). This locks InhA in a dead-end ternary complex, shutting down mycolic acid synthesis and lysing the bacterium."
        ),
        "key_residue_roles": {
            158: "TYR 158 is the catalytic dyad tyrosine. Its phenolic hydroxyl forms a strong hydrogen bond (2.34 Å) with the inhibitor's ether/phenolic oxygen, directly blocking hydride transfer.",
            301: "NAD 301 is the bound nicotinamide cofactor. Its pyridinium ring forms parallel π-π stacking contacts (2.66 Å) with the chlorinated phenyl ring of the drug.",
            98: "MET 98 lines the lipophilic substrate binding loop, engaging the halogenated ring in tight van der Waals contacts.",
            149: "PHE 149 lines the deep acyl pocket, stabilizing the hydrophobic core of the inhibitor."
        },
        "references": [
            {"citation": "Kuo M.R. et al. Targeting tuberculosis through inhibition of Enoyl reductase: structural basis. J Biol Chem 2003;278:20851-20859.", "doi": "10.1074/jbc.M212668200", "url": "https://www.rcsb.org/structure/2B35"},
            {"citation": "Rozwarski D.A. et al. Crystal structure of InhA in complex with NADH and triclosan. Science 1999;284:120-123.", "url": "https://pubmed.ncbi.nlm.nih.gov/10102809/"}
        ]
    },
    "diabetes": {
        "target_full_name": "Human Dipeptidyl Peptidase-4 (DPP-4 / CD26)",
        "organism": "Homo sapiens",
        "normal_function": (
            "DPP-4 is an intrinsic cell-surface serine exopeptidase that rapidly cleaves N-terminal dipeptides from incretin hormones, "
            "specifically degrading Glucagon-Like Peptide-1 (GLP-1) and GIP within 2 minutes of postprandial release."
        ),
        "disease_context": (
            "In Type 2 Diabetes Mellitus, impaired beta-cell insulin secretion and insulin resistance produce chronic hyperglycemia. "
            "Rapid degradation of GLP-1 by DPP-4 blunts the physiological incretin effect, preventing adequate insulin release and allowing unsuppressed glucagon secretion."
        ),
        "drug_name": "Sitagliptin (Januvia)",
        "drug_class": "Dipeptidyl Peptidase-4 (DPP-4) Competitive Inhibitor",
        "mechanism_of_action": (
            "Sitagliptin inserts into the catalytic cavity of DPP-4, anchoring its protonated beta-amino group between Glu 205 (2.83 Å) and Glu 206 (2.70 Å) "
            "via a strong double ionic salt bridge. Its trifluoromethyl-triazolopiperazine group packs against Tyr 662 and Phe 357, sterically blocking GLP-1 from reaching "
            "catalytic Ser 630. This extends endogenous active GLP-1 half-life, stimulating glucose-dependent insulin secretion."
        ),
        "key_residue_roles": {
            206: "GLU 206 provides a critical negatively charged carboxylate in the S2 subsite that forms a salt bridge (2.70 Å) with the primary amino group of the drug.",
            205: "GLU 205 acts in synergy with Glu 206 to form a bidentate ionic anchor (2.83 Å) mimicking the natural N-terminus of incretin hormones.",
            662: "TYR 662 forms the aromatic ceiling of the catalytic triad, stabilizing the heterocyclic core and trifluoromethyl group.",
            630: "SER 630 is the catalytic nucleophile of the Ser-Asp-His catalytic triad; sitagliptin sterically seals substrate access to this residue.",
            357: "PHE 357 forms the hydrophobic wall of the S1 subpocket, engaging the trifluorophenyl group in tight non-polar interactions."
        },
        "references": [
            {"citation": "Kim D. et al. Potent, orally active DPP-4 inhibitor Sitagliptin. J Med Chem 2005;48:141-151.", "doi": "10.1021/jm0493156", "url": "https://www.rcsb.org/structure/1X70"},
            {"citation": "Drucker D.J. The biology of incretin hormones. Cell Metab 2006;3:153-165.", "url": "https://pubmed.ncbi.nlm.nih.gov/16517403/"}
        ]
    }
}


def explain_docking_result(
    target_name: str,
    ligand_name: str,
    best_score: float,
    contacts: List[ResidueContact],
    pdb_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Synthesize a comprehensive, accessible 'WHY does it bind?' plain-language report.
    Connects the actual docking score and observed contacting residues to established pharmacology.
    """
    target_lower = target_name.lower()
    pdb_lower = (pdb_id or "").lower()
    matched_key = None
    if "abl" in target_lower or "1iep" in target_lower or "1iep" in pdb_lower or "cml" in target_lower or "leukemia" in target_lower:
        matched_key = "c-abl"
    elif "egfr" in target_lower or "2jiv" in target_lower or "2jiv" in pdb_lower or "lung" in target_lower or "nsclc" in target_lower:
        matched_key = "egfr"
    elif "malaria" in target_lower or "1j3i" in target_lower or "1j3i" in pdb_lower or "dhfr" in target_lower or "wr99210" in target_lower or "falciparum" in target_lower:
        matched_key = "malaria"
    elif "tuberculosis" in target_lower or "2b35" in target_lower or "2b35" in pdb_lower or "inha" in target_lower or "tb" in target_lower or "triclosan" in target_lower:
        matched_key = "tuberculosis"
    elif "diabetes" in target_lower or "1x70" in target_lower or "1x70" in pdb_lower or "dpp" in target_lower or "sitagliptin" in target_lower or "ptp1b" in target_lower:
        matched_key = "diabetes"
    elif "cox" in target_lower or "4ph9" in target_lower or "4ph9" in pdb_lower or "5kir" in target_lower or "ibuprofen" in target_lower:
        matched_key = "cox-2"

    mech_info = KNOWN_TARGET_MECHANISMS.get(matched_key) if matched_key else None

    # Identify which observed residues match known functional roles
    matched_residue_stories = []
    observed_res_numbers = {c.number: c for c in contacts}

    if mech_info:
        for res_num, role_text in mech_info["key_residue_roles"].items():
            if res_num in observed_res_numbers:
                c = observed_res_numbers[res_num]
                matched_residue_stories.append({
                    "residue": f"{c.residue} {c.number}",
                    "measured_distance": f"{c.minimum_distance:.2f} Å",
                    "interaction_type": c.interaction_type,
                    "contacting_atoms": f"{c.closest_protein_atom} - {c.closest_ligand_atom}",
                    "biological_significance": role_text
                })

    # Plain language evaluation of score
    if best_score <= -9.0:
        score_interpretation = (
            f"The predicted score of {best_score:.2f} kcal/mol represents a strongly favourable predicted binding pose "
            f"within the AutoDock Vina empirical scoring function, consistent with tight pocket packing."
        )
    elif best_score <= -6.0:
        score_interpretation = (
            f"The predicted score of {best_score:.2f} kcal/mol indicates a moderately favourable binding pose. "
            f"The ligand fits comfortably into the pocket cavity with modest non-covalent contacts."
        )
    else:
        score_interpretation = (
            f"The predicted score of {best_score:.2f} kcal/mol is relatively weak. The ligand may have limited steric or electrostatic "
            f"complementarity to this specific rigid pocket conformation."
        )

    # Custom mechanism description if Osimertinib
    if mech_info and ("osimertinib" in ligand_name.lower() or "azd9291" in ligand_name.lower()):
        moa = (
            "Osimertinib (Tagrisso / AZD9291) is a 3rd-generation irreversible mutant-selective EGFR TKI. "
            "Its flexible pyrimidine-indole core projects away from the bulky Met 790 gatekeeper sidechain, completely "
            "avoiding steric clash, while its electrophilic acrylamide warhead undergoes an irreversible 1,4-conjugate "
            "Michael addition with Cysteine 797. This permanent covalent linkage bypasses the 10-fold increase in ATP "
            "affinity of the T790M mutant, successfully shutting down oncogenic signaling."
        )
    else:
        moa = mech_info["mechanism_of_action"] if mech_info else "Inhibitory mechanism in biological systems."

    return {
        "target_name": target_name,
        "ligand_name": ligand_name,
        "best_score": best_score,
        "score_interpretation": score_interpretation,
        "normal_function": mech_info["normal_function"] if mech_info else "Target protein physiological function.",
        "disease_context": mech_info["disease_context"] if mech_info else "Associated clinical condition.",
        "mechanism_of_action": moa,
        "matched_key_residues": matched_residue_stories,
        "total_contacts_observed": len(contacts),
        "references": mech_info["references"] if mech_info else []
    }
