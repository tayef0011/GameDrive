import select
from evdev import InputDevice, ecodes as e


def approved_event(ev_type, code, value, allowed_keys):
    """Return (key_name, value) for an approved press/release, else None."""
    if ev_type != e.EV_KEY:
        return None
    if value not in (0, 1):      # 1 = press, 0 = release, 2 = auto-repeat
        return None
    name = e.KEY.get(code)
    if isinstance(name, list):
        name = name[0]
    if name not in allowed_keys:
        return None
    return name, value


def listen(path, allowed_keys, on_event, should_stop=lambda: False):
    """Read one keyboard. Never grabs the device, never stores keystrokes."""
    dev = InputDevice(path)
    try:
        while not should_stop():
            ready, _, _ = select.select([dev], [], [], 0.2)
            if not ready:
                continue
            for event in dev.read():
                result = approved_event(event.type, event.code,
                                        event.value, allowed_keys)
                if result:
                    on_event(*result)
    finally:
        dev.close()
