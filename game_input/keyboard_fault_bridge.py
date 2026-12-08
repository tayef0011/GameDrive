import argparse
import time
from contextlib import closing

from evdev import InputDevice, ecodes as e


def emit(device, state):
    x, y, left, right, fire = state

    device.write(e.EV_ABS, e.ABS_X, x)
    device.write(e.EV_ABS, e.ABS_Y, y)
    device.write(e.EV_ABS, e.ABS_Z, left)
    device.write(e.EV_ABS, e.ABS_RZ, right)
    device.write(e.EV_KEY, e.BTN_SOUTH, fire)
    device.syn()


def run(keyboard_path, source_path):

    with closing(InputDevice(keyboard_path)) as keyboard:
        with closing(InputDevice(source_path)) as source:

            if source.name != "GameDrive Fault Simulator":
                raise ValueError("Incorrect source device")

            print("Keyboard:", keyboard.name)
            print("Source:", source.name)
            print("Real-time controls active.")
            print("WASD = Drive | F = Fire")
            print("Ctrl+C to stop.")

            previous = None

            try:
                while True:
                    keys = set(keyboard.active_keys())

                    a = e.KEY_A in keys
                    d = e.KEY_D in keys

                    if a and not d:
                        x = -32767
                    elif d and not a:
                        x = 32767
                    else:
                        x = 4500

                    y = -2000

                    left = 900 if e.KEY_S in keys else 80
                    right = 850 if e.KEY_W in keys else 60
                    fire = int(e.KEY_F in keys)

                    current = (x, y, left, right, fire)

                    if current != previous:
                        emit(source, current)
                        previous = current

                    time.sleep(0.01)

            finally:
                emit(source, (4500, -2000, 80, 60, 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--keyboard", required=True)
    parser.add_argument("--source", required=True)
    args = parser.parse_args()

    try:
        run(args.keyboard, args.source)
    except KeyboardInterrupt:
        print("\nKeyboard bridge stopped.")
