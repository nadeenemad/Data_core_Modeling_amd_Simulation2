"""Export helpers: summary CSV and a standalone, printable HTML report (pure Python).

No extra dependencies: the report is one HTML file with inline CSS and inline SVG
charts drawn from the run's own data. Use the browser's Print dialog to save it as PDF.
"""
from datetime import datetime
from html import escape

import pandas as pd

from dc_stats import last_departure


def file_tag(result):
    p = result["params"]
    return f'mm{p["c"]}_lam{p["lam"]:g}_mu{p["mu"]:g}_T{p["T"]:g}_seed{p["seed"]}'


def summary_dataframe(result):
    """One row: the parameters used, the five metrics, and the theory references."""
    p, m, th = result["params"], result["metrics"], result["theory"]
    row = {
        "arrival_rate_lambda": p["lam"], "service_rate_mu": p["mu"], "servers": p["c"],
        "simulation_time_T": p["T"], "seed": p["seed"],
        "average_waiting_time_min": m["average_waiting_time"],
        "average_time_in_system_min": m["average_time_in_system"],
        "average_queue_length": m["average_queue_length"],
        "server_utilization": m["server_utilization"],
        "throughput_per_min": m["throughput"],
        "total_arrivals": m["total_arrivals"],
        "completed_during_observation": m["completed_during_observation"],
        "total_completed": m["total_completed"],
        "drain_end_time_min": m["drain_end_time"],
        "theory_Wq_min": th["theory_Wq"], "theory_W_min": th["theory_W"],
        "theory_Lq": th["theory_Lq"], "theory_utilization": th["theory_utilization"],
    }
    return pd.DataFrame([row])


def summary_csv(result):
    return summary_dataframe(result).to_csv(index=False).encode()


# --------------------------------------------------------------------------
# Tiny inline SVG charts
# --------------------------------------------------------------------------
def _svg_area(xs, ys, x_max, y_max, color="#B51A2B", w=640, h=170):
    if not len(xs) or y_max <= 0:
        return ""
    pad_l, pad_b, pad_t, pad_r = 40, 24, 8, 8
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    pts = [(pad_l + x / x_max * iw, pad_t + ih - min(y / y_max, 1) * ih) for x, y in zip(xs, ys)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pad_l},{pad_t + ih} {line} {pad_l + iw},{pad_t + ih}"
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">'
            f'<line x1="{pad_l}" y1="{pad_t + ih}" x2="{pad_l + iw}" y2="{pad_t + ih}" stroke="#E9E1DD"/>'
            f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + ih}" stroke="#E9E1DD"/>'
            f'<polygon points="{area}" fill="{color}" opacity=".14"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="2"/>'
            f'<text x="{pad_l - 6}" y="{pad_t + 10}" text-anchor="end" font-size="10" fill="#5F6778">{y_max:.2f}</text>'
            f'<text x="{pad_l - 6}" y="{pad_t + ih}" text-anchor="end" font-size="10" fill="#5F6778">0</text>'
            f'<text x="{pad_l}" y="{h - 6}" font-size="10" fill="#5F6778">0</text>'
            f'<text x="{pad_l + iw}" y="{h - 6}" text-anchor="end" font-size="10" fill="#5F6778">{x_max:g} min</text>'
            '</svg>')


def _svg_bars(labels, values, w=640, h=150):
    if not len(values):
        return ""
    top = max(max(values), 1e-9) * 1.15
    pad_l, pad_b, pad_t = 40, 26, 10
    iw, ih = w - pad_l - 8, h - pad_t - pad_b
    slot = iw / len(values)
    bar = min(48, slot * 0.6)
    parts = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img">']
    for i, (lab, v) in enumerate(zip(labels, values)):
        bh = v / top * ih
        x = pad_l + i * slot + (slot - bar) / 2
        parts.append(f'<rect x="{x:.1f}" y="{pad_t + ih - bh:.1f}" width="{bar:.1f}" height="{bh:.1f}" '
                     f'rx="4" fill="#B51A2B"/>')
        if len(values) <= 12:
            parts.append(f'<text x="{x + bar / 2:.1f}" y="{pad_t + ih - bh - 4:.1f}" text-anchor="middle" '
                         f'font-size="10" fill="#161E2F">{v:.1f}%</text>')
            parts.append(f'<text x="{x + bar / 2:.1f}" y="{h - 8}" text-anchor="middle" font-size="10" '
                         f'fill="#5F6778">{escape(lab)}</text>')
    parts.append("</svg>")
    return "".join(parts)


