"""
GeneDock UI Design System & Theme Engine
HOLOGRAPHIC QUANTUM LAB EDITION
Provides a high-tech holographic command center interface.
Includes quantum core animations, cyan laser vectors, frosted glassmorphic HUDs,
live animated audio waveforms, and dynamic telemetry widgets.
"""

import streamlit as st
from pathlib import Path


def inject_custom_css():
    """Inject master stylesheet for GeneDock's holographic quantum interface."""
    css_file = Path(__file__).parent / "assets" / "style.css"
    if css_file.exists():
        st.markdown(f"<style>\n{css_file.read_text(encoding='utf-8')}\n</style>", unsafe_allow_html=True)

    hud_supplement = """
    <style>
    /* Global Background Enforcement */
    html, body, .stApp {
        background-color: #050811 !important;
        color: #f1f5f9 !important;
    }

    /* Remove/Theme Streamlit Native Header Bar */
    header[data-testid="stHeader"],
    [data-testid="stHeader"],
    .stAppHeader,
    header {
        background: transparent !important;
        background-color: transparent !important;
        color: #00f0ff !important;
    }

    header[data-testid="stHeader"] * {
        color: #94a3b8 !important;
    }

    div[data-testid="stDecoration"] {
        display: none !important;
    }

    /* All text inside main container */
    .stMarkdown, p, span, label {
        color: #e2e8f0 !important;
    }

    /* Selectbox, Radio, and Input HUD styling */
    div[data-baseweb="select"] > div {
        background-color: rgba(8, 16, 32, 0.85) !important;
        border-color: rgba(0, 240, 255, 0.3) !important;
        color: #ffffff !important;
        border-radius: 10px !important;
    }
    div[data-baseweb="select"] > div:hover {
        border-color: #00f0ff !important;
        box-shadow: 0 0 15px rgba(0, 240, 255, 0.3) !important;
    }

    /* Text Input HUD */
    div[data-baseweb="input"] > div {
        background-color: rgba(8, 16, 32, 0.85) !important;
        border: 1px solid rgba(0, 240, 255, 0.3) !important;
        color: #00f0ff !important;
        border-radius: 10px !important;
    }

    /* Radio button active ring */
    div[role="radiogroup"] label div:first-child {
        border-color: #00f0ff !important;
    }

    /* Slider styling */
    div[data-testid="stSlider"] div[role="slider"] {
        background-color: #00f0ff !important;
        box-shadow: 0 0 12px #00f0ff !important;
    }

    /* Tab HUD */
    button[data-baseweb="tab"] {
        color: #94a3b8 !important;
        font-family: 'Orbitron', 'Rajdhani', sans-serif !important;
        letter-spacing: 1px !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #00f0ff !important;
        border-bottom: 2px solid #00f0ff !important;
        text-shadow: 0 0 10px rgba(0, 240, 255, 0.6) !important;
        background: rgba(0, 240, 255, 0.06) !important;
    }
    </style>
    """
    st.markdown(hud_supplement, unsafe_allow_html=True)


