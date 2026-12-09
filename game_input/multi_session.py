"""Per-player state; no Linux dependencies besides the injected pad."""
from game_input.mapping import ControllerMapper


class PlayerSession:
    def __init__(self, player, mapping, pad):
        self.player = player
        self.mapping = dict(mapping)
        self.pad = pad
        self.dropped = False
        self.mapper = self.new_mapper()

    def new_mapper(self):
        mapper = ControllerMapper()
        mapper.mapping = dict(self.mapping)
        return mapper

    def reset(self):
        self.mapper = self.new_mapper()
        self.pad.neutral()
        self.dropped = False

    def on_key(self, key, value):
        if self.dropped:
            return
        changes = self.mapper.process(key, value)
        if changes:
            self.pad.emit(changes)

    def mark_dropped(self):
        self.reset()
        self.dropped = True

    def resync(self, active_names):
        self.reset()
        for key in sorted(set(active_names) & set(self.mapping.values())):
            self.on_key(key, 1)
