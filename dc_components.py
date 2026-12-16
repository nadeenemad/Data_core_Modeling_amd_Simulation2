"""HTML snippets for the dashboard (pure functions that return strings).

Every string is built without blank lines or indented lines so that
Streamlit's markdown parser treats it as one HTML block.
"""
from html import escape

from dc_theme import LOGO_SVG, OK, WARN, BAD, ACCENT, icon

STATUS_COLORS = {"ready": "#FFD3C2", "ok": OK, "warn": WARN, "bad": BAD}


def header_html(status_text, status_tone="ready"):
    dot = STATUS_COLORS.get(status_tone, "#FFD3C2")
    return (
        '<div class="dc-header">'
        f'<div class="dc-brand"><div class="dc-logo">{LOGO_SVG}</div>'
        '<div><div class="dc-name">DataCore</div>'
        '<div class="dc-title" role="heading" aria-level="1">DataCore Simulation Platform</div>'
        '<div class="dc-subtitle">Queueing System Simulation &amp; Performance Analytics</div></div></div>'
        f'<div class="dc-pill" role="status"><span class="dc-dot" style="background:{dot}"></span>'
        f'{escape(status_text)}</div></div>'
    )


def section_html(title, subtitle=None):
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    return f'<div class="dc-section"><h3>{escape(title)}</h3>{sub}</div>'


# --------------------------------------------------------------------------
# KPI cards
# --------------------------------------------------------------------------
KPI_INFO = [
    ("wait", "clock", "Average Waiting Time",
     "Mean time a request waits in the queue before service starts."),
    ("system", "hourglass", "Average Time in System",
     "Waiting time plus service time, from arrival to departure."),
    ("queue", "queue", "Average Queue Length",
     "Time-weighted number of requests waiting (not in service) over [0, T]."),
    ("util", "gauge", "Server Utilization",
     "Share of total server capacity that was busy over [0, T], averaged across servers."),
    ("thru", "trend", "Throughput",
     "Requests completed during [0, T] divided by T."),
]


def kpi_specs(result):
    """The five backend metrics, formatted for display (values are not recomputed)."""
    p, m, th = result["params"], result["metrics"], result["theory"]
    values = {
        "wait": (f'{m["average_waiting_time"]:.4f}', "min",
                 f'Theory Wq: {th["theory_Wq"]:.4f} min'),
        "system": (f'{m["average_time_in_system"]:.4f}', "min",
                   f'Theory W: {th["theory_W"]:.4f} min'),
        "queue": (f'{m["average_queue_length"]:.4f}', "requests",
                  f'Theory Lq: {th["theory_Lq"]:.4f}'),
        "util": (f'{m["server_utilization"] * 100:.2f}', "%",
                 f'Theory ρ: {th["theory_utilization"] * 100:.2f} %'),
        "thru": (f'{m["throughput"]:.3f}', "req/min",
                 f'Arrival rate λ: {p["lam"]:g} req/min'),
    }
    return [dict(key=k, icon=i, name=n, desc=d, value=values[k][0],
                 unit=values[k][1], ref=values[k][2]) for k, i, n, d in KPI_INFO]


def kpi_placeholders():
    return [dict(key=k, icon=i, name=n, desc=d, value="—", unit="",
                 ref="Available after a run", empty=True) for k, i, n, d in KPI_INFO]


def kpi_grid_html(specs):
    cards = []
    for s in specs:
        cls = "dc-kpi is-empty" if s.get("empty") else "dc-kpi"
        unit = f'<span class="dc-kpi-unit">{escape(s["unit"])}</span>' if s["unit"] else ""
        cards.append(
            f'<div class="{cls}" data-metric="{s["key"]}">'
            f'<div class="dc-kpi-top"><div class="dc-kpi-ico">{icon(s["icon"], 18)}</div>'
            f'<div class="dc-kpi-name">{escape(s["name"])}</div></div>'
            f'<div class="dc-kpi-val">{escape(s["value"])}{unit}</div>'
            f'<div class="dc-kpi-ref">{escape(s["ref"])}</div>'
            f'<p class="dc-kpi-desc">{escape(s["desc"])}</p></div>')
    return f'<div class="dc-kpis">{"".join(cards)}</div>'


