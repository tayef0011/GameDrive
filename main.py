import argparse
import os
import sys

from evdev import InputDevice
from evdev.uinput import UInputError

from game_input.controller import VirtualController
from game_input.devices import VIRTUAL_PAD_NAME, enumerate_devices
from game_input.keymap_loader import load_mapping
from game_input.mapping import ControllerMapper
from game_input import worker

KEYMAP = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "keymap.json")


def make_handler(mapper, controller):
    """Connect worker events to mapper and controller."""
    def on_event(key, value):
        transitions = mapper.process(key, value)
        if transitions:
            controller.emit(transitions)
    return on_event


def check_device(path):
    """Fail with a clear message if the keyboard path is unusable."""
    try:
        dev = InputDevice(path)
    except (FileNotFoundError, NotADirectoryError):
        sys.exit(f"Error: {path} does not exist or is not a valid input device. Run: python main.py list")
    except PermissionError:
        sys.exit(f"Error: permission denied for {path}.")
    name = dev.name
    dev.close()
    if name.startswith(VIRTUAL_PAD_NAME):
        sys.exit("Error: that is our own virtual gamepad, not a keyboard.")
    return name


def cmd_list(args):
    devices = enumerate_devices()
    if not devices:
        print("No input devices found (WSL has none; use real Linux).")
        return
    for path, name, kind in devices:
        print(f"{path:22} {kind:14} {name}")


def cmd_monitor(args):
    check_device(args.keyboard)
    allowed = set(load_mapping(KEYMAP).values())

    def show(key, value):
        print(key, "pressed" if value == 1 else "released")

    print("Monitoring approved keys only. Ctrl+C to stop.")
    try:
        worker.listen(args.keyboard, allowed, show)
    except KeyboardInterrupt:
        print("\nStopped.")


def cmd_run(args):
    check_device(args.keyboard)

    try:
        mapping = load_mapping(KEYMAP)
    except ValueError as err:
        sys.exit(f"Error: invalid key mapping: {err}")

    mapper = ControllerMapper()
    mapper.mapping = mapping

    allowed = set(mapping.values())

    try:
        controller = VirtualController()
    except (RuntimeError, UInputError) as err:
        sys.exit(f"Error: {err}")

    try:
        if args.no_gui:
            print(
                "Virtual gamepad created. "
                "Press keys; Ctrl+C to stop."
            )

            try:
                worker.listen(
                    args.keyboard,
                    allowed,
                    make_handler(mapper, controller)
                )

            except KeyboardInterrupt:
                print("\nStopping.")

        else:
            from game_input.dashboard import run_dashboard

            print(
                "Virtual gamepad created. "
                "Opening dashboard."
            )

            run_dashboard(
                args.keyboard,
                allowed,
                mapper,
                controller
            )

    finally:
        controller.close()
        print("Virtual gamepad removed.")

def main():
    parser = argparse.ArgumentParser(description="Linux game input manager")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list input devices").set_defaults(
        func=cmd_list)

    mon = sub.add_parser("monitor", help="print approved key events")
    mon.add_argument("--keyboard", required=True)
    mon.set_defaults(func=cmd_monitor)

    run = sub.add_parser("run", help="keyboard -> virtual gamepad")
    run.add_argument("--keyboard", required=True)
    run.add_argument("--no-gui", action="store_true")
    run.set_defaults(func=cmd_run)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
