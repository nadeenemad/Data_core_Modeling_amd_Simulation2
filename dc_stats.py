"""Descriptive statistics derived from a finished run (pure numpy/pandas).

These are tallies and histograms of the simulation's own request log. They do
not add new performance metrics; they only show how the five backend metrics
came about.
"""
import numpy as np
import pandas as pd

SLICES = 50
HIST_BINS = 30


def arrivals_vs_completions(requests_df, T, bins=SLICES):
    """Arrivals and completions per minute in equal slices of [0, T]."""
    edges = np.linspace(0.0, T, bins + 1)
    width = np.diff(edges)
    arr = requests_df["arrival_time"].to_numpy(dtype=float)
    end = requests_df["completion_time"].to_numpy(dtype=float)
    arrived, _ = np.histogram(arr[arr <= T], bins=edges)
    completed, _ = np.histogram(end[end <= T], bins=edges)
    return pd.DataFrame({
        "minute": (edges[:-1] + edges[1:]) / 2,
        "arrivals_per_min": arrived / width,
        "completions_per_min": completed / width,
        "arrivals": arrived,
        "completions": completed,
    })


def interarrival_times(requests_df):
    """Gaps between consecutive arrivals (the first gap starts at time 0)."""
    arr = np.sort(requests_df["arrival_time"].to_numpy(dtype=float))
    return np.diff(np.concatenate([[0.0], arr]))


def hist_with_expected(values, rate, bins=HIST_BINS):
    """Histogram of ``values`` plus the counts an Exp(rate) model would give."""
    values = np.asarray(values, dtype=float)
    counts, edges = np.histogram(values, bins=bins)
    expected = len(values) * (np.exp(-rate * edges[:-1]) - np.exp(-rate * edges[1:]))
    return pd.DataFrame({"start": edges[:-1], "end": edges[1:],
                         "count": counts, "expected": expected})


def served_per_server(requests_df, c):
    counts = requests_df["server_id"].value_counts()
    return pd.DataFrame({
        "server": [f"Server {s}" for s in range(1, c + 1)],
        "served": [int(counts.get(s, 0)) for s in range(1, c + 1)],
    })


def peak_queue(events_df):
    """Largest queue length recorded in the event log."""
    if events_df is None or len(events_df) == 0:
        return 0
    return int(events_df["queue_length"].max())


def distribution_summary(values, rate):
    """Mean of ``values`` and its histogram against an Exp(rate) model."""
    values = np.asarray(values, dtype=float)
    return {"mean": float(values.mean()) if len(values) else 0.0,
            "hist": hist_with_expected(values, rate)}


def last_departure(requests_df):
    """Time of the last completed request (the backend's ``drain_end_time`` is the
    simulation clock when SimPy ran out of events, which can be slightly later)."""
    if requests_df is None or len(requests_df) == 0:
        return 0.0
    return float(requests_df["completion_time"].max())
