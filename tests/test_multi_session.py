import unittest
from game_input.multi_session import PlayerSession
from game_input.mapping import ControllerMapper


class FakePad:
    def __init__(self):
        self.neutral()

    def emit(self, changes):
        self.state.update(changes)

    def neutral(self):
        self.state = dict(
            ABS_X=0, ABS_Y=0, BTN_SOUTH=0, BTN_TR=0
        )


class TestSessions(unittest.TestCase):
    def setUp(self):
        mapping = ControllerMapper().mapping
        self.a = PlayerSession('P1', mapping, FakePad())
        self.b = PlayerSession('P2', mapping, FakePad())

    def test_isolation(self):
        self.a.on_key('KEY_W', 1)
        self.b.on_key('KEY_D', 1)
        self.assertEqual(self.a.pad.state['ABS_Y'], -32767)
        self.assertEqual(self.b.pad.state['ABS_X'], 32767)
        self.assertEqual(self.a.pad.state['ABS_X'], 0)
        self.assertEqual(self.b.pad.state['ABS_Y'], 0)

    def test_disconnect(self):
        self.a.on_key('KEY_W', 1)
        self.a.on_key('KEY_SPACE', 1)
        self.b.on_key('KEY_D', 1)
        self.a.reset()
        self.assertTrue(
            all(v == 0 for v in self.a.pad.state.values())
        )
        self.assertFalse(self.a.mapper.held)
        self.assertEqual(self.b.pad.state['ABS_X'], 32767)

    def test_reconnect(self):
        self.a.on_key('KEY_W', 1)
        self.a.reset()
        self.a.resync(['KEY_D', 'KEY_SPACE', 'KEY_Q'])
        self.assertEqual(self.a.pad.state['ABS_X'], 32767)
        self.assertEqual(self.a.pad.state['ABS_Y'], 0)
        self.assertEqual(self.a.pad.state['BTN_SOUTH'], 1)
        self.assertNotIn('KEY_Q', self.a.mapper.held)

    def test_overflow(self):
        self.a.on_key('KEY_W', 1)
        self.a.mark_dropped()
        self.a.on_key('KEY_D', 1)
        self.assertTrue(
            all(v == 0 for v in self.a.pad.state.values())
        )
        self.a.resync(['KEY_S'])
        self.assertEqual(self.a.pad.state['ABS_Y'], 32767)
        self.assertFalse(self.a.dropped)

    def test_opposites(self):
        self.a.on_key('KEY_W', 1)
        self.a.on_key('KEY_S', 1)
        self.assertEqual(self.a.pad.state['ABS_Y'], 0)
        self.a.on_key('KEY_S', 0)
        self.assertEqual(self.a.pad.state['ABS_Y'], -32767)

    def test_mapping_copy(self):
        self.a.mapping['move_up'] = 'KEY_I'
        self.a.reset()
        self.a.on_key('KEY_I', 1)
        self.b.on_key('KEY_W', 1)
        self.assertEqual(self.a.pad.state['ABS_Y'], -32767)
        self.assertEqual(self.b.pad.state['ABS_Y'], -32767)
        self.assertEqual(self.b.mapping['move_up'], 'KEY_W')


if __name__ == '__main__':
    unittest.main()
