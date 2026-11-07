import time

from game_input.mapping import ControllerMapper
from game_input.controller import VirtualController


mapper = ControllerMapper()
controller = VirtualController()

print("R pipeline started.")
print("Open evtest and select RUET Linux Virtual Gamepad.")
print("Events start in 60 seconds.")

time.sleep(60)

# W press
print("Testing W press...")
transitions = mapper.process("KEY_W", 1)
controller.emit(transitions)
time.sleep(2)

# W release
print("Testing W release...")
transitions = mapper.process("KEY_W", 0)
controller.emit(transitions)
time.sleep(2)

# Space press
print("Testing Space press...")
transitions = mapper.process("KEY_SPACE", 1)
controller.emit(transitions)
time.sleep(2)

# Space release
print("Testing Space release...")
transitions = mapper.process("KEY_SPACE", 0)
controller.emit(transitions)
time.sleep(2)

controller.close()

print("R pipeline test complete.")
