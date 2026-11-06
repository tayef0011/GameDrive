import unittest
from evdev import ecodes as e
from game_input.worker import approved_event

ALLOWED = {"KEY_W", "KEY_SPACE"}


class TestApprovedEvent(unittest.TestCase):
    def test_press(self):
        self.assertEqual(
            approved_event(e.EV_KEY, e.KEY_W, 1, ALLOWED), ("KEY_W", 1))

    def test_release(self):
        self.assertEqual(
            approved_event(e.EV_KEY, e.KEY_W, 0, ALLOWED), ("KEY_W", 0))

    def test_repeat_ignored(self):
        self.assertIsNone(approved_event(e.EV_KEY, e.KEY_W, 2, ALLOWED))

    def test_unapproved_key_ignored(self):
        self.assertIsNone(approved_event(e.EV_KEY, e.KEY_P, 1, ALLOWED))

    def test_non_key_event_ignored(self):
        self.assertIsNone(approved_event(e.EV_REL, e.REL_X, 5, ALLOWED))


if __name__ == "__main__":
    unittest.main()
