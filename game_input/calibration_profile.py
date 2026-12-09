"""Versioned, validated local calibration profiles (no event-number binding)."""
import json
import os
import tempfile
from pathlib import Path


def device_signature(device, axis_codes):
    info = device.info
    return {
        'name': device.name,
        'id': [info.bustype, info.vendor, info.product, info.version],
        'uniq': device.uniq or '',
        'ranges': {str(c): [device.absinfo(c).min, device.absinfo(c).max]
                   for c in sorted(axis_codes)},
    }


def validate_profile(data, signature, x_code, y_code, trigger_codes):
    if not isinstance(data, dict) or data.get('version') != 1:
        raise ValueError('Unsupported calibration profile version')
    if data.get('device') != signature:
        raise ValueError('Profile does not match this device or its axis ranges')
    try:
        x, y = data['x_cal'], data['y_cal']
        dz = data['deadzone']
        triggers = data['triggers']
        for code, axis in ((x_code, x), (y_code, y)):
            lo, hi = signature['ranges'][str(code)]
            if (not isinstance(axis, list) or len(axis) != 3
                    or any(type(v) is not int for v in axis)
                    or axis[0] != lo or axis[2] != hi
                    or not lo < axis[1] < hi):
                raise ValueError('Invalid saved stick calibration')
        if type(dz) not in (int, float) or not 0.03 <= dz <= 0.25:
            raise ValueError('Invalid saved deadzone')
        if not isinstance(triggers, dict) or set(triggers) != {str(c) for c in trigger_codes}:
            raise ValueError('Invalid saved trigger set')
        for c in trigger_codes:
            lo, hi = signature['ranges'][str(c)]
            pair = triggers[str(c)]
            if (not isinstance(pair, list) or len(pair) != 2
                    or any(type(v) is not int for v in pair)
                    or not lo <= pair[0] < pair[1] <= hi):
                raise ValueError('Invalid saved trigger calibration')
        return tuple(x), tuple(y), float(dz), {c: tuple(triggers[str(c)]) for c in trigger_codes}
    except (KeyError, TypeError) as exc:
        raise ValueError('Malformed calibration profile') from exc


def make_profile(signature, x_cal, y_cal, deadzone, trigger_cal):
    return {'version': 1, 'device': signature, 'x_cal': list(x_cal),
            'y_cal': list(y_cal), 'deadzone': deadzone,
            'triggers': {str(c): list(pair) for c, pair in trigger_cal.items()}}


def save_profile(path, data):
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                         dir=path.parent, delete=False) as handle:
            temp = Path(handle.name)
            json.dump(data, handle, indent=2, allow_nan=False)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def load_profile(path, signature, x_code, y_code, trigger_codes):
    with Path(path).expanduser().open(encoding='utf-8') as handle:
        data = json.load(handle)
    return validate_profile(data, signature, x_code, y_code, trigger_codes)
