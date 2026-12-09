# GameDrive 2.0

## Multi-Device Virtualization and Fault Recovery Engine

An Operating Systems Lab project that converts keyboard input
into Linux virtual gamepad events and supports independent
multi-player controller sessions.

## Features

- Keyboard-to-gamepad mapping
- Multiple independent virtual gamepads
- Per-player input state management
- Event-driven input monitoring
- Device disconnection handling
- Controller neutralization
- Device reconnection support
- SYN_DROPPED recovery
- Duplicate device validation
- Clean resource release

## Operating System Concepts

- Linux evdev subsystem
- Linux uinput subsystem
- Device virtualization
- File descriptors
- ioctl system calls
- epoll and event-driven I/O
- udev device monitoring
- Fault isolation and recovery
- Resource management

## Project Structure

    GameDrive/
    |-- game_input/
    |   |-- controller.py
    |   |-- devices.py
    |   |-- mapping.py
    |   |-- worker.py
    |   |-- dashboard.py
    |   |-- keymap_loader.py
    |   |-- multi_session.py
    |   `-- multi_manager.py
    |-- tests/
    |   |-- test_multi_session.py
    |   `-- test_multi_manager.py
    |-- docs/
    |   |-- test_matrix.md
    |   `-- multi-evidence/
    |-- demo_multi.py
    |-- main.py
    |-- requirements.txt
    `-- README.md

## Installation

Requires Linux with Python, evdev, pyudev and uinput support.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

Load the virtual input kernel module:

    sudo modprobe uinput

Ensure the current user has appropriate access to /dev/uinput
and the selected keyboard event devices.

## Usage

List available input devices:

    python main.py list

Create a players.json configuration containing two distinct
persistent keyboard device aliases:

    {
        "P1": "/dev/input/by-id/keyboard1-event-kbd",
        "P2": "/dev/input/by-id/keyboard2-event-kbd"
    }

Replace the example paths with the actual device aliases.

Start multi-device mode:

    python -m game_input.multi_manager --slots players.json

Stop the application with Ctrl+C.

## Run Tests

    python -m unittest discover -s tests -v

## Simulated Demonstration

    python demo_multi.py

Use evtest in separate terminals to monitor both virtual
gamepads. Follow the demonstration prompts.

This demonstration injects session-level key events directly.
It does not represent physical keyboard hot-plug testing.

## Testing Results

| Test category | Result |
|---------------|--------|
| Original regression tests | 21/21 passed |
| PlayerSession tests | 6/6 passed |
| MultiManager tests | 6/6 passed |
| Total automated tests | 33/33 passed |
| Simulated demonstration | 8/8 passed |
| Virtual gamepads | 2/2 verified |
| Duplicate alias rejection | Passed |
| Kernel device creation and removal | Passed |
| Physical recovery trials | Pending |

## Known Limitations

Testing was conducted on Ubuntu under WSL2.

The current environment does not expose physical keyboard
devices to Linux. Therefore, physical keyboard routing,
USB hot-plug recovery, recovery latency measurements and
full GUI regression testing remain pending.

Use a native Linux system or a correctly configured virtual
machine with physical keyboard passthrough for full validation.

## Documentation

See docs/test_matrix.md for detailed test results and
docs/multi-evidence/ for collected Module 02 evidence.

## End-to-End Synthetic Keyboard Validation

Two independent synthetic keyboards were created using
Linux uinput with scripts/sim_multi_keyboard.py.

All nine end-to-end synthetic tests passed:

- Independent keyboard creation and attachment
- Same-key input isolation
- Independent movement and button events
- Device removal detection
- Automatic controller neutralization
- Continued operation of the unaffected player
- Device reattachment without restarting MultiManager
- Complete resource cleanup

Run the synthetic keyboard generator:

    python scripts/sim_multi_keyboard.py

The generator supports individual device removal and
recreation using the commands:

    drop 2
    add 2

Temporary aliases and device permissions were manually
restored during reconnection testing.

Physical USB keyboard recovery and hardware recovery
latency measurements remain pending.
