"""Plain-language insights derived from a finished run (pure Python).

Every sentence is built from numbers the simulation produced (metrics, request
log, event log) or from the project's own steady-state M/M/c formulas
(``gui_analysis.theory_values``). Thresholds are rules of thumb and are worded
as such; nothing here claims more than the data shows.
"""
import numpy as np

from gui_analysis import theory_values, validate_inputs
from dc_stats import peak_queue


def _load_label(rho):
    if rho < 0.6:
        return "light", "good"
    if rho < 0.8:
        return "moderate", "info"
    if rho < 0.9:
        return "heavy", "watch"
    return "very heavy", "watch"


def build_insights(result):
    """List of {group, tone, title, text} dicts. tone is good / info / watch."""
    p, m, th, ch = result["params"], result["metrics"], result["theory"], result["charts"]
    lam, mu, c, T = p["lam"], p["mu"], p["c"], p["T"]
    rho = lam / (c * mu)
    wq, lq, util, thr = (m["average_waiting_time"], m["average_queue_length"],
                         m["server_utilization"], m["throughput"])
    out = []

    # --- load ---------------------------------------------------------------
    label, tone = _load_label(rho)
    text = (f"Requests arrive at λ = {lam:g} per minute and the {c} server{'s' if c > 1 else ''} "
            f"can finish up to c·μ = {c * mu:g} per minute, so ρ = λ/(c·μ) = {rho:.3f}. "
            f"That is a {label} load. ")
    text += ("In queueing theory, waiting grows very quickly as ρ approaches 1."
             if rho >= 0.8 else "There is comfortable spare capacity.")
    out.append(dict(group="Load", tone=tone, title=f"The system is under {label} load", text=text))

    if ch is None:
        return out

    # --- waiting ------------------------------------------------------------
    no_wait = ch["no_wait_pct"]
    ratio = wq * mu                       # mean wait expressed in mean service times
    if ratio < 0.5:
        wtone, wtitle = "good", "Waiting times are short"
    elif ratio < 1:
        wtone, wtitle = "info", "Waiting is shorter than a typical service"
    elif ratio < 3:
        wtone, wtitle = "info", "Waiting is longer than a typical service"
    else:
        wtone, wtitle = "watch", "Waiting times are long"
    out.append(dict(
        group="Waiting and queue", tone=wtone, title=wtitle,
        text=(f"{no_wait:.1f}% of requests started service immediately. Across all requests the "
              f"average wait was {wq:.4f} min ({wq * 60:.1f} s), which is {ratio:.2f}× the average "
              f"service time of {1 / mu:.4f} min.")))

    pk = peak_queue(result["events_df"])
    qtone = "good" if lq < 1 else "info" if lq < 5 else "watch"
    out.append(dict(
        group="Waiting and queue", tone=qtone,
        title="Queue size over the run",
        text=(f"On average {lq:.4f} requests were waiting at any moment (time-weighted over [0, T]). "
              f"The longest queue recorded in the event log was {pk} request{'s' if pk != 1 else ''}.")))

    # --- servers ------------------------------------------------------------
    util_text = (f"Servers were busy {util * 100:.1f}% of the time on average, against "
                 f"ρ = {rho * 100:.1f}% predicted by theory.")
    utone = "good" if util < 0.8 else "watch"
    if c > 1:
        vals = ch["servers"]["value"].to_numpy()
        spread = float(vals.max() - vals.min())
        if spread >= 5:
            util_text += (f" Utilization ranged from {vals.min():.1f}% (Server {int(vals.argmin()) + 1}) to "
                          f"{vals.max():.1f}% (Server {int(vals.argmax()) + 1}) because waiting requests "
                          f"take the lowest-numbered free server, so work is not spread evenly.")
        else:
            util_text += f" All servers were within {spread:.1f} percentage points of each other."
    out.append(dict(group="Servers", tone=utone, title="Server utilization", text=util_text))

    # --- throughput ---------------------------------------------------------
    backlog = m["total_arrivals"] - m["completed_during_observation"]
    kept_up = thr >= 0.95 * lam
    tail = ("Every request that arrived had finished by time T." if backlog == 0 else
            f"{backlog:,} request{'s were' if backlog != 1 else ' was'} still waiting or in service at "
            f"time T and finished during the drain period.")
    out.append(dict(
        group="Servers", tone="good" if kept_up else "watch",
        title="The system kept up with demand" if kept_up else "Completions lagged behind arrivals",
        text=(f"{m['completed_during_observation']:,} requests were completed during [0, T], a throughput of "
              f"{thr:.3f} per minute against an arrival rate of {lam:g}. {tail}")))

    # --- simulation vs theory ----------------------------------------------
    table = ch["comparison_table"]
    pct = table["Difference (%)"].to_numpy(dtype=float)
    if np.isfinite(pct).any():
        i = int(np.nanargmax(np.abs(pct)))
        gap, name = pct[i], table["Measure"].iloc[i]
        close = abs(gap) <= 10
        out.append(dict(
            group="Reliability", tone="good" if close else "info",
            title="Simulation versus steady-state theory",
            text=(f"The largest gap to theory is {gap:+.1f}% for {name}. "
                  + ("The run agrees closely with the M/M/c formulas."
                     if close else
                     "One finite run starts empty and uses random times, so gaps like this are normal; "
                     "averaging several replications (as the project report does) narrows them."))))

    if rho > 0.95:
        out.append(dict(group="Reliability", tone="watch", title="Close to saturation",
                        text="With ρ above 0.95 the queue becomes very large and a finite run can differ "
                             "widely from the steady-state formulas."))
    return out


# --------------------------------------------------------------------------
# What-if (theory only)
# --------------------------------------------------------------------------
def what_if_scenarios(result):
    """Steady-state predictions for a few neighbouring configurations.

    These come from the project's M/M/c formulas, not from new simulation runs.
    """
    p = result["params"]
    lam, mu, c, T, seed = p["lam"], p["mu"], p["c"], p["T"], p["seed"]
    base = result["theory"]
    cands = [("Arrival rate +10%", round(lam * 1.10, 4), c),
             ("Arrival rate +25%", round(lam * 1.25, 4), c),
             (f"One more server (c = {c + 1})", lam, c + 1)]
    if c > 1:
        cands.append((f"One fewer server (c = {c - 1})", lam, c - 1))

    rows = []
    for label, lam2, c2 in cands:
        errors = validate_inputs(lam2, mu, c2, T, seed)
        row = {"label": label, "lam": lam2, "c": c2, "mu": mu, "rho": lam2 / (c2 * mu),
               "status": "ok", "theory": None, "message": ""}
        if errors:
            unstable = any("Unstable" in e for e in errors)
            row["status"] = "unstable" if unstable else "unavailable"
            row["message"] = ("ρ ≥ 1: the queue would grow without bound." if unstable
                              else "Outside the limits of this tool.")
        else:
            th = theory_values(lam2, mu, c2)
            row["theory"] = th
            if base["theory_Wq"] > 1e-12:
                row["wq_change"] = th["theory_Wq"] / base["theory_Wq"]
        rows.append(row)
    return rows
