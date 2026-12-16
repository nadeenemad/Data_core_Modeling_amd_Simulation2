"""Replay of a finished simulation run (pure numpy/pandas, no Streamlit/Plotly).

The simulation already records, for every request, when it arrived, when
service started, when it completed and on which server. From that log the state
of the system at any time t is fully determined:

    waiting   : arrival <= t < service start        (FCFS order = arrival order)
    in service: service start <= t < completion     (one request per server)
    completed : completion <= t

Nothing here is random or invented: the replay shows what the run really did.
"""
import math

import numpy as np

QUEUE_SLOTS = 12          # waiting customers drawn individually (rest shown as "+N")
RECENT = 4                # latest arrivals / completions drawn

# Horizontal layout of the replay canvas (x runs 0-100)
LANES = {"arrivals": (2.0, 17.0), "queue": (21.0, 59.0),
         "servers": (63.0, 87.0), "done": (90.0, 99.0)}
X_ARRIVALS = 9.5
X_QUEUE_FRONT = 57.0
X_QUEUE_BACK = 26.0
X_SERVERS = 75.0
X_DONE = 94.5


def prepare_log(requests_df):
    """Sorted numpy view of the request log (ascending arrival time)."""
    df = requests_df.sort_values("arrival_time", kind="stable")
    e = df["completion_time"].to_numpy(dtype=float)
    order_e = np.argsort(e, kind="stable")
    return {
        "id": df["request_id"].to_numpy(dtype=int),
        "a": df["arrival_time"].to_numpy(dtype=float),
        "s": df["service_start_time"].to_numpy(dtype=float),
        "e": e,
        "srv": df["server_id"].fillna(0).to_numpy(dtype=int),
        "order_e": order_e,
        "e_sorted": e[order_e],
    }


def system_state(log, t):
    """State of the system at simulation time ``t`` (minutes)."""
    a, s, e = log["a"], log["s"], log["e"]
    n_arr = int(np.searchsorted(a, t, side="right"))
    s_head, e_head = s[:n_arr], e[:n_arr]

    waiting = np.flatnonzero(s_head > t)                       # front of the line first
    serving = np.flatnonzero((s_head <= t) & (e_head > t))
    done_n = int(np.searchsorted(log["e_sorted"], t, side="right"))
    done_idx = log["order_e"][max(0, done_n - RECENT):done_n][::-1]
    recent_arr = np.arange(max(0, n_arr - RECENT), n_arr)[::-1]

    ids = log["id"]
    return {
        "t": float(t),
        "arrived": n_arr,
        "waiting": [(int(ids[i]), float(a[i])) for i in waiting],
        "serving": {int(log["srv"][i]): (int(ids[i]), float(s[i])) for i in serving},
        "completed": done_n,
        "recent_arrivals": [(int(ids[i]), float(a[i])) for i in recent_arr],
        "recent_completed": [(int(ids[i]), float(e[i])) for i in done_idx],
    }


def geometry(c):
    """Canvas geometry for ``c`` servers (servers form a grid when c is large)."""
    cols = 1 if c <= 6 else 2 if c <= 16 else 4 if c <= 40 else 5
    rows = math.ceil(c / cols)
    height_units = max(rows, 3) + 2.4
    mid = height_units / 2
    unit_px = 58 if cols == 1 else 50 if cols == 2 else 40
    dx = {1: 0.0, 2: 11.0, 4: 6.0, 5: 5.0}[cols]
    centers = []
    for i in range(c):
        r, k = divmod(i, cols)
        centers.append((X_SERVERS + (k - (cols - 1) / 2) * dx,
                        mid + ((rows - 1) / 2 - r) * 1.0))
    return {
        "c": c, "cols": cols, "rows": rows, "H": height_units, "mid": mid,
        "height_px": int(130 + height_units * unit_px),
        "marker": 44 if cols == 1 else 36 if cols == 2 else 26,
        "show_ids": cols <= 2,
        "servers": centers,
    }


def _stack(n, mid):
    """y positions for ``n`` items stacked around ``mid`` (first item on top)."""
    return [mid + ((n - 1) / 2 - j) * 1.0 for j in range(n)]


def frame_payload(state, geom):
    """Everything one animation frame needs, as plain lists."""
    mid, c, t = geom["mid"], geom["c"], state["t"]

    ra = state["recent_arrivals"]
    arrivals = {"x": [X_ARRIVALS] * len(ra), "y": _stack(len(ra), mid),
                "text": [str(i) for i, _ in ra],
                "hover": [f"Request #{i}<br>Arrived at {x:.2f} min" for i, x in ra]}

    waiting = state["waiting"]
    shown = waiting[:QUEUE_SLOTS]
    step = (X_QUEUE_FRONT - X_QUEUE_BACK) / (QUEUE_SLOTS - 1)
    queue = {"x": [X_QUEUE_FRONT - k * step for k in range(len(shown))],
             "y": [mid] * len(shown),
             "text": [str(i) for i, _ in shown],
             "hover": [f"Request #{i}<br>Arrived at {x:.2f} min<br>Waiting for {t - x:.2f} min so far"
                       for i, x in shown]}

    sv = {"x": [], "y": [], "text": [], "color": [], "textcolor": [], "hover": []}
    busy = state["serving"]
    for sid in range(1, c + 1):
        x, y = geom["servers"][sid - 1]
        sv["x"].append(x)
        sv["y"].append(y)
        if sid in busy:
            rid, start = busy[sid]
            sv["text"].append(str(rid) if geom["show_ids"] else "")
            sv["color"].append("#B51A2B")
            sv["textcolor"].append("#FFFFFF")
            sv["hover"].append(f"Server {sid}<br>Serving request #{rid}<br>Service started at {start:.2f} min")
        else:
            sv["text"].append("")
            sv["color"].append("#F0EAE6")
            sv["textcolor"].append("#5F6778")
            sv["hover"].append(f"Server {sid}<br>Idle")

    rc = state["recent_completed"]
    done = {"x": [X_DONE] * len(rc), "y": _stack(len(rc), mid),
            "text": [str(i) for i, _ in rc],
            "hover": [f"Request #{i}<br>Completed at {x:.2f} min" for i, x in rc]}

    n_wait = len(waiting)
    cx, cy, ct = [9.5, 40.0, X_SERVERS, X_DONE], [0.45] * 4, [
        f"{state['arrived']:,} arrived so far",
        f"{n_wait:,} waiting",
        f"{len(busy)} of {c} busy",
        f"{state['completed']:,} done"]
    if n_wait > QUEUE_SLOTS:
        cx.append(X_QUEUE_BACK - 2.0)
        cy.append(mid + 1.0)
        ct.append(f"+{n_wait - QUEUE_SLOTS:,} more")
    counters = {"x": cx, "y": cy, "text": ct}

    return {"arrivals": arrivals, "queue": queue, "servers": sv, "done": done, "counters": counters}


def replay_times(start, length, n_frames=100):
    return np.linspace(start, start + length, n_frames + 1)


def busiest_moment(events_df):
    """(time, queue length) at the longest queue in the event log, or (None, 0)."""
    if events_df is None or len(events_df) == 0:
        return None, 0
    i = events_df["queue_length"].idxmax()
    q = int(events_df.loc[i, "queue_length"])
    return (float(events_df.loc[i, "time"]) if q > 0 else None), q
