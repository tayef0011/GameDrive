import argparse
import time
from contextlib import closing
from statistics import median

from evdev import InputDevice, UInput, AbsInfo, ecodes as e
from game_input.fault_engine import correct_stick
from game_input.calibration import calibrate_stick
from game_input.gamepad_reader import is_gamepad, read_position, read_ranges
from game_input.button_trigger import correct_trigger, ButtonDebouncer, TRIGGER_MAX

from game_input.calibration_profile import (
    device_signature, make_profile, save_profile, load_profile
)

OUTPUT_NAME = 'GameDrive Corrected Controller'
POLL_SECONDS = 0.005


class CorrectedController:
    def __init__(self, trigger_codes=(), buttons=(e.BTN_SOUTH, e.BTN_TR)):
        self.trigger_codes = tuple(trigger_codes)
        self.buttons = tuple(buttons)
        stick = AbsInfo(0, -32767, 32767, 0, 0, 0)
        trigger = AbsInfo(0, 0, TRIGGER_MAX, 0, 0, 0)
        caps = {e.EV_ABS: [(e.ABS_X, stick), (e.ABS_Y, stick)] +
                [(code, trigger) for code in self.trigger_codes],
                e.EV_KEY: list(self.buttons)}
        self.ui = UInput(caps, name=OUTPUT_NAME)

    def emit(self, x, y, triggers=None, transitions=()):
        self.ui.write(e.EV_ABS, e.ABS_X, x)
        self.ui.write(e.EV_ABS, e.ABS_Y, y)
        for code, value in (triggers or {}).items():
            self.ui.write(e.EV_ABS, code, value)
        for code, value in transitions:
            self.ui.write(e.EV_KEY, code, value)
        self.ui.syn()

    def neutral(self):
        self.emit(0, 0, {c: 0 for c in self.trigger_codes},
                  [(c, 0) for c in self.buttons])

    def close(self):
        try:
            self.neutral()
        finally:
            self.ui.close()


def drain_events(device):
    # This prototype uses current-state ioctls, not queued transitions.
    # Drain one batch to avoid an indefinitely growing event backlog.
    try:
        for _ in device.read():
            pass
    except BlockingIOError:
        pass


