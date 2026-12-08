"""Linux multi-keyboard supervisor; separate CLI from the original GUI."""
import argparse
import json
import os
import selectors
import stat
import time
from pathlib import Path

import pyudev
from evdev import InputDevice, ecodes as e
from game_input.controller import VirtualController
from game_input.keymap_loader import load_mapping
from game_input.multi_session import PlayerSession

PAD_PREFIX = "RUET Linux Virtual Gamepad"


def read_slots(filename):
    with open(filename, encoding="utf-8") as f:
        config = json.load(f)
    if not isinstance(config, dict) or set(config) != {"P1", "P2"}:
        raise ValueError("Configure exactly P1 and P2")
    paths = list(config.values())
    for path in paths:
        if not isinstance(path, str) or not (
            Path(path).parent in (Path('/dev/input/by-id'),
                                Path('/dev/input/by-path'))
            and Path(path).name.endswith('-event-kbd')
        ):
            raise ValueError("Use an actual persistent *-event-kbd alias")
    if len(set(paths)) != 2:
        raise ValueError("Each player needs a different alias")
    return config


def current_node(alias):
    try:
        node = os.path.realpath(alias)
        info = os.stat(node)
        if (Path(node).parent == Path('/dev/input')
                and Path(node).name.startswith('event')
                and stat.S_ISCHR(info.st_mode)):
            return node
    except OSError:
        pass
    return None


class Slot:
    def __init__(self, player, alias, session):
        self.player = player
        self.alias = alias
        self.session = session
        self.dev = None
        self.node = None
        self.status = None
        self.codes = {getattr(e, name): name
                    for name in session.mapping.values()}
        if len(self.codes) != len(session.mapping):
            raise ValueError("Mapping contains equivalent Linux key codes")

    def active_names(self):
        return [self.codes[code] for code in self.dev.active_keys()
                if code in self.codes]

    def announce(self, status):
        if status != self.status:
            print(f"{self.player}: {status}", flush=True)
            self.status = status


class MultiManager:
    def __init__(self, selector, monitor):
        self.selector = selector
        self.monitor = monitor
        self.slots = []

    def attach(self, slot, node):
        dev = InputDevice(node)
        try:
            keys = set(dev.capabilities(absinfo=False).get(e.EV_KEY, []))
            if dev.name.startswith(PAD_PREFIX) or not set(slot.codes) <= keys:
                raise ValueError("Not a compatible physical keyboard")
            if current_node(slot.alias) != node:
                raise OSError("Device changed during open")
            self.selector.register(dev, selectors.EVENT_READ, slot)
        except BaseException:
            dev.close()
            raise
        slot.dev, slot.node = dev, node
        try:
            slot.session.resync(slot.active_names())
        except BaseException:
            self.detach(slot)
            raise
        slot.announce(f"CONNECTED {node}")

    def detach(self, slot):
        if slot.dev is not None:
            dev = slot.dev
            slot.dev, slot.node = None, None
            try:
                self.selector.unregister(dev)
            finally:
                try:
                    dev.close()
                finally:
                    slot.session.reset()
        slot.announce("WAITING (pad remains registered)")

    def reconcile(self):
        # Reject two aliases pointing to the same physical event node.
        desired = [current_node(s.alias) for s in self.slots]
        for slot, node in zip(self.slots, desired):
            if node is not None and desired.count(node) > 1:
                self.detach(slot)
                slot.announce("CONFLICT: same event node")
                continue
            if slot.dev is not None and slot.node != node:
                self.detach(slot)
            if node is None:
                slot.announce("WAITING (pad remains registered)")
            elif slot.dev is None:
                try:
                    self.attach(slot, node)
                except (OSError, ValueError) as exc:
                    slot.announce(f"Cannot attach {node}: {exc}")

    def hotplug(self):
        # Drain a bounded batch; removal may invalidate a ready fd.
        for _ in range(64):
            device = self.monitor.poll(timeout=0)
            if device is None:
                break
            node = device.device_node
            if device.action == "remove" and node:
                for slot in self.slots:
                    if slot.node == node:
                        self.detach(slot)
        self.reconcile()

    def read_input(self, slot, dev):
        if slot.dev is not dev:
            return # stale ready notification after hot-plug
        try:
            events = list(dev.read())
        except BlockingIOError:
            return
        except OSError:
            self.detach(slot)
            return
        for event in events:
            if event.type == e.EV_SYN and event.code == e.SYN_DROPPED:
                slot.session.mark_dropped()
            elif slot.session.dropped:
                if event.type == e.EV_SYN and event.code == e.SYN_REPORT:
                    try:
                        names = slot.active_names()
                    except OSError:
                        self.detach(slot)
                        return
                    slot.session.resync(names)
            elif event.type == e.EV_KEY and event.value in (0, 1):
                name = slot.codes.get(event.code)
                if name:
                    slot.session.on_key(name, event.value)

    def run(self):
        self.selector.register(self.monitor, selectors.EVENT_READ, None)
        self.reconcile()
        next_scan = time.monotonic() + 1
        while True:
            ready = self.selector.select(timeout=0.25)
            # Process device notifications before input in this batch.
            if any(key.data is None for key, _ in ready):
                self.hotplug()
            for key, _ in ready:
                if key.data is not None:
                    self.read_input(key.data, key.fileobj)
            if time.monotonic() >= next_scan:
                self.reconcile()
                next_scan = time.monotonic() + 1

    def close(self):
        # Best effort for every slot, even if one device errors.
        for slot in self.slots:
            try:
                self.detach(slot)
            except Exception as exc:
                print(f"Detach error {slot.player}: {exc}")
            try:
                slot.session.pad.close()
            except Exception as exc:
                print(f"Close error {slot.player}: {exc}")
        self.selector.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--slots', default='players.json')
    parser.add_argument('--keymap', default='keymap.json')
    args = parser.parse_args()
    config = read_slots(args.slots)
    mapping = load_mapping(args.keymap)
    # Validate aliases and numeric key uniqueness before opening pads.
    if len({getattr(e, k) for k in mapping.values()}) != len(mapping):
        raise ValueError("Equivalent key codes in mapping")
    monitor = pyudev.Monitor.from_netlink(pyudev.Context())
    monitor.filter_by(subsystem='input')
    monitor.start()
    manager = MultiManager(selectors.DefaultSelector(), monitor)
    try:
        for player, alias in sorted(config.items()):
            pad = VirtualController(name=f'{PAD_PREFIX} {player}')
            try:
                session = PlayerSession(player, mapping, pad)
                manager.slots.append(Slot(player, alias, session))
            except BaseException:
                pad.close()
                raise
        manager.run()
    except KeyboardInterrupt:
        print('\nStopping GameDrive multi-device mode')
    finally:
        manager.close()


if __name__ == '__main__':
    main()
