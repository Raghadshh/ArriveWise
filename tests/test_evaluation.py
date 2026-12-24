"""Check the published evaluation against the two chronological test partitions."""

import json
import unittest
from pathlib import Path


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = json.loads((Path(__file__).resolve().parents[1] / "results.json").read_text())

    def test_weighted_national_scores(self):
        data = self.results["national"]
        combined = data["Both"]
        self.assertEqual(combined["n"], 1152854)
        self.assertEqual(combined["n"], data["Nov"]["n"] + data["Dec"]["n"])
        for method in ("baseline", "raw", "scaled"):
            for metric in ("brier", "log_loss", "mean_prediction"):
                total = sum(data[m]["n"] * data[m][method][metric] for m in ("Nov", "Dec"))
                self.assertAlmostEqual(total / combined["n"], combined[method][metric])

    def test_route_deadlines_use_same_flights(self):
        route = self.results["route"]
        rows = [route[str(b)] for b in (0, 15, 30, 60, 90, 120)]
        self.assertEqual({r["n"] for r in rows}, {948})
        for key in ("observed", "predicted"):
            values = [r[key] for r in rows]
            self.assertEqual(values, sorted(values))
            self.assertTrue(all(0 <= v <= 1 for v in values))
