TRIGGER_MAX = 1023


def correct_trigger(raw, rest, maximum, deadzone=0.02):
    if maximum <= rest or not 0 <= deadzone < 1:
        raise ValueError('Invalid trigger calibration')
    value = max(0.0, min(1.0, (raw - rest) / (maximum - rest)))
    if value <= deadzone:
        return 0
    return round((value - deadzone) / (1 - deadzone) * TRIGGER_MAX)


class ButtonDebouncer:
    def __init__(self, delay_ms=20):
        if delay_ms < 0:
            raise ValueError('Negative debounce delay')
        self.delay_ns = delay_ms * 1_000_000
        self.stable = 0
        self.candidate = 0
        self.since = 0

    def update(self, pressed, now_ns):
        pressed = int(bool(pressed))
        if pressed != self.candidate:
            self.candidate = pressed
            self.since = now_ns
        if (self.candidate != self.stable and
                now_ns - self.since >= self.delay_ns):
            self.stable = self.candidate
            return self.stable
        return None
