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
