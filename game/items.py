from dataclasses import dataclass
from math import sin

import pygame


@dataclass
class Item:
    item_id: str
    x: int
    y: int
    layer: int | None

    @property
    def rect(self):
        return pygame.Rect(self.x - 14, self.y - 20, 28, 40)

    @property
    def sprite_name(self):
        return "key" if self.item_id == "key" else "bottle"

    def available(self, layer, progress):
        return (self.layer is None or self.layer == layer) and not progress.collected(self.item_id)

    def draw(self, screen, camera, art, time):
        center = (self.x - camera.x, self.y - camera.y + round(sin(time * 4) * 5))
        art.draw_item(screen, self.sprite_name, center, time)


@dataclass
class Pickup:
    item: Item
    age: float = 0

    def draw(self, screen, camera, art, time):
        position = (self.item.x - camera.x, self.item.y - camera.y - round(self.age * 95))
        art.draw_item(screen, self.item.sprite_name, position, time, 1 - self.age / 0.42)
