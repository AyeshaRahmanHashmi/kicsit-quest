"""items.py - the 5 collectable items and where they spawn."""
import math
import random
import pygame
from settings import *
from render import draw_shadow

ITEM_COLORS = {"Book": (220, 90, 90), "Laptop": (120, 150, 200), "Snack": (240, 180, 80),
               "Wifi Router": (90, 190, 170), "Headphones": (170, 120, 210)}


def draw_item_icon(s, name, x, y):
    c = ITEM_COLORS[name]
    dark = tuple(int(v * 0.6) for v in c)
    if name == "Book":
        pygame.draw.rect(s, c, (x - 9, y - 9, 18, 18), border_radius=3)
        pygame.draw.rect(s, C_CREAM, (x - 6, y - 7, 13, 14), border_radius=2)
        pygame.draw.line(s, dark, (x - 6, y - 3), (x + 6, y - 3), 2)
        pygame.draw.line(s, dark, (x - 6, y + 2), (x + 6, y + 2), 2)
    elif name == "Laptop":
        pygame.draw.rect(s, dark, (x - 10, y - 8, 20, 12), border_radius=2)
        pygame.draw.rect(s, (190, 225, 255), (x - 8, y - 6, 16, 8))
        pygame.draw.rect(s, c, (x - 12, y + 5, 24, 4), border_radius=2)
    elif name == "Snack":
        pygame.draw.circle(s, c, (x, y), 10)
        for dx, dy in ((-3, -3), (3, 1), (-1, 5)):
            pygame.draw.circle(s, dark, (x + dx, y + dy), 2)
    elif name == "Wifi Router":
        pygame.draw.rect(s, dark, (x - 11, y + 1, 22, 9), border_radius=3)
        pygame.draw.line(s, c, (x - 7, y + 1), (x - 9, y - 9), 3)
        pygame.draw.line(s, c, (x + 7, y + 1), (x + 9, y - 9), 3)
        pygame.draw.circle(s, C_GOOD, (x - 5, y + 5), 2)
    else:
        pygame.draw.arc(s, c, (x - 10, y - 11, 20, 20), 0, 3.14, 3)
        pygame.draw.rect(s, dark, (x - 12, y - 2, 6, 11), border_radius=3)
        pygame.draw.rect(s, dark, (x + 6, y - 2, 6, 11), border_radius=3)


class Item:
    def __init__(self, name, scene, tile):
        self.name, self.scene, self.tile, self.collected = name, scene, tile, False
        self.rect = pygame.Rect(0, 0, 22, 22)
        self.rect.center = (tile[0] * TILE + TILE // 2, tile[1] * TILE + TILE // 2)
        self.phase = random.random() * 6.28

    @property
    def where(self):
                return "outside" if self.scene.name == "Outside" else self.scene.title

    def draw(self, surf, t, font, off):
        bob = math.sin(t * 3 + self.phase) * 3
        x, y = self.rect.centerx - off[0], self.rect.centery - off[1]
        glow = pygame.Surface((50, 50), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*ITEM_COLORS[self.name], 80), (25, 25), 22)
        surf.blit(glow, (x - 25, y - 25))
        draw_shadow(surf, x, y + 9, 18, 6, 45)
        draw_item_icon(surf, self.name, x, int(y + bob))
        tag = font.render(self.name, True, C_CREAM)
        bg = tag.get_rect(center=(x, y - 26)).inflate(8, 2)
        pygame.draw.rect(surf, C_INK, bg, border_radius=6)
        surf.blit(tag, tag.get_rect(center=bg.center))


def spawn_items(world):
    """Place the 5 items on DIFFERENT scenes (outside may be used twice).

    Tiles come from Scene.floor = reachable walkable tiles only, so an item can
    never be inside a wall, a desk, or a sealed-off pocket.
    """
    pool = [s for b in world.buildings for s in b.scenes] + [world.outdoor, world.outdoor]
    items, used = [], set()
    for name, scene in zip(ITEM_NAMES, random.sample(pool, len(ITEM_NAMES))):
        choices = [t for t in scene.floor if (id(scene), t) not in used and
                   (scene is not world.outdoor or abs(t[0] - world.spawn[0]) + abs(t[1] - world.spawn[1]) > 10)]
        tile = random.choice(choices)
        used.add((id(scene), tile))
        items.append(Item(name, scene, tile))
    return items