# --------------------------------------------------------------------------
# Overview pieces
# --------------------------------------------------------------------------
def chips_html(pairs):
    items = "".join(f'<div class="dc-chip"><span>{escape(str(k))}</span><b>{escape(str(v))}</b></div>'
                    for k, v in pairs)
    return f'<div class="dc-chips">{items}</div>'


def steps_html(steps):
    items = "".join(
        f'<div class="dc-step"><div class="dc-step-n">{i}</div>'
        f'<h5>{escape(t)}</h5><p>{escape(d)}</p></div>'
        for i, (t, d) in enumerate(steps, 1))
    return f'<div class="dc-steps">{items}</div>'


PROCESS_STEPS = [
    ("Configure", "Choose the arrival rate λ, the service rate μ, the number of servers c and "
                  "the simulation time T. Invalid or unstable inputs are blocked."),
    ("Generate arrivals", "Requests arrive at random: gaps between arrivals are exponential with mean "
                          "1/λ (a Poisson process). Arrivals stop at time T."),
    ("Queue and serve", "A SimPy model sends requests through one shared first-come-first-served "
                        "queue. Each request needs an exponential service time with mean 1/μ."),
    ("Measure", "Requests already in the system finish after T. The five metrics are then computed "
                "and compared with steady-state M/M/c theory."),
]

# Conceptual diagram (static). Not simulation data.
PIPELINE_SVG = """<div class="dc-card" style="padding:.8rem 1rem">
<svg viewBox="0 0 1000 215" width="100%" role="img" aria-label="Queueing system: arrivals join a queue, are served by c servers and leave">
<defs><marker id="dcArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#8791A5"/></marker></defs>
<g font-family="Manrope, Segoe UI, sans-serif">
<rect x="10" y="14" width="205" height="128" rx="16" fill="#FFFFFF" stroke="#E9E1DD"/>
<circle cx="60" cy="52" r="10" fill="#FFA586"/><circle cx="98" cy="52" r="10" fill="#FFA586"/><circle cx="136" cy="52" r="10" fill="#FFD3C2"/>
<path d="M150 52h26" stroke="#8791A5" stroke-width="2" stroke-dasharray="3 4" fill="none"/>
<text x="112" y="96" text-anchor="middle" font-size="16" font-weight="800" fill="#161E2F">Arrivals</text>
<text x="112" y="118" text-anchor="middle" font-size="12.5" fill="#5F6778">Customers arrive at random</text>
<rect x="272" y="14" width="205" height="128" rx="16" fill="#FFFFFF" stroke="#E9E1DD"/>
<circle cx="308" cy="52" r="10" fill="#FFD3C2" stroke="#B51A2B" stroke-width="1.5"/><circle cx="338" cy="52" r="10" fill="#FFD3C2" stroke="#B51A2B" stroke-width="1.5"/><circle cx="368" cy="52" r="10" fill="#FFD3C2" stroke="#B51A2B" stroke-width="1.5"/><circle cx="398" cy="52" r="10" fill="#FFD3C2" stroke="#B51A2B" stroke-width="1.5"/><circle cx="428" cy="52" r="10" fill="#FFD3C2" stroke="#B51A2B" stroke-width="1.5"/>
<text x="374" y="96" text-anchor="middle" font-size="16" font-weight="800" fill="#161E2F">Waiting queue</text>
<text x="374" y="118" text-anchor="middle" font-size="12.5" fill="#5F6778">First come, first served</text>
<rect x="534" y="14" width="205" height="128" rx="16" fill="#FFFFFF" stroke="#E9E1DD"/>
<rect x="572" y="36" width="34" height="34" rx="7" fill="#B51A2B"/><rect x="618" y="36" width="34" height="34" rx="7" fill="#B51A2B"/><rect x="664" y="36" width="34" height="34" rx="7" fill="#F0EAE6" stroke="#FFD3C2"/>
<text x="636" y="96" text-anchor="middle" font-size="16" font-weight="800" fill="#161E2F">Servers</text>
<text x="636" y="118" text-anchor="middle" font-size="12.5" fill="#5F6778">c identical servers</text>
<rect x="796" y="14" width="194" height="128" rx="16" fill="#FFFFFF" stroke="#E9E1DD"/>
<circle cx="893" cy="52" r="20" fill="#FFF1EA" stroke="#B51A2B" stroke-width="1.8"/><path d="M883 52l8 8 14-16" stroke="#B51A2B" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
<text x="893" y="96" text-anchor="middle" font-size="16" font-weight="800" fill="#161E2F">Completed</text>
<text x="893" y="118" text-anchor="middle" font-size="12.5" fill="#5F6778">Customers leave the system</text>
<path d="M219 78h48" stroke="#8791A5" stroke-width="2" marker-end="url(#dcArrow)" fill="none"/>
<path d="M481 78h48" stroke="#8791A5" stroke-width="2" marker-end="url(#dcArrow)" fill="none"/>
<path d="M743 78h48" stroke="#8791A5" stroke-width="2" marker-end="url(#dcArrow)" fill="none"/>
<text x="112" y="172" text-anchor="middle" font-size="13" font-weight="700" fill="#8E1423">rate λ per minute</text>
<text x="374" y="172" text-anchor="middle" font-size="13" font-weight="700" fill="#8E1423">one shared line</text>
<text x="636" y="172" text-anchor="middle" font-size="13" font-weight="700" fill="#8E1423">rate μ per server</text>
<text x="893" y="172" text-anchor="middle" font-size="13" font-weight="700" fill="#8E1423">counted as throughput</text>
<text x="500" y="203" text-anchor="middle" font-size="12" fill="#5F6778">Conceptual diagram of the M/M/c model simulated by this platform</text>
</g></svg></div>"""
PIPELINE_SVG = PIPELINE_SVG.replace("\n", "")