REPORT_CSS = """
body{font-family:Manrope,'Segoe UI',system-ui,sans-serif;color:#161E2F;background:#FBF8F6;margin:0;padding:2rem}
.page{max-width:900px;margin:0 auto;background:#fff;border:1px solid #E9E1DD;border-radius:16px;overflow:hidden}
header{background:linear-gradient(115deg,#161E2F,#242F49 60%,#541A2E);color:#fff;padding:1.6rem 2rem}
header h1{margin:0;font-size:1.5rem}header p{margin:.3rem 0 0;color:#E9D9D3;font-size:.9rem}
main{padding:1.6rem 2rem 2rem}h2{font-size:1.05rem;margin:1.6rem 0 .6rem;color:#161E2F}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{text-align:left;padding:.5rem .7rem;border-bottom:1px solid #E9E1DD}
th{background:#FFF1EA;color:#242F49}td.n{font-variant-numeric:tabular-nums}
.note{color:#5F6778;font-size:.82rem;line-height:1.5}
.ins{border-left:4px solid #B51A2B;background:#FFF8F5;padding:.55rem .9rem;margin:.5rem 0;border-radius:0 10px 10px 0}
.ins.good{border-color:#1F9D6B}.ins.watch{border-color:#D98A0B}
.ins b{display:block;font-size:.92rem}.ins span{font-size:.86rem;color:#4A5366}
@media print{body{background:#fff;padding:0}.page{border:none}}
"""


def report_html(result, insights):
    p, m, th, ch = result["params"], result["metrics"], result["theory"], result["charts"]
    stamp = result.get("finished_at") or datetime.now()
    rows_params = [("Arrival rate λ", f'{p["lam"]:g} requests/min'),
                   ("Service rate μ", f'{p["mu"]:g} requests/min per server'),
                   ("Number of servers c", f'{p["c"]}'),
                   ("Simulation time T", f'{p["T"]:g} min'),
                   ("Random seed", f'{p["seed"]}')]
    rows_metrics = [
        ("Average waiting time", f'{m["average_waiting_time"]:.4f} min', f'{th["theory_Wq"]:.4f} min'),
        ("Average time in system", f'{m["average_time_in_system"]:.4f} min', f'{th["theory_W"]:.4f} min'),
        ("Average queue length", f'{m["average_queue_length"]:.4f}', f'{th["theory_Lq"]:.4f}'),
        ("Server utilization", f'{m["server_utilization"] * 100:.2f} %', f'{th["theory_utilization"] * 100:.2f} %'),
        ("Throughput", f'{m["throughput"]:.3f} req/min', f'λ = {p["lam"]:g} req/min'),
    ]

    def table(head, rows):
        th_ = "".join(f"<th>{escape(h)}</th>" for h in head)
        body = "".join("<tr>" + "".join(f'<td class="n">{escape(str(v))}</td>' for v in r) + "</tr>"
                       for r in rows)
        return f"<table><tr>{th_}</tr>{body}</table>"

    charts = ""
    if ch is not None:
        q = ch["queue"]
        charts += ("<h2>Queue length over time</h2>"
                   + _svg_area(q["minute"].tolist(), q["value"].tolist(), p["T"],
                               max(float(q["value"].max()), 1e-9))
                   + '<p class="note">Time-weighted average number of waiting requests in each of '
                     f"{len(q)} equal slices of [0, T].</p>")
        s = ch["servers"]
        charts += ("<h2>Utilization by server</h2>"
                   + _svg_bars(s["server"].tolist(), s["value"].tolist())
                   + '<p class="note">Share of [0, T] each server was busy (%).</p>')

    ins = "".join(f'<div class="ins {escape(i["tone"])}"><b>{escape(i["title"])}</b>'
                  f'<span>{escape(i["text"])}</span></div>' for i in insights)
    facts = [("Total arrivals", f'{m["total_arrivals"]:,}'),
             ("Completed during [0, T]", f'{m["completed_during_observation"]:,}'),
             ("All completed (incl. drain)", f'{m["total_completed"]:,}'),
             ("Last departure", f'{last_departure(result["requests_df"]):.2f} min')]

    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>DataCore simulation report</title><style>{REPORT_CSS}</style></head><body>"
        f'<div class="page"><header><h1>DataCore Simulation Report</h1>'
        f"<p>M/M/{p['c']} queueing simulation · generated {stamp:%Y-%m-%d %H:%M}</p></header><main>"
        f"<h2>Parameters used</h2>{table(['Parameter', 'Value'], rows_params)}"
        f"<h2>Performance metrics</h2>{table(['Metric', 'Simulation', 'Steady-state theory'], rows_metrics)}"
        f'<p class="note">Throughput counts completions during [0, T] divided by T. Utilization and queue '
        f"length are measured over [0, T]; waiting and system time use every request that arrived in [0, T].</p>"
        f"<h2>Run facts</h2>{table(['Item', 'Value'], facts)}"
        f"{charts}"
        f"<h2>Insights</h2>{ins}"
        f'<p class="note">Model: Poisson arrivals, exponential service times, one shared first-come-first-served '
        f"queue, c identical servers (SimPy). Theory values are steady-state M/M/c formulas; a single finite "
        f"run is expected to differ from them.</p></main></div></body></html>"
    ).encode()
