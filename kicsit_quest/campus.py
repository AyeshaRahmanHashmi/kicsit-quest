"""campus.py - THE MAP DATA.  Edit the lists below to reshape the campus.

Everything is measured in TILES (1 tile = 32 px).  Press F1 in the game to
show a tile grid with coordinates - the easiest way to find the numbers.
This layout follows the hand-drawn KICSIT sketch (1 tile ~ 15 px of the sketch).
Each building also gets two interior scenes (floor 1 and floor 2).
"""
import random
from scene import Scene, Decor, shape_mask, DIRS
from settings import *

COLS, ROWS = 56, 63
SPAWN_TILE = (51, 59)                  # where the student starts (just inside the gate)
GATE_COLS = (50, 51, 52, 53)           # gap in the hedge wall at the bottom-right

# name, shape, (col, row, width, height), roof colour, (floor-1 room, floor-2 room)
# shapes: 'square' | 'diamond' | 'circle' | 'heart' (notched diamond) | 'tblock' (T-shape)
# rooms : classroom | lab | library | office | server | cafe   (what the inside looks like)
BUILDING_DEFS = [
    ("Academic Block 2", "heart",  (10, 1, 24, 24),  (232, 150, 120), ("lab", "server")),
    ("Academic Block 1", "tblock", (30, 23, 18, 13), (120, 170, 220), ("classroom", "library")),
    ("Admin Block",      "square", (15, 41, 14, 11), (150, 195, 150), ("office", "office")),
    ("Canteen",          "circle", (7, 33, 6, 6),    (240, 196, 110), ("cafe", "cafe")),
]
ROOM_LABEL = {"classroom": "Classrooms", "lab": "CS Labs", "library": "Library",
              "office": "Admin Office", "server": "Server Room", "cafe": "Canteen"}

# Ground layers, drawn in this order: (kind, (col, row, w, h)).  Purely visual, all walkable.
# kinds: path, sitting, roundabout, parking, road (long side = driving direction), plaza, field
GROUND = [
    ("path", (21, 25, 2, 16)),                                  # corridor: Academic Block 2 -> Admin Block
    ("path", (38, 36, 2, 2)), ("path", (38, 52, 2, 2)),         # fountain <-> Academic Block 1 / road
    ("path", (21, 52, 2, 2)),                                   # Admin Block door -> road
    ("sitting", (1, 30, 8, 12)),
    ("roundabout", (32, 38, 14, 14)),
    ("parking", (1, 43, 13, 15)),
    ("road", (14, 54, 36, 4)), ("road", (50, 54, 4, 9)),        # L-shaped road leading to the gate
]

# Hand-placed props: (kind, col, row, w, h)
DECOR = [
    ("fountain", 37, 43, 4, 4),                                  # centre of the round plaza
    ("bench", 35, 41, 2, 1), ("bench", 41, 41, 2, 1), ("bench", 35, 48, 2, 1), ("bench", 41, 48, 2, 1),
    ("bench", 5, 34, 1, 3, 0), ("bench", 14, 34, 1, 3, 1),       # canteen: left and right (last number = backrest side)
    ("bench", 2, 32, 1, 3, 0), ("bench", 2, 37, 1, 3, 0),        # sitting area
    ("pillar", 48, 61, 2, 2), ("pillar", 54, 61, 2, 2),          # entrance gate pillars
]
LAMPS = [(17, 53), (25, 53), (33, 53), (44, 53), (49, 60), (54, 58),
         (20, 30), (23, 36), (37, 36), (40, 36)]
CARS = [(2, 44), (6, 44), (10, 44), (2, 50), (6, 50), (10, 50), (2, 54), (6, 54)]   # each 3x2 tiles

# Building shapes whose INSIDE uses a simpler room shape
INTERIOR_KIND = {"heart": "diamond", "tblock": "square"}
INTERIOR_SIZE = {"square": (26, 16), "diamond": (24, 18), "circle": (24, 18)}


class Building:
    def __init__(self, name, kind, rect, color, themes):
        self.name, self.kind, self.rect, self.color, self.themes = name, kind, rect, color, themes
        self.doors = []                # outdoor door tiles (walkable portals)
        self.scenes = []               # [floor 1 scene, floor 2 scene]


class World:
    def __init__(self, outdoor):
        self.outdoor, self.buildings, self.spawn = outdoor, [], SPAWN_TILE

    def all_scenes(self):
        return [self.outdoor] + [s for b in self.buildings for s in b.scenes]


