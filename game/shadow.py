from enum import Enum, auto

import pygame

from game.settings import REVERSE


class State(Enum):
    PATROL = auto()
    NOTICE = auto()
    CHASE = auto()
    RETURN = auto()


class Shadow:
    def __init__(self, x, floor, left, right, direction):
        self.start = x
        self.left = left
        self.right = right
        self.initial_direction = direction
        self.rect = pygame.Rect(0, 0, 38, 58)
        self.rect.bottom = floor
        self.reset()

    def reset(self):
        self.x = float(self.start)
        self.rect.centerx = self.start
        self.direction = self.initial_direction
        self.state = State.PATROL
        self.timer = 0

    def release(self):
        if self.state in (State.NOTICE, State.CHASE):
            self.state = State.RETURN
            self.timer = 0.65

    def update(self, dt, player, level, viewport):
        if level.layer != REVERSE:
            self.release()
        elif self.state == State.PATROL and self.sees(player, level.platforms, viewport):
            self.state = State.NOTICE
            self.timer = 0.32

        if self.state == State.PATROL:
            self.patrol(104 * dt)
        elif self.state == State.NOTICE:
            self.timer -= dt
            if not self.sees(player, level.platforms, viewport):
                self.release()
            elif self.timer <= 0:
                self.state = State.CHASE
        elif self.state == State.CHASE:
            if not self.same_floor(player) or not self.clear_sight(player, level.platforms):
                self.release()
            else:
                distance = player.rect.centerx - self.x
                self.direction = 1 if distance >= 0 else -1
                self.move(self.direction * min(abs(distance), 230 * dt))
        elif self.state == State.RETURN:
            self.patrol(120 * dt)
            self.timer -= dt
            if self.timer <= 0:
                self.state = State.PATROL

    def same_floor(self, player):
        return abs(player.rect.bottom - self.rect.bottom) <= 18

    def sees(self, player, platforms, viewport):
        distance = player.rect.centerx - self.rect.centerx
        return (
            viewport.colliderect(self.rect)
            and viewport.colliderect(player.rect)
            and 0 <= distance * self.direction <= 260
            and self.same_floor(player)
            and self.clear_sight(player, platforms)
        )

    def clear_sight(self, player, platforms):
        eye = (self.rect.centerx, self.rect.top + 13)
        target = (player.rect.centerx, player.rect.top + 16)
        return not any(platform.clipline(eye, target) for platform in platforms)

    def touches(self, player):
        return self.rect.colliderect(player.rect) and self.same_floor(player)

    def patrol(self, distance):
        self.move(distance * self.direction)
        if self.x == self.left:
            self.direction = 1
        elif self.x == self.right:
            self.direction = -1

    def move(self, distance):
        self.x = max(self.left, min(self.right, self.x + distance))
        self.rect.centerx = round(self.x)
