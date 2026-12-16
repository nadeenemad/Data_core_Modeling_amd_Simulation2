"""DataCore Simulation Platform - Streamlit front end.

Run with:  streamlit run app.py

The simulation engine (simulation.py, arrival_process.py) is not modified. This file
collects the inputs, calls ``run_scenario`` (a thin wrapper around the project's
``run_simulation``) and presents the real results.

Layout of the code
    dc_theme.py       palette, icons, CSS
    dc_components.py  HTML pieces (header, KPI cards, diagram, insight cards)
    dc_charts.py      Plotly figures (all built from real simulation data)
    dc_replay.py      reconstructs the system state over time from the request log
    dc_stats.py       tallies/histograms of the request log
    dc_insights.py    plain-language findings derived from the results
    dc_report.py      CSV + HTML report export
    gui_analysis.py   validation and chart tables (unchanged)
"""
import traceback
from datetime import datetime

import streamlit as st

import dc_charts as charts
import dc_components as ui
import dc_insights as ins
import dc_replay as rp
import dc_report as report
import dc_stats as stats
from dc_theme import inject_css
from gui_analysis import (DEFAULTS, MAX_SERVERS, MAX_T, MIN_T, run_scenario,
                          theory_values, utilization_preview, validate_inputs)

st.set_page_config(page_title="DataCore Simulation Platform", page_icon=":material/dns:",
                   layout="wide", initial_sidebar_state="collapsed")
inject_css()

S = st.session_state

# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------
PAGES = [
    ("overview", ":material/space_dashboard: Overview"),
    ("configure", ":material/tune: Configure"),
    ("simulate", ":material/account_tree: Simulation"),
    ("results", ":material/monitoring: Results"),
    ("analytics", ":material/bar_chart: Analytics"),
    ("insights", ":material/lightbulb: Insights"),
    ("export", ":material/download: Export"),
]
LABEL = dict(PAGES)
PAGE_OF = {label: page for page, label in PAGES}

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------
CFG_DEFAULT = {"lam": float(DEFAULTS["lam"]), "mu": float(DEFAULTS["mu"]), "c": int(DEFAULTS["c"]),
               "T": float(DEFAULTS["T"]), "seed": int(DEFAULTS["seed"]), "random": False}
WKEY = {k: f"w_{k}" for k in CFG_DEFAULT}          # widget keys on the Configure page

S.setdefault("cfg", dict(CFG_DEFAULT))
S.setdefault("result", None)
S.setdefault("run_errors", [])
S.setdefault("pending_run", False)
S.setdefault("run_counter", 0)
S.setdefault("nav", LABEL["overview"])


def sync_cfg():
    """Copy widget values into the persistent config.

    Streamlit forgets the value of a widget that is not drawn on the current page,
    so the configuration lives in ``S.cfg`` and the widgets are re-seeded from it.
    """
    for key, wkey in WKEY.items():
        if wkey in S:
            S.cfg[key] = S[wkey]


sync_cfg()


def go(page):
    S["nav"] = LABEL[page]


def apply_cfg(values):
    for key, value in values.items():
        S.cfg[key] = value
        S[WKEY[key]] = value


def reset_all():
    apply_cfg(CFG_DEFAULT)
    S["result"] = None
    S["run_errors"] = []
    S["pending_run"] = False


def start_run():
    sync_cfg()
    cfg = S.cfg
    errors = validate_inputs(cfg["lam"], cfg["mu"], cfg["c"], cfg["T"], cfg["seed"])
    if errors:
        S["run_errors"] = errors
        go("configure")
        return
    S["run_errors"] = []
    S["pending_run"] = True
    go("results")


def run_baseline():
    apply_cfg({k: CFG_DEFAULT[k] for k in ("lam", "mu", "c", "T")})
    start_run()


def try_scenario(lam, c):
    apply_cfg({"lam": float(lam), "c": int(c)})
    go("configure")


