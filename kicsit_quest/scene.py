"""scene.py - one walkable 'room': the outdoor campus OR one floor of one building.

Every Scene has its own tile grid, collision, pathfinding and *portals*
(doors / stairs that lead to another Scene).  Logic only - drawing is in render.py.
"""
import math
from collections import deque
import random
import pygame
from settings import *

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def shape_mask(kind, w, h):
    """Set of (col,row) tiles forming a shape inside a w x h box.

    kinds: square, diamond, circle, heart (diamond with a V-notch in the top),
           tblock (a wide block with a narrower 8-tile 'stem' on the bottom)
    """
    cells, eps = set(), 1e-9
    for r in range(h):
        for c in range(w):
            u, v = (c + 0.5) / w, (r + 0.5) / h            # 0..1 position inside the box
            du, dv = abs(u - 0.5), abs(v - 0.5)
            if kind == "square":
                ok = True
            elif kind == "diamond":
                ok = du + dv <= 0.5 + eps
            elif kind == "circle":
                ok = du * du + dv * dv <= 0.25 + eps
            elif kind == "heart":
                ok = du + dv <= 0.5 + eps and not (du < 0.18 and v < 0.355 - du / 0.18 * 0.185)
            else:                                           # tblock
                stem0 = (w - 8) // 2
                ok = r < h - 3 or stem0 <= c < stem0 + 8
            if ok:
                cells.add((c, r))
    return cells


class Decor:
    """A prop (tree, bench, desk...).  `kind` decides how render.py draws it."""
    def __init__(self, kind, col, row, w=1, h=1, solid=True, variant=0):
        self.kind, self.col, self.row, self.w, self.h = kind, col, row, w, h
        self.solid, self.variant = solid, variant

    @property
    def rect(self):
        return pygame.Rect(self.col * TILE, self.row * TILE, self.w * TILE, self.h * TILE)

    @property
    def sort_y(self):                      # used to draw things in front/behind each other
        return (self.row + self.h) * TILE


class Scene:
    def __init__(self, name, cols, rows):
        self.name, self.cols, self.rows = name, cols, rows
        self.title = name                  # text shown in the HUD and item clues
        self.solid = [[False] * cols for _ in range(rows)]
        self.portals = {}                  # (col,row) -> (target Scene, (col,row) arrival tile)
        self.decor = []
        self.floor = []                    # every reachable walkable tile (for spawning)
        self.anchor = (1, 1)
        # drawing data (filled by campus.py, used by render.py)
        self.floor_tiles, self.wall_tiles, self.hedges = set(), set(), set()
        self.ground = []
        self.mini_color = {}
        self.mini_floor, self.mini_wall = (200, 186, 150), (90, 80, 96)
        self.surface = self.mini = None
        self.mini_k = 2

    @property
    def size_px(self):
        return self.cols * TILE, self.rows * TILE

    # ------------------------------------------------------------ building the grid
    def fill(self, c, r, w, h, value=True):
        for rr in range(r, r + h):
            for cc in range(c, c + w):
                if 0 <= cc < self.cols and 0 <= rr < self.rows:
                    self.solid[rr][cc] = value

    def add_decor(self, d):
        self.decor.append(d)
        if d.solid:
            self.fill(d.col, d.row, d.w, d.h)

    def finalize(self, anchor):
        """Call once the scene is complete: remembers which tiles are reachable."""
        self.anchor = anchor
        self.floor = sorted(t for t in self.reachable_tiles(anchor) if t not in self.portals)

    # ------------------------------------------------------------ collision
    def tile_solid(self, c, r):
        return c < 0 or r < 0 or c >= self.cols or r >= self.rows or self.solid[r][c]

    def rect_blocked(self, rect):
        for r in range(rect.top // TILE, (rect.bottom - 1) // TILE + 1):
            for c in range(rect.left // TILE, (rect.right - 1) // TILE + 1):
                if self.tile_solid(c, r):
                    return True
        return False

    def point_blocked(self, x, y):
        return self.tile_solid(int(x) // TILE, int(y) // TILE)

    # ------------------------------------------------------------ search helpers
    def reachable_tiles(self, start):
        seen, queue = {start}, deque([start])
        while queue:
            c, r = queue.popleft()
            for dc, dr in DIRS:
                n = (c + dc, r + dr)
                if n not in seen and not self.tile_solid(*n):
                    seen.add(n)
                    queue.append(n)
        return seen

    def find_path(self, start, goal):
        """Breadth-first search: list of tiles from start to goal (or [start] if impossible)."""
        if start == goal:
            return [start]
        prev, queue = {start: None}, deque([start])
        while queue and goal not in prev:
            cur = queue.popleft()
            for dc, dr in DIRS:
                n = (cur[0] + dc, cur[1] + dr)
                if n not in prev and not self.tile_solid(*n):
                    prev[n] = cur
                    queue.append(n)
        if goal not in prev:
            return [start]
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        return path[::-1]

    def line_clear(self, a, b, step=6):
        """True if no wall blocks the straight line a -> b (line of sight)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        dist = max(1.0, math.hypot(dx, dy))
        return not any(self.point_blocked(a[0] + dx * i / dist, a[1] + dy * i / dist)
                       for i in range(0, int(dist), step))

    def cast_ray(self, origin, angle, max_dist, step=4):
        dx, dy, d = math.cos(angle), math.sin(angle), 0
        while d < max_dist and not self.point_blocked(origin[0] + dx * d, origin[1] + dy * d):
            d += step
        return min(d, max_dist)