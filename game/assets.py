from math import cos, hypot, sin, tau
from pathlib import Path
from random import Random

import pygame

from game.settings import REVERSE, WINDOW_HEIGHT, WINDOW_WIDTH
from game.shadow import State

ROOT = Path(__file__).resolve().parent.parent / "assets"
THEMES = ("classroom", "corridor", "stairs", "library", "foyer", "outside")
SHIFT_DURATION = 0.62
MATERIALS = ("concrete", "desk", "metal", "shelf", "fence")
EDGES = (
    {"concrete": "#819087", "desk": "#b7986f", "metal": "#8da7a2",
     "shelf": "#bc9c71", "fence": "#7b9290"},
    {"concrete": "#697b60", "desk": "#937356", "metal": "#829b7a",
     "shelf": "#957759", "fence": "#7d8f70"},
)


class Art:
    def __init__(self):
        self.backgrounds = {
            (theme, layer): self.load(f"backgrounds/{theme}_{layer}.png", 3)
            for theme in THEMES for layer in range(2)
        }
        self.watchhouses = [self.load(f"backgrounds/watchhouse_{layer}.png", 3) for layer in range(2)]
        self.tiles = {
            (material, layer): self.load(f"tiles/{material}_{layer}.png", 2)
            for material in MATERIALS for layer in range(2)
        }
        self.students = [self.load(f"sprites/student_{frame}.png", 2) for frame in range(4)]
        self.shadows = [self.load(f"sprites/shadow_{frame}.png", 2) for frame in range(2)]
        self.items = {name: self.load(f"sprites/{name}.png", 2) for name in ("bottle", "key")}
        self.shift_graffiti, self.shift_sparks = self.make_shift_graffiti()
        tag = self.shift_sparks.copy()
        tag.blit(self.shift_graffiti, self.shift_graffiti.get_rect(center=tag.get_rect().center))
        self.menu_tag = pygame.transform.rotozoom(tag, -9, 2.6)
        self.menu_tag.set_alpha(88)
        size = (WINDOW_WIDTH, WINDOW_HEIGHT)
        self.wave_background = pygame.Surface(size, pygame.SRCALPHA)
        self.wave_mask = pygame.Surface(size, pygame.SRCALPHA)
        self.wave_ink = pygame.Surface(size, pygame.SRCALPHA)
        self.wave_shape = [
            (cos(angle), sin(angle) * 0.84, 1 + 0.022 * sin(angle * 7) + 0.012 * cos(angle * 13))
            for angle in (tau * step / 96 for step in range(96))
        ]
        self.shift_blocked = pygame.Surface((176, 112), pygame.SRCALPHA)
        pygame.draw.line(self.shift_blocked, "#dc9d7f", (71, 59), (79, 51), 2)
        pygame.draw.line(self.shift_blocked, "#dc9d7f", (92, 58), (103, 49), 2)
        rng = Random(21)
        self.ash = [(rng.random(), rng.random(), rng.randint(7, 30)) for _ in range(65)]

    @staticmethod
    def load(filename, scale):
        image = pygame.image.load(ROOT / filename).convert_alpha()
        size = image.get_width() * scale, image.get_height() * scale
        return pygame.transform.scale(image, size)

    def draw_background(self, screen, theme, layer, camera, time):
        image = self.backgrounds[theme, layer]
        width, height = screen.get_size()
        x = -int(camera.x * 0.76) % image.get_width() - image.get_width()
        travel = max(0, image.get_height() - height)
        y = -min(travel, round(camera.y * 0.24))
        for left in range(x, width, image.get_width()):
            screen.blit(image, (left, y))

        if layer == REVERSE:
            for px, py, speed in self.ash:
                x = int(px * width - camera.x * 0.25 - time * speed / 3) % width
                y = int(py * height + time * speed) % height
                color = "#918373" if speed > 20 else "#535951"
                pygame.draw.rect(screen, color, (x, y, 2, 2))

    def platform_image(self, size, material, layer):
        image = pygame.Surface(size)
        tile = self.tiles[material, layer]
        for y in range(0, size[1], tile.get_height()):
            for x in range(0, size[0], tile.get_width()):
                image.blit(tile, (x, y))
        edge = EDGES[layer][material]
        pygame.draw.rect(image, edge, (0, 0, size[0], 4))
        pygame.draw.line(image, edge, (0, 0), (0, size[1] - 1), 2)
        pygame.draw.line(image, "#282e30", (0, size[1] - 1), (size[0], size[1] - 1), 3)
        return image

    def draw_player(self, screen, camera, player):
        frame = int(player.walk_time * 12) % 4 if player.on_ground else 1
        sprite = self.students[frame]
        if player.direction < 0:
            sprite = pygame.transform.flip(sprite, True, False)
        screen.blit(sprite, camera.apply(player.rect))

    def draw_shadow(self, screen, camera, shadow, time):
        sprite = self.shadows[int(time * 7) % 2 if shadow.state != State.NOTICE else 1]
        if shadow.direction < 0:
            sprite = pygame.transform.flip(sprite, True, False)
        rect = sprite.get_rect(midbottom=camera.apply(shadow.rect).midbottom)
        screen.blit(sprite, rect)
        if shadow.state == State.NOTICE:
            x, y = rect.midtop
            pygame.draw.line(screen, "#edaa86", (x, y - 17), (x, y - 9), 3)
            pygame.draw.rect(screen, "#edaa86", (x - 1, y - 6, 3, 3))

    def draw_item(self, screen, name, center, time, opacity=1):
        sprite = self.items[name]
        if name == "bottle":
            width = max(8, round(sprite.get_width() * (0.72 + 0.28 * abs(sin(time * 4)))))
            sprite = pygame.transform.scale(sprite, (width, sprite.get_height()))
        sprite = pygame.transform.rotate(sprite, 10 * sin(time * 5))
        sprite.set_alpha(round(255 * max(0, opacity)))
        screen.blit(sprite, sprite.get_rect(center=center))

    def draw_door(self, screen, rect, layer, time, opening):
        if layer == REVERSE:
            pulse = round(3 * sin(time * 5))
            pygame.draw.rect(screen, "#4a393e", rect.inflate(12 + pulse, 10 + pulse), 3)
            pygame.draw.rect(screen, "#171d20", rect)
            for index in range(4):
                inset = 4 + index * 5
                frame = rect.inflate(-inset * 2, -inset * 2)
                pygame.draw.rect(screen, ("#997477", "#675b67", "#75a59a", "#384d4b")[index],
                                 frame.move(pulse, 0), 2)
        else:
            pygame.draw.rect(screen, "#262d30", rect.inflate(12, 6))
            pygame.draw.rect(screen, "#ccb184", rect.inflate(8, 4), 2)
            pygame.draw.rect(screen, "#161e23", rect)
            panel = rect.copy()
            panel.width = max(4, round(rect.width * (1 - opening)))
            pygame.draw.rect(screen, "#685e50", panel)
            if panel.width > 20:
                pygame.draw.rect(screen, "#81786b", (panel.x + 6, panel.y + 8, panel.width - 12, 32))
                pygame.draw.rect(screen, "#e4bc81", (panel.right - 11, panel.centery + 8, 6, 3))

    def draw_layer_wave(self, screen, theme, layer, camera, time, center, age):
        if age >= SHIFT_DURATION:
            return

        x, y = center
        width, height = screen.get_size()
        reach = hypot(max(abs(x), abs(width - x)), max(abs(y), abs(height - y)) / 0.84)
        progress = age / SHIFT_DURATION
        radius = 24 + reach * (1 - (1 - progress) ** 1.35)
        self.draw_background(self.wave_background, theme, 1 - layer, camera, time)

        self.wave_mask.fill("white")
        for offset, alpha in ((32, 225), (25, 177), (18, 121), (11, 68), (4, 24), (-3, 0)):
            points = self.wave_points(center, radius + offset)
            pygame.draw.polygon(self.wave_mask, (255, 255, 255, alpha), points)
        self.wave_background.blit(self.wave_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        screen.blit(self.wave_background, (0, 0))

        self.wave_ink.fill((0, 0, 0, 0))
        points = self.wave_points(center, radius + 12)
        for first, last, color in ((4, 18, (119, 203, 195)), (23, 38, (172, 144, 214)),
                                   (44, 52, (205, 128, 168)), (56, 72, (119, 203, 195)),
                                   (76, 87, (205, 128, 168)), (90, 96, (172, 144, 214))):
            pygame.draw.lines(self.wave_ink, (*color, round(96 * (1 - progress))),
                              False, points[first:last], 2)
        screen.blit(self.wave_ink, (0, 0))

    def wave_points(self, center, radius):
        x, y = center
        return [(round(x + dx * edge * radius), round(y + dy * edge * radius))
                for dx, dy, edge in self.wave_shape]

    @staticmethod
    def make_shift_graffiti():
        face = pygame.Surface((112, 86), pygame.SRCALPHA)
        sparks = pygame.Surface((176, 112), pygame.SRCALPHA)
        cyan, pink, violet = "#9cddd7", "#e598b9", "#b4a5de"
        for width, points in (
            (5, ((44, 27), (40, 35), (39, 39))),
            (4, ((65, 23), (60, 34))),
        ):
            pygame.draw.lines(face, cyan, False, points, width)
        pygame.draw.lines(face, pink, False,
                          ((34, 46), (37, 52), (43, 57), (53, 58), (64, 53), (72, 44)), 3)
        pygame.draw.lines(face, pink, False, ((40, 59), (48, 62), (56, 61), (65, 56)), 1)
        for color, width, points in (
            (pink, 3, ((22, 65), (37, 56), (41, 57))),
            (pink, 1, ((22, 72), (33, 66))),
            (violet, 2, ((44, 40), (35, 31), (37, 28), (26, 20))),
            (violet, 2, ((121, 58), (135, 51), (139, 52), (151, 44))),
            (cyan, 2, ((111, 36), (121, 28), (120, 25), (129, 16))),
            (pink, 2, ((108, 72), (118, 79), (119, 84))),
        ):
            pygame.draw.lines(sparks, color, False, points, width)
        for x, y, color in ((16, 64, pink), (32, 23, violet), (145, 56, violet),
                            (132, 21, cyan), (123, 86, pink), (113, 80, pink)):
            sparks.set_at((x, y), color)
        return face, sparks

    def draw_shift(self, screen, center, age, denied=False):
        duration = 0.18 if denied else 0.47
        if age >= duration:
            return

        progress = age / duration
        opacity = min(1, (age + 0.012) / 0.07) * (1 - progress) ** 1.25
        x, y = center
        if denied:
            self.shift_blocked.set_alpha(round(126 * opacity))
            screen.blit(self.shift_blocked, self.shift_blocked.get_rect(center=(x, y - 44)))
            return

        position = x, y - 62 - round(12 * progress)
        burst = pygame.transform.scale_by(self.shift_sparks, 0.68 + progress * 0.62)
        burst.set_alpha(round(150 * opacity))
        screen.blit(burst, burst.get_rect(center=position))
        self.shift_graffiti.set_alpha(round(192 * opacity))
        screen.blit(self.shift_graffiti, self.shift_graffiti.get_rect(center=position))
