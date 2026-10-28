import time
from game_input.controller import VirtualController

controller = VirtualController()

print("Virtual gamepad created.")
print("Open evtest and select the virtual gamepad.")
print("Events will start in 15 seconds...")

time.sleep(15)

print("Sending BTN_SOUTH press...")
controller.emit([("BTN_SOUTH", 1)])
time.sleep(2)

print("Sending BTN_SOUTH release...")
controller.emit([("BTN_SOUTH", 0)])
time.sleep(2)

print("Sending ABS_Y forward...")
controller.emit([("ABS_Y", -32767)])
time.sleep(2)

print("Returning ABS_Y to center...")
controller.emit([("ABS_Y", 0)])

time.sleep(10)

controller.close()
print("Virtual gamepad closed.")