def inputs_changed(result, cfg):
    """True when the current inputs differ from those that produced ``result``."""
    try:
        p = result["params"]
        same = (p["lam"], p["mu"], p["c"], p["T"]) == (
            float(cfg["lam"]), float(cfg["mu"]), int(cfg["c"]), float(cfg["T"]))
        if not cfg["random"]:
            same = same and int(cfg["seed"]) == p["seed"]
        return not same
    except (TypeError, ValueError):
        return True


def status_for_header():
    cfg, result = S.cfg, S.result
    errors = validate_inputs(cfg["lam"], cfg["mu"], cfg["c"], cfg["T"], cfg["seed"])
    if result is None:
        return ("Configuration needs attention", "warn") if errors else ("Ready to simulate", "ready")
    if inputs_changed(result, cfg):
        return "Inputs changed · run again to update", "warn"
    return f"Results available · M/M/{result['params']['c']}", "ok"


# ---------------------------------------------------------------------------
# Header, run, navigation
# ---------------------------------------------------------------------------
header_slot = st.empty()

if S["pending_run"]:
    S["pending_run"] = False
    cfg = S.cfg
    try:
        with st.spinner("Running the simulation…"):
            fresh = run_scenario(cfg["lam"], cfg["mu"], cfg["c"], cfg["T"], cfg["seed"], cfg["random"])
        S["run_counter"] += 1
        fresh["run_id"] = S["run_counter"]
        fresh["finished_at"] = datetime.now()
        S["result"] = fresh
        S["run_errors"] = []
        st.toast(f"Simulation complete: {fresh['metrics']['total_arrivals']:,} requests in "
                 f"{fresh['runtime']:.2f} s.", icon=":material/check_circle:")
    except ValueError as exc:                    # validation / unstable system
        S["run_errors"] = str(exc).split("\n")
        go("configure")
    except Exception as exc:                     # anything unexpected
        S["run_errors"] = [f"Unexpected error while running the simulation: {exc}"]
        S["trace"] = traceback.format_exc()
        go("configure")

status_text, status_tone = status_for_header()
header_slot.markdown(ui.header_html(status_text, status_tone), unsafe_allow_html=True)

with st.container(key="navbar"):
    selected = st.segmented_control("Sections", options=[label for _, label in PAGES], key="nav",
                                    label_visibility="collapsed")
current_label = selected or S.get("_last_label", LABEL["overview"])
S["_last_label"] = current_label
page_id = PAGE_OF[current_label]

result = S["result"]


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def section(title, subtitle=None):
    st.markdown(ui.section_html(title, subtitle), unsafe_allow_html=True)


def show_plot(fig, key):
    try:
        st.plotly_chart(fig, width="stretch", config=charts.PLOT_CONFIG, theme=None, key=key)
    except TypeError:                            # older Streamlit without ``width``
        st.plotly_chart(fig, use_container_width=True, config=charts.PLOT_CONFIG, theme=None, key=key)


def empty_state(page, title, text):
    with st.container(border=True, key=f"panel_empty_{page}"):
        st.markdown(f"#### {title}")
        st.markdown(text)
        left, right, _ = st.columns([1.3, 1.3, 2])
        left.button("Set up a simulation", key=f"empty_cfg_{page}", type="primary", width="stretch",
                    icon=":material/tune:", on_click=go, args=("configure",))
        right.button("Run the baseline", key=f"empty_run_{page}", width="stretch",
                     icon=":material/play_arrow:", on_click=run_baseline,
                     help="λ = 4, μ = 6, 1 server, T = 1000 min, seed 42")


def need_result(page, what):
    if result is None:
        empty_state(page, "No results yet",
                    f"Run a simulation to see {what}. Choose your parameters on the **Configure** page, "
                    "or run the project's baseline scenario in one click.")
        return False
    if result["charts"] is None:
        st.warning("No requests arrived during this run, so there is nothing to show. "
                   "Increase λ or the simulation time.", icon=":material/warning:")
        return False
    return True


