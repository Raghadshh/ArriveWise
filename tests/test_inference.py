import unittest
from collections import Counter

from inference import adjusted, bootstrap, rates


class InferenceTests(unittest.TestCase):
    def test_pool_flights_before_comparing(self):
        self.assertEqual(rates([[1, 1, 0, 2], [2, 3, 1, 2]]), (.75, .25, .5))

    def test_months_remain_separate(self):
        days = {"2025-01-01": [1, 2, 1, 2], "2025-02-01": [2, 2, 1, 1]}
        estimates, intervals, p = bootstrap(days, 100)
        self.assertEqual(estimates, (.75, 2 / 3, .75 - 2 / 3))
        self.assertEqual(intervals[2], (estimates[2], estimates[2]))
        self.assertEqual(p, 1 / 101)

    def test_null(self):
        self.assertEqual(bootstrap({"2025-01-01": [1, 2, 2, 4]}, 100)[2], 1)

    def test_shared_weights(self):
        cells = {1: Counter({("A", True): 5, ("B", False): 5}),
                 2: Counter({("A", False): 15, ("B", True): 5}),
                 3: Counter({("A", True): 20})}
        self.assertEqual(adjusted(cells, ("A", "B")), ({"A": 1/3, "B": 2/3}, 2, 30))
