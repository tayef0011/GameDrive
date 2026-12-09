import unittest
from game_input.fault_dashboard import axis_fraction, magnitude

class TestDashboardMath(unittest.TestCase):
    def test_center(self):
        self.assertEqual(axis_fraction(0,-32767,32767,True),0)
    def test_full_range(self):
        self.assertEqual(axis_fraction(-32767,-32767,32767,True),-1)
        self.assertEqual(axis_fraction(32767,-32767,32767,True),1)
    def test_trigger(self):
        self.assertAlmostEqual(axis_fraction(80,0,1023),80/1023)
    def test_clamp(self):
        self.assertEqual(axis_fraction(200,0,100),1)
    def test_invalid_range(self):
        with self.assertRaises(ValueError): axis_fraction(0,0,0)
    def test_displacement(self):
        self.assertAlmostEqual(magnitude(.3,.4),50)
