# Test matrix (member I)

Machine: Ubuntu on WSL2. WSL has no physical keyboard, so tests were run
with a synthetic keyboard created via uinput (scripts/sim_keyboard.py).
This is NOT a physical keyboard. Physical-keyboard tests still need the
Ubuntu VM.

| ID | Test | Status | Evidence / note |
|----|------|--------|-----------------|
| T01 | main.py list shows keyboard | PASS (synthetic) | After glob fix, list shows /dev/input/event0 "TEST Synthetic Keyboard". Physical keyboard NOT YET RUN (needs VM). |
| T02 | monitor: KEY_W value 1 then 0 | NOT YET RUN | worker filter unit-tested (5 tests pass); real keys need VM. |
| T03 | mouse events | NOT YET RUN | Optional, not implemented in main.py. |
| T04 | keymap edit / duplicate rejected | PASS (unit tests) | tests/test_keymap.py, 5 tests, WSL, commit b646835. |
| T05 | uinput pad visible in evtest | PASS | evtest showed "RUET Linux Virtual Gamepad" with BTN_SOUTH, BTN_TR, ABS_X, ABS_Y (-32767..32767). WSL2. |
| T06 | W -> ABS_Y -32767 then 0 | PASS (synthetic) | evtest: ABS_Y -32767, then 0. Synthetic keyboard via uinput, WSL2. Physical keyboard NOT YET RUN. Screenshot: docs/evidence/T06_synthetic_pipeline.png |
| T07 | Space / Shift -> BTN_SOUTH / BTN_TR | PASS (synthetic) | evtest: BTN_SOUTH 1 then 0; BTN_TR 1 then 0. Physical keyboard NOT YET RUN. |
| T08 | W+S, A+D conflicts | PARTIAL | W+S cancel passes in R's unit test. A, S, D single keys pass (synthetic). Simultaneous A+D and hardware not tested. |
| T09 | Ctrl+C removes virtual pad | PASS (synthetic) | Ctrl+C on main.py run printed "Virtual gamepad removed." WSL2. |
| T10 | permissions / bad path errors | PARTIAL | Bad path (event99) gives clear error. uinput-denied message fix made; needs VM check. |
| T11 | GUI dashboard | NOT BUILT | Optional (Level C). |
| T12 | regression: unittest | PASS (partial) | 17 own tests + R's 4 mapping tests pass. R's 2 uinput tests need /dev/uinput access. |

## Issues found
1. Hardware tests need a keyboard device. WSL has none by default, so
   a synthetic uinput keyboard was used for now; physical tests moved
   to an Ubuntu VM.
2. evdev raises UInputError (not PermissionError), so R's friendly
   message was skipped and a traceback shown. Fixed in main.py.
3. evdev's list_devices() returned [] even though /dev/input/event0 was
   readable and InputDevice() could open it. Fixed in devices.py by
   using glob("/dev/input/event*"). Commit: 74fad68.
4. Earlier suspicion: mapper emits both ABS_X and ABS_Y on every key.
   NOT reproduced in evtest, where each key gave only one axis event
   (single-key presses only; held-key combinations not tested).

---

# Module 02: Multi-Device Virtualization and Fault Recovery

## Test environment

- Platform: Ubuntu on WSL2
- Kernel: 6.18.58.1-microsoft-standard-WSL2
- Python: 3.14
- pyudev: 0.24.5
- Git branch: indro-work
- Virtual gamepads: 2
- Physical keyboards available to Linux: 0

## Module 02 acceptance test matrix

