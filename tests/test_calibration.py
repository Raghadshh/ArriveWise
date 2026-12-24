import unittest

import numpy as np

from calibration import diagnostics, fit_scale, paired_interval
from models import sigmoid


class CalibrationTests(unittest.TestCase):
    def test_recovers_group_rates(self):
        z = np.repeat([-1., 1.], 4)
        y = np.array([1, 0, 0, 0, 1, 1, 1, 0])
        offset, slope = fit_scale(z, y)
        np.testing.assert_allclose(sigmoid(offset + slope * np.array([-1., 1.])), [.25, .75])

    def test_rejects_constant_scores(self):
        with self.assertRaises(ValueError):
            fit_scale(np.ones(2), np.array([0, 1]))

    def test_bins_include_endpoints(self):
        stats, groups = diagnostics(np.array([0, 1, 1]), np.array([0., .7, 1.]))
        self.assertEqual([g[0] for g in groups], [0, 7, 9])
        self.assertAlmostEqual(stats["ece"], .1)

    def test_paired_gain_sign(self):
        y = np.array([1, 0, 0])
        dates = np.array([1, 2, 2])
        np.testing.assert_allclose(paired_interval(y, np.full(3, .5), y, dates), [.25, .25])
