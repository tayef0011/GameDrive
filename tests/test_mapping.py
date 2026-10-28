import unittest
from game_input.mapping import ControllerMapper


class TestControllerMapper(unittest.TestCase):

    def setUp(self):
        self.mapper = ControllerMapper()

    def test_w_press(self):
        result = self.mapper.process("KEY_W", 1)
        self.assertIn(("ABS_Y", -32767), result)

    def test_w_release(self):
        self.mapper.process("KEY_W", 1)
        result = self.mapper.process("KEY_W", 0)
        self.assertIn(("ABS_Y", 0), result)

    def test_w_s_cancel(self):
        self.mapper.process("KEY_W", 1)
        result = self.mapper.process("KEY_S", 1)
        self.assertIn(("ABS_Y", 0), result)

    def test_space(self):
        result = self.mapper.process("KEY_SPACE", 1)
        self.assertIn(("BTN_SOUTH", 1), result)


if __name__ == "__main__":
    unittest.main()
