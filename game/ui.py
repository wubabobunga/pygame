from random import Random

import pygame

from game.settings import NORMAL


ENDINGS = {
    "bus": ("Последний автобус", "За воротами ещё горели фары последнего автобуса. Ты успел"),
    "loop": ("Ещё один круг", "Ты шагнул за ворота. Под ногами снова скрипнул пол знакомого коридора"),
    "secret": ("Служебный выход", "За стеной оказался тихий двор. До ворот идти не пришлось"),
}

INK = "#ecdfc8"
MUTED = "#bfb0a7"
MINT = "#a5d9cb"
PINK = "#df9dbc"
VIOLET = "#9d88c6"
PANEL = "#201d25"

BUTTONS = {
    "MENU": ((86, 397, 255, 44, "Начать игру"), (89, 449, 168, 42, "Выход")),
    "PAUSE": ((70, 253, 306, 45, "Продолжить"), (74, 307, 258, 44, "В главное меню")),
    "ENDING": ((89, 366, 281, 44, "Вернуться в меню"),),
}

LETTERS = {
    "Д": (((7, 47), (13, 30), (16, 7), (35, 3), (37, 44)),
          ((2, 59), (3, 50), (46, 45), (45, 57))),
    "В": (((6, 54), (9, 5), (24, 2), (36, 8), (35, 17), (25, 25), (9, 28)),
          ((13, 26), (30, 24), (39, 31), (41, 41), (35, 49), (21, 53), (7, 53))),
    "А": (((1, 55), (14, 30), (28, 3), (36, 15), (45, 50)),
          ((9, 38), (24, 33), (40, 34))),
    "С": (((43, 9), (35, 3), (21, 5), (9, 15), (5, 31), (9, 45), (20, 53), (37, 49), (45, 40)),),
    "Л": (((1, 53), (13, 42), (22, 16), (29, 5), (33, 6), (45, 52)),),
    "О": (((30, 3), (15, 8), (5, 24), (5, 39), (12, 51), (28, 53), (40, 44),
           (46, 30), (42, 13), (34, 6), (25, 6)),),
    "Я": (((45, 4), (43, 33), (44, 54)),
          ((43, 5), (25, 3), (14, 8), (9, 18), (14, 27), (28, 30), (41, 27)),
          ((34, 29), (21, 39), (7, 54))),
}


