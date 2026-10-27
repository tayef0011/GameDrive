from evdev import UInput, AbsInfo, ecodes as e


class VirtualController:
    def __init__(self):
        # Joystick axis range:
        # -32767 = one direction
        # 0      = center
        # 32767  = opposite direction
        axis = AbsInfo(
            value=0,
            min=-32767,
            max=32767,
            fuzz=0,
            flat=0,
            resolution=0
        )

        # Define what our virtual controller supports
        capabilities = {
            e.EV_KEY: [
                e.BTN_SOUTH,   # Jump
                e.BTN_TR       # Sprint
            ],

            e.EV_ABS: [
                (e.ABS_X, axis),   # Left / Right
                (e.ABS_Y, axis)    # Up / Down
            ]
        }

        # Create the virtual controller in Linux
        self.ui = UInput(
            capabilities,
            name="RUET Linux Virtual Gamepad"
        )

        # Remember whether the controller has already been closed
        self.closed = False

    def emit(self, transitions):
        # Do nothing if the controller has already been closed
        if self.closed:
            return

        for code, value in transitions:

            if code == "ABS_X":
                self.ui.write(
                    e.EV_ABS,
                    e.ABS_X,
                    value
                )

            elif code == "ABS_Y":
                self.ui.write(
                    e.EV_ABS,
                    e.ABS_Y,
                    value
                )

            elif code == "BTN_SOUTH":
                self.ui.write(
                    e.EV_KEY,
                    e.BTN_SOUTH,
                    value
                )

            elif code == "BTN_TR":
                self.ui.write(
                    e.EV_KEY,
                    e.BTN_TR,
                    value
                )

        # Tell Linux that this group of events is complete
        self.ui.syn()

    def neutral(self):
        # Do nothing if already closed
        if self.closed:
            return

        # Return joystick axes to the center
        self.ui.write(
            e.EV_ABS,
            e.ABS_X,
            0
        )

        self.ui.write(
            e.EV_ABS,
            e.ABS_Y,
            0
        )

        # Release controller buttons
        self.ui.write(
            e.EV_KEY,
            e.BTN_SOUTH,
            0
        )

        self.ui.write(
            e.EV_KEY,
            e.BTN_TR,
            0
        )

        self.ui.syn()

    def close(self):
        # Prevent closing the same controller twice
        if self.closed:
            return

        try:
            # Release everything before destroying the device
            self.neutral()

        finally:
            # Remove the virtual device from Linux
            self.ui.close()
            self.closed = True
