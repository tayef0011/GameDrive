from game_input.controller import VirtualController

controller = VirtualController()

print("Virtual controller created.")

controller.close()
print("First close successful.")

controller.close()
print("Second close successful.")

print("Clean shutdown test passed.")
