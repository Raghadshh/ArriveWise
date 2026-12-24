import unittest

from recommend import compare, deadline_rate, local


def record(delay, cancelled="0"):
    return dict(ArrDelay=str(delay), Cancelled=cancelled, Diverted="0",
                DivReachedDest="", DivArrDelay="", Reporting_Airline="AA", CRSDepTime="0800")


class RecommendationTests(unittest.TestCase):
    def setUp(self):
        self.history = [record(-5), record(30), record(60), record("", "1")]
        self.model = dict(offset=0, slope=1, model=dict(intercept=0, terms={}))
        flight = dict(option="A", carrier="AA", departure="2027-03-12T08:00",
                      arrival="2027-03-12T09:30", price=150)
        self.options = [flight, dict(flight, option="B", departure="2027-03-12T08:45",
                                     arrival="2027-03-12T10:15", price=100)]

    def rank(self, budget=200, minimum=.5, earliest=None):
        return compare(self.options, self.model, self.history, local("2027-03-12T10:00"),
                       budget, minimum, earliest)

    def test_monotone_and_cancelled_never_recovers(self):
        actual = [deadline_rate(.5, b, self.history) for b in (-10, -5, 30, 60, 600)]
        self.assertEqual(actual, [0, .25, .5, .75, .75])

    def test_minimum_inclusive(self):
        self.assertEqual(self.rank()[0]["option"], "A")
        self.assertEqual(self.rank(minimum=0)[0]["option"], "B")

    def test_no_match(self):
        self.assertFalse(any(r["eligible"] for r in self.rank(budget=110)))
        self.assertEqual(self.rank(budget=50), [])

    def test_departure_cutoff(self):
        self.assertEqual(len(self.rank(earliest=local("2027-03-12T08:30"))), 1)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            self.rank(minimum=90)
        with self.assertRaises(ValueError):
            local("2027-03-12T08:30Z")
