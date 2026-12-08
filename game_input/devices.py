import glob

from evdev import InputDevice, ecodes as e

VIRTUAL_PAD_NAME = "RUET Linux Virtual Gamepad"


def classify(caps):
    """caps is the dict from device.capabilities(). Returns a label."""
    keys = set(caps.get(e.EV_KEY, []))
    if e.KEY_W in keys and e.KEY_A in keys and e.KEY_SPACE in keys:
        return "keyboard-like"
    if e.BTN_LEFT in keys and e.EV_REL in caps:
        return "mouse-like"
    return "other"


def enumerate_devices():
    """Return a list of (path, name, kind) for real input devices."""
    found = []
    for path in sorted(glob.glob("/dev/input/event*")):
        try:
            dev = InputDevice(path)
        except PermissionError:
            found.append((path, "(permission denied)", "unknown"))
            continue
        if dev.name.startswith(VIRTUAL_PAD_NAME):
            dev.close()
            continue  # never use our own virtual pad as a source
        kind = classify(dev.capabilities(absinfo=False))
        found.append((path, dev.name, kind))
        dev.close()
    return found
