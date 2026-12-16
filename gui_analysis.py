"""GUI support code for DataCore (no Streamlit imports, so it is easy to test).

This module never changes the simulation. It only
  1. validates user inputs before they reach ``run_simulation``,
  2. calls the existing ``run_simulation`` / ``SimulationConfig``, and
  3. turns the simulation's own output (request log, metrics) into the small
     tables the dashboard charts need.

Every number shown in the GUI comes from ``run_simulation`` or from the
theoretical formulas already in ``team5_experiments.py``.
"""
import math
import random
import time

import numpy as np
import pandas as pd

from simulation import SimulationConfig, run_simulation
from team5_experiments import theoretical_mm1, theoretical_mmc

# Baseline values from the project report / README.
DEFAULTS = {"lam": 4.0, "mu": 6.0, "c": 1, "T": 1000.0, "seed": 42}

# Safety limits so a typo cannot freeze the app or exhaust memory.
MAX_SERVERS = 50
MIN_T, MAX_T = 1.0, 20_000.0
MAX_EXPECTED_ARRIVALS = 100_000   # lambda * T

LOAD_BINS = 100         # time bins for queue length / utilization charts
THROUGHPUT_BINS = 50    # time bins for the throughput chart
HIST_BINS = 30


# --------------------------------------------------------------------------
# Validation
# --------------------------------------------------------------------------
def _as_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def validate_inputs(lam, mu, c, T, seed=0):
    """Return a list of human-readable problems (empty list = inputs are OK)."""
    errors = []
    lam_v, mu_v, c_v, t_v, seed_v = (_as_number(v) for v in (lam, mu, c, T, seed))

    if lam_v is None or lam_v <= 0:
        errors.append("Arrival rate (λ) must be a number greater than 0.")
    if mu_v is None or mu_v <= 0:
        errors.append("Service rate (μ) must be a number greater than 0.")
    if c_v is None or c_v != int(c_v) or not 1 <= c_v <= MAX_SERVERS:
        errors.append(f"Number of servers must be a whole number from 1 to {MAX_SERVERS}.")
    if t_v is None or not MIN_T <= t_v <= MAX_T:
        errors.append(f"Simulation time must be between {MIN_T:g} and {MAX_T:,.0f} minutes.")
    if seed_v is None or seed_v != int(seed_v) or not 0 <= seed_v < 2**32:
        errors.append("Random seed must be a whole number from 0 to 4,294,967,295.")
    if errors:                      # the checks below need valid numbers
        return errors

    if lam_v >= c_v * mu_v:
        needed = int(lam_v // mu_v) + 1
        errors.append(
            f"Unstable system: λ = {lam_v:g} must be smaller than c·μ = {c_v * mu_v:g}. "
            f"Reduce λ, increase μ, or use at least {needed} servers "
            f"(requires {needed} × {mu_v:g} > {lam_v:g})."
        )
    if lam_v * t_v > MAX_EXPECTED_ARRIVALS:
        errors.append(
            f"λ × T = {lam_v * t_v:,.0f} expected requests exceeds the limit of "
            f"{MAX_EXPECTED_ARRIVALS:,}. Lower λ or the simulation time."
        )
    return errors


def utilization_preview(lam, mu, c):
    """rho = lambda / (c * mu), or None when the inputs are not usable."""
    lam_v, mu_v, c_v = _as_number(lam), _as_number(mu), _as_number(c)
    if not lam_v or not mu_v or not c_v or lam_v <= 0 or mu_v <= 0 or c_v < 1:
        return None
    return lam_v / (c_v * mu_v)


def theory_values(lam, mu, c):
    """Steady-state reference values (reuses team5_experiments)."""
    return theoretical_mm1(lam, mu) if c == 1 else theoretical_mmc(lam, mu, c)


# --------------------------------------------------------------------------
# Chart data helpers
# --------------------------------------------------------------------------
def time_weighted_bins(times, deltas, T, bins):
    """Average of a step function over equal time bins covering [0, T].

    ``times``/``deltas`` describe jumps (+1 / -1) of a counting function that
    starts at 0. The mean of the returned array equals the time average over
    [0, T], so it agrees with the simulation's own queue-length/utilization
    metrics.
    """
    times = np.asarray(times, dtype=float)
    deltas = np.asarray(deltas, dtype=float)
    order = np.argsort(times, kind="stable")
    values = np.cumsum(deltas[order])
    edges = np.linspace(0.0, T, bins + 1)

    seg_t = np.concatenate([[0.0], np.clip(times[order], 0.0, T), [T]])
    seg_v = np.concatenate([[0.0], values])           # value on [seg_t[i], seg_t[i+1])
    cum = np.concatenate([[0.0], np.cumsum(seg_v * np.diff(seg_t))])
    idx = np.clip(np.searchsorted(seg_t, edges, side="right") - 1, 0, len(seg_v) - 1)
    area = cum[idx] + seg_v[idx] * (edges - seg_t[idx])
    return np.diff(area) / np.diff(edges)


def _bin_midpoints(T, bins):
    edges = np.linspace(0.0, T, bins + 1)
    return (edges[:-1] + edges[1:]) / 2


def build_chart_data(requests_df, metrics, busy_time_by_server, theory):
    """Derive all chart tables from the simulation output."""
    T, c, lam = metrics["observation_time"], metrics["servers"], metrics["lambda"]
    data = {}

    arrivals = requests_df["arrival_time"].to_numpy()
    starts = requests_df["service_start_time"].to_numpy()
    ends = requests_df["completion_time"].to_numpy()

    # Queue length over time: +1 when a request arrives, -1 when it starts service.
    q = time_weighted_bins(np.concatenate([arrivals, starts]),
                           np.concatenate([np.ones(len(arrivals)), -np.ones(len(starts))]),
                           T, LOAD_BINS)
    data["queue"] = pd.DataFrame({"minute": _bin_midpoints(T, LOAD_BINS), "value": q})

    # Busy servers over time: +1 at service start, -1 at completion.
    busy = time_weighted_bins(np.concatenate([starts, ends]),
                              np.concatenate([np.ones(len(starts)), -np.ones(len(ends))]),
                              T, LOAD_BINS)
    data["utilization"] = pd.DataFrame({"minute": _bin_midpoints(T, LOAD_BINS),
                                        "value": busy / c * 100})

    # Throughput over time: completions inside each bin / bin width.
    edges = np.linspace(0.0, T, THROUGHPUT_BINS + 1)
    done = ends[ends <= T]
    counts, _ = np.histogram(done, bins=edges)
    data["throughput"] = pd.DataFrame({"minute": _bin_midpoints(T, THROUGHPUT_BINS),
                                       "value": counts / np.diff(edges)})

    # Waiting times of requests that actually had to wait.
    waits = requests_df["waiting_time"].to_numpy()
    waited = waits[waits > 1e-9]
    data["no_wait_pct"] = float((waits <= 1e-9).mean() * 100) if len(waits) else 0.0
    data["waited_count"] = int(len(waited))
    if len(waited):
        counts, hist_edges = np.histogram(waited, bins=HIST_BINS)
        data["wait_hist"] = pd.DataFrame({"start": hist_edges[:-1], "end": hist_edges[1:],
                                          "count": counts})
    else:
        data["wait_hist"] = pd.DataFrame(columns=["start", "end", "count"])

    # Per-server utilization over [0, T].
    data["servers"] = pd.DataFrame({
        "server": [f"Server {s}" for s in sorted(busy_time_by_server)],
        "value": [busy_time_by_server[s] / T * 100 for s in sorted(busy_time_by_server)],
    })

    # Simulation vs steady-state theory.
    sim_vals = {
        "Avg waiting time Wq (min)": metrics["average_waiting_time"],
        "Avg time in system W (min)": metrics["average_time_in_system"],
        "Avg queue length Lq": metrics["average_queue_length"],
        "Server utilization (%)": metrics["server_utilization"] * 100,
    }
    th_vals = {
        "Avg waiting time Wq (min)": theory["theory_Wq"],
        "Avg time in system W (min)": theory["theory_W"],
        "Avg queue length Lq": theory["theory_Lq"],
        "Server utilization (%)": theory["theory_utilization"] * 100,
    }
    rows = []
    for name in sim_vals:
        rows.append({"measure": name, "source": "Simulation", "value": sim_vals[name]})
        rows.append({"measure": name, "source": "Theory", "value": th_vals[name]})
    data["comparison_long"] = pd.DataFrame(rows)
    data["comparison_table"] = pd.DataFrame({
        "Measure": list(sim_vals),
        "Simulation": list(sim_vals.values()),
        "Theory": [th_vals[k] for k in sim_vals],
        "Difference": [sim_vals[k] - th_vals[k] for k in sim_vals],
        "Difference (%)": [
            (sim_vals[k] - th_vals[k]) / th_vals[k] * 100 if th_vals[k] > 1e-12 else np.nan
            for k in sim_vals
        ],
    })
    data["lam"] = lam
    data["theory_throughput"] = lam
    return data


# --------------------------------------------------------------------------
# Main entry point used by the app
# --------------------------------------------------------------------------
def run_scenario(lam, mu, c, T, seed, randomize_seed=False):
    """Validate, run the existing simulation, and prepare everything to display.

    Raises ``ValueError`` (with a readable message) for invalid input.
    """
    if randomize_seed:
        seed = random.randrange(2**31)
    errors = validate_inputs(lam, mu, c, T, seed)
    if errors:
        raise ValueError("\n".join(errors))

    config = SimulationConfig(lam=float(lam), mu=float(mu), c=int(c),
                              T=float(T), seed=int(seed))
    started = time.perf_counter()
    result = run_simulation(config)               # <- the project's own simulation
    runtime = time.perf_counter() - started

    metrics = result["metrics"]
    requests_df = pd.DataFrame(result["requests"])
    events_df = pd.DataFrame(result["events"])
    theory = theory_values(config.lam, config.mu, config.c)

    charts = build_chart_data(requests_df, metrics, result["busy_time_by_server"], theory) \
        if len(requests_df) else None

    return {
        "params": {"lam": config.lam, "mu": config.mu, "c": config.c,
                   "T": config.T, "seed": config.seed},
        "metrics": metrics,
        "theory": theory,
        "requests_df": requests_df,
        "events_df": events_df,
        "charts": charts,
        "runtime": runtime,
        "requests_csv": requests_df.to_csv(index=False).encode(),
        "events_csv": events_df.to_csv(index=False).encode(),
    }
