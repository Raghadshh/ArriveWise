import unittest

from outcomes import met_deadline


class DeadlineTests(unittest.TestCase):
    def test_arrival_at_deadline_counts(self):
        self.assertIs(met_deadline(10, 10), True)

    def test_short_delay_can_miss_deadline(self):
        self.assertIs(met_deadline(10, 12), False)

    def test_early_arrival_can_recover_negative_buffer(self):
        self.assertIs(met_deadline(-5, -8), True)

    def test_cancellation_is_a_miss(self):
        self.assertIs(met_deadline(120, None, cancelled=True), False)

    def test_missing_delay_is_unknown(self):
        for delay in (None, float("nan")):
            self.assertIsNone(met_deadline(30, delay))

    def test_diversion_uses_final_delay(self):
        result = met_deadline(
            30, None, diverted=True, reached_destination=True, diverted_arrival_delay=25
        )
        self.assertIs(result, True)

    def test_diversion_never_reached_destination(self):
        self.assertIs(
            met_deadline(90, None, diverted=True, reached_destination=False), False
        )

    def test_unconfirmed_diversion_is_unknown(self):
        self.assertIsNone(met_deadline(90, None, diverted=True))

    def test_invalid_buffer(self):
        with self.assertRaises(ValueError):
            met_deadline(float("nan"), 15)