TARGET_PROFILES = {
    "Malaria (PfDHFR / PDB: 1J3I)": {
        "disease_name": "Malaria (Plasmodium falciparum)",
        "short_name": "Malaria",
        "icon": "🦟",
        "protein": "PfDHFR-TS",
        "pdb_id": "1J3I",
        "resolution": "2.33 Å",
        "coords": "28.02, 6.08, 59.78",
        "top_lead": "WR99210",
        "lead_affinity": "-8.60 kcal/mol",
        "tag_color": "#a855f7",
        "glow_color": "rgba(168, 85, 247, 0.4)",
        "badge": "TARGET ACQUIRED"
    },
    "Tuberculosis (InhA / PDB: 2B35)": {
        "disease_name": "Tuberculosis (Mycobacterium tb)",
        "short_name": "Tuberculosis",
        "icon": "🫁",
        "protein": "InhA Enoyl Reductase",
        "pdb_id": "2B35",
        "resolution": "1.90 Å",
        "coords": "16.85, 11.57, 9.98",
        "top_lead": "Pyridomycin",
        "lead_affinity": "-9.19 kcal/mol",
        "tag_color": "#00f0ff",
        "glow_color": "rgba(0, 240, 255, 0.4)",
        "badge": "TARGET ACQUIRED"
    },
    "Type 2 Diabetes (PTP1B / PDB: 1X70)": {
        "disease_name": "Type 2 Diabetes (Human Metabolic)",
        "short_name": "Diabetes T2D",
        "icon": "🩸",
        "protein": "PTP1B / DPP-4",
        "pdb_id": "1X70",
        "resolution": "1.85 Å",
        "coords": "41.18, 51.05, 35.63",
        "top_lead": "Sitagliptin",
        "lead_affinity": "-9.12 kcal/mol",
        "tag_color": "#10b981",
        "glow_color": "rgba(16, 185, 129, 0.4)",
        "badge": "TARGET ACQUIRED"
    },
    "Chronic Myeloid Leukemia (c-Abl / PDB: 1IEP)": {
        "disease_name": "Chronic Myeloid Leukemia (BCR-ABL)",
        "short_name": "CML Leukemia",
        "icon": "🧬",
        "protein": "c-Abl Kinase Domain",
        "pdb_id": "1IEP",
        "resolution": "2.10 Å",
        "coords": "15.61, 53.38, 15.46",
        "top_lead": "Imatinib",
        "lead_affinity": "-9.30 kcal/mol",
        "tag_color": "#3b82f6",
        "glow_color": "rgba(59, 130, 246, 0.4)",
        "badge": "TARGET ACQUIRED"
    },
    "Inflammation (COX-2 / PDB: 4PH9)": {
        "disease_name": "Inflammation & Pain Pathway",
        "short_name": "Inflammation",
        "icon": "💊",
        "protein": "Cyclooxygenase-2 (COX-2)",
        "pdb_id": "4PH9",
        "resolution": "1.81 Å",
        "coords": "13.01, 23.49, 25.26",
        "top_lead": "Ibuprofen",
        "lead_affinity": "-7.60 kcal/mol",
        "tag_color": "#ec4899",
        "glow_color": "rgba(236, 72, 153, 0.4)",
        "badge": "TARGET ACQUIRED"
    },
    "Oncogenic Cancer (EGFR T790M / PDB: 2JIV)": {
        "disease_name": "Non-Small Cell Lung Cancer",
        "short_name": "Lung Cancer",
        "icon": "⚡",
        "protein": "EGFR T790M Kinase",
        "pdb_id": "2JIV",
        "resolution": "1.95 Å",
        "coords": "4.77, 3.66, 17.11",
        "top_lead": "Osimertinib",
        "lead_affinity": "-8.90 kcal/mol",
        "tag_color": "#f59e0b",
        "glow_color": "rgba(245, 158, 11, 0.4)",
        "badge": "TARGET ACQUIRED"
    }
}


def get_target_profile(key_or_name: str) -> dict:
    """Retrieve disease target profile with robust fallback matching."""
    if key_or_name in TARGET_PROFILES:
        return TARGET_PROFILES[key_or_name]
    k_lower = (key_or_name or "").lower()
    if any(m in k_lower for m in ("malaria", "1j3i", "dhfr", "falciparum")):
        return TARGET_PROFILES["Malaria (PfDHFR / PDB: 1J3I)"]
    elif any(m in k_lower for m in ("tb", "2b35", "inha", "tuberculosis")):
        return TARGET_PROFILES["Tuberculosis (InhA / PDB: 2B35)"]
    elif any(m in k_lower for m in ("diabetes", "1x70", "ptp1b", "dpp", "sitagliptin")):
        return TARGET_PROFILES["Type 2 Diabetes (PTP1B / PDB: 1X70)"]
    elif any(m in k_lower for m in ("leukemia", "1iep", "abl", "c-abl", "imatinib")):
        return TARGET_PROFILES["Chronic Myeloid Leukemia (c-Abl / PDB: 1IEP)"]
    elif any(m in k_lower for m in ("cox", "4ph9", "ibuprofen", "inflammation")):
        return TARGET_PROFILES["Inflammation (COX-2 / PDB: 4PH9)"]
    elif any(m in k_lower for m in ("cancer", "lung", "2jiv", "egfr", "gefitinib")):
        return TARGET_PROFILES["Oncogenic Cancer (EGFR T790M / PDB: 2JIV)"]
    return TARGET_PROFILES["Malaria (PfDHFR / PDB: 1J3I)"]


