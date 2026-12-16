"""Plotly figures for the DataCore dashboard.

Every figure is built from the simulation's own output (request log, event log,
metrics) or from the project's steady-state theory functions. Nothing is
simulated or smoothed here.
"""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import dc_replay as rp
from dc_theme import (BG, FONT, GRID, INK, PEACH_SOFT, PEACH_2, LINE, MUTED, NAVY, NAVY_2,
                      ACCENT)

PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"],
               "responsive": True}
THEORY_COLOR = "#8791A5"
WARM = "#D98A0B"


def _base(fig, title=None, height=360, legend=True):
    fig.update_layout(
        template="plotly_white",
        title=dict(text=title, x=0, xanchor="left", font=dict(size=15, color=INK)) if title else None,
        height=height,
        margin=dict(l=56, r=18, t=70 if title else 30, b=50),
        font=dict(family=FONT, color=INK, size=12),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF",
        hoverlabel=dict(bgcolor=NAVY, font=dict(color="#FFFFFF", family=FONT)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                    bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=LINE)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=LINE)
    return fig


def _hline(fig, T, y, name, color, dash, row=None, col=None):
    trace = go.Scatter(x=[0, T], y=[y, y], mode="lines", name=name,
                       line=dict(color=color, width=2, dash=dash),
                       hovertemplate=f"{name}: %{{y:.4f}}<extra></extra>")
    if row is None:
        fig.add_trace(trace)
    else:
        fig.add_trace(trace, row=row, col=col)


# --------------------------------------------------------------------------
# Load over time
# --------------------------------------------------------------------------
def queue_length_chart(ch, m, theory):
    df, T = ch["queue"], m["observation_time"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["minute"], y=df["value"], mode="lines", name="Queue length (per time slice)",
        line=dict(color=ACCENT, width=2), fill="tozeroy", fillcolor="rgba(181,26,43,.12)",
        hovertemplate="Minute %{x:.1f}<br>Avg. waiting: %{y:.3f} requests<extra></extra>"))
    _hline(fig, T, m["average_queue_length"], "Run average (Lq)", NAVY_2, "dash")
    _hline(fig, T, theory["theory_Lq"], "Steady-state theory (Lq)", THEORY_COLOR, "dot")
    _base(fig, "Queue length over time")
    fig.update_xaxes(title="Simulation time (minutes)", range=[0, T])
    fig.update_yaxes(title="Requests waiting", rangemode="tozero")
    return fig


def utilization_time_chart(ch, m, theory):
    df, T = ch["utilization"], m["observation_time"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["minute"], y=df["value"], mode="lines", name="Utilization (per time slice)",
        line=dict(color=NAVY_2, width=2), fill="tozeroy", fillcolor="rgba(36,47,73,.10)",
        hovertemplate="Minute %{x:.1f}<br>Busy: %{y:.1f}%<extra></extra>"))
    _hline(fig, T, m["server_utilization"] * 100, "Run average", ACCENT, "dash")
    _hline(fig, T, theory["theory_utilization"] * 100, "Steady-state theory (ρ)", THEORY_COLOR, "dot")
    _base(fig, "Server utilization over time")
    fig.update_xaxes(title="Simulation time (minutes)", range=[0, T])
    fig.update_yaxes(title="Servers busy (%)", range=[0, 100])
    return fig


def flow_chart(flow, m, p):
    """Arrivals and completions per minute in each slice, with run-level references."""
    T = m["observation_time"]
    half = T / len(flow) / 2
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=flow["minute"], y=flow["arrivals_per_min"], name="Arrivals per minute",
        marker=dict(color=PEACH_SOFT, line=dict(color=ACCENT, width=0.6)), width=half * 2,
        customdata=flow["arrivals"],
        hovertemplate="Minute %{x:.1f}<br>%{y:.2f} arrivals/min (%{customdata} requests)<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=flow["minute"], y=flow["completions_per_min"], mode="lines+markers",
        name="Completions per minute", line=dict(color=NAVY_2, width=2), marker=dict(size=4),
        customdata=flow["completions"],
        hovertemplate="Minute %{x:.1f}<br>%{y:.2f} completions/min (%{customdata} requests)<extra></extra>"))
    _hline(fig, T, p["lam"], "Arrival rate λ (input)", ACCENT, "dash")
    _hline(fig, T, m["throughput"], "Run throughput", THEORY_COLOR, "dot")
    _base(fig, "Arrivals and completions per minute")
    fig.update_xaxes(title="Simulation time (minutes)", range=[0, T])
    fig.update_yaxes(title="Requests per minute", rangemode="tozero")
    return fig