def stale_banner():
    if result is not None and inputs_changed(result, S.cfg):
        st.info("The inputs on the Configure page have changed since this run. What you see below still "
                "belongs to the previous run; run the simulation again to update it.",
                icon=":material/info:")


def run_summary_chips(p):
    return ui.chips_html([("Model", f"M/M/{p['c']}"), ("Arrival rate λ", f"{p['lam']:g} /min"),
                          ("Service rate μ", f"{p['mu']:g} /min"), ("Servers c", p["c"]),
                          ("Time T", f"{p['T']:g} min"), ("Seed", p["seed"])])


def run_stats(r):
    """Descriptive tallies of the run, computed once per run."""
    if r.get("_stats") is None:
        df, p = r["requests_df"], r["params"]
        r["_stats"] = {
            "flow": stats.arrivals_vs_completions(df, p["T"]),
            "inter": stats.distribution_summary(stats.interarrival_times(df), p["lam"]),
            "service": stats.distribution_summary(df["service_time"].to_numpy(), p["mu"]),
            "served": stats.served_per_server(df, p["c"]),
        }
    return r["_stats"]


# ---------------------------------------------------------------------------
# Page: Overview
# ---------------------------------------------------------------------------
def page_overview():
    cfg = S.cfg
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown(
            '<div class="dc-card"><h4>A data-center queue, simulated</h4>'
            "<p>DataCore models a service that receives requests at random, lets them wait in a shared "
            "first-come-first-served queue, processes them on one or more identical servers and sends "
            "them away. The platform runs a discrete-event simulation (SimPy), measures five performance "
            "metrics and sets them against steady-state queueing theory, so you can see what happens "
            "when demand grows or when servers are added.</p></div>", unsafe_allow_html=True)
        b1, b2, _ = st.columns([1.3, 1.3, 1.4])
        b1.button("Configure and run", key="ov_cfg", type="primary", width="stretch",
                  icon=":material/tune:", on_click=go, args=("configure",))
        b2.button("Run the baseline", key="ov_run", width="stretch", icon=":material/play_arrow:",
                  on_click=run_baseline, help="λ = 4, μ = 6, 1 server, T = 1000 min, seed 42")
    with right:
        rho = utilization_preview(cfg["lam"], cfg["mu"], cfg["c"])
        pairs = [("Arrival rate λ", f"{cfg['lam']:g} /min"), ("Service rate μ", f"{cfg['mu']:g} /min"),
                 ("Servers c", f"{cfg['c']}"), ("Time T", f"{cfg['T']:g} min"),
                 ("Load ρ", f"{rho:.3f}" if rho is not None else "—"),
                 ("Model", f"M/M/{cfg['c']}")]
        st.markdown('<div class="dc-card"><h4>Current configuration</h4>'
                    + ui.chips_html(pairs) + "</div>", unsafe_allow_html=True)

    section("How the modeled system works",
            "Customers arrive, wait if every server is busy, get served and leave.")
    st.markdown(ui.PIPELINE_SVG, unsafe_allow_html=True)

    if result is None:
        section("Performance metrics",
                "The five measures this platform reports. Values appear after the first run.")
        st.markdown(ui.kpi_grid_html(ui.kpi_placeholders()), unsafe_allow_html=True)
    else:
        section("Performance at a glance", "From the latest run.")
        st.markdown(run_summary_chips(result["params"]), unsafe_allow_html=True)
        st.markdown("<div style='height:.7rem'></div>", unsafe_allow_html=True)
        st.markdown(ui.kpi_grid_html(ui.kpi_specs(result)), unsafe_allow_html=True)

    section("How a simulation run works")
    st.markdown(ui.steps_html(ui.PROCESS_STEPS), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Page: Configure
# ---------------------------------------------------------------------------
PRESETS = [
    ("Baseline, 1 server", dict(lam=4.0, mu=6.0, c=1, T=1000.0)),
    ("Baseline, 3 servers", dict(lam=4.0, mu=6.0, c=3, T=1000.0)),
    ("Heavy load, 1 server", dict(lam=5.0, mu=6.0, c=1, T=1000.0)),
    ("Heavy load, 3 servers", dict(lam=5.0, mu=6.0, c=3, T=1000.0)),
]


def hint(text):
    st.markdown(f'<div class="dc-hint">{text}</div>', unsafe_allow_html=True)


def page_configure():
    for key, wkey in WKEY.items():                # re-seed widgets the first time the page is drawn
        S.setdefault(wkey, S.cfg[key])

    if S["run_errors"]:
        st.error("**The simulation did not start.** Please fix the following:\n\n"
                 + "\n".join(f"- {e}" for e in S["run_errors"]), icon=":material/error:")
        if S.get("trace"):
            with st.expander("Technical details"):
                st.code(S["trace"])

    left, right = st.columns([3, 2], gap="large")
    with left:
        section("Simulation parameters", "Four inputs define the system. Each field explains itself below.")
        top, bottom = st.columns(2), st.columns(2)

        with top[0], st.container(border=True, key="panel_lam"):
            st.markdown(ui.param_head_html("λ", "Arrival rate",
                        "How many requests arrive per minute, on average."), unsafe_allow_html=True)
            lam = st.number_input("Arrival rate λ (requests per minute)", key=WKEY["lam"], min_value=0.01,
                                  max_value=1000.0, step=0.1, format="%.2f", label_visibility="collapsed")
            if lam:
                hint(f"A new request about every {60 / lam:.1f} s")

        with top[1], st.container(border=True, key="panel_mu"):
            st.markdown(ui.param_head_html("μ", "Service rate",
                        "How many requests one server can finish per minute."), unsafe_allow_html=True)
            mu = st.number_input("Service rate μ (requests per minute per server)", key=WKEY["mu"],
                                 min_value=0.01, max_value=1000.0, step=0.1, format="%.2f",
                                 label_visibility="collapsed")
            if mu:
                hint(f"Average service takes {60 / mu:.1f} s")

        with bottom[0], st.container(border=True, key="panel_c"):
            st.markdown(ui.param_head_html("c", "Number of servers",
                        f"Identical servers sharing one waiting line (1 to {MAX_SERVERS})."),
                        unsafe_allow_html=True)
            c = st.number_input("Number of servers c", key=WKEY["c"], min_value=1, max_value=MAX_SERVERS,
                                step=1, format="%d", label_visibility="collapsed")
            if mu and c:
                hint(f"Total capacity c·μ = {c * mu:g} requests/min")

        with bottom[1], st.container(border=True, key="panel_T"):
            st.markdown(ui.param_head_html("T", "Simulation time",
                        "Minutes of simulated time during which requests keep arriving."),
                        unsafe_allow_html=True)
            T = st.number_input("Simulation time T (minutes)", key=WKEY["T"], min_value=float(MIN_T),
                                max_value=float(MAX_T), step=100.0, format="%.0f",
                                label_visibility="collapsed")
            if lam and T:
                hint(f"About {lam * T:,.0f} requests expected (λ × T)")

        with st.expander("Advanced options"):
            seed = st.number_input("Random seed", key=WKEY["seed"], min_value=0, max_value=2**32 - 1,
                                   step=1, format="%d",
                                   help="The same inputs and the same seed always give identical results. "
                                        "The project report's baseline uses seed 42.")
            st.toggle("Use a new random seed on every run", key=WKEY["random"])

        section("Quick scenarios", "Load a ready-made setup, then press Run simulation.")
        for i, (col, (label, values)) in enumerate(zip(st.columns(len(PRESETS)), PRESETS)):
            col.button(label, key=f"preset_{i}", width="stretch", on_click=apply_cfg, args=(values,))

    with right:
        section("Configuration check")
        problems = validate_inputs(lam, mu, c, T, seed)
        rho = utilization_preview(lam, mu, c)
        with st.container(border=True, key="panel_check"):
            if rho is not None:
                if rho >= 1:
                    state = "Unstable: demand exceeds capacity"
                elif rho >= 0.9:
                    state = "Stable, but close to saturation"
                elif rho >= 0.8:
                    state = "Stable, heavy load"
                elif rho >= 0.6:
                    state = "Stable, moderate load"
                else:
                    state = "Stable, light load"
                st.markdown(
                    '<div style="display:flex;justify-content:space-between;font-weight:700;'
                    f'margin-bottom:.4rem"><span>Load ρ = λ / (c·μ)</span><span>{rho:.3f}</span></div>'
                    + ui.load_meter_html(rho)
                    + f'<div style="font-size:.85rem;color:#5F6778;margin-top:.45rem">{state}</div>',
                    unsafe_allow_html=True)
            for message in problems:
                st.error(message, icon=":material/error:")
            if not problems:
                try:
                    th = theory_values(float(lam), float(mu), int(c))
                    st.markdown(
                        '<div style="margin-top:.7rem;font-size:.86rem;color:#5F6778">Steady-state theory '
                        f'predicts an average wait of <b>{th["theory_Wq"]:.4f} min</b> and '
                        f'<b>{th["theory_Lq"]:.4f}</b> requests waiting. The simulation will show how close '
                        'one finite run gets.</div>', unsafe_allow_html=True)
                except ValueError:
                    pass
        b1, b2 = st.columns([3, 2])
        b1.button("Run simulation", key="run_btn", type="primary", width="stretch",
                  icon=":material/play_arrow:", on_click=start_run, disabled=bool(problems),
                  help="Run the simulation with these inputs")
        b2.button("Reset", key="reset_btn", width="stretch", icon=":material/restart_alt:",
                  on_click=reset_all, help="Restore the default inputs and clear the results")
        if result is not None:
            st.caption("Results from the previous run are kept until you run again or press Reset.")


# ---------------------------------------------------------------------------
# Page: Simulation (animated replay)
# ---------------------------------------------------------------------------
SPEEDS = {"Slow": 160, "Normal": 90, "Fast": 40}
LENGTHS = [10, 20, 30, 60]


def jump_to_busiest():
    r = S["result"]
    if r is None:
        return
    t_peak, _ = rp.busiest_moment(r["events_df"])
    if t_peak is None:
        return
    length = S.get("rp_len", 20)
    max_start = max(0.0, stats.last_departure(r["requests_df"]) - length)
    S["rp_start"] = float(min(max(round((t_peak - length / 2) * 2) / 2, 0.0), max_start))


def page_simulation():
    if not need_result("simulate", "the queueing system in motion"):
        return
    stale_banner()
    r = result
    p, m = r["params"], r["metrics"]
    end_time = stats.last_departure(r["requests_df"])

    section("System replay",
            "A replay of this run's own event log. Every customer is a real request from the simulation; "
            "nothing is random or invented, and the replay does not change any result.")

    if S.get("rp_run") != r["run_id"]:            # first visit after a new run
        S["rp_run"] = r["run_id"]
        S["rp_len"] = 20
        S["rp_log"] = rp.prepare_log(r["requests_df"])
        S["rp_fig_key"] = None
        S.pop("rp_start", None)
        t_peak, _ = rp.busiest_moment(r["events_df"])
        S["rp_start"] = 0.0 if t_peak is None else float(
            min(max(round((t_peak - 10) * 2) / 2, 0.0), max(0.0, end_time - 20)))
    S.setdefault("rp_len", 20)
    S.setdefault("rp_speed", "Normal")
    S.setdefault("rp_start", 0.0)

    c1, c2, c3, c4 = st.columns([1.2, 2.6, 1.2, 1.4], vertical_alignment="bottom")
    length = c1.selectbox("Replay length", LENGTHS, key="rp_len", format_func=lambda v: f"{v} min")
    max_start = max(0.0, end_time - length)
    S["rp_start"] = float(min(max(S["rp_start"], 0.0), max_start))
    if max_start >= 1.0:
        start = c2.slider("Replay starts at (simulation minutes)", min_value=0.0, max_value=float(max_start),
                          step=0.5, key="rp_start", format="%.1f")
    else:
        start = 0.0
        c2.caption("The whole run fits in one replay window.")
    speed = c3.selectbox("Speed", list(SPEEDS), key="rp_speed")
    c4.button("Jump to busiest moment", key="rp_jump", width="stretch", on_click=jump_to_busiest,
              icon=":material/vertical_align_center:",
              help="Start the replay around the longest queue of this run")

    cache_key = (r["run_id"], float(start), length, speed)
    if S.get("rp_fig_key") != cache_key:
        times = rp.replay_times(float(start), float(length), 100)
        S["rp_fig"] = charts.replay_figure(S["rp_log"], p["c"], times, SPEEDS[speed])
        S["rp_fig_key"] = cache_key
    st.markdown(ui.legend_html(), unsafe_allow_html=True)
    with st.container(border=True, key="panel_replay"):
        show_plot(S["rp_fig"], key="replay_fig")

    t_peak, q_peak = rp.busiest_moment(r["events_df"])
    peak_text = (f"The longest queue of this run had {q_peak} request{'s' if q_peak != 1 else ''}, "
                 f"around minute {t_peak:.1f}." if t_peak is not None else
                 "No request had to wait in this run.")
    st.caption("Press Play, or drag the slider to scrub through time. Hover over a customer or a server for "
               f"details. {peak_text} The replay window covers {length} of the {end_time:.0f} "
               "simulated minutes (including the drain period after T).")


# ---------------------------------------------------------------------------
# Page: Results
# ---------------------------------------------------------------------------
def page_results():
    if not need_result("results", "the five performance metrics"):
        return
    stale_banner()
    p, m, ch = result["params"], result["metrics"], result["charts"]

    section("Performance metrics", "Exact values reported by the simulation backend for the latest run.")
    st.markdown(run_summary_chips(p), unsafe_allow_html=True)
    st.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)
    st.markdown(ui.kpi_grid_html(ui.kpi_specs(result)), unsafe_allow_html=True)

    st.markdown("<div style='height:.9rem'></div>", unsafe_allow_html=True)
    st.markdown(ui.facts_html([
        ("Total arrivals", f"{m['total_arrivals']:,}"),
        ("Completed in [0, T]", f"{m['completed_during_observation']:,}"),
        ("All completed (incl. drain)", f"{m['total_completed']:,}"),
        ("Started immediately", f"{ch['no_wait_pct']:.1f}%"),
        ("Last departure", f"{stats.last_departure(result['requests_df']):.2f} min"),
        ("Run time", f"{result['runtime']:.2f} s")]), unsafe_allow_html=True)

    if p["lam"] / (p["c"] * p["mu"]) > 0.95:
        st.warning("The system is close to saturation (ρ > 0.95). Queues become very large and a finite run "
                   "can differ widely from steady-state theory.", icon=":material/warning:")

    section("Explore this run")
    n1, n2, n3 = st.columns(3)
    n1.button("Watch the replay", key="res_sim", width="stretch", on_click=go, args=("simulate",),
              icon=":material/account_tree:")
    n2.button("Open the charts", key="res_ana", width="stretch", on_click=go, args=("analytics",),
              icon=":material/bar_chart:")
    n3.button("Read the insights", key="res_ins", width="stretch", on_click=go, args=("insights",),
              icon=":material/lightbulb:")


