"""
GeneDock 2D Interaction Diagram Generator
Generates clean, spacious, publication-ready 2D interaction maps with surrounding
residue badges, staggered multi-tier orbits to eliminate visual congestion,
interaction-type colors, and measured distances in Ångströms.
"""

from typing import List, Optional
import math
from core.models import ResidueContact


def generate_2d_interaction_map_svg(
    contacts: List[ResidueContact],
    ligand_name: str = "Ligand",
    target_name: str = "Target Protein",
    smiles: Optional[str] = None,
    width: int = 460,
    height: int = 475
) -> str:
    """
    Generate an uncluttered SVG diagram representing 2D non-covalent protein-ligand interactions.
    Uses a staggered dual-orbit layout so adjacent residue badges never collide or overlap.
    """
    center_x = width / 2.0
    center_y = 238.0

    # Staggered orbits to ensure zero badge overlap
    # Outer orbit for even indices, inner orbit for odd indices
    r_outer = 168.0
    r_inner = 116.0
    r_hub = 44.0

    # Filter to top contacts (up to 12)
    top_contacts = contacts[:12] if contacts else []
    num_contacts = len(top_contacts)

    svg_elements = []

    # SVG Canvas header
    svg_elements.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="100%" height="{height}" style="background-color: #060b18; border-radius: 8px; border: 1px solid rgba(0,240,255,0.22); font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif; display:block;">'
    )

    # Defs for glow and drop shadow
    svg_elements.append(
        """<defs>
        <filter id="hub-glow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#00f0ff" flood-opacity="0.3"/>
        </filter>
        <filter id="badge-shadow" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000000" flood-opacity="0.6"/>
        </filter>
        </defs>"""
    )

    # Title & Subtitle
    display_title = f"{ligand_name} in {target_name}"
    if len(display_title) > 42:
        display_title = display_title[:39] + "..."

    svg_elements.append(
        f'<text x="20" y="28" font-size="13" font-weight="bold" fill="#f8fafc">2D Interaction Map: <tspan fill="#00f0ff">{display_title}</tspan></text>'
    )
    svg_elements.append(
        f'<text x="20" y="44" font-size="10.5" fill="#94a3b8">Non-covalent contacts ≤ 4.0 Å | Staggered Dual-Tier Orbit</text>'
    )

    # Orbit guide rings (subtle dashed circles)
    svg_elements.append(
        f'<circle cx="{center_x}" cy="{center_y}" r="{r_inner}" fill="none" stroke="rgba(255,255,255,0.04)" stroke-dasharray="3,5" />'
    )
    svg_elements.append(
        f'<circle cx="{center_x}" cy="{center_y}" r="{r_outer}" fill="none" stroke="rgba(255,255,255,0.04)" stroke-dasharray="3,5" />'
    )

    # Central Ligand Hub
    svg_elements.append(
        f'<circle cx="{center_x}" cy="{center_y}" r="{r_hub}" fill="rgba(0, 240, 255, 0.12)" stroke="#00f0ff" stroke-width="2.2" filter="url(#hub-glow)" />'
    )
    # Shorten ligand name if needed
    hub_name = ligand_name if len(ligand_name) <= 12 else ligand_name[:10] + "…"
    svg_elements.append(
        f'<text x="{center_x}" y="{center_y - 4}" font-size="12" font-weight="bold" fill="#00f0ff" text-anchor="middle">{hub_name}</text>'
    )
    svg_elements.append(
        f'<text x="{center_x}" y="{center_y + 12}" font-size="9" fill="#7dd3fc" text-anchor="middle" font-weight="600">LIGAND CORE</text>'
    )

    if not top_contacts:
        svg_elements.append(
            f'<text x="{center_x}" y="{center_y + 80}" font-size="12" fill="#9ca3af" text-anchor="middle">No residue contacts within cutoff</text>'
        )
    else:
        for idx, contact in enumerate(top_contacts):
            # Stagger orbit: even idx -> outer orbit, odd idx -> inner orbit
            is_outer = (idx % 2 == 0)
            radius = r_outer if is_outer else r_inner
            chip_radius = 104.0 if is_outer else 76.0

            angle = (2.0 * math.pi * idx) / num_contacts - (math.pi / 2.0)
            node_x = center_x + radius * math.cos(angle)
            node_y = center_y + radius * math.sin(angle)

            # Connector ray
            is_hbond = "Hydrogen" in contact.interaction_type
            dash = "4,3" if is_hbond else "none"
            stroke_width = "2" if is_hbond else "1.2"
            svg_elements.append(
                f'<line x1="{center_x}" y1="{center_y}" x2="{node_x}" y2="{node_y}" '
                f'stroke="{contact.color_hex}" stroke-width="{stroke_width}" stroke-dasharray="{dash}" opacity="0.75" />'
            )

            # Distance pill placed at appropriate radius along ray
            mid_x = center_x + chip_radius * math.cos(angle)
            mid_y = center_y + chip_radius * math.sin(angle)
            chip_w = 38
            chip_h = 16
            svg_elements.append(
                f'<rect x="{mid_x - chip_w / 2.0}" y="{mid_y - chip_h / 2.0}" width="{chip_w}" height="{chip_h}" rx="4" '
                f'fill="#050a16" stroke="{contact.color_hex}" stroke-width="1" />'
            )
            svg_elements.append(
                f'<text x="{mid_x}" y="{mid_y + 3.5}" font-size="9" font-weight="700" fill="#f1f5f9" text-anchor="middle">{contact.minimum_distance:.2f}Å</text>'
            )

            # Outer Residue Badge
            badge_width = 78
            badge_height = 24
            bx = node_x - badge_width / 2.0
            by = node_y - badge_height / 2.0

            # Badge background with interaction color border
            svg_elements.append(
                f'<rect x="{bx}" y="{by}" width="{badge_width}" height="{badge_height}" rx="5" '
                f'fill="#0a1224" stroke="{contact.color_hex}" stroke-width="1.8" filter="url(#badge-shadow)" />'
            )
            # Residue Label
            res_label = f"{contact.residue} {contact.number}"
            svg_elements.append(
                f'<text x="{node_x}" y="{node_y - 1}" font-size="10.5" font-weight="bold" fill="#ffffff" text-anchor="middle">{res_label}</text>'
            )
            # Sublabel: abbreviated interaction type
            type_abbr = "H-Bond" if "Hydrogen" in contact.interaction_type else ("Hydrophobic" if "Hydrophobic" in contact.interaction_type else ("Salt Bridge" if "Salt" in contact.interaction_type else "vdW"))
            svg_elements.append(
                f'<text x="{node_x}" y="{node_y + 8.5}" font-size="8" fill="{contact.color_hex}" font-weight="700" text-anchor="middle">{type_abbr}</text>'
            )

    # Footer Legend (Two compact lines at bottom)
    leg_y1 = height - 32
    leg_y2 = height - 16
    svg_elements.append(
        f'<g transform="translate(24, {leg_y1})">'
        f'<circle cx="6" cy="0" r="4.5" fill="#00E676" />'
        f'<text x="16" y="3.5" font-size="9.5" fill="#cbd5e1" font-weight="500">H-Bond (≤ 3.5 Å)</text>'
        f'<circle cx="210" cy="0" r="4.5" fill="#FF9100" />'
        f'<text x="220" y="3.5" font-size="9.5" fill="#cbd5e1" font-weight="500">Hydrophobic (≤ 4.0 Å)</text>'
        f'</g>'
    )
    svg_elements.append(
        f'<g transform="translate(24, {leg_y2})">'
        f'<circle cx="6" cy="0" r="4.5" fill="#D500F9" />'
        f'<text x="16" y="3.5" font-size="9.5" fill="#cbd5e1" font-weight="500">Salt Bridge / Electrostatic</text>'
        f'<circle cx="210" cy="0" r="4.5" fill="#00E5FF" />'
        f'<text x="220" y="3.5" font-size="9.5" fill="#cbd5e1" font-weight="500">Van der Waals (vdW)</text>'
        f'</g>'
    )

    svg_elements.append('</svg>')
    return "\n".join(svg_elements)