def run(path, bypass=False, left_max=None, right_max=None, debounce_ms=20, profile_path=None, recalibrate=False):
    with closing(InputDevice(path)) as device:
        if device.name == OUTPUT_NAME:
            raise ValueError('Cannot use corrected controller as input')
        if not is_gamepad(device):
            raise ValueError('Unsupported gamepad')
        caps = device.capabilities(absinfo=False)
        # This prototype assumes ABS_Z and ABS_RZ are positive-going triggers.
        trigger_codes = [c for c in (e.ABS_Z, e.ABS_RZ)
                         if c in caps.get(e.EV_ABS, [])]
        buttons = sorted(c for c in caps.get(e.EV_KEY, [])
                         if (e.BTN_JOYSTICK <= c < e.BTN_GAMEPAD + 16)
                         or (e.BTN_DPAD_UP <= c <= e.BTN_DPAD_RIGHT))
        trigger_info = {c: device.absinfo(c) for c in trigger_codes}
        limits = {e.ABS_Z: left_max, e.ABS_RZ: right_max}
        for code, limit in limits.items():
            if limit is not None and code not in trigger_codes:
                raise ValueError('Requested trigger axis is not supported')
        print('Source:', device.name)
        x_range, y_range = read_ranges(device)
        signature = device_signature(device, [e.ABS_X, e.ABS_Y] + trigger_codes)
        if bypass:
            # Bypass must not read or overwrite a correction profile.
            x_cal = (x_range[0], sum(x_range) / 2, x_range[1])
            y_cal = (y_range[0], sum(y_range) / 2, y_range[1])
            deadzone = 0
            trigger_cal = {c: (trigger_info[c].min, trigger_info[c].max)
                           for c in trigger_codes}
        elif profile_path and not recalibrate:
            x_cal, y_cal, deadzone, trigger_cal = load_profile(
                profile_path, signature, e.ABS_X, e.ABS_Y, trigger_codes)
            print('Calibration profile loaded:', profile_path)
        else:
            print('Keep both sticks and triggers released during calibration.')
            print('Calibrating...', flush=True)
            samples = []
            trigger_samples = {c: [] for c in trigger_codes}
            for _ in range(100):
                drain_events(device)
                samples.append(read_position(device))
                for c in trigger_codes:
                    trigger_samples[c].append(device.absinfo(c).value)
                time.sleep(0.02)
            x_cal, y_cal, deadzone = calibrate_stick(samples, x_range, y_range)
            trigger_cal = {}
            for c in trigger_codes:
                info = trigger_info[c]
                rest = round(median(trigger_samples[c]))
                maximum = info.max if limits[c] is None else limits[c]
                if not info.min <= rest < maximum <= info.max:
                    raise ValueError('Invalid trigger calibration; release triggers and check maximum')
                trigger_cal[c] = (rest, maximum)
            if profile_path:
                save_profile(profile_path, make_profile(signature, x_cal, y_cal,
                                                        deadzone, trigger_cal))
                print('Calibration profile saved:', profile_path)
        print('X calibration:', x_cal)
        print('Y calibration:', y_cal)
        print('Deadzone:', deadzone)
        for c in trigger_codes:
            print(f'Trigger {e.ABS[c]}: rest={trigger_cal[c][0]}, max={trigger_cal[c][1]}')
        print('Correction: OFF' if bypass else 'Correction: ON')
        filters = {c: ButtonDebouncer(0 if bypass else debounce_ms) for c in buttons}
        controller = CorrectedController(trigger_codes, buttons)
        try:
            print('Corrected virtual controller created.')
            print('Ctrl+C to stop.', flush=True)
            previous = None
            while True:
                drain_events(device)
                raw = read_position(device)
                output = correct_stick(*raw, x_cal, y_cal, deadzone)
                raw_triggers = {c: device.absinfo(c).value for c in trigger_codes}
                triggers = {c: correct_trigger(v, *trigger_cal[c],
                                              deadzone=0 if bypass else 0.02)
                            for c, v in raw_triggers.items()}
                pressed = set(device.active_keys())
                now = time.monotonic_ns()
                transitions = []
                for c, filt in filters.items():
                    result = filt.update(c in pressed, now)
                    if result is not None:
                        transitions.append((c, result))
                        print(f'Button {c}: {result}', flush=True)
                current = (raw, output, raw_triggers, triggers)
                if current != previous or transitions:
                    controller.emit(*output, triggers, transitions)
                    if current != previous:
                        print(f'Raw: {raw} | Output: {output}', flush=True)
                        for c in trigger_codes:
                            print(f'{e.ABS[c]} raw={raw_triggers[c]} | output={triggers[c]}', flush=True)
                    previous = current
                time.sleep(POLL_SECONDS)
        finally:
            controller.close()
            print('Virtual controller removed.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--device', required=True)
    parser.add_argument('--bypass', action='store_true')
    parser.add_argument('--left-max', type=int)
    parser.add_argument('--right-max', type=int)
    parser.add_argument('--debounce-ms', type=int, default=20)
    parser.add_argument('--profile', help='Path to calibration JSON')
    parser.add_argument('--recalibrate', action='store_true', help='Measure and save a new profile')
    args = parser.parse_args()
    try:
        if not 0 <= args.debounce_ms <= 100:
            raise ValueError('Debounce must be between 0 and 100 ms')
        if args.recalibrate and not args.profile:
            raise ValueError('--recalibrate requires --profile')
        if args.bypass and (args.profile or args.left_max is not None or args.right_max is not None):
            raise ValueError('Bypass cannot be combined with a profile or trigger limits')
        if args.profile and not args.recalibrate and (args.left_max is not None or args.right_max is not None):
            raise ValueError('Use --recalibrate to change saved trigger limits')
        run(args.device, args.bypass, args.left_max, args.right_max,
            args.debounce_ms, args.profile, args.recalibrate)
    except KeyboardInterrupt:
        print('\nController stopped.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'Error: {error}\n')


if __name__ == '__main__':
    main()
