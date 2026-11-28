from dataclasses import dataclass

from game.settings import NORMAL


@dataclass(frozen=True)
class Checkpoint:
    position: tuple[int, int]
    layer: int
    bottles: frozenset[str]


class Progress:
    def __init__(self):
        self.has_key = False
        self.bottles = set()
        self.checkpoint = None
        self.open_locks = set()

    def enter_room(self, spawn):
        self.set_checkpoint(spawn, NORMAL)

    def set_checkpoint(self, position, layer):
        self.checkpoint = Checkpoint(position, layer, frozenset(self.bottles))

    def restore_checkpoint(self):
        self.bottles = set(self.checkpoint.bottles)
        return self.checkpoint

    def collect(self, item_id):
        if item_id == "key":
            self.has_key = True
            self.open_locks.add("key")
        else:
            self.bottles.add(item_id)

    def collected(self, item_id):
        if item_id == "key":
            return self.has_key
        return item_id in self.bottles
