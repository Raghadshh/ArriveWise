import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from features import FEATURES, build, minutes, split, transform


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(FlightDate="2025-01-04", Origin="DFW", Dest="DEN",
                        Reporting_Airline="AA", CRSDepTime="0715", CRSArrTime="0900",
                        Distance="641.00", ArrDelay="30", Cancelled="0", Diverted="0",
                        DivReachedDest="", DivArrDelay="")

    def test_outcomes_cannot_change_inputs(self):
        hit = transform(self.row, 2025, 1)
        miss = transform(dict(self.row, Cancelled="1", ArrDelay=""), 2025, 1)
        self.assertEqual(hit[1:-1], miss[1:-1])
        self.assertEqual((hit[-1], miss[-1]), (1, 0))
        self.assertEqual(len(hit[1:-1]), len(FEATURES))
        self.assertEqual(hit[5:9], (5, 1, 435, 540))

    def test_unknown(self):
        self.assertIsNone(transform(dict(self.row, ArrDelay=""), 2025, 1))

    def test_time_boundaries(self):
        self.assertEqual(minutes("2400"), 0)
        with self.assertRaises(ValueError):
            minutes("2360")

    def test_split_boundaries(self):
        self.assertEqual([split(m) for m in (8, 9, 10, 11)],
                         ["train", "validation", "validation", "test"])
        with self.assertRaises(ValueError):
            transform(self.row, 2025, 2)

    def test_multiple_routes(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "sample.zip"
            with ZipFile(source, "w") as archive:
                archive.writestr("sample.csv", ",".join(self.row) + "\n" +
                                 ",".join(self.row.values()) + "\n" +
                                 ",".join(dict(self.row, Origin="ORD").values()))
            self.assertEqual(build(source, root, 2025, 1), ("train", 1, 2, 2))
