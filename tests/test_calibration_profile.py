import copy
import json
import tempfile
import unittest
from pathlib import Path
from game_input.calibration_profile import make_profile, save_profile, load_profile


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'nested' / 'pad.json'
        self.signature = {'name': 'Test Pad', 'id': [3, 1, 2, 1], 'uniq': '',
                          'ranges': {'0': [-32767, 32767], '1': [-32767, 32767],
                                     '2': [0, 1023], '5': [0, 1023]}}
        self.values = ((-32767, 4500, 32767), (-32767, -2000, 32767),
                       0.03, {2: (80, 900), 5: (60, 850)})
        self.data = make_profile(self.signature, *self.values)

    def load(self, signature=None):
        return load_profile(self.path, signature or self.signature, 0, 1, [2, 5])

    def test_round_trip(self):
        save_profile(self.path, self.data)
        self.assertEqual(self.load(), self.values)

    def test_overwrite(self):
        save_profile(self.path, self.data)
        self.data['deadzone'] = 0.08
        save_profile(self.path, self.data)
        self.assertEqual(self.load()[2], 0.08)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_mismatch(self):
        save_profile(self.path, self.data)
        other = copy.deepcopy(self.signature)
        other['name'] = 'Other Pad'
        with self.assertRaises(ValueError):
            self.load(other)

    def test_invalid_center(self):
        self.data['x_cal'][1] = 32767
        save_profile(self.path, self.data)
        with self.assertRaises(ValueError):
            self.load()

    def test_invalid_deadzone(self):
        self.data['deadzone'] = 0.8
        save_profile(self.path, self.data)
        with self.assertRaises(ValueError):
            self.load()

    def test_invalid_trigger(self):
        self.data['triggers']['2'] = [900, 80]
        save_profile(self.path, self.data)
        with self.assertRaises(ValueError):
            self.load()

    def test_missing_profile(self):
        with self.assertRaises(FileNotFoundError):
            self.load()

    def test_corrupt_json(self):
        self.path.parent.mkdir()
        self.path.write_text('{', encoding='utf-8')
        with self.assertRaises(json.JSONDecodeError):
            self.load()

    def test_version(self):
        self.data['version'] = 99
        save_profile(self.path, self.data)
        with self.assertRaises(ValueError):
            self.load()
