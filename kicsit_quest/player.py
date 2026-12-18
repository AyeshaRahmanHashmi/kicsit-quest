"""player.py - the student you control (WASD / arrows).  Looks and perks come from settings.CHARACTERS."""
import pygame
from settings import *
from characters import draw_person


class Player:
    def __init__(self, char_id="ali"):
        self.rect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
        self.scene = None
        self.facing = pygame.Vector2(0, 1)
        self.walk_t, self.invuln, self.moving = 0.0, 0.0, False
        self.set_character(char_id)

    def set_character(self, char_id):
        self.char_id, self.cfg = char_id, CHARACTERS[char_id]
        self.speed = PLAYER_SPEED * self.cfg["speed"]        # perks
        self.stealth = self.cfg["stealth"]                   # <1 = teachers see you from less far
        self.reach = PICKUP_RANGE * self.cfg["reach"]        # pick-up distance

    @property
    def pos(self):
        return pygame.Vector2(self.rect.center)

    def place(self, scene, tile):
        """Put the player in the middle of `tile` of `scene`."""
        self.scene = scene
        self.rect.center = (tile[0] * TILE + TILE // 2, tile[1] * TILE + TILE // 2)

    def check_portal(self):
        """Walking onto a door / stairs tile moves you.  Returns None, 'door' or 'stairs'."""
        tile = (self.rect.centerx // TILE, self.rect.centery // TILE)
        if tile in self.scene.portals:
            old = self.scene
            scene, arrival = self.scene.portals[tile]
            self.place(scene, arrival)
            return "door" if "Outside" in (old.name, scene.name) else "stairs"
        return None

    def update(self, dt, keys):
        self.invuln = max(0.0, self.invuln - dt)
        move = pygame.Vector2((keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT]),
                              (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP]))
        self.moving = move.length_squared() > 0
        if not self.moving:
            return
        move = move.normalize()
        self.facing = move
        self.walk_t += dt * 9
        step = move * self.speed * dt
        self.rect.x += round(step.x)                        # one axis at a time = slide along walls
        if self.scene.rect_blocked(self.rect):
            self.rect.x -= round(step.x)
        self.rect.y += round(step.y)
        if self.scene.rect_blocked(self.rect):
            self.rect.y -= round(step.y)

    def draw(self, surf, t, off):
        if self.invuln > 0 and int(t * 10) % 2 == 0:
            return                                           # blink while safe
        draw_person(surf, self.char_id, self.rect.centerx - off[0], self.rect.centery - off[1],
                    self.facing, self.walk_t, self.moving)