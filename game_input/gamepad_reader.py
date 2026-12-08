import argparse
import time
from contextlib import closing

from evdev import InputDevice, list_devices
from evdev import ecodes as e

from game_input.calibration import calibrate_stick
from game_input.fault_engine import correct_stick


def is_gamepad(device):
    caps = device.capabilities(absinfo=False)

    axes = caps.get(e.EV_ABS, [])
    buttons = caps.get(e.EV_KEY, [])

    return (
        e.ABS_X in axes
        and e.ABS_Y in axes
        and (
            e.BTN_SOUTH in buttons
            or e.BTN_TRIGGER in buttons
        )
    )


def detect_gamepads():
    found = []

    for path in list_devices():
        try:
            with closing(InputDevice(path)) as device:
                if is_gamepad(device):
                    found.append((path, device.name))

        except OSError:
            continue

    return found


def read_position(device):
    x = device.absinfo(e.ABS_X).value
    y = device.absinfo(e.ABS_Y).value

    return x, y


def read_ranges(device):
    x = device.absinfo(e.ABS_X)
    y = device.absinfo(e.ABS_Y)

    return (x.min, x.max), (y.min, y.max)


def collect_samples(device, count=100):
    samples = []

    for _ in range(count):
        samples.append(read_position(device))
        time.sleep(0.02)

    return samples


def monitor(path):
    with closing(InputDevice(path)) as device:
        if not is_gamepad(device):
            raise ValueError("Unsupported gamepad")

        print("Connected:", device.name)
        print("Keep the joystick untouched.")
        print("Calibrating...")

        x_range, y_range = read_ranges(device)
        samples = collect_samples(device)

        x_cal, y_cal, deadzone = calibrate_stick(
            samples, x_range, y_range
        )

        print("X calibration:", x_cal)
        print("Y calibration:", y_cal)
        print("Adaptive deadzone:", deadzone)
        print("Calibration completed.")
        print("Ctrl+C to stop monitoring.\n")

        previous = None

        while True:
            raw = read_position(device)

            corrected = correct_stick(
                raw[0],
                raw[1],
                x_cal,
                y_cal,
                deadzone
            )

            current = (raw, corrected)

            if current != previous:
                print(
                    f"Raw: {raw} | "
                    f"Corrected: {corrected}",
                    flush=True
                )

                previous = current

            time.sleep(0.02)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--list", action="store_true")
    parser.add_argument("--device")

    args = parser.parse_args()

    try:
        if args.list:
            devices = detect_gamepads()

            if not devices:
                print("No accessible gamepads found.")

            for path, name in devices:
                print(path, name)

        elif args.device:
            monitor(args.device)

        else:
            parser.print_help()

    except KeyboardInterrupt:
        print("\nMonitoring stopped.")

    except (OSError, ValueError) as error:
        print("Error:", error)


if __name__ == "__main__":
    main()
