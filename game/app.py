from enum import Enum, auto

import pygame

from game import settings
from game.assets import Art
from game.camera import Camera
from game.items import Pickup
from game.level import Level
from game.maps import ROOMS
from game.player import Player
from game.progress import Progress
from game.ui import UI


class Mode(Enum):
    MENU = auto()
    PLAY = auto()
    PAUSE = auto()
    ENDING = auto()


LEFT_KEYS = {pygame.K_a, pygame.K_LEFT}
RIGHT_KEYS = {pygame.K_d, pygame.K_RIGHT}
PHYSICAL_KEYS = {
    pygame.KSCAN_A: pygame.K_a,
    pygame.KSCAN_D: pygame.K_d,
    pygame.KSCAN_Q: pygame.K_q,
    pygame.KSCAN_R: pygame.K_r,
    pygame.KSCAN_E: pygame.K_e,
}


class Game:
    def __init__(self, fullscreen=True):
        pygame.display.init()
        pygame.font.init()
        self.size = (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        self.screen = pygame.Surface(self.size)
        self.fullscreen = fullscreen
        self.open_window()

        self.clock = pygame.time.Clock()
        self.art = Art()
        self.ui = UI()
        self.camera = Camera(*self.size)
        self.menu_camera = Camera(*self.size)
        self.mode = Mode.MENU
        self.selection = 0
        self.running = False
        self.time = 0
        self.held = set()

    def open_window(self):
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.window = pygame.display.set_mode((0, 0) if self.fullscreen else self.size, flags)
        pygame.display.set_caption(settings.WINDOW_TITLE)
        self.screen_area = self.screen.get_rect().fit(self.window.get_rect())
        self.window.fill("#10161b")

    def start_game(self):
        self.progress = Progress()
        self.ending = None
        self.mode = Mode.PLAY
        self.load_room(0)

    def load_room(self, index):
        self.room_index = index
        self.level = Level(ROOMS[index], self.art)
        self.progress.enter_room(self.level.spawn)
        self.player = Player(*self.level.spawn)
        self.active_flag = self.touching_flag = None
        self.respawn_player()

    def respawn_player(self):
        checkpoint = self.progress.restore_checkpoint()
        self.level.restore_checkpoint(checkpoint, self.progress.open_locks)
        self.player.reset(*checkpoint.position)
        self.player.check_ground(self.level.platforms)
        for shadow in self.level.shadows:
            shadow.reset()
        self.touching_flag = self.active_flag
        self.pickups = []
        self.shift_age = self.blocked_shift_age = 1
        self.shift_origin = self.player.rect.center
        self.transition = self.secret_delay = None
        self.message = ""
        self.message_time = 0
        self.shutter_age = 1
        self.update_camera()

    def run(self):
        self.running = True
        try:
            while self.running:
                dt = min(self.clock.tick(settings.FPS) / 1000, 0.05)
                self.handle_events()
                if not self.running:
                    break
                self.update(dt)
                self.draw()
        finally:
            pygame.quit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.WINDOWFOCUSLOST:
                self.held.clear()
                if self.mode == Mode.PLAY:
                    self.pause()
            elif event.type == pygame.KEYUP:
                self.held.discard(self.event_key(event))
            elif event.type == pygame.KEYDOWN:
                key = self.event_key(event)
                if key in LEFT_KEYS or key in RIGHT_KEYS:
                    self.held.add(key)
                self.handle_key(key)
            elif event.type == pygame.MOUSEMOTION:
                self.handle_pointer(event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_pointer(event.pos, confirm=True)

    def handle_pointer(self, position, confirm=False):
        if self.mode == Mode.PLAY or not self.screen_area.collidepoint(position):
            return
        x, y = position
        point = ((x - self.screen_area.left) * self.size[0] // self.screen_area.width,
                 (y - self.screen_area.top) * self.size[1] // self.screen_area.height)
        button = self.ui.button_at(self.mode.name, point)
        if button is not None:
            self.selection = button
            if confirm:
                self.handle_key(pygame.K_RETURN)

    @staticmethod
    def event_key(event):
        return PHYSICAL_KEYS.get(getattr(event, "scancode", None), event.key)

    def handle_key(self, key):
        if key == pygame.K_F11:
            self.fullscreen = not self.fullscreen
            self.open_window()
            return

        confirm = key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
        if self.mode in (Mode.MENU, Mode.PAUSE):
            if key in (pygame.K_UP, pygame.K_DOWN):
                self.selection = 1 - self.selection
            elif confirm:
                if self.mode == Mode.MENU:
                    if self.selection == 0:
                        self.start_game()
                    else:
                        self.running = False
                elif self.selection == 0:
                    self.mode = Mode.PLAY
                else:
                    self.show_menu()
            elif key == pygame.K_ESCAPE and self.mode == Mode.PAUSE:
                self.mode = Mode.PLAY
        elif self.mode == Mode.ENDING:
            if confirm or key == pygame.K_ESCAPE:
                self.show_menu()
        elif key == pygame.K_ESCAPE:
            self.pause()
        elif self.transition is None and self.secret_delay is None:
            if key == pygame.K_SPACE:
                self.player.jump()
            elif key == pygame.K_q:
                self.switch_layer()
            elif key == pygame.K_r:
                self.respawn_player()
            elif key == pygame.K_e:
                self.interact()

    def show_menu(self):
        self.mode = Mode.MENU
        self.selection = 0

    def pause(self):
        self.mode = Mode.PAUSE
        self.selection = 0

    def notify(self, message, duration=2.4):
        self.message = message
        self.message_time = duration

    def switch_layer(self):
        switched = self.level.try_switch_layer(self.player.rect)
        if switched:
            self.shift_origin = self.player.rect.center
            self.shift_age = 0
            self.player.check_ground(self.level.platforms)
        else:
            self.blocked_shift_age = 0
            self.notify("В другом слое здесь препятствие.", 1.3)

    def interact(self):
        action = self.nearby_action()
        if action == "switch":
            self.open_lock("Штора открыта.")
        elif action == "gate":
            if self.level.layer != settings.NORMAL:
                self.notify("Вернись в обычный слой, чтобы открыть замок.")
            elif not self.progress.has_key:
                self.notify("Нужен ключ из библиотеки.")
            else:
                self.open_lock("Замок открыт. Выход за воротами.")

    def nearby_action(self):
        if not self.level.locked:
            return None
        reach = self.player.rect.inflate(62, 12)
        if self.level.switch and reach.colliderect(self.level.switch):
            return "switch"
        if self.level.lock_kind == "gate" and reach.colliderect(self.level.lock[0]):
            return "gate"
        return None

    def open_lock(self, message):
        self.progress.open_locks.add(self.level.lock_kind)
        self.level.locked = False
        if self.level.lock_kind == "switch":
            self.shutter_age = 0
        self.notify(message)

    def update(self, dt):
        if self.mode == Mode.PAUSE:
            return
        self.time += dt
        if self.mode != Mode.PLAY:
            return
        if self.transition is not None:
            self.transition += dt
            if self.transition >= 0.34:
                self.load_room(self.room_index + 1)
            return
        if self.secret_delay is not None:
            self.secret_delay -= dt
            if self.secret_delay <= 0:
                self.finish("secret")
            return

        remaining = dt
        while remaining > 0 and self.mode == Mode.PLAY:
            step = min(remaining, 1 / 120)
            remaining -= step
            if self.update_world(step):
                break

    def update_world(self, dt):
        self.shift_age += dt
        self.blocked_shift_age += dt
        self.shutter_age = min(1, self.shutter_age + dt / 0.6)
        self.message_time -= dt
        for pickup in self.pickups:
            pickup.age += dt
        self.pickups = [pickup for pickup in self.pickups if pickup.age < 0.42]

        direction = bool(self.held & RIGHT_KEYS) - bool(self.held & LEFT_KEYS)
        self.level.update_secret(self.player, direction)
        self.player.update(dt, self.level.platforms, self.level.width, direction)
        if self.player.rect.top > self.level.height + 45:
            self.respawn_player()
            return True

        if self.level.secret_open and self.player.rect.right <= self.level.secret[0].left:
            self.secret_delay = 0.42
            return True

        self.update_camera()
        viewport = self.screen.get_rect().move(self.camera.x, self.camera.y)
        for shadow in self.level.shadows:
            shadow.update(dt, self.player, self.level, viewport)
            if self.level.layer == settings.REVERSE and shadow.touches(self.player):
                self.respawn_player()
                return True

        self.update_items()
        self.update_checkpoint()

        if self.player.rect.colliderect(self.level.exit):
            return self.reach_exit()
        return False

    def update_items(self):
        for item in self.level.items:
            if item.available(self.level.layer, self.progress) and self.player.rect.colliderect(item.rect):
                self.progress.collect(item.item_id)
                self.pickups.append(Pickup(item))
                if item.item_id == "key":
                    self.open_lock("Ключ взят. Боковая дверь открыта.")

    def update_checkpoint(self):
        flag = None
        if self.player.on_ground:
            flag = next((flag for flag in self.level.flags
                         if flag.bottom == self.player.rect.bottom and flag.colliderect(self.player.rect)), None)
        if flag is not None and flag is not self.touching_flag:
            position = (flag.centerx - self.player.rect.width // 2, flag.bottom - self.player.rect.height)
            candidate = self.player.rect.copy()
            candidate.topleft = position
            if candidate.collidelist(self.level.platforms) != -1:
                position = self.player.rect.topleft
            self.progress.set_checkpoint(position, self.level.layer)
            self.active_flag = flag
            self.notify("Контрольная точка", 1.3)
        self.touching_flag = flag

    def reach_exit(self):
        if self.level.locked:
            return False
        if self.room_index < len(ROOMS) - 1:
            self.transition = 0
            return True
        if self.progress.has_key and self.level.layer == settings.NORMAL:
            self.finish("bus" if len(self.progress.bottles) >= 3 else "loop")
            return True
        if self.level.layer == settings.REVERSE:
            self.notify("Выйди за ограду в обычном слое.")
        return False

    def finish(self, ending):
        self.ending = ending
        self.mode = Mode.ENDING

    def update_camera(self):
        self.camera.update(self.player.rect, self.level.width, self.level.height)

    def current_message(self):
        if self.message_time > 0:
            return self.message
        action = self.nearby_action()
        if action == "switch":
            return "E   включить привод"
        if action == "gate":
            return "E   открыть замок"
        return ""

    def draw(self):
        if self.mode == Mode.MENU:
            self.draw_menu()
        else:
            self.draw_world()
            if self.mode == Mode.PAUSE:
                self.ui.pause(self.screen, self.selection)
            elif self.mode == Mode.ENDING:
                self.ui.ending(self.screen, self.ending)

        if self.screen_area.size == self.size:
            self.window.blit(self.screen, self.screen_area)
        else:
            self.window.blit(pygame.transform.scale(self.screen, self.screen_area.size), self.screen_area)
        pygame.display.flip()

    def draw_menu(self):
        self.art.draw_background(self.screen, "corridor", settings.REVERSE, self.menu_camera, self.time)
        tag = self.art.menu_tag
        self.screen.blit(tag, tag.get_rect(center=(764, 290)))
        self.ui.menu(self.screen, self.selection)

    def draw_world(self):
        opening = min(1, self.transition / 0.34) if self.transition is not None else 0
        x, y = self.shift_origin
        origin = x - self.camera.x, y - self.camera.y
        self.art.draw_background(self.screen, self.level.theme, self.level.layer, self.camera, self.time)
        self.art.draw_layer_wave(self.screen, self.level.theme, self.level.layer,
                                 self.camera, self.time, origin, self.shift_age)
        self.level.draw(self.screen, self.camera, self.art, self.ui, self.progress,
                        self.time, self.active_flag, opening, self.shutter_age)
        if self.level.layer == settings.REVERSE:
            for shadow in self.level.shadows:
                self.art.draw_shadow(self.screen, self.camera, shadow, self.time)
        self.art.draw_player(self.screen, self.camera, self.player)
        self.level.draw_secret(self.screen, self.camera)
        for pickup in self.pickups:
            pickup.draw(self.screen, self.camera, self.art, self.time)
        self.art.draw_shift(self.screen, origin, self.shift_age)
        self.art.draw_shift(self.screen, self.camera.apply(self.player.rect).center,
                            self.blocked_shift_age, denied=True)
        if self.transition is not None:
            self.ui.overlay(self.screen, round(190 * opening ** 3))
        self.ui.hud(self.screen, self.art, self.level, self.progress, self.current_message())