# ---------------------------------------------------------------------------
# Page: Analytics
# ---------------------------------------------------------------------------
def panel(fig, key, caption=None):
    with st.container(border=True, key=f"panel_{key}"):
        show_plot(fig, key=key)
        if caption:
            st.caption(caption)


def page_analytics():
    if not need_result("analytics", "interactive charts"):
        return
    stale_banner()
    p, m, th, ch = result["params"], result["metrics"], result["theory"], result["charts"]
    s = run_stats(result)

    section("Interactive analytics", "Every chart is drawn from this run's request log, event log or metrics. "
                                      "Hover for exact values; use the toolbar to zoom.")
    t_load, t_wait, t_srv, t_theory = st.tabs(
        ["Load over time", "Waiting and service", "Servers", "Simulation vs theory"])

    with t_load:
        st.caption("Each point is the time-weighted average over one equal slice of [0, T]; "
                   "the dashed line is the average over the whole run.")
        a, b = st.columns(2)
        with a:
            panel(charts.queue_length_chart(ch, m, th), "queue_len")
        with b:
            panel(charts.utilization_time_chart(ch, m, th), "util_time")
        panel(charts.flow_chart(s["flow"], m, p), "flow",
              "Completions per minute follow arrivals per minute, lagging slightly while a queue exists. "
              "The run throughput line is completions in [0, T] divided by T.")

    with t_wait:
        a, b = st.columns([2, 3])
        with a:
            panel(charts.waiting_histogram(ch), "wait_hist",
                  f"{ch['no_wait_pct']:.1f}% of requests started service immediately and are not drawn; "
                  f"the chart shows the other {ch['waited_count']:,}.")
        with b:
            panel(charts.arrival_service_histograms(s["inter"], s["service"], p), "dists",
                  "Bars show what this run produced; the dashed line is what an exponential distribution "
                  "with the input rate would give. Close agreement means the generators behave as modeled.")

    with t_srv:
        a, b = st.columns(2)
        with a:
            panel(charts.server_utilization_chart(ch, m), "srv_util",
                  "Waiting requests take the lowest-numbered free server, so lower-numbered servers are busier."
                  if p["c"] > 1 else "With one server, the bar equals the overall utilization.")
        with b:
            panel(charts.served_per_server_chart(s["served"]), "srv_served",
                  "Counts every request completed by the server, including those finished after T.")

    with t_theory:
        panel(charts.comparison_chart(ch), "theory_cmp")
        st.dataframe(
            ch["comparison_table"], hide_index=True, width="stretch",
            column_config={"Simulation": st.column_config.NumberColumn(format="%.4f"),
                           "Theory": st.column_config.NumberColumn(format="%.4f"),
                           "Difference": st.column_config.NumberColumn(format="%+.4f"),
                           "Difference (%)": st.column_config.NumberColumn(format="%+.1f%%")})
        st.caption("Theory = steady-state M/M/c formulas from team5_experiments.py. One finite run starts "
                   "empty and uses random times, so differences are expected (the project report averages "
                   "10 replications).")


