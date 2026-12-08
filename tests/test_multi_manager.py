"""Adapter tests using fake hardware. Requires evdev and pyudev imports."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from evdev import ecodes as e
from game_input.mapping import ControllerMapper
from game_input.multi_session import PlayerSession
from game_input.multi_manager import MultiManager, Slot


class TestManager(unittest.TestCase):
    def setUp(self):
        self.manager = MultiManager(Mock(), Mock())
        self.pad = Mock()
        self.session = PlayerSession('P1', ControllerMapper().mapping, self.pad)
        self.slot = Slot('P1', '/dev/input/by-path/test-event-kbd', self.session)
        self.slot.dev = Mock()
        self.slot.node = '/dev/input/event7'
        self.manager.slots = [self.slot]

    def test_read_routes_to_own_pad(self):
        self.slot.dev.read.return_value = [SimpleNamespace(
            type=e.EV_KEY, code=e.KEY_W, value=1)]
        self.manager.read_input(self.slot, self.slot.dev)
        self.assertIn(('ABS_Y', -32767), self.pad.emit.call_args.args[0])

    def test_read_error_neutralizes(self):
        self.slot.dev.read.side_effect = OSError('unplug')
        self.manager.read_input(self.slot, self.slot.dev)
        self.assertIsNone(self.slot.dev)
        self.pad.neutral.assert_called_once()
        self.pad.close.assert_not_called()

    def test_stale_ready_event_ignored(self):
        stale = Mock()
        self.manager.read_input(self.slot, stale)
        stale.read.assert_not_called()

    def test_drop_and_resync(self):
        self.slot.dev.read.return_value = [
            SimpleNamespace(type=e.EV_SYN, code=e.SYN_DROPPED, value=0),
            SimpleNamespace(type=e.EV_KEY, code=e.KEY_W, value=1),
            SimpleNamespace(type=e.EV_SYN, code=e.SYN_REPORT, value=0)]
        self.slot.dev.active_keys.return_value = [e.KEY_D]
        self.manager.read_input(self.slot, self.slot.dev)
        self.assertFalse(self.session.dropped)
        self.assertEqual(self.session.mapper.held, {'KEY_D'})
        self.assertIn(('ABS_X', 32767), self.pad.emit.call_args.args[0])

    @patch('game_input.multi_manager.current_node', return_value=None)
    def test_remove_preserves_virtual_pad(self, mock_node):
        self.manager.monitor.poll.side_effect = [SimpleNamespace(
            action='remove', device_node=self.slot.node), None]
        self.manager.hotplug()
        self.assertIsNone(self.slot.dev)
        self.pad.neutral.assert_called_once()
        self.pad.close.assert_not_called()

    @patch('game_input.multi_manager.current_node', return_value='/dev/input/event7')
    def test_alias_conflict(self, mock_node):
        other = Slot('P2', '/dev/input/by-id/other-event-kbd',
                    PlayerSession('P2', ControllerMapper().mapping, Mock()))
        self.manager.slots.append(other)
        self.manager.reconcile()
        self.assertIsNone(self.slot.dev)
        self.assertIsNone(other.dev)
        self.assertIn('CONFLICT', other.status)


if __name__ == '__main__':
    unittest.main()
