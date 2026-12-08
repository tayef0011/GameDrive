import argparse
import time
from contextlib import closing

from evdev import InputDevice, UInput, AbsInfo
from evdev import ecodes as e

from game_input.fault_engine import correct_stick
from game_input.calibration import calibrate_stick

from game_input.gamepad_reader import (
    is_gamepad,
    read_position,
    read_ranges,
    collect_samples
)


OUTPUT_NAME = "GameDrive Corrected Controller"


class CorrectedController:

    def __init__(self):

        axis = AbsInfo(
            value=0,
            min=-32767,
            max=32767,
            fuzz=0,
            flat=0,
            resolution=0
        )

        capabilities = {
            e.EV_ABS: [
                (e.ABS_X, axis),
                (e.ABS_Y, axis)
            ],
            e.EV_KEY: [
                e.BTN_SOUTH,
                e.BTN_TR
            ]
        }

        self.ui = UInput(
            capabilities,
            name=OUTPUT_NAME
        )

    def emit(self, x, y):

        self.ui.write(e.EV_ABS, e.ABS_X, x)
        self.ui.write(e.EV_ABS, e.ABS_Y, y)
        self.ui.syn()

    def neutral(self):

        self.emit(0, 0)

    def close(self):

        try:
            self.neutral()
        finally:
            self.ui.close()


def run(path, bypass=False):

    with closing(InputDevice(path)) as device:

        if device.name == OUTPUT_NAME:
            raise ValueError(
                "Cannot use corrected controller as input"
            )

        if not is_gamepad(device):
            raise ValueError("Unsupported gamepad")

        print("Source:", device.name)
        print("Keep the joystick untouched.")
        print("Calibrating...")

        x_range, y_range = read_ranges(device)
        samples = collect_samples(device)

        x_cal, y_cal, deadzone = calibrate_stick(
            samples, x_range, y_range
        )

        print("X calibration:", x_cal)
        print("Y calibration:", y_cal)
        print("Deadzone:", deadzone)

        if bypass:
            x_cal = (
                x_range[0],
                sum(x_range) / 2,
                x_range[1]
            )

            y_cal = (
                y_range[0],
                sum(y_range) / 2,
                y_range[1]
            )

            deadzone = 0
            print("Correction: OFF")
        else:
            print("Correction: ON")

        controller = CorrectedController()

        try:
            print("Corrected virtual controller created.")
            print("Ctrl+C to stop.")

            previous = None

            while True:

                raw = read_position(device)

                output = correct_stick(
                    raw[0],
                    raw[1],
                    x_cal,
                    y_cal,
                    deadzone
                )

                current = (raw, output)

                if current != previous:

                    controller.emit(*output)

                    print(
                        f"Raw: {raw} | "
                        f"Output: {output}",
                        flush=True
                    )

                    previous = current

                time.sleep(0.02)

        finally:
            controller.close()
            print("Virtual controller removed.")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--device",
        required=True
    )

    parser.add_argument(
        "--bypass",
        action="store_true"
    )

    args = parser.parse_args()

    try:
        run(args.device, args.bypass)

    except KeyboardInterrupt:
        print("\nController stopped.")

    except (OSError, ValueError) as error:
        print("Error:", error)


if __name__ == "__main__":
    main()
