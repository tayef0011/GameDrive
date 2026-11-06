import json
import os
import tempfile
import unittest

from game_input.keymap_loader import load_mapping

DEFAULT = {"move_up": "KEY_W", "move_down": "KEY_S", "move_left": "KEY_A",
           "move_right": "KEY_D", "jump": "KEY_SPACE",
           "sprint": "KEY_LEFTSHIFT"}


def write_temp(data):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(data, f)
    f.close()
    return f.name


class TestKeymap(unittest.TestCase):
    def test_default_loads(self):
        self.assertEqual(load_mapping("keymap.json"), DEFAULT)

    def test_custom_key(self):
        data = dict(DEFAULT, jump="KEY_E")
        p = write_temp(data)
        self.assertEqual(load_mapping(p)["jump"], "KEY_E")
        os.remove(p)

    def test_duplicate_rejected(self):
        p = write_temp(dict(DEFAULT, jump="KEY_W"))
        with self.assertRaises(ValueError):
            load_mapping(p)
        os.remove(p)

    def test_missing_action_rejected(self):
        data = dict(DEFAULT)
        del data["sprint"]
        p = write_temp(data)
        with self.assertRaises(ValueError):
            load_mapping(p)
        os.remove(p)

    def test_invalid_key_rejected(self):
        p = write_temp(dict(DEFAULT, jump="KEY_BANANA"))
        with self.assertRaises(ValueError):
            load_mapping(p)
        os.remove(p)


if __name__ == "__main__":
    unittest.main()
