"""teacher.py - patrolling faculty.  They roam the campus AND walk through doors / stairs."""
import math
import random
import pygame
from settings import *
from characters import draw_person


class Teacher:
    def __init__(self, kind, scene, tile, cfg):
        self.kind, self.style, self.cfg, self.scene = kind, TEACHER_TYPES[kind], cfg, scene
        self.rect = pygame.Rect(0, 0, 24, 24)
        self.rect.center = (tile[0] * TILE + 16, tile[1] * TILE + 16)
        self.facing = pygame.Vector2(1, 0)
        self.path, self.goal_portal = [], None
        self.state = "patrol"                  # patrol / chase / scold
        self.timer = self.lost = self.repath = self.cooldown = self.portal_cd = self.walk_t = 0.0
        self.say, self.say_time = "", 0.0
        self.spotted_now = self.moving = False

    @property
    def pos(self):
        return pygame.Vector2(self.rect.center)

    def tile(self):
        return (self.rect.centerx // TILE, self.rect.centery // TILE)

    def speak(self, text, secs):
        self.say, self.say_time = text, secs

    # ----------------------------------------------------------- senses
    def can_see(self, target, reach=1.0):
        d = target - self.pos
        dist = d.length()
        if dist == 0 or dist > self.cfg["vision_range"] * reach:
            return False
        diff = abs((math.degrees(math.atan2(d.y, d.x) - math.atan2(self.facing.y, self.facing.x)) + 180) % 360 - 180)
        if diff > self.cfg["vision_angle"] / 2 and dist > 40:       # very close = always noticed
            return False
        return self.scene.line_clear(self.pos, target)
    # ----------------------------------------------------------- brain
    def _pick_goal(self):
        """Wander: sometimes head for a door/stairs, otherwise any random reachable tile."""
        if self.scene.portals and self.portal_cd <= 0 and random.random() < 0.35:
            goal = random.choice(list(self.scene.portals))
            self.goal_portal = goal
        else:
            goal, self.goal_portal = random.choice(self.scene.floor), None
        self.path = self.scene.find_path(self.tile(), goal)[1:]

    def _use_portal(self):
        target, arrival = self.scene.portals[self.goal_portal]
        self.scene = target
        self.rect.center = (arrival[0] * TILE + 16, arrival[1] * TILE + 16)
        self.path, self.goal_portal, self.portal_cd, self.lost = [], None, 8.0, 0.0

    def scold(self, text):
        self.state, self.timer, self.cooldown = "scold", TEACHER_STUN_TIME, INVULN_AFTER_CATCH
        self.speak(text, TEACHER_STUN_TIME)

    def update(self, dt, player):
        """Returns True if this teacher just caught the player."""
        self.spotted_now = False
        self.cooldown = max(0.0, self.cooldown - dt)
        self.portal_cd = max(0.0, self.portal_cd - dt)
        self.say_time = max(0.0, self.say_time - dt)
        if self.state == "scold":
            self.timer -= dt
            if self.timer <= 0:
                self.state, self.path = "patrol", []
            return False
        same = self.scene is player.scene
        if same and player.invuln <= 0 and self.can_see(player.pos, player.stealth):
            if self.state != "chase":
                self.speak(random.choice(self.style["spot"]).format(look=player.cfg["look"]), 1.6)
                self.spotted_now = True
            self.state, self.lost = "chase", 0.0
        elif self.state == "chase":
            self.lost += dt
            if self.lost > 3.0:
                self.state, self.path, self.goal_portal = "patrol", [], None

        self.moving = bool(self.path)
        speed = self.cfg["chase"] if self.state == "chase" else self.cfg["speed"]
        if self.state == "chase":
            self.repath -= dt
            if self.repath <= 0 or not self.path:
                self.repath = 0.4
                if same:                                       # chase the student directly
                    goal, self.goal_portal = (player.rect.centerx // TILE, player.rect.centery // TILE), None
                else:                                          # follow through the door/stairs the student used
                    exits = [t for t, (sc, _) in self.scene.portals.items() if sc is player.scene]
                    goal = exits[0] if exits else None
                    self.goal_portal = goal
                if goal is None:
                    self.state = "patrol"
                else:
                    self.path = self.scene.find_path(self.tile(), goal)[1:]
        elif not self.path and not self.goal_portal:
            self._pick_goal()

        if self.path:                                          # walk toward the next tile centre
            nxt = self.path[0]
            target = pygame.Vector2(nxt[0] * TILE + 16, nxt[1] * TILE + 16)
            d = target - self.pos
            if d.length() <= speed * dt:
                self.rect.center = target
                self.path.pop(0)
            else:
                self.facing += (d.normalize() - self.facing) * min(1, dt * 10)
                if self.facing.length() > 0:
                    self.facing = self.facing.normalize()
                self.rect.center = self.pos + d.normalize() * speed * dt
                self.walk_t += dt * 8
        if not self.path and self.goal_portal and self.tile() == self.goal_portal:
            self._use_portal()
            return False
        if not self.path and self.goal_portal:                 # path ended elsewhere: choose again
            self.goal_portal = None

        return same and self.cooldown <= 0 and player.invuln <= 0 and self.rect.colliderect(player.rect.inflate(6, 6))

    # ----------------------------------------------------------- drawing
    def cone_points(self, off):
        rng, half = self.cfg["vision_range"], math.radians(self.cfg["vision_angle"] / 2)
        base = math.atan2(self.facing.y, self.facing.x)
        cx, cy = self.rect.centerx - off[0], self.rect.centery - off[1]
        pts = [(cx, cy)]
        for i in range(15):                                    # rays stop at walls
            a = base - half + 2 * half * i / 14
            d = self.scene.cast_ray(self.rect.center, a, rng)
            pts.append((cx + math.cos(a) * d, cy + math.sin(a) * d))
        return pts

    def draw(self, surf, t, font, small, off):
        x, y = self.rect.centerx - off[0], self.rect.centery - off[1]
        draw_person(surf, self.kind, x, y, self.facing, self.walk_t, self.moving and self.state != "scold")
        tag = small.render(self.style["tag"], True, C_INK)               # name tag over the head
        bg = tag.get_rect(center=(x, y - 44)).inflate(10, 4)
        pygame.draw.rect(surf, self.style["tag_color"], bg, border_radius=6)
        pygame.draw.rect(surf, C_INK, bg, 2, border_radius=6)
        surf.blit(tag, tag.get_rect(center=bg.center))
        if self.state == "chase":
            surf.blit(font.render("!", True, C_ACCENT2), (x + 14, y - 58))


    def draw_dialogue(self, surf, font, off):
        if self.say_time <= 0:
            return
        x, y = self.rect.centerx - off[0], self.rect.centery - off[1]
        img = font.render(self.say, True, C_INK)
        box = img.get_rect().inflate(24, 16)
        box.midbottom = (x, y - 42)
        box.clamp_ip(pygame.Rect(4, 4, VIEW_W - 8, VIEW_H - 8))
        pygame.draw.rect(surf, C_CREAM, box, border_radius=10)
        pygame.draw.rect(surf, C_INK, box, 3, border_radius=10)
        tx = max(box.left + 14, min(x, box.right - 14))
        pygame.draw.polygon(surf, C_CREAM, [(tx - 7, box.bottom - 1), (tx + 7, box.bottom - 1), (tx, box.bottom + 10)])
        pygame.draw.lines(surf, C_INK, False, [(tx - 7, box.bottom), (tx, box.bottom + 10), (tx + 7, box.bottom)], 3)
        surf.blit(img, img.get_rect(center=box.center))