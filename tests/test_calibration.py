import unittest
from game_input.calibration import calibrate_stick


class TestCalibration(unittest.TestCase):

    def setUp(self):
        self.axis_range = (-32767, 32767)

    def calibrate(self, samples):
        return calibrate_stick(
            samples,
            self.axis_range,
            self.axis_range
        )

    def test_center(self):
        x, y, dz = self.calibrate(
            [(4500, -2000)] * 20
        )

        self.assertEqual(x, (-32767, 4500, 32767))
        self.assertEqual(y, (-32767, -2000, 32767))
        self.assertEqual(dz, 0.03)

    def test_adaptive_noise(self):
        samples = [(4500, -2000)] * 20
        samples += [
            (6500, -2000),
            (2500, -2000)
        ] * 5

        _, _, dz = self.calibrate(samples)

        self.assertGreater(dz, 0.03)
        self.assertLessEqual(dz, 0.25)

    def test_too_few_samples(self):
        with self.assertRaises(ValueError):
            self.calibrate([(0, 0)] * 5)

    def test_invalid_center(self):
        with self.assertRaises(ValueError):
            self.calibrate([(32767, 0)] * 20)

    def test_excessive_noise(self):
        samples = [
            (-20000, 0),
            (20000, 0)
        ] * 10

        with self.assertRaises(ValueError):
            self.calibrate(samples)


if __name__ == "__main__":
    unittest.main()
