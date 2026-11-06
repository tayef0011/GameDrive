import unittest
from evdev import ecodes as e
from game_input.devices import classify


class TestClassify(unittest.TestCase):
    def test_keyboard(self):
        caps = {e.EV_KEY: [e.KEY_W, e.KEY_A, e.KEY_SPACE, e.KEY_S]}
        self.assertEqual(classify(caps), "keyboard-like")

    def test_mouse(self):
        caps = {e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT], e.EV_REL: [e.REL_X]}
        self.assertEqual(classify(caps), "mouse-like")

    def test_other(self):
        caps = {e.EV_KEY: [e.KEY_POWER]}
        self.assertEqual(classify(caps), "other")

    def test_empty(self):
        self.assertEqual(classify({}), "other")


if __name__ == "__main__":
    unittest.main()
