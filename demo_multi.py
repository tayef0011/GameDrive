from game_input.controller import VirtualController
from game_input.mapping import ControllerMapper
from game_input.multi_session import PlayerSession

pad1 = VirtualController(name="RUET Linux Virtual Gamepad P1")
pad2 = None

try:
    pad2 = VirtualController(name="RUET Linux Virtual Gamepad P2")

    mapping = ControllerMapper().mapping
    p1 = PlayerSession("P1", mapping, pad1)
    p2 = PlayerSession("P2", mapping, pad2)

    print("Two virtual gamepads created.")
    input("Open both evtest monitors, then press Enter...")

    p1.on_key("KEY_W", 1)
    print("TEST 1: P1 holds W")
    input("Press Enter for next test...")

    p2.on_key("KEY_W", 1)
    print("TEST 2: P2 also holds W")
    input("Press Enter for next test...")

    p1.on_key("KEY_W", 0)
    print("TEST 3: P1 releases W")
    input("Press Enter for next test...")

    p1.on_key("KEY_D", 1)
    print("TEST 4: P1 holds D")
    input("Press Enter for next test...")

    p2.reset()
    print("TEST 5: Simulated P2 disconnect")
    input("Press Enter for next test...")

    p2.resync(["KEY_A"])
    print("TEST 6: Simulated P2 reconnect")
    input("Press Enter for next test...")

    p1.on_key("KEY_SPACE", 1)
    p2.on_key("KEY_LEFTSHIFT", 1)
    print("TEST 7: Independent buttons")
    input("Press Enter for next test...")

    p1.reset()
    p2.reset()
    print("TEST 8: Both controllers neutral")
    input("Press Enter to close...")

finally:
    try:
        pad1.close()
    finally:
        if pad2 is not None:
            pad2.close()

    print("Both controllers closed successfully.")