# ---------------------------------------------------------------------------
# Page: Insights
# ---------------------------------------------------------------------------
GROUP_ORDER = ["Load", "Waiting and queue", "Servers", "Reliability"]


def page_insights():
    if not need_result("insights", "plain-language insights"):
        return
    stale_banner()
    items = ins.build_insights(result)

    section("What the results say", "Each statement is calculated from this run's numbers. "
                                    "Thresholds such as \"heavy load\" are rules of thumb.")
    for group in GROUP_ORDER:
        group_items = [i for i in items if i["group"] == group]
        if group_items:
            st.markdown(f"**{group}**")
            st.markdown("".join(ui.insight_html(i) for i in group_items), unsafe_allow_html=True)

    section("What if the system changes?",
            "Steady-state predictions from the project's M/M/c formulas (not new simulation runs). "
            "Load a scenario into Configure and run it to test the prediction with the simulator.")
    scenarios = ins.what_if_scenarios(result)
    base_wq = result["theory"]["theory_Wq"]
    for col, (i, sc) in zip(st.columns(len(scenarios)), enumerate(scenarios)):
        with col, st.container(border=True, key=f"panel_wi_{i}"):
            st.markdown(f"**{sc['label']}**")
            st.caption(f"λ = {sc['lam']:g}, μ = {sc['mu']:g}, c = {sc['c']}")
            if sc["status"] == "ok":
                th = sc["theory"]
                change = f" ({sc['wq_change']:.2f}× the current prediction)" if "wq_change" in sc else ""
                st.markdown(f"ρ = **{sc['rho']:.3f}**  \nPredicted wait: **{th['theory_Wq']:.4f} min**{change}  \n"
                            f"Predicted queue: **{th['theory_Lq']:.4f}**")
            else:
                st.markdown(sc["message"])
            st.button("Set up in Configure", key=f"wi_btn_{i}", width="stretch",
                      disabled=sc["status"] != "ok", on_click=try_scenario, args=(sc["lam"], sc["c"]))
    st.caption(f"Current configuration for reference: predicted wait {base_wq:.4f} min, "
               f"ρ = {result['params']['lam'] / (result['params']['c'] * result['params']['mu']):.3f}.")


