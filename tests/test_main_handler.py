import unittest

from game_input.keymap_loader import load_mapping
from game_input.mapping import ControllerMapper
from main import make_handler


class FakeController:
    def __init__(self):
        self.sent = []

    def emit(self, transitions):
        self.sent.extend(transitions)


class TestHandler(unittest.TestCase):
    def setUp(self):
        self.ctrl = FakeController()
        self.mapper = ControllerMapper()
        self.mapper.mapping = load_mapping("keymap.json")
        self.handle = make_handler(self.mapper, self.ctrl)

    def test_w_press_and_release(self):
        self.handle("KEY_W", 1)
        self.assertIn(("ABS_Y", -32767), self.ctrl.sent)
        self.handle("KEY_W", 0)
        self.assertEqual(self.ctrl.sent[-2], ("ABS_Y", 0))

    def test_space_button(self):
        self.handle("KEY_SPACE", 1)
        self.assertIn(("BTN_SOUTH", 1), self.ctrl.sent)

    def test_unmapped_key_sends_nothing(self):
        self.handle("KEY_P", 1)
        self.assertEqual(self.ctrl.sent, [])


if __name__ == "__main__":
    unittest.main()