# ------------------------------------------------------------------ interiors
def build_interior(b, floor_no):
    kind = INTERIOR_KIND.get(b.kind, b.kind)
    theme = b.themes[floor_no]
    W, H = INTERIOR_SIZE[kind]
    s = Scene(f"{b.name} - Floor {floor_no + 1}", W, H)
    label = ROOM_LABEL[theme]
    s.title = f"{b.name} F{floor_no + 1}" + ("" if label == b.name else f" - {label}")
    s.floor_color_shift = 0.93 if floor_no else 1.0
    s.theme, s.floor_no = theme, floor_no
    mask = shape_mask(kind, W, H)
    s.fill(0, 0, W, H)                                       # start with everything solid
    for r in range(H):
        for c in range(W):
            if (c, r) not in mask:
                s.mini_color[(c, r)] = C_VOID
    for c, r in mask:                                        # edge of the shape = wall ring
        if all((c + dc, r + dr) in mask for dc, dr in DIRS):
            s.floor_tiles.add((c, r))
            s.solid[r][c] = False
        else:
            s.wall_tiles.add((c, r))
    # exit doorway: bottom-most tile of the two centre columns
    s.exits, s.exit_arrivals = [], []
    for col in (W // 2 - 1, W // 2):
        row = max(r for c, r in mask if c == col)
        s.exits.append((col, row))
        s.exit_arrivals.append((col, row - 1))
        s.solid[row][col] = False
        s.wall_tiles.discard((col, row))
    # stairs (against a little stairwell block, so they can only be entered from the south)
    sx, sy = W // 2 - 1, 3
    s.stairs = [(sx, sy), (sx + 1, sy)]
    block = [(c, r) for c in range(sx - 1, sx + 3) for r in (sy - 2, sy - 1)] + [(sx - 1, sy), (sx + 2, sy)]
    for t in block:
        if t in s.floor_tiles:
            s.floor_tiles.discard(t)
            s.wall_tiles.add(t)
            s.solid[t[1]][t[0]] = True
    furnish(s, theme, W, H, sx, sy, floor_no)
    return s


def furnish(s, theme, W, H, sx, sy, floor_no):
    """Fill the room with furniture.  Pieces are spaced so there are always 2-tile aisles."""
    def clear_zone(t):                   # keep stairs and exit areas empty
        c, r = t
        return (sx - 3 <= c <= sx + 4 and sy <= r <= sy + 4) or (W // 2 - 4 <= c <= W // 2 + 3 and r >= H - 5)

    def put(kind, c, r, w, h, variant=0):
        tiles = [(c + i, r + j) for i in range(w) for j in range(h)]
        if all(t in s.floor_tiles and not s.solid[t[1]][t[0]] and not clear_zone(t) for t in tiles):
            s.add_decor(Decor(kind, c, r, w, h, variant=variant))

    o = floor_no                          # shift the layout a little on floor 2
    if theme == "classroom":
        for r in range(5, H - 4, 3):
            for c in range(3 + o, W - 3, 4):
                put("desk", c, r, 2, 1)
    elif theme == "lab":
        for r in range(5, H - 4, 3):
            for c in range(3 + o, W - 4, 6):
                put("labtable", c, r, 4, 1)
    elif theme == "library":
        for c in range(3 + o, W - 3, 3):
            for r in range(4, H - 5, 5):
                put("shelf", c, r, 1, 3)
    elif theme == "office":
        for r in range(5, H - 4, 4):
            for c in range(4 + o, W - 4, 5):
                put("desk", c, r, 2, 1)
        for r in range(5, H - 5, 4):
            put("cabinet", 2, r, 1, 2)
            put("cabinet", W - 3, r, 1, 2)
    elif theme == "server":
        for c in range(3 + o, W - 3, 3):
            for r in range(5, H - 5, 4):
                put("rack", c, r, 1, 2)
    elif theme == "cafe":
        put("bench", 3, 6, 1, 5, 0)          # benches on the LEFT and RIGHT of the round hall
        put("bench", W - 4, 6, 1, 5, 1)
        for r in range(4 + o, H - 5, 4):
            for c in range(6, W - 9, 4):
                put("table", c, r, 2, 2)


# ------------------------------------------------------------------ outdoor + linking
def rect_tiles(rect, pad=0):
    c, r, w, h = rect
    return {(x, y) for x in range(c - pad, c + w + pad) for y in range(r - pad, r + h + pad)}


def build_world(seed=None):
    out = Scene("Outside", COLS, ROWS)
    out.ground = GROUND
    out.banner = (GATE_COLS[0] - 2, ROWS - 4, len(GATE_COLS) + 4)   # gate sign: col, row, width in tiles
    out.mini_floor, out.mini_wall = (130, 176, 112), (70, 120, 80)
    world = World(out)
    # hedge border with a gap for the gate
    for c in range(COLS):
        for r in (0, ROWS - 1):
            if not (r == ROWS - 1 and c in GATE_COLS):
                out.hedges.add((c, r))
    for r in range(ROWS):
        out.hedges |= {(0, r), (COLS - 1, r)}
    for c, r in out.hedges:
        out.solid[r][c] = True
    # buildings
    reserved = set()
    for d in BUILDING_DEFS:
        b = Building(*d)
        c0, r0, w, h = b.rect
        tiles = {(c0 + c, r0 + r) for c, r in shape_mask(b.kind, w, h)}
        for c, r in tiles:
            out.solid[r][c] = True
            out.mini_color[(c, r)] = b.color
        cc = c0 + w // 2
        for col in ([cc - 1, cc] if w % 2 == 0 else [cc]):          # 2-tile door on even widths
            b.doors.append((col, max(r for c, r in tiles if c == col)))
        for c, r in b.doors:
            out.solid[r][c] = False
            reserved |= rect_tiles((c - 2, r + 1, 5, 3))          # keep area below door free
        reserved |= rect_tiles(b.rect, 2)
        b.scenes = [build_interior(b, 0), build_interior(b, 1)]
        world.buildings.append(b)
    # props
    for kind, c, r, w, h, *extra in DECOR:
        out.add_decor(Decor(kind, c, r, w, h, variant=extra[0] if extra else 0))
    for c, r in LAMPS:
        out.add_decor(Decor("lamp", c, r))
    for i, (c, r) in enumerate(CARS):
        out.add_decor(Decor("car", c, r, 3, 2, variant=i % 4))
    # trees: scattered randomly on plain grass (fixed seed = same trees every launch)
    for _, rect in GROUND:
        reserved |= rect_tiles(rect, 1)
    for d in out.decor:
        reserved |= rect_tiles((d.col, d.row, d.w, d.h), 1)
    reserved |= rect_tiles((SPAWN_TILE[0] - 3, SPAWN_TILE[1] - 3, 7, 7))
    rng, taken = random.Random(seed or 11), set()
    for r in range(1, ROWS - 1):
        for c in range(1, COLS - 1):
            near = any((c + dx, r + dy) in taken for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            if (c, r) not in reserved and not out.solid[r][c] and not near and rng.random() < 0.09:
                taken.add((c, r))
                out.add_decor(Decor("tree", c, r, variant=rng.randint(0, 2)))
    for _ in range(90):
        c, r = rng.randint(1, COLS - 2), rng.randint(1, ROWS - 2)
        if (c, r) not in reserved and not out.solid[r][c] and (c, r) not in taken:
            taken.add((c, r))
            out.add_decor(Decor("bush", c, r, solid=False, variant=rng.randint(0, 3)))
    link(world)
    return world


def link(world):
    """Connect doors and stairs, then finalize every scene."""
    out = world.outdoor
    for b in world.buildings:
        s0, s1 = b.scenes
        for i, (c, r) in enumerate(b.doors):
            arr = s0.exit_arrivals[min(i, len(s0.exit_arrivals) - 1)]
            out.portals[(c, r)] = (s0, arr)
        for k, ex in enumerate(s0.exits):
            c, r = b.doors[min(k, len(b.doors) - 1)]
            s0.portals[ex] = (out, (c, r + 1))
        for st in s0.stairs:
            s0.portals[st] = (s1, (st[0], st[1] + 1))
            s1.portals[st] = (s0, (st[0], st[1] + 1))
    out.finalize(SPAWN_TILE)
    for b in world.buildings:
        for s in b.scenes:
            s.finalize(s.exit_arrivals[0])
    validate(world)


def validate(world):
    """Friendly errors if an edit to the map made a door or stairs unusable."""
    for s in world.all_scenes():
        if not s.floor:
            raise ValueError(f"{s.name}: no walkable floor")
        for tile, (target, arr) in s.portals.items():
            if arr not in target.floor:
                raise ValueError(f"{s.name}: portal {tile} leads to {arr} in '{target.name}', which is blocked or unreachable")
            if not any((tile[0] + dc, tile[1] + dr) in s.floor for dc, dr in DIRS):
                raise ValueError(f"{s.name}: portal {tile} cannot be reached")