# --------------------------------------------------------------------------
# Waiting and service
# --------------------------------------------------------------------------
def waiting_histogram(ch):
    h = ch["wait_hist"]
    fig = go.Figure()
    if len(h):
        centers = (h["start"] + h["end"]) / 2
        fig.add_trace(go.Bar(
            x=centers, y=h["count"], width=(h["end"] - h["start"]),
            marker=dict(color=ACCENT, opacity=0.9),
            customdata=np.stack([h["start"], h["end"]], axis=-1),
            hovertemplate="%{customdata[0]:.3f} to %{customdata[1]:.3f} min<br>%{y} requests<extra></extra>"))
    _base(fig, "Waiting-time distribution (requests that had to wait)", legend=False)
    fig.update_xaxes(title="Waiting time (minutes)", rangemode="tozero")
    fig.update_yaxes(title="Number of requests")
    return fig


def arrival_service_histograms(inter, service, p):
    """Observed inter-arrival and service times against the model's exponential input."""
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.1, subplot_titles=(
        f"Time between arrivals · mean {inter['mean']:.3f} min (1/λ = {1 / p['lam']:.3f})",
        f"Service time · mean {service['mean']:.3f} min (1/μ = {1 / p['mu']:.3f})"))
    for col, d, name in ((1, inter, "Observed gaps"), (2, service, "Observed service times")):
        h = d["hist"]
        centers = (h["start"] + h["end"]) / 2
        fig.add_trace(go.Bar(
            x=centers, y=h["count"], width=(h["end"] - h["start"]), name=name,
            marker=dict(color=PEACH_SOFT, line=dict(color=ACCENT, width=0.6)),
            customdata=np.stack([h["start"], h["end"]], axis=-1),
            hovertemplate="%{customdata[0]:.3f} to %{customdata[1]:.3f} min<br>%{y} requests<extra></extra>"),
            row=1, col=col)
        fig.add_trace(go.Scatter(
            x=centers, y=h["expected"], mode="lines", name="Exponential model (input)",
            line=dict(color=NAVY_2, width=2, dash="dash"), showlegend=(col == 1),
            hovertemplate="Expected: %{y:.1f} requests<extra></extra>"), row=1, col=col)
        fig.update_xaxes(title="Minutes", row=1, col=col, rangemode="tozero")
    fig.update_yaxes(title="Number of requests", row=1, col=1)
    _base(fig, None, height=360)
    fig.update_layout(margin=dict(l=56, r=18, t=60, b=50), showlegend=False)
    fig.update_annotations(font=dict(size=12, color=INK))
    return fig


# --------------------------------------------------------------------------
# Servers
# --------------------------------------------------------------------------
def server_utilization_chart(ch, m):
    srv = ch["servers"]
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=srv["server"], y=srv["value"], name="Busy share of [0, T]",
        marker=dict(color=ACCENT, opacity=0.92),
        text=[f"{v:.1f}%" for v in srv["value"]] if len(srv) <= 12 else None,
        textposition="outside", cliponaxis=False,
        hovertemplate="%{x}<br>Utilization: %{y:.2f}%<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=[srv["server"].iloc[0], srv["server"].iloc[-1]],
        y=[m["server_utilization"] * 100] * 2, mode="lines", name="Average over all servers",
        line=dict(color=NAVY_2, width=2, dash="dash"),
        hovertemplate="Average: %{y:.2f}%<extra></extra>"))
    _base(fig, "Utilization by server")
    fig.update_yaxes(title="Busy share of [0, T] (%)", range=[0, 112])
    fig.update_xaxes(tickangle=0 if len(srv) <= 6 else -60)
    return fig


