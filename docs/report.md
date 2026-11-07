# Linux Game Input Driver Manager and Virtual Controller

## 1. Problem and objective
## 2. OS concepts used (evdev, uinput, kernel vs user space, device files)
## 3. Architecture
Keyboard -> kernel driver -> evdev (/dev/input/eventN) -> worker.py
-> ControllerMapper -> VirtualController (uinput) -> evtest
## 4. Implementation (what each file does)
## 5. Testing and evidence (see docs/test_matrix.md)
## 6. Issues found and fixes
## 7. Limitations
