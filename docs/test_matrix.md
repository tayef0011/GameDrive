# Test matrix (member I)

Machine so far: Ubuntu on WSL2 (no /dev/input). Real-keyboard tests
are NOT YET RUN; they need the Ubuntu VM.

| ID | Test | Status | Evidence / note |
|----|------|--------|-----------------|
| T01 | main.py list shows real keyboard | NOT YET RUN | WSL printed "No input devices found" (expected, no /dev/input). Needs VM. |
| T02 | monitor: KEY_W value 1 then 0 | NOT YET RUN | worker filter unit-tested (5 tests pass); real keys need VM. |
| T03 | mouse events | NOT YET RUN | Optional, not implemented in main.py. |
| T04 | keymap edit / duplicate rejected | PASS (unit tests) | tests/test_keymap.py, 5 tests, WSL, commit b646835. |
| T05 | uinput pad visible in evtest | PARTIAL | R's pipeline test created and closed the pad in WSL after setfacl. evtest NOT yet observed. |
| T06 | physical W -> ABS_Y -32767 then 0 | NOT YET RUN | Handler logic unit-tested with a fake controller; real run needs VM. |
| T07 | Space / Shift -> BTN_SOUTH / BTN_TR | NOT YET RUN | Space unit-tested; hardware run needs VM. |
| T08 | W+S, A+D conflicts | PARTIAL | W+S cancel passes in R's unit test; A+D and hardware not tested. |
| T09 | Ctrl+C removes virtual pad | PASS (synthetic) | Ctrl+C on main.py run printed "Virtual gamepad removed." WSL2. |
| T10 | permissions / bad path errors | PARTIAL | Bad path (event99) gives clear error. uinput-denied message fix made; needs VM check. |
| T11 | GUI dashboard | NOT BUILT | Optional (Level C). |
| T12 | regression: unittest | PASS (partial) | 17 own tests + R's 4 mapping tests pass. R's 2 uinput tests need /dev/uinput access. |

## Issues found
1. WSL has no /dev/input, so hardware tests moved to an Ubuntu VM.
2. evdev raises UInputError (not PermissionError), so R's friendly
   message was skipped and a traceback shown. Fixed in main.py.
3. R's mapper emits ABS_X and ABS_Y on every mapped key event, not only
   on change. Harmless, but to discuss with R.