def render_app_header(current_section: str = "Quantum Command Core", active_target_key: str = None, *args, **kwargs):
    """
    Render Mod 3.1 Modular Tri-Wing Holographic Deck with dynamic disease target widget.
    Center pod updates dynamically based on the active target (Malaria, TB, T2D, Lung Cancer).
    """
    if active_target_key is None:
        active_target_key = st.session_state.get("selected_disease_target", "Malaria (PfDHFR / PDB: 1J3I)")

    target_data = get_target_profile(active_target_key)

    header_html = f"""
    <div style="position:relative; margin-bottom:20px;">
        <!-- Laser Rail across background -->
        <div style="position:absolute; top:50%; left:20px; right:20px; height:2px; background:linear-gradient(90deg, transparent, #00f0ff 25%, #38bdf8 75%, transparent); box-shadow:0 0 12px #00f0ff, 0 0 25px rgba(0, 240, 255, 0.4); z-index:1; transform:translateY(-50%);"></div>

        <div style="display:grid; grid-template-columns:1.05fr 1.45fr 1.05fr; gap:16px; position:relative; z-index:2;">
            <!-- Pod 1: Identity & Heartbeat -->
            <div style="background:rgba(6, 12, 26, 0.9); backdrop-filter:blur(12px); border:1px solid rgba(0, 240, 255, 0.35); border-top:3px solid #00f0ff; border-radius:12px; padding:16px 18px; box-shadow:0 0 25px rgba(0, 240, 255, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.1);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <div style="font-family:'Orbitron', sans-serif; font-size:15px; font-weight:800; color:#ffffff; letter-spacing:1.5px; display:flex; align-items:center; gap:8px;">
                        <span style="color:#00f0ff; filter:drop-shadow(0 0 8px #00f0ff);">⚡</span> GENEDOCK
                    </div>
                    <div style="display:flex; align-items:flex-end; gap:3px; height:14px;">
                        <div class="jarvis-wave-bar" style="height:8px; animation:waveformBar2 0.8s infinite ease-in-out;"></div>
                        <div class="jarvis-wave-bar" style="height:14px; animation:waveformBar 1.2s infinite ease-in-out;"></div>
                        <div class="jarvis-wave-bar" style="height:10px; animation:waveformBar3 0.9s infinite ease-in-out;"></div>
                        <div class="jarvis-wave-bar" style="height:14px; animation:waveformBar 1.4s infinite ease-in-out;"></div>
                        <div class="jarvis-wave-bar" style="height:6px; animation:waveformBar2 1.1s infinite ease-in-out;"></div>
                    </div>
                </div>
                <div style="font-size:10.5px; color:#38bdf8; letter-spacing:0.8px; font-family:'JetBrains Mono', monospace; margin-bottom:6px;">
                    QUANTUM COMMAND CORE // HUD v2.5
                </div>
                <div style="display:flex; align-items:center; gap:6px; font-size:10.5px; color:#94a3b8; font-family:'JetBrains Mono', monospace;">
                    <span class="gd-status-dot"></span>
                    <span>PROTOCOL ONLINE (PORT 8501)</span>
                </div>
            </div>

            <!-- Pod 2: Dynamic Disease Target Widget (Updates live!) -->
            <div style="background:rgba(6, 12, 26, 0.92); backdrop-filter:blur(12px); border:1px solid {target_data['glow_color']}; border-top:3px solid {target_data['tag_color']}; border-radius:12px; padding:16px 20px; box-shadow:0 0 30px {target_data['glow_color']}, inset 0 1px 0 rgba(255, 255, 255, 0.1); transition: all 0.3s ease;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                    <div style="font-size:10.5px; font-weight:700; color:{target_data['tag_color']}; letter-spacing:1px; display:flex; align-items:center; gap:6px; font-family:'JetBrains Mono', monospace;">
                        <span>🎯</span> ACTIVE RESEARCH TARGET LOCK
                    </div>
                    <span style="background:rgba(16, 185, 129, 0.15); color:#10b981; border:1px solid rgba(16, 185, 129, 0.4); border-radius:12px; font-size:9.5px; font-weight:700; padding:2px 8px; font-family:'JetBrains Mono', monospace;">
                        {target_data['badge']}
                    </span>
                </div>
                <div style="font-family:'Orbitron', sans-serif; font-size:14px; font-weight:700; color:#ffffff; margin-bottom:4px; display:flex; align-items:center; gap:6px;">
                    <span>{target_data['icon']}</span>
                    <span>{target_data['disease_name']}</span>
                </div>
                <div style="display:flex; justify-content:space-between; align-items:center; font-size:10.5px; font-family:'JetBrains Mono', monospace; color:#94a3b8; flex-wrap:wrap; gap:6px;">
                    <span>{target_data['protein']} • PDB: <strong style="color:{target_data['tag_color']};">{target_data['pdb_id']}</strong> ({target_data['resolution']})</span>
                    <span style="color:#facc15;">XYZ: {target_data['coords']}</span>
                </div>
                <div style="margin-top:6px; padding-top:6px; border-top:1px solid rgba(255, 255, 255, 0.06); display:flex; justify-content:space-between; align-items:center; font-size:10px; font-family:'JetBrains Mono', monospace;">
                    <span style="color:#cbd5e1;">Top Lead: <strong style="color:#ffffff;">{target_data['top_lead']}</strong></span>
                    <span class="gd-pill gd-pill-blue" style="font-size:9px; padding:1px 6px;">Score: {target_data['lead_affinity']}</span>
                </div>
            </div>

            <!-- Pod 3: Solver Telemetry & Sector -->
            <div style="background:rgba(6, 12, 26, 0.9); backdrop-filter:blur(12px); border:1px solid rgba(0, 240, 255, 0.35); border-top:3px solid #00f0ff; border-radius:12px; padding:16px 18px; box-shadow:0 0 25px rgba(0, 240, 255, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.1);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                    <div style="font-size:10.5px; font-weight:700; color:#94a3b8; letter-spacing:1px; font-family:'JetBrains Mono', monospace;">
                        SOLVER & TELEMETRY
                    </div>
                    <div style="background:rgba(0, 240, 255, 0.1); border:1px solid rgba(0, 240, 255, 0.35); border-radius:6px; padding:2px 8px; font-size:10px; font-family:'JetBrains Mono', monospace; color:#00f0ff; font-weight:700;">
                        SECTOR: {current_section.upper()}
                    </div>
                </div>
                <div style="font-size:10.5px; color:#cbd5e1; line-height:1.6; font-family:'JetBrains Mono', monospace;">
                    • <strong>Core Output:</strong> <span style="color:#00f0ff;">100% Online</span><br/>
                    • <strong>Engine:</strong> AutoDock Vina v1.2.7 (GAFF2)<br/>
                    • <strong>Integrity:</strong> <span style="color:#10b981;">55/55 Benchmarks Verified</span>
                </div>
            </div>
        </div>
    </div>
    """
    cleaned = "\n".join(line.lstrip() for line in header_html.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)





