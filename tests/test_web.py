"""Check the static site's estimates against the Python recommendation engine."""

import json
import shutil
import subprocess
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from recommend import compare, history


@unittest.skipUnless(shutil.which("node") and Path("data/calibrated.json").exists()
                     and Path("data/inference-2025.csv").exists(), "Requires Node and local models")
class WebTests(unittest.TestCase):
    def test_scores(self):
        bundle = json.loads(Path("data/calibrated.json").read_text())
        records = history()
        cases, expected = [], []
        for i, carrier in enumerate(sorted({r["Reporting_Airline"] for r in records})):
            for hour, buffer in [(3, -10), (8, 15), (11, 30), (13, 105), (18, 240)]:
                dep = datetime(2027, 3, 8 + i, hour)
                arr = dep + timedelta(minutes=75)
                deadline = arr + timedelta(minutes=buffer)
                option = dict(option="test", price=100, carrier=carrier,
                              departure=dep.isoformat(), arrival=arr.isoformat())
                result = compare([option], bundle, records, deadline, 200, 0)[0]
                expected.append(result["probability"])
                cases.append([dict(carrier=carrier, dep=dep.strftime("%H:%M"),
                                   arr=arr.strftime("%H:%M")), str(dep.date()), deadline.strftime("%H:%M")])
        script = "\n".join(Path(f"docs/{s}.js").read_text(encoding="utf-8-sig")
                           for s in ("data", "score"))
        script += "\nconsole.log(JSON.stringify(" + json.dumps(cases) + ".map(c=>score(...c).p)))"
        actual = json.loads(subprocess.check_output(["node"], input=script.encode()))
        self.assertEqual(len(actual), len(expected))
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b, places=10)

