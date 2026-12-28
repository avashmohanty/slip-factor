import csv
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import slip_factor as sf  # noqa: E402

SAMPLE = os.path.join(ROOT, "sample_data", "history.csv")
D = dt.date.fromisoformat


def item(i, team, on, due, actual=None):
    return sf.Item(str(i), team, f"item {i}", D(on), D(due), D(actual) if actual else None)


def steady_team(team="A", ratio=1.5, n=6, planned=10):
    """n finished items that each took `ratio` times the plan, a month apart."""
    out = []
    for k in range(n):
        on = D("2026-01-01") + dt.timedelta(days=30 * k)
        out.append(sf.Item(f"{team}{k}", team, "x", on, on + dt.timedelta(days=planned),
                           on + dt.timedelta(days=round(planned * ratio))))
    return out


class ItemTests(unittest.TestCase):
    def test_ratio_and_slip(self):
        i = item(1, "A", "2026-01-01", "2026-01-11", "2026-01-16")
        self.assertAlmostEqual(i.ratio, 1.5)
        self.assertEqual(i.slip_days, 5)

    def test_same_day_commitment_counts_as_one_day(self):
        i = item(1, "A", "2026-01-01", "2026-01-01", "2026-01-03")
        self.assertEqual(i.planned_days, 1)
        self.assertEqual(i.ratio, 2.0)

    def test_open_item_has_no_ratio(self):
        with self.assertRaises(ValueError):
            item(1, "A", "2026-01-01", "2026-01-11").ratio


class PercentileTests(unittest.TestCase):
    def test_interpolates(self):
        self.assertEqual(sf.percentile([1, 2, 3, 4, 5], 50), 3)
        self.assertAlmostEqual(sf.percentile([1, 2, 3, 4, 5], 80), 4.2)
        self.assertEqual(sf.percentile([7], 80), 7)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            sf.percentile([], 50)


class FactorAndForecastTests(unittest.TestCase):
    def test_steady_team_factor(self):
        f = sf.team_factors(steady_team(ratio=1.5))["A"]
        self.assertEqual((f.p50, f.p80, f.source), (1.5, 1.5, "team"))
        self.assertEqual(f.on_time_pct, 0.0)

    def test_thin_history_falls_back_to_portfolio(self):
        items = steady_team("A", 2.0, 6) + steady_team("B", 1.0, 2)
        f = sf.team_factors(items, min_history=5)
        self.assertEqual(f["B"].source, "portfolio")
        self.assertEqual(f["B"].samples, 2)
        self.assertEqual(f["B"].on_time_pct, 100.0)

    def test_forecast_projects_from_commit_day(self):
        items = steady_team("A", 1.5) + [item("open", "A", "2027-01-01", "2027-01-21")]
        [fc] = sf.forecast(items, sf.team_factors(items))
        self.assertEqual(fc.p50_date, D("2027-01-31"))   # 20 planned days x 1.5 = 30
        self.assertEqual(fc.p50_gap, 10)

    def test_unknown_team_uses_portfolio(self):
        items = steady_team("A", 1.2)
        factors = sf.team_factors(items)
        [fc] = sf.forecast([item("o", "Zed", "2027-01-01", "2027-01-11")], factors)
        self.assertEqual(fc.factor.team, "(portfolio)")

    def test_forecast_sorted_by_biggest_gap(self):
        items = steady_team("A", 2.0) + [item("small", "A", "2027-01-01", "2027-01-03"),
                                          item("big", "A", "2027-01-01", "2027-03-01")]
        fcs = sf.forecast(items, sf.team_factors(items))
        self.assertEqual([f.item.id for f in fcs], ["big", "small"])

    def test_no_finished_items_gives_no_factors(self):
        self.assertEqual(sf.team_factors([item(1, "A", "2027-01-01", "2027-01-11")]), {})