def render_sidebar_header():
    """Render high-tech tactical command header with animated audio telemetry in sidebar."""
    header_html = """
<div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.35); border-radius:14px; padding:16px 14px; margin-bottom:18px; box-shadow:0 0 20px rgba(0, 240, 255, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.08);">
    <div style="display:flex; justify-content:space-between; align-items:center;">
        <div style="display:flex; align-items:center; gap:8px;">
            <span style="color:#00f0ff; font-size:16px; filter:drop-shadow(0 0 8px #00f0ff); animation:arcPulse 2s infinite ease-in-out;">⚡</span>
            <span style="font-family:'Orbitron', sans-serif; font-size:14.5px; font-weight:800; color:#ffffff; letter-spacing:1.2px;">GENEDOCK</span>
        </div>
        <span class="gd-pill gd-pill-green" style="font-size:9px; padding:2px 8px;">HUD v2.5</span>
    </div>
    <div style="font-size:10px; color:#38bdf8; font-family:'JetBrains Mono', monospace; margin-top:5px; letter-spacing:0.8px; display:flex; align-items:center; gap:6px;">
        <span class="gd-status-dot"></span> PROTOCOL ONLINE [PORT 8501]
    </div>
    <div style="display:flex; align-items:center; justify-content:center; gap:4px; height:24px; margin-top:10px; padding:4px 8px; background:rgba(0, 240, 255, 0.04); border-radius:8px; border:1px solid rgba(0, 240, 255, 0.15);">
        <div class="jarvis-wave-bar" style="height:8px; animation:waveformBar1 1.1s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:16px; animation:waveformBar2 0.8s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:22px; animation:waveformBar3 1.4s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:12px; animation:waveformBar4 1.0s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:20px; animation:waveformBar3 0.9s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:14px; animation:waveformBar2 1.2s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:8px; animation:waveformBar1 1.5s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:18px; animation:waveformBar4 0.7s infinite ease-in-out;"></div>
        <div class="jarvis-wave-bar" style="height:10px; animation:waveformBar2 1.3s infinite ease-in-out;"></div>
    </div>
</div>
"""
    cleaned = "\n".join(line.lstrip() for line in header_html.strip().splitlines())
    st.sidebar.markdown(cleaned, unsafe_allow_html=True)


