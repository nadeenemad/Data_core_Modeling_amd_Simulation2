"""Tests for the dashboard support modules (no Streamlit/Plotly UI needed).

Run:  python -m unittest -v test_dashboard.py

They run the real simulation and check that the replay, statistics, insights and
exports are consistent with the backend's own logs and metrics.
"""
import unittest

import numpy as np

import dc_components as ui
import dc_insights as ins
import dc_replay as rp
import dc_report as report
import dc_stats as stats
from gui_analysis import run_scenario


class TestDashboardModules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runs = {c: run_scenario(4, 6, c, 1000, 42) for c in (1, 3)}

    def test_replay_matches_event_log(self):
        for c, r in self.runs.items():
            log, ev = rp.prepare_log(r["requests_df"]), r["events_df"]
            for _, e in ev[ev.event.isin(["arrival", "service_start"])].iloc[::9].iterrows():
                s = rp.system_state(log, e.time)
                self.assertEqual(len(s["waiting"]), e.queue_length)
                self.assertEqual(len(s["serving"]), e.busy_servers)

    def test_replay_start_and_end(self):
        for r in self.runs.values():
            log = rp.prepare_log(r["requests_df"])
            s0 = rp.system_state(log, 0.0)
            self.assertEqual((s0["arrived"], s0["completed"], len(s0["waiting"])), (0, 0, 0))
            end = rp.system_state(log, stats.last_departure(r["requests_df"]) + 1)
            self.assertEqual(end["completed"], r["metrics"]["total_completed"])
            self.assertFalse(end["waiting"] or end["serving"])

    def test_stats_match_metrics(self):
        for r in self.runs.values():
            m = r["metrics"]
            flow = stats.arrivals_vs_completions(r["requests_df"], m["observation_time"])
            self.assertEqual(int(flow["arrivals"].sum()), m["total_arrivals"])
            self.assertAlmostEqual(flow["completions_per_min"].mean(), m["throughput"], places=9)
            served = stats.served_per_server(r["requests_df"], m["servers"])
            self.assertEqual(int(served["served"].sum()), m["total_arrivals"])

    def test_geometry_fits_canvas(self):
        for c in (1, 3, 7, 16, 17, 50):
            g = rp.geometry(c)
            self.assertEqual(len(g["servers"]), c)
            for x, y in g["servers"]:
                self.assertTrue(0 < x < 100 and 0 < y < g["H"])

    def test_insights_and_what_if(self):
        for r in self.runs.values():
            items = ins.build_insights(r)
            self.assertGreaterEqual(len(items), 6)
            self.assertTrue(all(i["tone"] in ("good", "info", "watch") for i in items))
            for sc in ins.what_if_scenarios(r):
                self.assertIn(sc["status"], ("ok", "unstable", "unavailable"))

    def test_exports(self):
        r = self.runs[3]
        html = report.report_html(r, ins.build_insights(r)).decode()
        self.assertIn("Parameters used", html)
        csv = report.summary_csv(r).decode().splitlines()
        self.assertEqual(len(csv), 2)

    def test_kpi_cards_use_backend_values(self):
        for r in self.runs.values():
            html = ui.kpi_grid_html(ui.kpi_specs(r))
            m = r["metrics"]
            self.assertIn(f'{m["average_waiting_time"]:.4f}', html)
            self.assertIn(f'{m["server_utilization"] * 100:.2f}', html)
            self.assertEqual(html.count("dc-kpi-name"), 5)

    def test_html_is_markdown_safe(self):
        for s in (ui.PIPELINE_SVG, ui.legend_html(), ui.steps_html(ui.PROCESS_STEPS),
                  ui.kpi_grid_html(ui.kpi_placeholders())):
            self.assertNotIn("\n\n", s)


if __name__ == "__main__":
    unittest.main()