def served_per_server_chart(served):
    fig = go.Figure(data=[go.Bar(
        x=served["server"], y=served["served"], marker=dict(color=NAVY_2, opacity=0.9),
        text=[f"{v:,}" for v in served["served"]] if len(served) <= 12 else None,
        textposition="outside", cliponaxis=False,
        hovertemplate="%{x}<br>%{y:,} requests served<extra></extra>")])
    _base(fig, "Requests served by each server", legend=False)
    fig.update_yaxes(title="Requests served (incl. drain period)", rangemode="tozero")
    fig.update_xaxes(tickangle=0 if len(served) <= 6 else -60)
    return fig


# --------------------------------------------------------------------------
# Simulation vs theory
# --------------------------------------------------------------------------
def comparison_chart(ch):
    comp = ch["comparison_long"]
    measures = list(dict.fromkeys(comp["measure"]))
    fig = make_subplots(rows=2, cols=2, subplot_titles=measures,
                        horizontal_spacing=0.12, vertical_spacing=0.2)
    colors = {"Simulation": ACCENT, "Theory": PEACH_SOFT}
    for i, measure in enumerate(measures):
        row, col = divmod(i, 2)
        sub = comp[comp["measure"] == measure]
        fig.add_trace(go.Bar(
            x=sub["source"], y=sub["value"], marker=dict(color=[colors[s] for s in sub["source"]],
                                                         line=dict(color=ACCENT, width=1)),
            text=[f"{v:.4f}" for v in sub["value"]], textposition="outside", cliponaxis=False,
            hovertemplate="%{x}: %{y:.4f}<extra></extra>", showlegend=False),
            row=row + 1, col=col + 1)
        top = float(sub["value"].max()) * 1.25 or 1.0
        fig.update_yaxes(range=[0, top], row=row + 1, col=col + 1)
    _base(fig, None, height=520, legend=False)
    fig.update_layout(margin=dict(l=50, r=18, t=50, b=40))
    fig.update_annotations(font=dict(size=12, color=INK))
    return fig


# --------------------------------------------------------------------------
# Animated replay of the real event log
# --------------------------------------------------------------------------
def _replay_traces(p, geom):
    size = geom["marker"]
    return [
        go.Scatter(x=p["arrivals"]["x"], y=p["arrivals"]["y"], mode="markers+text",
                   text=p["arrivals"]["text"], textfont=dict(size=10, color=NAVY),
                   marker=dict(size=28, color="#FFA586", opacity=0.9, line=dict(color="#FFFFFF", width=1.5)),
                   hovertext=p["arrivals"]["hover"], hoverinfo="text", showlegend=False),
        go.Scatter(x=p["queue"]["x"], y=p["queue"]["y"], mode="markers+text",
                   text=p["queue"]["text"], textfont=dict(size=10, color=NAVY),
                   marker=dict(size=28, color=PEACH_SOFT, line=dict(color=ACCENT, width=1.5)),
                   hovertext=p["queue"]["hover"], hoverinfo="text", showlegend=False),
        go.Scatter(x=p["servers"]["x"], y=p["servers"]["y"], mode="markers+text",
                   text=p["servers"]["text"],
                   textfont=dict(size=11, color=p["servers"]["textcolor"]),
                   marker=dict(symbol="square", size=size, color=p["servers"]["color"],
                               line=dict(color=ACCENT, width=1.5)),
                   hovertext=p["servers"]["hover"], hoverinfo="text", showlegend=False),
        go.Scatter(x=p["done"]["x"], y=p["done"]["y"], mode="markers+text",
                   text=p["done"]["text"], textfont=dict(size=10, color=NAVY),
                   marker=dict(size=28, color="#A3ABBB", line=dict(color="#FFFFFF", width=1.5)),
                   hovertext=p["done"]["hover"], hoverinfo="text", showlegend=False),
        go.Scatter(x=p["counters"]["x"], y=p["counters"]["y"], mode="text",
                   text=p["counters"]["text"], textfont=dict(size=13, color=INK),
                   hoverinfo="skip", showlegend=False),
    ]


