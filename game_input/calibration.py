import math
from statistics import median
from game_input.fault_engine import normalize_axis


def calibrate_stick(samples, x_range, y_range):
    if len(samples) < 20:
        raise ValueError("At least 20 idle samples required")

    x_center = round(median(x for x, y in samples))
    y_center = round(median(y for x, y in samples))

    x_cal = (x_range[0], x_center, x_range[1])
    y_cal = (y_range[0], y_center, y_range[1])

    noise = []

    for x, y in samples:
        nx = normalize_axis(x, *x_cal)
        ny = normalize_axis(y, *y_cal)
        noise.append(math.hypot(nx, ny))

    noise.sort()

    index = math.ceil(0.95 * len(noise)) - 1

    deadzone = max(0.03, noise[index] + 0.02)

    if deadzone > 0.25:
        raise ValueError("Unstable idle input; recalibrate")

    return x_cal, y_cal, round(deadzone, 4)
