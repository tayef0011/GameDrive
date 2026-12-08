import math
import unittest

from game_input.fault_engine import correct_stick


class TestFaultEngine(unittest.TestCase):

    def setUp(self):
        self.x_cal = (-32767, 4500, 32767)
        self.y_cal = (-32767, -2000, 32767)

    def test_idle_drift(self):
        result = correct_stick(
            4500, -2000, self.x_cal, self.y_cal
        )
        self.assertEqual(result, (0, 0))

    def test_small_noise(self):
        result = correct_stick(
            5000, -1900, self.x_cal, self.y_cal
        )
        self.assertEqual(result, (0, 0))

    def test_full_right(self):
        result = correct_stick(
            32767, -2000, self.x_cal, self.y_cal
        )
        self.assertEqual(result, (32767, 0))

    def test_full_left(self):
        result = correct_stick(
            -32767, -2000, self.x_cal, self.y_cal
        )
        self.assertEqual(result, (-32767, 0))

    def test_diagonal(self):
        x, y = correct_stick(
            32767, 32767, self.x_cal, self.y_cal
        )
        self.assertAlmostEqual(
            math.hypot(x, y), 32767, delta=1
        )

    def test_invalid_calibration(self):
        with self.assertRaises(ValueError):
            correct_stick(
                0, 0, (0, 0, 10), self.y_cal
            )


if __name__ == "__main__":
    unittest.main()
