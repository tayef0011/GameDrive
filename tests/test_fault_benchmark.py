import unittest
from game_input.fault_benchmark import summarize, match_events

class TestBenchmark(unittest.TestCase):
    def test_stats(self):
        s=summarize(list(range(1,21)))
        self.assertEqual(s['p95'],19)
        self.assertEqual(s['median'],10.5)
    def test_empty(self):
        with self.assertRaises(ValueError): summarize([])
    def test_match(self):
        self.assertAlmostEqual(match_events([(1,32767)],[(1.005,32767)])[0],5)
    def test_wrong_value(self):
        self.assertEqual(match_events([(1,32767)],[(1.005,-32767)]),[])
    def test_stale(self):
        self.assertEqual(match_events([(1,32767)],[(0.9,32767),(2.1,32767)]),[])
    def test_next_change(self):
        self.assertEqual(match_events([(1,32767),(1.1,-32767)],[(1.2,32767)]),[])
