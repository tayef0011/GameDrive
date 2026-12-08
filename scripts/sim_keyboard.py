"""Synthetic keyboard for WSL testing (NOT a physical keyboard)."""
import time
from evdev import UInput, ecodes as e

KEYS = [e.KEY_W, e.KEY_A, e.KEY_S, e.KEY_D, e.KEY_SPACE, e.KEY_LEFTSHIFT]
SEQ = [(e.KEY_W, "W"), (e.KEY_SPACE, "SPACE"), (e.KEY_LEFTSHIFT, "SHIFT"),
       (e.KEY_A, "A"), (e.KEY_S, "S"), (e.KEY_D, "D")]

ui = UInput({e.EV_KEY: KEYS}, name="TEST Synthetic Keyboard")
try:
    print("Synthetic keyboard created.")
    input("Set up the other terminals, then press Enter here to start...")
    for key, name in SEQ:
        print("press", name)
        ui.write(e.EV_KEY, key, 1)
        ui.syn()
        time.sleep(1)
        print("release", name)
        ui.write(e.EV_KEY, key, 0)
        ui.syn()
        time.sleep(1)
    print("Done. Press Ctrl+C to remove the keyboard.")
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    ui.close()
    print("Synthetic keyboard removed.")