def render_sidebar_footer(total_runs: int = 0):
    """Render tactical HUD telemetry card with circular efficiency gauge in sidebar."""
    st.sidebar.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    footer_html = f"""
<div style="background:rgba(8, 16, 32, 0.85); border:1px solid rgba(0, 240, 255, 0.3); border-radius:14px; padding:16px 14px; box-shadow:0 0 20px rgba(0, 240, 255, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.05); font-family:'JetBrains Mono', monospace;">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; padding-bottom:8px; border-bottom:1px solid rgba(0, 240, 255, 0.15);">
        <span style="font-family:'Orbitron', sans-serif; font-size:11px; font-weight:800; color:#00f0ff; letter-spacing:1px; display:flex; align-items:center; gap:6px;">
            <span style="color:#00f0ff;">⚡</span> HUD TELEMETRY
        </span>
        <span class="gd-status-dot"></span>
    </div>
    <div style="display:flex; align-items:center; gap:12px; margin-bottom:12px;">
        <div style="width:68px; height:68px; position:relative; flex-shrink:0;">
            <svg viewBox="0 0 100 100" style="width:100%; height:100%; transform:rotate(-90deg);">
                <circle cx="50" cy="50" r="40" fill="none" stroke="rgba(0, 240, 255, 0.15)" stroke-width="7" />
                <circle cx="50" cy="50" r="40" fill="none" stroke="#00f0ff" stroke-width="7" stroke-dasharray="251.2" stroke-dashoffset="25" stroke-linecap="round" style="filter:drop-shadow(0 0 6px #00f0ff);" />
            </svg>
            <div style="position:absolute; top:0; left:0; width:100%; height:100%; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center;">
                <span style="font-family:'Orbitron', sans-serif; font-size:12px; font-weight:800; color:#ffffff; line-height:1;">100%</span>
                <span style="font-size:7.5px; color:#38bdf8; letter-spacing:0.5px; margin-top:2px;">EFFICIENCY</span>
            </div>
        </div>
        <div style="font-size:10px; line-height:1.6; color:#94a3b8;">
            <div><strong style="color:#ffffff;">Simulations:</strong> <span style="color:#00f0ff;">{total_runs}</span> in DB</div>
            <div><strong style="color:#ffffff;">Solver:</strong> Vina v1.2.7</div>
            <div><strong style="color:#ffffff;">Protocol:</strong> Precision GAFF2</div>
        </div>
    </div>
    <div style="padding-top:10px; border-top:1px solid rgba(255, 255, 255, 0.06); display:flex; gap:6px; flex-wrap:wrap;">
        <span class="gd-pill gd-pill-purple" style="font-size:8.5px !important; padding:2px 7px !important;">1J3I MALARIA</span>
        <span class="gd-pill gd-pill-blue" style="font-size:8.5px !important; padding:2px 7px !important;">2B35 TB</span>
        <span class="gd-pill gd-pill-green" style="font-size:8.5px !important; padding:2px 7px !important;">1X70 T2D</span>
        <span class="gd-pill gd-pill-amber" style="font-size:8.5px !important; padding:2px 7px !important;">2JIV NSCLC</span>
        <span class="gd-pill gd-pill-blue" style="font-size:8.5px !important; padding:2px 7px !important;">1IEP CML</span>
    </div>
</div>
"""
    cleaned = "\n".join(line.lstrip() for line in footer_html.strip().splitlines())
    st.sidebar.markdown(cleaned, unsafe_allow_html=True)