class BacktestTests(unittest.TestCase):
    def test_uses_only_history_known_at_commit_time(self):
        # 5 early items take 2x; later items also take 2x. Only later ones get tested.
        items = steady_team("A", 2.0, n=8)
        bt = sf.backtest(items, min_history=5)
        self.assertGreaterEqual(bt["tested"], 1)
        self.assertEqual(bt["adj_mae"], 0.0)       # steady team: perfect P50
        self.assertEqual(bt["raw_mae"], 10.0)      # always 10 days late against plan
        self.assertEqual(bt["error_cut_pct"], 100.0)

    def test_nothing_testable(self):
        self.assertEqual(sf.backtest(steady_team(n=3), min_history=5), {"tested": 0})


class LoadingTests(unittest.TestCase):
    def write(self, tmp, name, text):
        p = os.path.join(tmp, name)
        with open(p, "w") as fh:
            fh.write(text)
        return p

    def test_header_aliases_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "h.json")
            with open(p, "w") as fh:
                json.dump({"items": [{"Key": "AB-1", "Squad": "Core", "Summary": "s",
                                      "Baseline_Set": "2026-01-01", "Due": "2026-01-11",
                                      "Resolved": "2026-01-15T09:00:00"}]}, fh)
            [i] = sf.load_items(p)
            self.assertEqual((i.id, i.team, i.actual_date), ("AB-1", "Core", D("2026-01-15")))

    def test_rejects_due_before_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.write(tmp, "h.csv", "id,team,committed_on,committed_date,actual_date\n"
                                         "1,A,2026-02-01,2026-01-01,\n")
            with self.assertRaises(ValueError):
                sf.load_items(p)

    def test_rejects_missing_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.write(tmp, "h.csv", "id,team,committed_on,committed_date\n1,A,,2026-01-01\n")
            with self.assertRaises(ValueError):
                sf.load_items(p)


class SampleDataTests(unittest.TestCase):
    """Locks in the measured result quoted in the README."""

    def setUp(self):
        self.items = sf.load_items(SAMPLE)

    def test_shape(self):
        self.assertEqual(len(self.items), 204)
        self.assertEqual(sum(not i.done for i in self.items), 24)

    def test_backtest_headline(self):
        bt = sf.backtest(self.items)
        self.assertEqual(bt["tested"], 112)
        self.assertEqual((bt["raw_mae"], bt["adj_mae"]), (15.7, 7.7))
        self.assertEqual((bt["on_time_committed"], bt["on_time_p80"]), (5.4, 76.8))

    def test_generator_is_reproducible(self):
        import importlib.util
        with open(SAMPLE, newline="") as fh:
            before = fh.read()
        spec = importlib.util.spec_from_file_location(
            "gen", os.path.join(ROOT, "sample_data", "generate_sample.py"))
        gen = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen)
        with redirect_stdout(io.StringIO()):
            gen.main()
        with open(SAMPLE, newline="") as fh:
            self.assertEqual(fh.read(), before)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sf.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_markdown(self):
        code, out, _ = self.run_cli(SAMPLE)
        self.assertEqual(code, 0)
        self.assertIn("**15.7 days**", out)
        self.assertIn("| Vendor Integration |", out)

    def test_csv_html_and_forecast_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "f.csv")
            h = os.path.join(tmp, "r.html")
            code, _, _ = self.run_cli(SAMPLE, "--format", "html", "--out", h, "--forecast-csv", f)
            self.assertEqual(code, 0)
            with open(f) as fh:
                self.assertEqual(len(list(csv.DictReader(fh))), 24)
            with open(h) as fh:
                self.assertIn("<!DOCTYPE html>", fh.read())

    def test_no_history_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "h.csv")
            with open(p, "w") as fh:
                fh.write("id,team,committed_on,committed_date,actual_date\n1,A,2027-01-01,2027-01-10,\n")
            code, _, err = self.run_cli(p)
            self.assertEqual(code, 1)
            self.assertIn("no finished items", err)


if __name__ == "__main__":
    unittest.main()