class UI:
    def __init__(self):
        family = "dejavusans,arial,liberationsans"
        self.fonts = {size: pygame.font.SysFont(family, size) for size in (15, 18, 21, 26, 46)}
        self.fonts[46].bold = True
        self.title = self.make_title()

    @staticmethod
    def make_title():
        image = pygame.Surface((490, 275), pygame.SRCALPHA)
        paint = pygame.Surface(image.get_size(), pygame.SRCALPHA)
        for word, positions, scale, pigment, shadow in (
            ("ДВА", ((17, 22), (114, 13), (213, 7)), 1.85, INK, "#655365"),
            ("СЛОЯ", ((12, 140), (118, 128), (223, 121), (326, 111)), 2.0, MINT, "#41656b"),
        ):
            for letter, (left, top) in zip(word, positions):
                for stroke in LETTERS[letter]:
                    points = [(round(left + x * scale), round(top + y * scale)) for x, y in stroke]
                    pygame.draw.lines(image, shadow, False, [(x + 5, y + 7) for x, y in points], 15)
                    for index, (start, end) in enumerate(zip(points, points[1:])):
                        width = (11, 16, 13, 14)[index % 4]
                        pygame.draw.line(paint, pigment, start, end, width)
                        pygame.draw.circle(paint, pigment, end, width // 2 - 1)
                    start, end = points[-2:]
                    pygame.draw.line(paint, pigment, (start[0] + 6, start[1] - 5),
                                     (end[0] + 10, end[1] - 5), 2)
        rng = Random(51)
        for _ in range(2300):
            x, y = rng.randrange(paint.get_width() - 4), rng.randrange(paint.get_height())
            if paint.get_at((x, y)).a:
                pygame.draw.line(paint, (0, 0, 0, 0), (x, y), (x + rng.randrange(1, 5), y - 1))
        image.blit(paint, (0, 0))
        pygame.draw.lines(image, PINK, False, ((29, 251), (117, 237), (218, 232), (288, 225)), 4)
        pygame.draw.line(image, VIOLET, (144, 246), (235, 240), 2)
        return image

    def text(self, screen, value, size, color, position, anchor="topleft"):
        image = self.fonts[size].render(value, True, color)
        rect = image.get_rect()
        setattr(rect, anchor, position)
        screen.blit(image, rect)
        return rect

    @staticmethod
    def scrap(screen, rect, color):
        x, y, w, h = rect
        pygame.draw.polygon(screen, color, ((x + 7, y + 1), (x + w - 5, y), (x + w, y + 7),
                                           (x + w - 4, y + h - 5), (x + w - 12, y + h - 2),
                                           (x, y + h), (x + 3, y + 15), (x, y + 9)))

    def sign(self, screen, label, center):
        width, height = self.fonts[15].size(label)
        panel = pygame.Rect(0, 0, width + 22, height + 10)
        panel.center = center
        if screen.get_rect().colliderect(panel):
            self.scrap(screen, panel, PANEL)
            pygame.draw.line(screen, "#806f8d", (panel.left + 5, panel.bottom - 2),
                             (panel.left + 32, panel.bottom - 4), 2)
            self.text(screen, label, 15, INK, center, "center")

    def hud(self, screen, art, room, progress, message):
        name_width = self.fonts[21].size(room.name)[0]
        label = pygame.Rect(18, 16, max(name_width + 35, 152), 55)
        self.scrap(screen, label, PANEL)
        accent = MINT if room.layer == NORMAL else PINK
        pygame.draw.lines(screen, accent, False, ((24, 18), (20, 34), (21, 51)), 3)
        layer = "Обычный слой" if room.layer == NORMAL else "Обратный слой"
        self.text(screen, room.name, 21, INK, (31, 19))
        self.text(screen, layer, 15, accent, (32, 47))

        right = pygame.Rect(screen.get_width() - 141, 15, 121, 42)
        self.scrap(screen, right, PANEL)
        screen.blit(art.items["bottle"], (right.x + 5, right.y + 2))
        self.text(screen, f"{len(progress.bottles)}/5", 21, INK, (right.x + 33, right.centery), "midleft")
        if progress.has_key:
            screen.blit(art.items["key"], (right.right - 39, right.y + 4))
        else:
            key = art.items["key"].copy()
            key.set_alpha(66)
            screen.blit(key, (right.right - 39, right.y + 4))
        if message:
            self.sign(screen, message, (screen.get_width() // 2, screen.get_height() - 44))

    def menu(self, screen, selection):
        self.overlay(screen, 52)
        self.edge(screen, ((561, 0), (542, 73), (525, 76), (508, 167), (536, 220),
                           (502, 327), (516, 402), (479, 524), (493, 600)), 214)
        screen.blit(self.title, (69, 96))
        self.buttons(screen, "MENU", selection)
        self.text(screen, "↑ ↓ и Enter  /  мышь", 15, MUTED, (105, 520))

    def pause(self, screen, selection):
        self.overlay(screen, 104)
        self.edge(screen, ((427, 0), (413, 98), (438, 155), (417, 286),
                           (425, 329), (402, 488), (411, 600)), 232)
        self.text(screen, "Пауза", 46, INK, (76, 152))
        pygame.draw.lines(screen, VIOLET, False, ((81, 214), (171, 211), (220, 202)), 3)
        self.buttons(screen, "PAUSE", selection)
        self.text(screen, "Q  сменить слой   ·   R  к флажку", 15, MUTED, (83, 391))
        self.text(screen, "E  взаимодействовать", 15, MUTED, (83, 417))

    def ending(self, screen, ending):
        self.overlay(screen, 170)
        title, phrase = ENDINGS[ending]
        panel = pygame.Rect(58, 145, 870, 293)
        self.scrap(screen, panel, PANEL)
        self.text(screen, title, 46, INK, (89, 193))
        pygame.draw.lines(screen, PINK, False, ((91, 256), (196, 252), (278, 246)), 3)
        self.text(screen, phrase, 21, INK, (90, 284))
        self.buttons(screen, "ENDING", 0)

    def buttons(self, screen, menu, selection):
        for index, (*geometry, label) in enumerate(BUTTONS[menu]):
            rect = pygame.Rect(geometry)
            x, y = rect.topleft
            active = index == selection
            if active:
                self.scrap(screen, rect.move(3, 4), "#655365")
                self.scrap(screen, rect, "#d2a6b9")
                pygame.draw.lines(screen, PANEL, False,
                                  ((x + 16, y + 22), (x + 34, y + 20), (x + 28, y + 14)), 2)
                pygame.draw.line(screen, PANEL, (x + 34, y + 20), (x + 28, y + 27), 2)
            self.text(screen, label, 26, PANEL if active else INK,
                      (x + (45 if active else 17), rect.centery), "midleft")

    @staticmethod
    def button_at(mode, position):
        for index, (*geometry, _) in enumerate(BUTTONS.get(mode, ())):
            if pygame.Rect(geometry).collidepoint(position):
                return index
        return None

    @staticmethod
    def edge(screen, points, alpha):
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(shade, (29, 23, 33, alpha), [(0, 0), *points, (0, screen.get_height())])
        pygame.draw.lines(shade, (151, 118, 157, 88), False, points, 2)
        screen.blit(shade, (0, 0))

    @staticmethod
    def overlay(screen, alpha):
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((20, 16, 26, alpha))
        screen.blit(shade, (0, 0))