def render_jarvis_speech(message: str, subtext: str = "QUANTUM PROTOCOL ONLINE", status: str = "SYSTEM OPTIMAL"):
    """
    Render live animated speech bubble with pulsing audio equalizer waveform.
    """
    st.markdown(
        f"""
        <div class="jarvis-hud-box">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <div style="display:flex; align-items:center; gap:8px;">
                    <div class="jarvis-waveform-container">
                        <div class="jarvis-wave-bar"></div>
                        <div class="jarvis-wave-bar"></div>
                        <div class="jarvis-wave-bar"></div>
                        <div class="jarvis-wave-bar"></div>
                        <div class="jarvis-wave-bar"></div>
                        <div class="jarvis-wave-bar"></div>
                    </div>
                    <span style="font-family:'Orbitron', sans-serif; font-size:11px; font-weight:800; color:#00f0ff; letter-spacing:1px;">
                        ⚡ GENEDOCK AI // {subtext}
                    </span>
                </div>
                <span class="gd-pill gd-pill-blue">{status}</span>
            </div>
            <div style="font-size:14px; color:#f8fafc; font-weight:500; line-height:1.6; padding-left:4px;">
                <em>"{message}"</em>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


render_quantum_speech = render_jarvis_speech


def render_stepper(current_step: int = 1):
    """Render 3-step sequential progress nodes."""
    steps = [
        {"num": 1, "label": "STAGE 1", "title": "Biological Hypothesis"},
        {"num": 2, "label": "STAGE 2", "title": "Pocket Radar & Prep"},
        {"num": 3, "label": "STAGE 3", "title": "Quantum Docking"}
    ]
    html = ['<div class="gd-stepper-container">']
    for idx, s in enumerate(steps):
        num = s["num"]
        if current_step > num:
            state_class = "gd-step-completed"
            circle_content = "✓"
        elif current_step == num:
            state_class = "gd-step-active"
            circle_content = str(num)
        else:
            state_class = "gd-step-upcoming"
            circle_content = str(num)
        
        step_html = f'''
        <div class="gd-step-item {state_class}">
            <div class="gd-step-circle">{circle_content}</div>
            <div class="gd-step-content">
                <span class="gd-step-label">{s["label"]}</span>
                <span class="gd-step-title">{s["title"]}</span>
            </div>
        </div>
        '''
        html.append(step_html)
        if idx < len(steps) - 1:
            conn_class = "completed" if current_step > num else ""
            html.append(f'<div class="gd-step-connector {conn_class}"></div>')
    html.append('</div>')
    st.markdown("".join(html), unsafe_allow_html=True)


render_wizard_stepper = render_stepper


def render_card_box(title: str, content: str, icon: str = "⚡", border_color: str = "#00f0ff"):
    """Render a structured holographic glass card with glowing top border accent."""
    st.markdown(
        f"""
        <div class="gd-card" style="border-top: 2px solid {border_color}; box-shadow: 0 0 20px rgba(0, 240, 255, 0.08);">
            <div class="gd-card-header" style="color: {border_color};">
                {icon} {title}
            </div>
            <div class="gd-card-body">
                {content}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )





def render_clean_html(html_str: str):
    """Strip leading whitespace from every line to prevent accidental markdown code-block triggers."""
    cleaned = "\n".join(line.lstrip() for line in html_str.strip().splitlines())
    st.markdown(cleaned, unsafe_allow_html=True)


def render_footer():
    """Render holographic quantum footer."""
    st.markdown(
        """
        <div style="margin-top: 50px; padding: 24px 0 12px 0; border-top: 1px solid rgba(0, 240, 255, 0.15); text-align: center; color: #64748b; font-size: 11.5px; font-family:'JetBrains Mono', monospace;">
            <div style="font-weight: 700; color: #00f0ff; margin-bottom: 4px; letter-spacing:1px;">
                ⚡ GENEDOCK QUANTUM HUD // MOLECULAR DOCKING SUITE
            </div>
            <div>
                AutoDock Vina Engine • RDKit Graph Automorphism • Academic Research & Pharmacology Protocol
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )



