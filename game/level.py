import pygame

from game.items import Item
from game.settings import NORMAL, REVERSE
from game.shadow import Shadow


class Level:
    def __init__(self, data, art):
        self.name = data["name"]
        self.theme = data["theme"]
        self.width, self.height = data["size"]
        self.spawn = data["spawn"]
        self.layer = NORMAL

        self.common_platforms = self.make_platforms(data["common"], art)
        self.layer_platforms = (
            self.make_platforms(data.get("normal", ()), art),
            self.make_platforms(data.get("reverse", ()), art),
        )
        self.exit = pygame.Rect(0, 0, 62, 91)
        self.exit.midbottom = data["exit"]
        self.flags = [pygame.Rect(x - 18, floor - 62, 36, 62) for x, floor in data.get("flags", ())]
        self.items = [Item(*item) for item in data.get("items", ())]
        self.shadows = [Shadow(*shadow) for shadow in data.get("shadows", ())]
        self.signs = data.get("signs", ())
        self.glass = pygame.Rect(data["glass"]) if "glass" in data else None
        self.switch = None
        if "switch" in data:
            x, floor = data["switch"]
            self.switch = pygame.Rect(x - 16, floor - 58, 32, 58)
        self.lock_kind = None
        self.lock = None
        if "lock" in data:
            *coordinates, self.lock_kind = data["lock"]
            material = "fence" if self.lock_kind == "gate" else "metal"
            self.lock = self.make_platforms([(*coordinates, material)], art)[0]

        self.secret = None
        if "secret" in data:
            self.secret = self.make_platforms([(*data["secret"], "concrete")], art)[0]
        self.locked = self.lock is not None
        self.secret_open = False
        self.secret_cover = None
        if self.secret:
            wall = self.secret[0]
            self.secret_cover = self.make_platforms([(0, wall.y, wall.right, wall.height, "concrete")], art)[0]

    @staticmethod
    def make_platforms(data, art):
        platforms = []
        for x, y, width, height, material in data:
            rect = pygame.Rect(x, y, width, height)
            images = tuple(art.platform_image(rect.size, material, layer) for layer in (NORMAL, REVERSE))
            platforms.append((rect, images))
        return platforms

    def _solids(self, layer, ignore_secret=False):
        platforms = [rect for rect, _ in self.common_platforms + self.layer_platforms[layer]]
        if self.locked:
            platforms.append(self.lock[0])
        if self.secret and not ignore_secret:
            platforms.append(self.secret[0])
        return platforms

    @property
    def platforms(self):
        return self._solids(self.layer, self.secret_open)

    def restore_checkpoint(self, checkpoint, open_locks):
        self.layer = checkpoint.layer
        self.locked = self.lock is not None and self.lock_kind not in open_locks
        self.secret_open = False

    def try_switch_layer(self, player_rect):
        target = 1 - self.layer
        if player_rect.collidelist(self._solids(target)) != -1:
            return False

        self.layer = target
        self.secret_open = False
        if target == NORMAL:
            for shadow in self.shadows:
                shadow.release()
        return True

    def update_secret(self, player, direction):
        if self.secret is None:
            return
        wall = self.secret[0]
        entering = player.rect.left >= wall.right and direction < 0 and player.airborne_jump
        inside = self.secret_open and player.rect.colliderect(wall)
        self.secret_open = self.layer == REVERSE and (entering or inside)

    def draw(self, screen, camera, art, ui, progress, time, active_flag, opening, shutter_age):
        self.draw_details(screen, camera, art)
        art.draw_door(screen, camera.apply(self.exit), self.layer, time, opening)
        viewport = screen.get_rect()
        solids = self.common_platforms + self.layer_platforms[self.layer]
        if self.locked:
            solids = solids + [self.lock]
        for rect, images in solids:
            position = camera.apply(rect)
            if viewport.colliderect(position):
                screen.blit(images[self.layer], position)
        if shutter_age < 1:
            rect, images = self.lock
            panel = images[self.layer]
            raised = round(rect.height * shutter_age)
            screen.blit(panel, camera.apply(rect), (0, raised, rect.width, rect.height - raised))
        for flag in self.flags:
            x, y = camera.apply(flag).topleft
            pole = "#abded0" if flag is active_flag else "#a29983"
            pygame.draw.line(screen, pole, (x + 16, y + 7), (x + 16, y + 62), 3)
            pygame.draw.polygon(screen, pole, [(x + 17, y + 8), (x + 35, y + 15), (x + 17, y + 24)])
        for item in self.items:
            if item.available(self.layer, progress):
                item.draw(screen, camera, art, time)
        for x, y, label in self.signs:
            ui.sign(screen, label, (x - camera.x, y - camera.y))

    def draw_secret(self, screen, camera):
        if self.secret_cover:
            rect, images = self.secret_cover
            screen.blit(images[self.layer], camera.apply(rect))

    def draw_details(self, screen, camera, art):
        if self.theme == "outside":
            image = art.watchhouses[self.layer]
            rect = image.get_rect(bottomleft=(739 - camera.x, 520 - camera.y))
            screen.blit(image, rect)
        if self.glass:
            frame = camera.apply(self.glass)
            panel = pygame.Surface(frame.size, pygame.SRCALPHA)
            if self.theme == "foyer":
                outside = art.backgrounds["outside", self.layer]
                panel.blit(outside, (0, 0), (230, 309, frame.width, frame.height))
            else:
                panel.fill((87, 132, 131, 48) if self.layer == NORMAL else (59, 98, 88, 50))
            for x in range(0, frame.width, 85):
                pygame.draw.line(panel, (114, 149, 140, 160), (x, 0), (x, frame.height), 3)
                pygame.draw.line(panel, (170, 212, 195, 65), (x + 9, 85), (x + 42, 37), 4)
            pygame.draw.rect(panel, (114, 149, 140, 160), panel.get_rect(), 4)
            screen.blit(panel, frame)

        if self.switch:
            rect = camera.apply(self.switch)
            lock = camera.apply(self.lock[0])
            color = "#bc8761" if self.locked else "#88c6a6"
            pygame.draw.lines(screen, "#282d2e", False,
                              (rect.midright, (lock.centerx, rect.centery), lock.midtop), 6)
            pygame.draw.lines(screen, color, False,
                              (rect.midright, (lock.centerx, rect.centery), lock.midtop), 2)
            pygame.draw.rect(screen, "#323d3e", rect)
            pygame.draw.rect(screen, "#87968a", rect, 2)
            pygame.draw.rect(screen, color, rect.inflate(-12, -31))
