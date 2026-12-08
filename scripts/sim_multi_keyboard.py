"""Two synthetic keyboards for GameDrive testing."""

from evdev import UInput, ecodes as e

KEYS = {
    "w": e.KEY_W,
    "a": e.KEY_A,
    "s": e.KEY_S,
    "d": e.KEY_D,
    "space": e.KEY_SPACE,
    "shift": e.KEY_LEFTSHIFT,
}

devices = {}

try:
    for player in ("1", "2"):
        devices[player] = UInput(
            {e.EV_KEY: list(KEYS.values())},
            name=f"TEST Synthetic Keyboard P{player}"
        )

    print("Two synthetic keyboards created.")
    print("P1: TEST Synthetic Keyboard P1")
    print("P2: TEST Synthetic Keyboard P2")

    print("\nAvailable commands:")
    print("1 w down")
    print("1 w up")
    print("2 w down")
    print("2 w up")
    print("1 space down")
    print("2 shift down")
    print("quit")

    while True:
        command = input("\nCommand: ").strip().lower()

        if command == "quit":
            break

        parts = command.split()

        if len(parts) == 2:
            action, player = parts

            if player not in ("1", "2"):
                print("Invalid player")
                continue

            if action == "drop":
                if player in devices:
                    devices.pop(player).close()
                    print(f"P{player}: Keyboard disconnected")
                else:
                    print("Already disconnected")
                continue

            if action == "add":
                if player not in devices:
                    devices[player] = UInput(
                        {e.EV_KEY: list(KEYS.values())},
                        name=f"TEST Synthetic Keyboard P{player}"
                    )
                    print(f"P{player}: Keyboard recreated")
                else:
                    print("Already connected")
                continue


        if len(parts) != 3:
            print("Format: PLAYER KEY down/up")
            continue

        player, key, action = parts

        if (player not in devices
                or key not in KEYS
                or action not in ("down", "up")):
            print("Invalid command")
            continue

        value = 1 if action == "down" else 0

        devices[player].write(e.EV_KEY, KEYS[key], value)
        devices[player].syn()

        print(f"P{player}: KEY_{key.upper()} {action}")

except (KeyboardInterrupt, EOFError):
    pass

finally:
    for device in devices.values():
        device.close()

    print("Both synthetic keyboards removed.")