# ---------------------------------------------------------------------------
# Page: Export
# ---------------------------------------------------------------------------
def page_export():
    if not need_result("export", "export options"):
        return
    stale_banner()
    p, m, th = result["params"], result["metrics"], result["theory"]
    tag = report.file_tag(result)

    section("Run summary", "The parameters used and the metrics that came out of them.")
    a, b = st.columns(2, gap="large")
    a.markdown(ui.kv_card_html("Parameters used", [
        ("Arrival rate λ", f"{p['lam']:g} requests/min"), ("Service rate μ", f"{p['mu']:g} requests/min"),
        ("Servers c", p["c"]), ("Simulation time T", f"{p['T']:g} min"), ("Random seed", p["seed"])]),
        unsafe_allow_html=True)
    b.markdown(ui.kv_card_html("Performance metrics", [
        ("Average waiting time", f"{m['average_waiting_time']:.4f} min"),
        ("Average time in system", f"{m['average_time_in_system']:.4f} min"),
        ("Average queue length", f"{m['average_queue_length']:.4f}"),
        ("Server utilization", f"{m['server_utilization'] * 100:.2f} %"),
        ("Throughput", f"{m['throughput']:.3f} req/min")]), unsafe_allow_html=True)

    section("Downloads")
    insights = ins.build_insights(result)
    d1, d2 = st.columns(2)
    d1.download_button("Report (HTML, printable to PDF)", report.report_html(result, insights),
                       file_name=f"datacore_report_{tag}.html", mime="text/html", width="stretch",
                       icon=":material/description:", on_click="ignore")
    d2.download_button("Summary: parameters and metrics (CSV)", report.summary_csv(result),
                       file_name=f"summary_{tag}.csv", mime="text/csv", width="stretch",
                       icon=":material/table:", on_click="ignore")
    d3, d4 = st.columns(2)
    d3.download_button("Request log (CSV)", result["requests_csv"], file_name=f"requests_{tag}.csv",
                       mime="text/csv", width="stretch", icon=":material/download:", on_click="ignore")
    d4.download_button("Event log (CSV)", result["events_csv"], file_name=f"events_{tag}.csv",
                       mime="text/csv", width="stretch", icon=":material/download:", on_click="ignore")
    st.caption("To save the report as a PDF, open the HTML file in a browser and use Print, then Save as PDF.")

    with st.expander("Preview the request log"):
        st.caption(f"First 500 of {len(result['requests_df']):,} requests.")
        st.dataframe(result["requests_df"].head(500), hide_index=True, width="stretch")


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------
PAGE_FUNCS = {"overview": page_overview, "configure": page_configure, "simulate": page_simulation,
              "results": page_results, "analytics": page_analytics, "insights": page_insights,
              "export": page_export}

try:
    PAGE_FUNCS[page_id]()
except Exception as exc:                         # keep the app alive whatever happens on a page
    st.error(f"Something went wrong while drawing this page: {exc}", icon=":material/error:")
    with st.expander("Technical details"):
        st.code(traceback.format_exc())
