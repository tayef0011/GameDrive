import json
from evdev import ecodes

REQUIRED_ACTIONS = ["move_up", "move_down", "move_left",
                    "move_right", "jump", "sprint"]


def load_mapping(path="keymap.json"):
    with open(path, encoding="utf-8") as f:
        mapping = json.load(f)

    missing = [a for a in REQUIRED_ACTIONS if a not in mapping]
    if missing:
        raise ValueError(f"Missing actions: {missing}")

    extra = [a for a in mapping if a not in REQUIRED_ACTIONS]
    if extra:
        raise ValueError(f"Unknown actions: {extra}")

    for action, key in mapping.items():
        if not (isinstance(key, str) and key.startswith("KEY_")
                and hasattr(ecodes, key)):
            raise ValueError(f"{action}: '{key}' is not a valid KEY_* name")

    keys = list(mapping.values())
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate key assignment")

    return mapping
