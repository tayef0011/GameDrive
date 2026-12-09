import unittest
from game_input.button_trigger import correct_trigger, ButtonDebouncer


class TestTrigger(unittest.TestCase):
    def test_rest(self):
        self.assertEqual(correct_trigger(80, 80, 900), 0)

    def test_full(self):
        self.assertEqual(correct_trigger(900, 80, 900), 1023)

    def test_noise(self):
        self.assertEqual(correct_trigger(85, 80, 900), 0)

    def test_clamp(self):
        self.assertEqual(correct_trigger(1023, 80, 900), 1023)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            correct_trigger(80, 80, 80)


class TestButton(unittest.TestCase):
    def test_bounce(self):
        b = ButtonDebouncer()
        self.assertIsNone(b.update(1, 0))
        self.assertIsNone(b.update(0, 4_000_000))
        self.assertIsNone(b.update(1, 8_000_000))
        self.assertIsNone(b.update(1, 27_000_000))
        self.assertEqual(b.update(1, 28_000_000), 1)
        self.assertIsNone(b.update(1, 50_000_000))

    def test_release(self):
        b = ButtonDebouncer()
        b.update(1, 0)
        self.assertEqual(b.update(1, 20_000_000), 1)
        self.assertIsNone(b.update(0, 30_000_000))
        self.assertEqual(b.update(0, 50_000_000), 0)

    def test_bypass(self):
        b = ButtonDebouncer(0)
        self.assertEqual(b.update(1, 0), 1)
        self.assertEqual(b.update(0, 1), 0)
