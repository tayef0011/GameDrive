class ControllerMapper:
    def __init__(self):
        self.held = set()

        self.mapping = {
            "move_up": "KEY_W",
            "move_down": "KEY_S",
            "move_left": "KEY_A",
            "move_right": "KEY_D",
            "jump": "KEY_SPACE",
            "sprint": "KEY_LEFTSHIFT",
        }

    def process(self, key, state):
        if state not in (0, 1):
            return []

        if key not in self.mapping.values():
            return []
        if state == 1:
            self.held.add(key)
        else:
            self.held.discard(key)

        output = []

	#W/S
        up = self.mapping["move_up"]
        down = self.mapping["move_down"]

        new_y = 32767 * (
            int(down in self.held)
            - int(up in self.held)
        )

        output.append(("ABS_Y", new_y))
	#A/D
        left = self.mapping["move_left"]
        right = self.mapping["move_right"]

        new_x = 32767 * (
            int(right in self.held)
            - int(left in self.held)
        )

        output.append(("ABS_X", new_x))

        # Jump
        if key == self.mapping["jump"]:
            output.append(("BTN_SOUTH", state))

        # Sprint
        if key == self.mapping["sprint"]:
            output.append(("BTN_TR", state))

        return output
