import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from analysis import analyze, period, rows, write_report


class RouteTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def archive(self, year, month):
        path = self.root / f"{month}.zip"
        header = ("Origin,Dest,Cancelled,Diverted,ArrDelay,DivReachedDest,DivArrDelay,"
                  "Year,Month,Reporting_Airline,CRSDepTime\n")
        data = ("DFW,DEN,1,0,,,,2025,1,AA,0600\n" if month == 1 else
                "DFW,DEN,0,0,30,,,2025,2,UA,1800\n"
                "DFW,DEN,0,0,-1,,,2025,2,UA,1200\n"
                "DFW,DEN,,0,,,,2025,2,UA,\n")
        with ZipFile(path, "w") as archive:
            archive.writestr("data.csv", header + data)
        return path

    def test_boundaries(self):
        self.assertEqual([period(t) for t in ("0559", "600", "1200", "1800", "2400")],
                         ["Overnight", "Morning", "Afternoon", "Evening", "Overnight"])
        with self.assertRaises(ValueError):
            period("1260")

    def test_weighted_rates_and_exports(self):
        groups = analyze(2025, [1, 2], self.archive)
        self.assertEqual(list(rows(groups))[1][2:], (4, 2, 1, 1, "66.7%", 1, 3, "33.3%"))
        self.assertEqual(groups["Scheduled departure", "Morning"]["cancelled"], 1)
        self.assertEqual(groups["Reporting airline", "UA"][True], 2)
        write_report(groups, self.root / "sample", "Test")
        for ext in ("csv", "html"):
            self.assertIn("66.7%", (self.root / f"sample.{ext}").read_text(encoding="utf-8"))

    def test_wrong_year(self):
        with self.assertRaisesRegex(ValueError, "Flight date"):
            analyze(2024, [1], self.archive)
