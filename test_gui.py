"""Tests for the Streamlit GUI layer.

Run:  python -m unittest -v test_gui.py

Part 1 checks gui_analysis.py (validation + chart data) against the simulation.
Part 2 drives the real app.py with Streamlit's AppTest (inputs, Run, Reset, errors).
"""
import unittest

import numpy as np

from gui_analysis import (DEFAULTS, build_chart_data, run_scenario, time_weighted_bins,
                          validate_inputs)
from simulation import SimulationConfig, run_simulation


class TestValidation(unittest.TestCase):
    def test_defaults_are_valid(self):
        d = DEFAULTS
        self.assertEqual(validate_inputs(d["lam"], d["mu"], d["c"], d["T"], d["seed"]), [])

    def test_rejects_bad_values(self):
        bad = [(0, 6, 1, 1000), (-1, 6, 1, 1000), (4, 0, 1, 1000), (4, 6, 0, 1000),
               (4, 6, 2.5, 1000), (4, 6, 1, 0), (4, 6, 1, 10**7), (4, 6, 1000, 1000),
               (float("nan"), 6, 1, 1000), ("abc", 6, 1, 1000), (None, 6, 1, 1000)]
        for lam, mu, c, T in bad:
            self.assertTrue(validate_inputs(lam, mu, c, T, 42), (lam, mu, c, T))

    def test_unstable_message_suggests_servers(self):
        (msg,) = validate_inputs(20, 6, 1, 1000, 42)
        self.assertIn("Unstable", msg)
        self.assertIn("at least 4 servers", msg)

    def test_too_many_expected_arrivals(self):
        self.assertTrue(any("exceeds the limit" in e
                            for e in validate_inputs(50, 6, 10, 5000, 42)))

    def test_bad_seed(self):
        self.assertTrue(validate_inputs(4, 6, 1, 1000, -5))

    def test_run_scenario_raises_valueerror(self):
        with self.assertRaises(ValueError):
            run_scenario(20, 6, 1, 1000, 42)


class TestChartDataMatchesSimulation(unittest.TestCase):
    def check(self, lam, mu, c, T, seed):
        out = run_scenario(lam, mu, c, T, seed)
        direct = run_simulation(SimulationConfig(lam=lam, mu=mu, c=c, T=T, seed=seed))
        # GUI metrics are exactly the simulation's metrics (not recomputed / invented)
        self.assertEqual(out["metrics"], direct["metrics"])
        ch = out["charts"]
        # Time-binned charts average back to the simulation's own metrics
        self.assertAlmostEqual(ch["queue"]["value"].mean(),
                               out["metrics"]["average_queue_length"], places=9)
        self.assertAlmostEqual(ch["utilization"]["value"].mean() / 100,
                               out["metrics"]["server_utilization"], places=9)
        self.assertAlmostEqual(ch["throughput"]["value"].mean(),
                               out["metrics"]["throughput"], places=9)
        self.assertAlmostEqual(ch["servers"]["value"].mean() / 100,
                               out["metrics"]["server_utilization"], places=9)
        self.assertEqual(len(ch["servers"]), c)

    def test_mm1_baseline(self):
        self.check(4, 6, 1, 1000, 42)

    def test_mm3_baseline(self):
        self.check(4, 6, 3, 1000, 42)

    def test_other_parameters(self):
        self.check(5.5, 6, 1, 300, 7)
        self.check(10, 6, 2, 200, 3)
        self.check(0.5, 2, 4, 50, 11)

    def test_matches_project_csv(self):
        """The GUI reproduces the project's own saved baseline results."""
        import pandas as pd
        saved = pd.read_csv("comparison_results.csv")
        for c in (1, 3):
            row = saved[saved["servers"] == c].iloc[0]
            m = run_scenario(4, 6, c, 1000, 42)["metrics"]
            self.assertAlmostEqual(m["average_waiting_time"], row["average_waiting_time"])
            self.assertAlmostEqual(m["throughput"], row["throughput"])

    def test_time_weighted_bins_simple_case(self):
        # Value 1 on [2, 6), 0 elsewhere, T = 10, 5 bins of width 2
        got = time_weighted_bins([2, 6], [1, -1], 10, 5)
        np.testing.assert_allclose(got, [0, 1, 1, 0, 0])


