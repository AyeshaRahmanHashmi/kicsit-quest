"""render.py - all drawing of scenes and props (the 'art department').

Scenes are drawn ONCE onto big surfaces at start-up (fast).  Props (trees,
desks...) are small cached sprites drawn each frame so they can be sorted
in front of / behind the characters.  If assets/<kind>.png exists it is used
instead of the code-drawn sprite (see assets.py).
"""
import random
import pygame
from settings import *
import assets
from canvas import Canvas

DEPTH = 22          # how tall buildings look from the front (pixels)

def shade(col, k):
    return tuple(max(0, min(255, int(v * k))) for v in col)


def draw_shadow(surf, x, y, w=20, h=8, alpha=60):
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(layer, (20, 20, 30, alpha), layer.get_rect())
    surf.blit(layer, (x - w // 2, y))


def shape(surf, kind, rect, color, width=0):
    r = pygame.Rect(rect)
    x, y, w, h = r
    if kind == "square":
        pygame.draw.rect(surf, color, r, width, border_radius=10)
    elif kind == "diamond":
        pygame.draw.polygon(surf, color, [r.midtop, r.midright, r.midbottom, r.midleft], width)
    elif kind == "heart":                                          # diamond with a V-notch on top
        pts = [(x, y + .5 * h), (x + .32 * w, y + .17 * h), (x + .5 * w, y + .355 * h),
               (x + .68 * w, y + .17 * h), (x + w, y + .5 * h), (x + .5 * w, y + h)]
        pygame.draw.polygon(surf, color, pts, width)
    elif kind == "tblock":                                         # wide block + narrow stem below
        sw, sh = w * 8 / 18, h * 3 / 13
        x0, x1, ym = x + (w - sw) / 2, x + (w + sw) / 2, y + h - sh
        pygame.draw.polygon(surf, color, [(x, y), (x + w, y), (x + w, ym), (x1, ym), (x1, y + h),
                                          (x0, y + h), (x0, ym), (x, ym)], width)
    else:
        pygame.draw.ellipse(surf, color, r, width)


def text(surf, font, s, center, color, shadow=True):
    img = font.render(s, True, color)
    rect = img.get_rect(center=center)
    if shadow:
        surf.blit(font.render(s, True, C_INK), rect.move(1, 2))
    surf.blit(img, rect)


def _font(size):
    return pygame.font.SysFont("georgia,verdana", size, bold=True)


# ====================================================================== outdoor
def render_outdoor(scene, world):
    surf = pygame.Surface(scene.size_px)
    rng, font = random.Random(7), _font(15)
    for r in range(scene.rows):                                    # checkered grass + tufts
        for c in range(scene.cols):
            pygame.draw.rect(surf, C_GRASS_A if (r + c) % 2 == 0 else C_GRASS_B, (c * TILE, r * TILE, TILE, TILE))
            if rng.random() < 0.15:
                x, y = c * TILE + rng.randint(6, 24), r * TILE + rng.randint(10, 28)
                pygame.draw.line(surf, (96, 150, 90), (x, y), (x - 2, y - 5), 2)
                pygame.draw.line(surf, (96, 150, 90), (x, y), (x + 2, y - 5), 2)
            elif rng.random() < 0.07:                              # tiny flowers
                fx, fy = c * TILE + rng.randint(5, 26), r * TILE + rng.randint(6, 26)
                col = rng.choice([(255, 236, 140), (255, 255, 255), (250, 170, 190), (190, 170, 250)])
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    pygame.draw.circle(surf, col, (fx + dx, fy + dy), 1)
                pygame.draw.circle(surf, (250, 200, 80), (fx, fy), 1)
    px = lambda rc: pygame.Rect(rc[0] * TILE, rc[1] * TILE, rc[2] * TILE, rc[3] * TILE)
    for kind, rc in scene.ground:                                  # path outlines first...
        if kind == "path":
            pygame.draw.rect(surf, C_PATH_EDGE, px(rc).inflate(6, 6), border_radius=10)
    for kind, rc in scene.ground:                                  # ...then the fills
        R = px(rc)
        if kind == "path":
            pygame.draw.rect(surf, C_PATH, R, border_radius=8)
        elif kind == "plaza":
            for r in range(rc[1], rc[1] + rc[3]):
                for c in range(rc[0], rc[0] + rc[2]):
                    pygame.draw.rect(surf, (232, 214, 178) if (r + c) % 2 else (222, 202, 164), (c * TILE, r * TILE, TILE, TILE))
            text(surf, font, "Main Plaza", (R.centerx, R.y + 14), (150, 124, 84), False)
        elif kind == "road":
            pygame.draw.rect(surf, (190, 180, 170), R.inflate(8, 8))
            pygame.draw.rect(surf, (98, 98, 110), R)
            if R.w >= R.h:                                         # dashed centre line along the long side
                for x in range(R.x + 8, R.right - 20, 40):
                    pygame.draw.rect(surf, (240, 230, 160), (x, R.centery - 3, 20, 6))
            else:
                for y in range(R.y + 8, R.bottom - 20, 40):
                    pygame.draw.rect(surf, (240, 230, 160), (R.centerx - 3, y, 6, 20))
        elif kind == "sitting":
            pygame.draw.rect(surf, (214, 200, 168), R, border_radius=14)
            pygame.draw.rect(surf, C_PATH_EDGE, R, 4, border_radius=14)
            text(surf, font, "Sitting Area", (R.centerx, R.y + 16), (150, 124, 84), False)
        elif kind == "roundabout":                                 # ring road + grass with a cross of paths
            cx, cy, rad = R.centerx, R.centery, R.w // 2
            pygame.draw.circle(surf, C_PATH_EDGE, (cx, cy), rad + 3)
            pygame.draw.circle(surf, C_PATH, (cx, cy), rad)
            pygame.draw.circle(surf, C_PATH_EDGE, (cx, cy), rad - TILE + 3)
            pygame.draw.circle(surf, C_GRASS_A, (cx, cy), rad - TILE)
            pygame.draw.rect(surf, C_PATH, (cx - 14, cy - rad + TILE, 28, 2 * (rad - TILE)))
            pygame.draw.rect(surf, C_PATH, (cx - rad + TILE, cy - 14, 2 * (rad - TILE), 28))
            text(surf, font, "Fountain", (cx, cy + 74), C_INK, False)
        elif kind == "parking":
            pygame.draw.rect(surf, (128, 128, 140), R, border_radius=6)
            for x in range(R.x + TILE, R.right - 8, TILE * 4):
                pygame.draw.line(surf, (235, 235, 240), (x, R.y + 8), (x, R.y + 4 * TILE), 3)
                pygame.draw.line(surf, (235, 235, 240), (x, R.y + 5 * TILE), (x, R.bottom - 8), 3)
            text(surf, font, "Parking", (R.centerx, R.bottom - 14), (235, 235, 240), False)
        elif kind == "field":
            pygame.draw.rect(surf, (104, 160, 92), R, border_radius=6)
            pygame.draw.rect(surf, (240, 244, 235), R.inflate(-16, -16), 3)
            pygame.draw.circle(surf, (240, 244, 235), R.center, 40, 3)
            pygame.draw.line(surf, (240, 244, 235), (R.x + 8, R.centery), (R.right - 8, R.centery), 3)
            text(surf, font, "Sports Ground", (R.centerx, R.y + 20), C_CREAM)
    for c, r in scene.hedges:                                      # hedge border
        R = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
        pygame.draw.rect(surf, C_HEDGE_DARK, R, border_radius=6)
        pygame.draw.rect(surf, C_HEDGE, R.inflate(-4, -8).move(0, -3), border_radius=8)
    for b in world.buildings:
        draw_building(surf, b, font)
        bc, br, bw = scene.banner                                      # banner over the gate
        beam = pygame.Rect(bc * TILE, br * TILE + 6, bw * TILE, 26)
        gate = assets.load("gate", width=bw * TILE)                    # your own gate.png replaces the sign
    if gate:
        surf.blit(gate, (bc * TILE, (br + 1) * TILE - gate.get_height()))
    else:
        pygame.draw.rect(surf, (150, 104, 70), beam.move(0, 4), border_radius=8)
        pygame.draw.rect(surf, (214, 168, 112), beam, border_radius=8)
        text(surf, _font(14), "KICSIT  -  Main Gate", beam.center, C_CREAM)
    return surf


def draw_building(surf, b, font):
    c, r, w, h = b.rect
    R = pygame.Rect(c * TILE, r * TILE, w * TILE, h * TILE)
    sh = pygame.Surface((R.w + 40, R.h + 40), pygame.SRCALPHA)
    shape(sh, b.kind, (20, 26, R.w, R.h), (20, 20, 30, 60))
    surf.blit(sh, (R.x - 20, R.y - 16))
    wall = shade(b.color, 0.62)
    for k in range(DEPTH):                                         # extrude = stack copies of the shape
        shape(surf, b.kind, R.move(0, -k), wall)
    roof = R.move(0, -DEPTH)
    shape(surf, b.kind, roof, b.color)
    shape(surf, b.kind, roof.inflate(-12, -12), shade(b.color, 1.08))
    shape(surf, b.kind, roof, shade(b.color, 1.25), 3)
    if b.kind == "square":                                         # windows on the front wall
        for x in range(R.x + 18, R.right - 18, 30):
            pygame.draw.rect(surf, (255, 240, 190), (x, R.bottom - 14, 14, 9), border_radius=3)
    ly = {"tblock": roof.y + (roof.h - 3 * TILE) // 2, "heart": roof.y + int(roof.h * .58)}.get(b.kind, roof.centery)
    text(surf, font, b.name, (roof.centerx, ly - 8), C_INK, False)
    text(surf, pygame.font.SysFont("verdana", 11, bold=True), "2 floors", (roof.centerx, ly + 10), shade(b.color, .55), False)
    for dc, dr in b.doors:                                         # door arches
        d = pygame.Rect(dc * TILE + 3, dr * TILE + 6, TILE - 6, TILE - 6)
        pygame.draw.rect(surf, (96, 64, 52), d, border_top_left_radius=12, border_top_right_radius=12)
        pygame.draw.rect(surf, (255, 214, 140), d.inflate(-10, -10).move(0, 3), border_radius=4)


# ====================================================================== interiors
THEME_FLOOR = {"classroom": ((224, 198, 152), (214, 188, 142)), "lab": ((196, 210, 230), (184, 200, 224)),
               "library": ((206, 172, 132), (196, 162, 122)), "office": ((208, 218, 192), (198, 208, 182)),
               "server": ((156, 166, 182), (146, 156, 172)), "cafe": ((242, 222, 192), (234, 210, 178))}


def render_interior(scene):
    surf = pygame.Surface(scene.size_px)
    surf.fill(C_VOID)
    a, b = [shade(c, scene.floor_color_shift) for c in THEME_FLOOR[scene.theme]]
    for c, r in scene.floor_tiles | set(scene.exits):
        pygame.draw.rect(surf, a if (c + r) % 2 == 0 else b, (c * TILE, r * TILE, TILE, TILE))
    for c, r in scene.wall_tiles:                                  # walls: light top, dark front face
        R = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
        pygame.draw.rect(surf, (118, 106, 124), R)
        if (c, r + 1) in scene.floor_tiles or (c, r + 1) in scene.exits or (c, r + 1) in scene.stairs:
            pygame.draw.rect(surf, (80, 70, 90), (R.x, R.y + 16, TILE, 16))
            pygame.draw.line(surf, (60, 52, 70), (R.x, R.bottom - 1), (R.right, R.bottom - 1), 2)
    small = pygame.font.SysFont("verdana", 11, bold=True)
    for c, r in scene.stairs:                                      # staircase
        R = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
        for i in range(5):
            pygame.draw.rect(surf, shade((196, 176, 140), 0.75 + i * 0.07), (R.x, R.y + i * 6, TILE, 6))
    cx = scene.stairs[0][0] * TILE + TILE
    text(surf, small, "STAIRS DOWN" if scene.floor_no else "STAIRS UP", (cx, scene.stairs[0][1] * TILE - 40), C_CREAM)
    for c, r in scene.exits:                                       # exit door
        R = pygame.Rect(c * TILE, r * TILE, TILE, TILE)
        pygame.draw.rect(surf, (96, 64, 52), R)
        pygame.draw.rect(surf, (255, 214, 140), R.inflate(-8, -8))
    ex = scene.exits[0][0] * TILE + TILE
    text(surf, small, "EXIT", (ex, scene.exits[0][1] * TILE - 12), C_CREAM)
    return surf


# ====================================================================== props
# Each prop is drawn once with smooth edges (Canvas) and cached.  If assets/<kind>.png exists, that is used.
PAD = 16
UP = {"tree": 70, "bush": 22, "lamp": 64, "fountain": 34, "car": 22, "pillar": 52, "bench": 34,
      "desk": 26, "labtable": 30, "shelf": 34, "rack": 36, "table": 20, "cabinet": 30}
_sprites = {}


def blk(c, x, y, w, h, col, lift, r=4):
    """Fake-3D block: footprint (x,y,w,h) raised by `lift` pixels."""
    c.rect((x, y - lift + 5, w, h + lift - 5), shade(col, .64), r)
    c.rect((x, y - lift, w, h - 4), col, r)
    c.rect((x + 1, y - lift + 1, w - 2, h - 6), shade(col, 1.14), r, 1.2)


def _tree(c, x, y, W, H, v):
    gx, gy = x + W / 2, y + H - 3
    c.ellipse((gx - 19, gy - 6, 38, 12), (20, 30, 20, 70))
    c.rect((gx - 3.5, gy - 28, 7, 29), (112, 78, 56), 3)
    c.rect((gx - 3.5, gy - 28, 3, 29), (140, 100, 72), 2)
    if v == 2:                                                    # pine
        for ty, hw, k in ((-16, 17, .85), (-30, 14, 1.0), (-44, 10.5, 1.12)):
            col = (52, 120, 88)
            c.poly([(gx - hw, gy + ty), (gx + hw, gy + ty), (gx, gy + ty - 26)], shade(col, k * .82))
            c.poly([(gx - hw, gy + ty), (gx, gy + ty), (gx, gy + ty - 26)], shade(col, k))
        return
    g = [(64, 140, 84), (104, 172, 92)][v]
    for dx, dy, rr in ((-14, -34, 14), (14, -34, 14), (0, -44, 17), (-8, -56, 12), (9, -54, 12)):
        c.circle((gx + dx, gy + dy + 2), rr, shade(g, .72))
    for dx, dy, rr in ((-14, -36, 13), (14, -36, 13), (0, -46, 16), (-8, -58, 11), (9, -56, 11)):
        c.circle((gx + dx, gy + dy), rr, g)
    for dx, dy, rr in ((-6, -52, 8), (-15, -41, 5), (6, -62, 5)):
        c.circle((gx + dx, gy + dy), rr, shade(g, 1.2))
    rng = random.Random(v + 3)
    for _ in range(10 if v == 0 else 16):
        px, py = gx + rng.randint(-24, 24), gy - rng.randint(34, 66)
        if v == 1:
            c.circle((px, py), 2.1, (252, 188, 206))                  # blossoms
        else:
            c.circle((px, py), 1.6, shade(g, .8))


def _bench(c, x, y, W, H, d):
    wood, dk = (190, 138, 92), (130, 90, 62)
    if d.h > d.w:                                                 # vertical bench (backrest on the left)
        c.rect((x + 6, y + 8, W - 8, H - 12), (20, 30, 20, 60), 5)
        c.rect((x + 10, y + 4, 17, H - 14), wood, 3)
        c.rect((x + 10, y + H - 14, 17, 5), dk, 2)
        for lx in (x + 15, x + 21):
            c.line((lx, y + 6), (lx, y + H - 12), dk, .8)
        c.rect((x + 3, y - 3, 6, H - 12), shade(wood, 1.08), 2)
        c.rect((x + 3, y + H - 16, 6, 4), dk, 2)
        return
    yb = y + H - 4
    c.ellipse((x + 3, yb - 4, W - 6, 8), (20, 30, 20, 60))
    for lx in (x + 9, x + W - 13):
        c.rect((lx, yb - 7, 4, 8), (70, 52, 44), 1)
        c.rect((lx, yb - 30, 3, 20), dk, 1)
    for k in range(2):
        c.rect((x + 4, yb - 31 + k * 7, W - 8, 5.5), wood if k else shade(wood, 1.1), 2)
    c.rect((x + 4, yb - 15, W - 8, 6), shade(wood, 1.12), 2)
    c.rect((x + 4, yb - 10, W - 8, 4), dk, 2)


def _car(c, x, y, W, H, v):
    col = [(224, 92, 92), (92, 142, 224), (242, 202, 92), (232, 232, 238)][v]
    c.ellipse((x + 2, y + 44, W - 4, 14), (20, 30, 20, 70))
    c.rect((x + 3, y + 20, W - 6, 28, ), col, 10)
    c.rect((x + 20, y + 5, W - 40, 24), shade(col, .92), 9)
    c.rect((x + 24, y + 9, (W - 56) / 2 - 1, 13), (190, 226, 246), 4)
    c.rect((x + 24 + (W - 56) / 2 + 2, y + 9, (W - 56) / 2 - 1, 13), (190, 226, 246), 4)
    c.rect((x + 8, y + 36, W - 16, 2.4), shade(col, .8), 1)
    c.rect((x + W - 9, y + 27, 5, 6), (255, 240, 170), 2)
    c.rect((x + 4, y + 27, 4, 6), (226, 70, 70), 2)
    for wx in (x + 21, x + W - 21):
        c.circle((wx, y + 49), 8.5, (40, 36, 46))
        c.circle((wx, y + 49), 4, (170, 170, 182))


def _make_sprite(d):
    W, H, up, k, v = d.w * TILE, d.h * TILE, UP.get(d.kind, 24), d.kind, d.variant
    # ---------- your own PNG?
    if k == "bench" and d.h > d.w:
        img = assets.load("bench_v", 0, height=H) or assets.load("bench", 0, height=H, rotate=90 if v % 2 == 0 else -90)
    else:
        img = assets.load(k, v, width=assets.WIDTH_TILES.get(k, d.w) * TILE)
    if img:
        return img, (img.get_width() - W) // 2
    # ---------- built-in drawing
    c = Canvas(W + 2 * PAD, H + up, 3)
    x, y = PAD, up
    gx = x + W / 2
    if k == "tree":
        _tree(c, x, y, W, H, v % 3)
    elif k == "bush":
        gy = y + H - 4
        c.ellipse((gx - 15, gy - 4, 30, 9), (20, 30, 20, 60))
        for dx, dy, rr, kk in ((-8, -7, 8, .8), (8, -7, 8, .8), (0, -12, 9, .85), (-8, -8, 7.5, 1), (8, -8, 7.5, 1), (0, -13, 8.5, 1.08)):
            c.circle((gx + dx, gy + dy), rr, shade((78, 150, 92), kk))
        for dx, dy in ((-7, -9), (5, -14), (9, -6)):
            c.circle((gx + dx, gy + dy), 1.7, [(250, 170, 190), (255, 236, 140)][v % 2])
    elif k == "bench":
        _bench(c, x, y, W, H, d)
    elif k == "car":
        _car(c, x, y, W, H, v % 4)
    elif k == "fountain":
        cy = y + H / 2
        c.ellipse((x + 2, y + 8, W - 4, H - 12), (176, 170, 186))
        c.ellipse((x + 2, y + 4, W - 4, H - 12), (210, 206, 218))
        c.ellipse((x + 12, y + 14, W - 24, H - 32), (112, 192, 232))
        c.ellipse((x + 22, y + 22, W - 44, H - 48), (150, 214, 244), 1.5)
        c.rect((gx - 7, cy - 26, 14, 26), (190, 185, 200), 4)
        c.ellipse((gx - 17, cy - 36, 34, 14), (206, 202, 214))
        c.ellipse((gx - 12, cy - 34, 24, 8), (130, 204, 240))
        for dx, dy in ((-9, -46), (-4, -52), (0, -55), (5, -51), (10, -45), (0, -44)):
            c.circle((gx + dx, cy + dy + 6), 2.4, (232, 246, 255))
    elif k == "pillar":
        c.rect((x + 8, y + H - 10, W - 16, 10), (176, 140, 104), 4)
        c.rect((x + 14, y - 30, W - 28, H + 8), (222, 192, 148), 6)
        c.rect((x + 14, y - 30, 9, H + 8), (240, 214, 174), 5)
        c.rect((x + 8, y - 38, W - 16, 10), (160, 120, 90), 4)
        c.circle((gx, y - 43), 6, (250, 222, 140))
    elif k == "lamp":
        gy = y + H - 2
        c.ellipse((gx - 7, gy - 3, 14, 5), (60, 56, 66))
        c.rect((gx - 1.8, gy - 46, 3.6, 46), (74, 68, 82), 1.5)
        c.circle((gx, gy - 50), 15, (255, 236, 160, 46))
        c.circle((gx, gy - 50), 7, (255, 236, 160))
        c.circle((gx, gy - 50), 4, (255, 252, 218))
    elif k == "desk":
        blk(c, x + 2, y + 6, W - 4, H - 8, (194, 144, 98), 12)
        c.rect((gx - 9, y - 18, 18, 11), (52, 60, 84), 2)
        c.rect((gx - 7, y - 16, 14, 7), (140, 210, 232), 1)
        c.rect((gx - 2, y - 7, 4, 3), (52, 60, 84))
    elif k == "labtable":
        blk(c, x + 2, y + 6, W - 4, H - 8, (152, 164, 184), 14)
        for mx in range(x + 14, x + W - 20, 36):
            c.rect((mx, y - 26, 24, 15), (50, 60, 80), 2)
            c.rect((mx + 3, y - 24, 18, 10), (130, 210, 230), 1)
    elif k == "shelf":
        blk(c, x + 2, y + 4, W - 4, H - 6, (150, 104, 70), 16, 3)
        for i, by in enumerate(range(y - 12, y + H - 12, 8)):
            c.rect((x + 6, by, W - 12, 5.5), [(212, 92, 92), (92, 152, 212), (232, 192, 92)][i % 3], 1)
    elif k == "rack":
        blk(c, x + 3, y + 4, W - 6, H - 6, (62, 66, 80), 20, 3)
        for i, by in enumerate(range(y - 16, y + H - 14, 8)):
            c.circle((x + 10, by + 3), 2, (120, 230, 140) if i % 2 else (240, 180, 90))
            c.rect((x + 15, by + 1.5, 9, 3), (96, 100, 118), 1)
    elif k == "table":
        c.ellipse((x + 2, y + H - 16, W - 4, 14), (20, 30, 20, 60))
        c.ellipse((x + 4, y + 12, W - 8, H - 20), (150, 104, 76))
        c.ellipse((x + 4, y + 4, W - 8, H - 20), (216, 168, 122))
        c.ellipse((x + 10, y + 9, W - 20, H - 32), (230, 188, 144), 1)
        c.circle((gx + 8, y + H / 2 - 4), 3, (250, 250, 244))
    else:                                                         # cabinet / anything else
        blk(c, x + 3, y + 4, W - 6, H - 6, (152, 158, 170), 18, 3)
        c.line((x + 9, y - 10), (x + 9, y + 4), (90, 94, 108), 1.2)
    spr = c.done()
    if k == "bench" and d.h > d.w and v % 2 == 1:                  # backrest on the right instead
        spr = pygame.transform.flip(spr, True, False)
    return spr, PAD


def draw_decor(surf, d, off):
    key = (d.kind, d.w, d.h, d.variant)
    if key not in _sprites:
        _sprites[key] = _make_sprite(d)
    spr, left = _sprites[key]
    surf.blit(spr, (d.col * TILE - left - off[0], (d.row + d.h) * TILE - spr.get_height() - off[1]))


_cloud = None


def draw_cloud_shadows(v, off, t, size):
    """Soft cloud shadows drifting over the outdoor map."""
    global _cloud
    if _cloud is None:
        _cloud = pygame.Surface((420, 170), pygame.SRCALPHA)
        for dx, dy, rx, ry in ((0, 40, 230, 80), (130, 0, 230, 100), (60, 70, 280, 80)):
            pygame.draw.ellipse(_cloud, (20, 30, 60, 24), (dx, dy, rx, ry))
    for i, (bx, by) in enumerate(((0, 100), (700, 520), (1300, 1100), (300, 1500), (1000, 1850))):
        x = (bx + t * 14 * (1 + i % 2 * .4)) % (size[0] + 800) - 400
        v.blit(_cloud, (x - off[0], by - off[1]))

# ====================================================================== minimap + prepare
def build_minimap(scene):
    k = max(2, min(200 // scene.cols, 130 // scene.rows))
    m = pygame.Surface((scene.cols * k, scene.rows * k))
    for r in range(scene.rows):
        for c in range(scene.cols):
            col = scene.mini_color.get((c, r), scene.mini_wall if scene.solid[r][c] else scene.mini_floor)
            pygame.draw.rect(m, col, (c * k, r * k, k, k))
    scene.mini, scene.mini_k = m, k


def prepare_world(world):
    """Pre-render every scene (called once, after the display exists)."""
    world.outdoor.surface = render_outdoor(world.outdoor, world)
    for b in world.buildings:
        for s in b.scenes:
            s.surface = render_interior(s)
    for s in world.all_scenes():
        build_minimap(s)