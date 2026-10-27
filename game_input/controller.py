from evdev import UInput, AbsInfo, ecodes as e


class VirtualController:
    def __init__(self):
        axis = AbsInfo(
            value=0,
            min=-32767,
            max=32767,
            fuzz=0,
            flat=0,
            resolution=0
        )

        capabilities = {
            e.EV_KEY: [
                e.BTN_SOUTH,
                e.BTN_TR
            ],

            e.EV_ABS: [
                (e.ABS_X, axis),
                (e.ABS_Y, axis)
            ]
        }

        self.ui = UInput(
            capabilities,
            name="RUET Linux Virtual Gamepad"
        )

    def emit(self, transitions):
        for code, value in transitions:

            if code == "ABS_X":
                self.ui.write(e.EV_ABS, e.ABS_X, value)

            elif code == "ABS_Y":
                self.ui.write(e.EV_ABS, e.ABS_Y, value)

            elif code == "BTN_SOUTH":
                self.ui.write(e.EV_KEY, e.BTN_SOUTH, value)

            elif code == "BTN_TR":
                self.ui.write(e.EV_KEY, e.BTN_TR, value)

        self.ui.syn()

    def neutral(self):
        self.ui.write(e.EV_ABS, e.ABS_X, 0)
        self.ui.write(e.EV_ABS, e.ABS_Y, 0)
        self.ui.write(e.EV_KEY, e.BTN_SOUTH, 0)
        self.ui.write(e.EV_KEY, e.BTN_TR, 0)
        self.ui.syn()

    def close(self):
        self.neutral()
        self.ui.close()