# --------------------------------------------------------------------------
# Insights
# --------------------------------------------------------------------------
_TONE_ICON = {"good": "check", "watch": "alert", "info": "info"}


def insight_html(item):
    tone = item.get("tone", "info")
    return (f'<div class="dc-insight {tone}"><div class="dc-insight-ico">{icon(_TONE_ICON[tone], 22)}</div>'
            f'<div><div class="dc-insight-title">{escape(item["title"])}</div>'
            f'<p>{escape(item["text"])}</p></div></div>')


# --------------------------------------------------------------------------
# Configuration page helpers
# --------------------------------------------------------------------------
def param_head_html(symbol, name, helptext):
    return (f'<div class="dc-param-head"><div class="dc-param-sym">{escape(symbol)}</div>'
            f'<div class="dc-param-name">{escape(name)}</div></div>'
            f'<p class="dc-param-help">{escape(helptext)}</p>')


def load_meter_html(rho):
    """Bar showing rho = lambda / (c * mu). Full bar = 100 % of capacity."""
    width = max(0.0, min(rho, 1.0)) * 100
    cls = "bad" if rho >= 1 else "warn" if rho >= 0.9 else ""
    return f'<div class="dc-meter {cls}"><div style="width:{width:.1f}%"></div></div>'


def legend_html():
    return ('<div class="dc-legend">'
            '<span><i style="background:#FFD3C2"></i>Customer waiting in the queue</span>'
            '<span><i style="background:#FFA586"></i>Latest arrivals</span>'
            f'<span><i style="background:{ACCENT}"></i>Server busy (request number shown)</span>'
            '<span><i style="background:#F0EAE6"></i>Server idle</span>'
            '<span><i style="background:#A3ABBB"></i>Latest completed</span></div>')


def kv_card_html(title, rows):
    """Small two-column card: label on the left, value on the right."""
    body = "".join(
        f'<div style="display:flex;justify-content:space-between;gap:1rem;padding:.42rem 0;'
        f'border-bottom:1px solid #F0EAE6"><span style="color:#5F6778;font-size:.88rem">{escape(str(k))}</span>'
        f'<b style="font-size:.9rem;font-variant-numeric:tabular-nums">{escape(str(v))}</b></div>'
        for k, v in rows)
    return f'<div class="dc-card"><h4>{escape(title)}</h4>{body}</div>'


def facts_html(pairs):
    items = "".join(f'<span>{escape(str(k))} <b>{escape(str(v))}</b></span>' for k, v in pairs)
    return f'<div class="dc-facts">{items}</div>'
