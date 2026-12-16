"""Visual identity for the DataCore Simulation Platform (colours, icons, CSS).

Pure presentation code: nothing in here touches the simulation.
"""

# --- Palette (midnight navy, crimson, peach, burgundy) -------------------
NAVY = "#161E2F"        # midnight navy (header, strong text)
NAVY_2 = "#242F49"      # secondary navy (series colour, dark accents)
SLATE = "#384358"       # slate blue (tertiary)
ACCENT = "#B51A2B"      # crimson: primary accent
PEACH = "#FFA586"       # peach highlight
BURGUNDY = "#541A2E"    # deep burgundy (emphasis)
ACCENT_D = "#8E1423"    # pressed / emphasis text
PEACH_SOFT = "#FFD3C2"  # soft peach (queue, fills)
PEACH_2 = "#FFF1EA"      # very light peach (panels, lanes)
BG = "#FBF8F6"          # warm off-white page background
CARD = "#FFFFFF"
INK = "#161E2F"         # body text
MUTED = "#5F6778"       # secondary text
LINE = "#E9E1DD"        # hairlines
GRID = "#F0EAE6"        # chart grid
OK = "#1F9D6B"          # status: good
WARN = "#D98A0B"        # status: attention
BAD = "#D64550"         # status: error
FONT = "Manrope, 'Segoe UI', system-ui, -apple-system, sans-serif"

# --- Icons (24x24 stroke icons) -----------------------------------------
_PATHS = {
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "hourglass": '<path d="M6 2h12M6 22h12M7 2c0 5 5 6 5 10s-5 5-5 10M17 2c0 5-5 6-5 10s5 5 5 10"/>',
    "queue": ('<rect x="3" y="4" width="18" height="4" rx="1.2"/>'
              '<rect x="3" y="10" width="14" height="4" rx="1.2"/>'
              '<rect x="3" y="16" width="9" height="4" rx="1.2"/>'),
    "gauge": '<path d="M4 18a8 8 0 1 1 16 0"/><path d="M12 18l4-6"/><circle cx="12" cy="18" r="1"/>',
    "trend": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "server": ('<rect x="3" y="3" width="18" height="7" rx="2"/>'
               '<rect x="3" y="14" width="18" height="7" rx="2"/>'
               '<path d="M7 6.5h.01M7 17.5h.01"/>'),
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>',
    "alert": '<path d="M12 3l10 18H2L12 3z"/><path d="M12 10v5M12 18h.01"/>',
    "spark": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18"/>',
}


def icon(name, size=20):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{_PATHS[name]}</svg>')


LOGO_SVG = (
    '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
    '<rect x="3" y="3" width="18" height="5" rx="1.6" fill="#FFFFFF"/>'
    '<rect x="3" y="10" width="18" height="5" rx="1.6" fill="#FFD3C2"/>'
    '<rect x="3" y="17" width="18" height="4" rx="1.6" fill="#FFA586"/>'
    '<circle cx="6.5" cy="5.5" r="1.1" fill="#B51A2B"/>'
    '<circle cx="6.5" cy="12.5" r="1.1" fill="#B51A2B"/></svg>'
)

# --- CSS -----------------------------------------------------------------
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

.stApp, .stApp button, .stApp input, .stApp textarea {{ font-family: {FONT}; }}
.stApp {{ background: {BG}; color: {INK}; }}
.block-container {{ max-width: 1240px; padding: 2.8rem 2rem 4rem; }}
footer {{ visibility: hidden; }}

/* ---------- Header ---------- */
.dc-header {{
    background: linear-gradient(115deg, {NAVY} 0%, #242F49 60%, #541A2E 100%);
    border-radius: 18px; padding: 1.2rem 1.6rem; color: #fff;
    display: flex; align-items: center; justify-content: space-between;
    gap: 1rem; flex-wrap: wrap;
    box-shadow: 0 12px 32px rgba(22, 30, 47, .28);
}}
.dc-brand {{ display: flex; align-items: center; gap: .95rem; }}
.dc-logo {{ width: 48px; height: 48px; border-radius: 13px; display: grid; place-items: center;
            background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18); }}
