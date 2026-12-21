import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from baseline import download, report, summarize

HEADER = "Origin,Dest,Cancelled,Diverted,ArrDelay,DivReachedDest,DivArrDelay\n"


class BaselineTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "sample.zip"

    def write_archive(self, rows):
        with ZipFile(self.path, "w") as archive:
            archive.writestr("flights.csv", HEADER + rows)
            archive.writestr("readme.txt", "Synthetic records")

    def test_route_filter_and_buffers(self):
        self.write_archive(
            "DEN,DFW,0,0,10,,\n"
            "DFW,DEN,0,0,-5,,\n"
            "DFW,DEN,0.00,0.00,15.00,,\n"
            "DFW,DEN,1,0,,,\n"
            "DFW,DEN,0,1,,1,60\n"
            "DFW,DEN,0,0,,,\n"
        )
        counts = summarize(self.path)
        self.assertEqual(counts[0], {True: 1, False: 3, None: 1})
        self.assertEqual(counts[15][True], 2)
        self.assertEqual(counts[60][True], 3)
        self.assertIn("75.0%", list(report(counts))[-1])

    def test_no_known_outcomes(self):
        self.write_archive("DFW,DEN,,0,2,,\n")
        self.assertIn("N/A", list(report(summarize(self.path)))[1])

    def test_empty_route(self):
        self.write_archive("DFW,JFK,0,0,10,,\n")
        with self.assertRaisesRegex(ValueError, "No DFW"):
            summarize(self.path)

    @patch("baseline.urlretrieve")
    def test_download_and_cache(self, retrieve):
        self.write_archive("DFW,DEN,0,0,1,,\n")
        retrieve.side_effect = lambda url, dest: dest.write_bytes(self.path.read_bytes())
        with patch("baseline.Path", return_value=self.path.parent):
            first = download(2025, 1)
            self.assertEqual(download(2025, 1), first)
            self.assertEqual(summarize(first)[15][True], 1)
        retrieve.assert_called_once()
