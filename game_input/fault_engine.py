import math

MAX_AXIS = 32767


def normalize_axis(raw, minimum, center, maximum):
    if not minimum < center < maximum:
        raise ValueError("Invalid axis calibration")

    if raw >= center:
        value = (raw - center) / (maximum - center)
    else:
        value = (raw - center) / (center - minimum)

    return max(-1.0, min(1.0, value))


def correct_stick(raw_x, raw_y, x_cal, y_cal,
                  deadzone=0.10):

    if not 0 <= deadzone < 1:
        raise ValueError("Deadzone must be between 0 and 1")

    x = normalize_axis(raw_x, *x_cal)
    y = normalize_axis(raw_y, *y_cal)

    magnitude = math.hypot(x, y)

    if magnitude <= deadzone:
        return 0, 0

    strength = (
        (min(magnitude, 1.0) - deadzone)
        / (1.0 - deadzone)
    )

    scale = strength / magnitude

    return (
        round(x * scale * MAX_AXIS),
        round(y * scale * MAX_AXIS)
    )