| ID | Test | Status | Evidence / note |
|----|------|--------|-----------------|
| M01 | Two independent virtual gamepads | PASS | Both P1 and P2 registered and visible in evtest. |
| M02 | Same-key input isolation | PASS (simulated) | Both sessions independently produced ABS_Y=-32767. Physical input pending. |
| M03 | Independent movement and buttons | PASS (simulated) | P1 and P2 produced independent axis and button events. |
| M04 | Disconnect neutralizes affected player | PASS (simulated) | P2 reset to neutral while P1 retained ABS_X=32767. |
| M05 | Reconnection without restarting | PARTIAL | Session resync passed. Physical reconnection pending. |
| M06 | Missing keyboard automatically attaches | PARTIAL | WAITING state verified. Automatic attachment pending. |
| M07 | Duplicate aliases and devices rejected | PASS (CLI and mocked) | Duplicate alias produced expected ValueError. |
| M08 | Permission error and retry | NOT RUN | Requires accessible input device. |
| M09 | SYN_DROPPED recovery | PASS (mocked) | MultiManager unit test passed. |
| M10 | Ctrl+C removes both gamepads | PASS | Device removal and UI_DEV_DESTROY verified. |
| M11 | Baseline regression and original GUI | PARTIAL | 33 unit tests passed. Original list command works. GUI pending. |
| M12 | Three physical recovery trials | NOT RUN | Physical hardware unavailable in current WSL2 setup. |

## Automated tests

- Original regression tests: 21/21 passed.
- PlayerSession tests: 6/6 passed.
- MultiManager tests: 6/6 passed.
- Total: 33/33 passed.

## Simulated demonstration results

| Test | Player 1 | Player 2 | Result |
|------|----------|----------|--------|
| 1 | ABS_Y=-32767 | Neutral | PASS |
| 2 | ABS_Y=-32767 | ABS_Y=-32767 | PASS |
| 3 | Neutral | ABS_Y=-32767 | PASS |
| 4 | ABS_X=32767 | ABS_Y=-32767 | PASS |
| 5 | ABS_X=32767 | Neutral | PASS |
| 6 | ABS_X=32767 | ABS_X=-32767 | PASS |
| 7 | BTN_SOUTH=1 | BTN_TR=1 | PASS |
| 8 | All neutral | All neutral | PASS |

Total: 8/8 simulated demonstration tests passed.

The demonstration uses direct PlayerSession method calls
and real Linux virtual gamepads. It does not verify physical
keyboard routing or actual USB hot-plug recovery.

## Kernel system-call evidence

- openat("/dev/uinput"): successful for two devices.
- UI_DEV_CREATE: successful for both virtual gamepads.
- epoll_ctl: successful descriptor registration.
- UI_DEV_DESTROY: successful for both virtual gamepads.

Evidence directory: docs/multi-evidence/

## Known limitations

1. Physical keyboards are not exposed in the current WSL2 setup.
2. Physical unplug/replug tests remain pending.
3. Physical recovery latency has not been measured.
4. Input-device permission recovery requires further testing.
5. Original GUI regression testing remains pending.

## Conclusion

The Module 02 software implementation, automated unit tests,
virtual gamepad output, simulated session isolation and
state recovery tests passed.

Full hardware acceptance requires further testing on Linux
with two accessible physical keyboards.

## Additional end-to-end synthetic keyboard testing

Two synthetic keyboards were created using Linux uinput.
MultiManager processed actual evdev input events and routed
them to two independent virtual gamepads.

| ID | Test | Result |
|----|------|--------|
| E01 | Two synthetic keyboards created | PASS |
| E02 | Temporary keyboard aliases configured | PASS |
| E03 | MultiManager attaches both keyboards | PASS |
| E04 | Same-key input isolation | PASS |
| E05 | Independent movement | PASS |
| E06 | Independent button events | PASS |
| E07 | Device removal and automatic neutralization | PASS |
| E08 | Device reattachment without manager restart | PASS |
| E09 | Clean shutdown | PASS |

### Observed recovery results

- P2 entered WAITING state after device removal.
- P2 ABS_Y changed from -32767 to 0.
- P2 BTN_TR changed from 1 to 0.
- P1 continued accepting movement events.
- P2 reconnected without restarting MultiManager.
- P2 ABS_X=-32767 and BTN_TR=1 verified after reconnect.
- Both virtual gamepads remained registered during recovery.

### Limitations

Synthetic keyboard aliases and permissions were restored
manually after device recreation. MultiManager then
reattached the device without restarting.

This verifies kernel-level synthetic device recovery,
not physical USB hot-plug recovery.

Recovery latency was not measured because manual operations
were involved. Physical hardware acceptance remains pending.