.dc-name {{ font-size: .8rem; font-weight: 700; color: {PEACH}; margin: 0 0 .1rem; letter-spacing: .01em; }}
.dc-title {{ font-size: 1.35rem; font-weight: 800; letter-spacing: -.01em; margin: 0; color: #fff; line-height: 1.2; }}
.dc-subtitle {{ font-size: .9rem; color: #E9D9D3; margin: .15rem 0 0; }}
.dc-pill {{ display: inline-flex; align-items: center; gap: .55rem; padding: .42rem .9rem;
            border-radius: 999px; background: rgba(255,255,255,.1);
            border: 1px solid rgba(255,255,255,.22); font-size: .82rem; font-weight: 600; color: #fff; }}
.dc-dot {{ width: .56rem; height: .56rem; border-radius: 50%; display: inline-block; }}

/* ---------- Navigation bar ---------- */
[class*="st-key-navbar"] {{
    background: {CARD}; border: 1px solid {LINE}; border-radius: 14px;
    padding: .4rem .6rem; margin: 1rem 0 1.4rem;
    box-shadow: 0 6px 18px rgba(84, 26, 46, .06);
}}

/* ---------- Section titles ---------- */
.dc-section {{ margin: 1.3rem 0 .7rem; }}
.dc-section h3 {{ font-size: 1.12rem; font-weight: 800; margin: 0; padding: 0; color: {INK}; letter-spacing: -.005em; }}
.dc-section p {{ margin: .2rem 0 0; color: {MUTED}; font-size: .9rem; max-width: 70ch; }}

/* ---------- Generic card ---------- */
.dc-card {{
    background: {CARD}; border: 1px solid {LINE}; border-radius: 16px;
    padding: 1.1rem 1.25rem;
    box-shadow: 0 1px 2px rgba(22,30,47,.04), 0 10px 26px rgba(84,26,46,.07);
}}
.dc-card h4 {{ margin: 0 0 .35rem; font-size: 1rem; font-weight: 800; color: {INK}; }}
.dc-card p {{ margin: 0; color: {MUTED}; font-size: .9rem; line-height: 1.55; }}

/* Streamlit bordered containers used as panels */
[class*="st-key-panel_"] {{
    background: {CARD}; border: 1px solid {LINE} !important; border-radius: 16px;
    box-shadow: 0 1px 2px rgba(22,30,47,.04), 0 10px 26px rgba(84,26,46,.07);
}}

/* ---------- KPI cards ---------- */
.dc-kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: .9rem; }}
.dc-kpi {{
    background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 1rem 1.1rem 1.05rem;
    box-shadow: 0 1px 2px rgba(22,30,47,.04), 0 10px 26px rgba(84,26,46,.07);
    animation: dc-rise .45s ease both;
}}
.dc-kpi:nth-child(2) {{ animation-delay: .05s; }}
.dc-kpi:nth-child(3) {{ animation-delay: .10s; }}
.dc-kpi:nth-child(4) {{ animation-delay: .15s; }}
.dc-kpi:nth-child(5) {{ animation-delay: .20s; }}
.dc-kpi-top {{ display: flex; align-items: center; gap: .6rem; }}
.dc-kpi-ico {{ width: 34px; height: 34px; border-radius: 10px; background: {PEACH_2}; color: {ACCENT};
               display: grid; place-items: center; flex: none; }}
.dc-kpi-name {{ font-size: .86rem; font-weight: 700; color: {INK}; line-height: 1.25; }}
.dc-kpi-val {{ font-size: 1.85rem; font-weight: 800; color: {NAVY}; margin: .75rem 0 .1rem;
               letter-spacing: -.02em; font-variant-numeric: tabular-nums; line-height: 1.1; }}
.dc-kpi-unit {{ font-size: .85rem; font-weight: 600; color: {MUTED}; margin-left: .35rem; letter-spacing: 0; }}
.dc-kpi-ref {{ font-size: .78rem; font-weight: 600; color: {ACCENT_D}; margin: .1rem 0 .55rem; font-variant-numeric: tabular-nums; }}
.dc-kpi-desc {{ font-size: .8rem; color: {MUTED}; margin: 0; line-height: 1.45; }}
.dc-kpi.is-empty .dc-kpi-val {{ color: #C3C8D4; }}
.dc-kpi.is-empty .dc-kpi-ref {{ color: {MUTED}; font-weight: 500; }}
@keyframes dc-rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}

/* ---------- Chips (configuration summary) ---------- */
.dc-chips {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: .7rem; }}
.dc-chip {{ background: {PEACH_2}; border: 1px solid {LINE}; border-radius: 12px; padding: .65rem .85rem; }}
.dc-chip span {{ display: block; font-size: .76rem; color: {MUTED}; font-weight: 600; }}
.dc-chip b {{ display: block; font-size: 1.1rem; color: {NAVY}; font-weight: 800; margin-top: .1rem;
              font-variant-numeric: tabular-nums; }}

/* ---------- Steps ---------- */
.dc-steps {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: .9rem; }}
.dc-step {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 1rem 1.1rem;
            box-shadow: 0 1px 2px rgba(22,30,47,.04); }}
.dc-step-n {{ width: 28px; height: 28px; border-radius: 50%; background: {ACCENT}; color: #fff;
              font-weight: 800; font-size: .85rem; display: grid; place-items: center; margin-bottom: .6rem; }}
.dc-step h5 {{ margin: 0 0 .25rem; font-size: .95rem; font-weight: 800; color: {INK}; }}
.dc-step p {{ margin: 0; font-size: .84rem; color: {MUTED}; line-height: 1.5; }}

/* ---------- Insights ---------- */
.dc-insight {{ display: flex; gap: .85rem; background: {CARD}; border: 1px solid {LINE};
               border-left: 4px solid {NAVY_2}; border-radius: 14px; padding: .9rem 1.05rem; margin-bottom: .7rem;
               box-shadow: 0 1px 2px rgba(22,30,47,.04); }}
.dc-insight.good {{ border-left-color: {OK}; }}
.dc-insight.watch {{ border-left-color: {WARN}; }}
.dc-insight-ico {{ color: {NAVY_2}; flex: none; margin-top: .1rem; }}
.dc-insight.good .dc-insight-ico {{ color: {OK}; }}
.dc-insight.watch .dc-insight-ico {{ color: {WARN}; }}
.dc-insight-title {{ font-weight: 800; font-size: .95rem; color: {INK}; margin-bottom: .15rem; }}
.dc-insight p {{ margin: 0; color: {MUTED}; font-size: .88rem; line-height: 1.55; }}

/* ---------- Load meter (Configure page) ---------- */
.dc-meter {{ height: 10px; border-radius: 999px; background: {PEACH_2}; border: 1px solid {LINE}; overflow: hidden; }}
.dc-meter > div {{ height: 100%; border-radius: 999px; background: {NAVY_2}; }}
.dc-meter.warn > div {{ background: {WARN}; }}
.dc-meter.bad > div {{ background: {BAD}; }}
.dc-param-head {{ display: flex; align-items: center; gap: .6rem; margin-bottom: .15rem; }}
.dc-param-sym {{ width: 32px; height: 32px; border-radius: 10px; background: {PEACH_2}; color: {ACCENT};
                 font-weight: 800; display: grid; place-items: center; flex: none; }}
.dc-param-name {{ font-weight: 800; font-size: .95rem; color: {INK}; }}
.dc-param-help {{ font-size: .82rem; color: {MUTED}; margin: 0 0 .4rem; line-height: 1.45; }}
.dc-hint {{ font-size: .8rem; color: {ACCENT_D}; font-weight: 600; margin-top: -.2rem; }}
.dc-facts {{ display: flex; flex-wrap: wrap; gap: .4rem 1.4rem; font-size: .85rem; color: {MUTED}; }}
.dc-facts b {{ color: {INK}; font-variant-numeric: tabular-nums; }}
.dc-legend {{ display: flex; flex-wrap: wrap; gap: .4rem 1.2rem; font-size: .82rem; color: {MUTED}; margin: .2rem 0 .6rem; }}
.dc-legend i {{ display: inline-block; width: .85rem; height: .85rem; border-radius: 50%; margin-right: .4rem;
                vertical-align: -2px; border: 1.5px solid {ACCENT}; }}

/* ---------- Primary button ---------- */
button[kind="primary"] {{ font-weight: 700; }}

/* ---------- Small screens ---------- */
@media (max-width: 760px) {{
    .block-container {{ padding: 2.4rem .9rem 3rem; }}
    .dc-header {{ padding: 1rem; }}
    .dc-title {{ font-size: 1.15rem; }}
    .dc-kpi-val {{ font-size: 1.6rem; }}
}}
@media (prefers-reduced-motion: reduce) {{ .dc-kpi {{ animation: none; }} }}
</style>
"""


def inject_css():
    import streamlit as st
    st.markdown(CSS, unsafe_allow_html=True)
