import unittest

import numpy as np

from models import NAMES, encode, fit, metrics, predict


class ProbabilityTests(unittest.TestCase):
    def test_validation_categories_stay_unknown(self):
        vocab = [{} for _ in NAMES]
        row = "2025-01-01,JFK,LAX,AA,1,2,0,419,620,2475,1".split(",")
        first = next(encode([row], vocab, True))
        row[-1] = "0"
        second = next(encode([row], vocab, False))
        self.assertEqual(first[:-1], second[:-1])
        row[1] = "DFW"
        self.assertEqual(next(encode([row], vocab, False))[0], 0)
        self.assertNotIn("DFW", vocab[0])

    def test_learned_order_and_unseen_category(self):
        x = np.array([[1, 1, 2, 2]])
        y = np.array([1., 1., 0., 0.])
        model = fit(x, y)
        high, low, unknown = predict(model, np.array([[1, 2, 0]]))
        self.assertGreater(high, unknown)
        self.assertLess(low, unknown)
        self.assertAlmostEqual(unknown, 0.5)

    def test_constant_metrics(self):
        scores = metrics(np.array([0., 1.]), 0.5)
        self.assertAlmostEqual(scores["brier"], 0.25)
        self.assertAlmostEqual(scores["log_loss"], np.log(2))

    def test_reject_single_class(self):
        with self.assertRaises(ValueError):
            fit(np.array([[1, 1]]), np.ones(2))