class TestAppUI(unittest.TestCase):
    """End-to-end tests of app.py through Streamlit's AppTest (multi-page dashboard)."""

    CONFIGURE = ":material/tune: Configure"
    RESULTS = ":material/monitoring: Results"
    ANALYTICS = ":material/bar_chart: Analytics"
    INSIGHTS = ":material/lightbulb: Insights"
    EXPORT = ":material/download: Export"

    @staticmethod
    def fresh(page=None):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file("app.py", default_timeout=90)
        if page:
            at.session_state["nav"] = page
        return at.run()

    @staticmethod
    def html(at):
        return " ".join(m.value for m in at.markdown)

    def run_baseline_on_configure(self):
        at = self.fresh(self.CONFIGURE)
        at.button(key="run_btn").click().run()
        return at

    def test_initial_state_is_overview_without_results(self):
        at = self.fresh()
        self.assertFalse(at.exception)
        self.assertIn("DataCore Simulation Platform", self.html(at))
        self.assertIn("Available after a run", self.html(at))

    def test_run_shows_five_metrics_with_backend_values(self):
        at = self.run_baseline_on_configure()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["nav"], self.RESULTS)
        text = self.html(at)
        for name in ("Average Waiting Time", "Average Time in System", "Average Queue Length",
                     "Server Utilization", "Throughput"):
            self.assertIn(name, text)
        direct = run_simulation(SimulationConfig(lam=4, mu=6, c=1, T=1000, seed=42))["metrics"]
        self.assertIn(f'{direct["average_waiting_time"]:.4f}', text)
        self.assertIn(f'{direct["server_utilization"] * 100:.2f}', text)
        self.assertIn(f'{direct["throughput"]:.3f}', text)

    def test_changing_inputs_changes_results(self):
        at = self.run_baseline_on_configure()
        first = self.html(at)
        at.session_state["nav"] = self.CONFIGURE
        at.run()
        at.number_input(key="w_lam").set_value(5.0)
        at.number_input(key="w_c").set_value(3)
        at.button(key="run_btn").click().run()
        self.assertFalse(at.exception)
        self.assertNotEqual(first, self.html(at))
        self.assertIn("M/M/3", self.html(at))

    def test_unstable_input_shows_error_and_blocks_run(self):
        at = self.fresh(self.CONFIGURE)
        at.number_input(key="w_lam").set_value(20.0).run()
        self.assertFalse(at.exception)
        self.assertTrue(any("Unstable" in e.value for e in at.error))
        self.assertTrue(at.button(key="run_btn").disabled)

    def test_invalid_numbers_show_errors(self):
        at = self.fresh(self.CONFIGURE)
        at.number_input(key="w_T").set_value(1.0).run()
        at.number_input(key="w_lam").set_value(0.01).run()
        self.assertFalse(at.exception)

    def test_reset_restores_defaults_and_clears_results(self):
        at = self.fresh(self.CONFIGURE)
        at.number_input(key="w_lam").set_value(5.0)
        at.number_input(key="w_c").set_value(2)
        at.button(key="run_btn").click().run()
        self.assertIsNotNone(at.session_state["result"])
        at.session_state["nav"] = self.CONFIGURE
        at.run()
        at.button(key="reset_btn").click().run()
        self.assertFalse(at.exception)
        self.assertIsNone(at.session_state["result"])
        self.assertEqual(at.number_input(key="w_lam").value, DEFAULTS["lam"])
        self.assertEqual(at.number_input(key="w_c").value, DEFAULTS["c"])

    def test_results_survive_navigation(self):
        at = self.run_baseline_on_configure()
        run_id = at.session_state["result"]["run_id"]
        for page in (self.ANALYTICS, self.INSIGHTS, self.EXPORT, self.RESULTS):
            at.session_state["nav"] = page
            at.run()
            self.assertFalse(at.exception, page)
        self.assertEqual(at.session_state["result"]["run_id"], run_id)

    def test_same_seed_repeatable(self):
        at = self.run_baseline_on_configure()
        a = at.session_state["result"]["metrics"]
        at.session_state["nav"] = self.CONFIGURE
        at.run()
        at.button(key="run_btn").click().run()
        self.assertEqual(a, at.session_state["result"]["metrics"])


if __name__ == "__main__":
    unittest.main()