def replay_figure(log, c, times, frame_ms=90):
    """Animated Plotly figure: one frame per entry in ``times`` (minutes)."""
    geom = rp.geometry(c)
    H, mid = geom["H"], geom["mid"]
    payloads = [rp.frame_payload(rp.system_state(log, float(t)), geom) for t in times]

    fig = go.Figure(
        data=_replay_traces(payloads[0], geom),
        frames=[go.Frame(data=_replay_traces(pl, geom), name=f"f{i}", traces=[0, 1, 2, 3, 4])
                for i, pl in enumerate(payloads)])

    shapes, annotations = [], []
    titles = {"arrivals": "Incoming customers", "queue": "Waiting queue (first come, first served)",
              "servers": "Servers", "done": "Completed"}
    for key, (x0, x1) in rp.LANES.items():
        shapes.append(dict(type="rect", xref="x", yref="y", x0=x0, x1=x1, y0=0.95, y1=H - 0.75,
                           fillcolor=PEACH_2, line=dict(color=LINE, width=1), layer="below"))
        annotations.append(dict(x=(x0 + x1) / 2, y=H - 0.35, xref="x", yref="y", showarrow=False,
                                text=f"<b>{titles[key]}</b>", font=dict(size=12, color=INK)))
    keys = list(rp.LANES)
    for a, b in zip(keys[:-1], keys[1:]):
        annotations.append(dict(x=rp.LANES[b][0] - 0.4, y=mid, ax=rp.LANES[a][1] + 0.4, ay=mid,
                                xref="x", yref="y", axref="x", ayref="y", showarrow=True,
                                arrowhead=3, arrowsize=1, arrowwidth=1.6, arrowcolor=MUTED, text=""))
    for sid, (x, y) in enumerate(geom["servers"], 1):
        annotations.append(dict(x=x, y=y - 0.55, xref="x", yref="y", showarrow=False,
                                text=f"S{sid}", font=dict(size=9, color=MUTED)))

    steps = [dict(method="animate", label=f"{t:.1f}",
                  args=[[f"f{i}"], dict(mode="immediate", frame=dict(duration=0, redraw=True),
                                        transition=dict(duration=0))])
             for i, t in enumerate(times)]
    fig.update_layout(
        template="plotly_white", height=geom["height_px"],
        margin=dict(l=8, r=8, t=8, b=120),
        font=dict(family=FONT, color=INK), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF",
        xaxis=dict(visible=False, range=[0, 100], fixedrange=True),
        yaxis=dict(visible=False, range=[0, H], fixedrange=True),
        shapes=shapes, annotations=annotations, showlegend=False, dragmode=False,
        hoverlabel=dict(bgcolor=NAVY, font=dict(color="#FFFFFF", family=FONT)),
        updatemenus=[dict(
            type="buttons", direction="left", showactive=False, x=0.0, xanchor="left",
            y=0, yanchor="top", pad=dict(t=34, r=8),
            buttons=[
                dict(label="▶  Play", method="animate",
                     args=[None, dict(frame=dict(duration=frame_ms, redraw=True), fromcurrent=True,
                                      transition=dict(duration=0), mode="immediate")]),
                dict(label="❚❚  Pause", method="animate",
                     args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate",
                                        transition=dict(duration=0))]),
            ])],
        sliders=[dict(active=0, steps=steps, x=0.2, len=0.8, y=0, yanchor="top",
                      pad=dict(t=34, b=0), ticklen=0, minorticklen=0,
                      font=dict(size=1, color="rgba(0,0,0,0)"),
                      currentvalue=dict(prefix="Simulation time: ", suffix=" min", visible=True,
                                        xanchor="left", font=dict(size=13, color=INK)),
                      bgcolor=LINE, bordercolor=LINE, activebgcolor=ACCENT)],
    )
    return fig
