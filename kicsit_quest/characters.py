"""characters.py - smooth 'chibi' people (students AND teachers).

Each person is drawn procedurally for 3 directions (down / up / right; left is
the mirrored right) and 4 walk frames, then cached.  To add a character just add
a dictionary to LOOKS - no images needed.
"""
import math
import pygame
from canvas import Canvas

U_W, U_H = 36, 48          # sprite size in drawing units
FEET_Y = 44                # y of the soles inside the sprite
INK = (58, 46, 56)
WHITE = (255, 252, 244)

# skin hair hair_style(short|long|ponytail|bun) top top2 bottom shoes
# optional: cap phones hood pack glasses shirt tie scarf mustache beard tie_hair
LOOKS = {
    "ali":    dict(skin=(244, 208, 176), hair=(52, 42, 46), hair_style="short", top=(86, 120, 196), top2=(66, 96, 166),
                   bottom=(62, 70, 104), shoes=(245, 245, 245), cap=(224, 66, 66)),
    "sara":   dict(skin=(236, 196, 166), hair=(70, 42, 38), hair_style="ponytail", tie_hair=(250, 200, 70),
                   top=(72, 176, 164), top2=(250, 226, 160), bottom=(76, 76, 118), shoes=(210, 96, 120)),
    "hamza":  dict(skin=(214, 172, 138), hair=(34, 30, 38), hair_style="short", top=(92, 164, 100), top2=(66, 126, 76),
                   bottom=(72, 80, 100), shoes=(70, 70, 82), phones=(252, 204, 92), hood=True),
    "zainab": dict(skin=(242, 204, 176), hair=(96, 56, 36), hair_style="bun", top=(248, 198, 88), top2=(232, 150, 72),
                   bottom=(84, 94, 134), shoes=(250, 250, 250), pack=(176, 104, 200)),
    "HOD":    dict(skin=(234, 192, 162), hair=(58, 48, 48), hair_style="short", top=(70, 82, 140), top2=(52, 62, 112),
                   bottom=(52, 54, 76), shoes=(40, 36, 44), shirt=True, tie=(214, 64, 64), glasses=True, mustache=True),
    "SIR":    dict(skin=(214, 172, 138), hair=(38, 32, 36), hair_style="short", top=(102, 138, 100), top2=(76, 108, 78),
                   bottom=(62, 62, 70), shoes=(48, 40, 40), shirt=True, tie=(90, 150, 170), glasses=True),
    "PROF":   dict(skin=(232, 194, 166), hair=(176, 176, 182), hair_style="short", top=(142, 92, 92), top2=(110, 68, 72),
                   bottom=(60, 52, 56), shoes=(40, 36, 40), shirt=True, tie=(240, 200, 96), glasses=True, beard=(186, 186, 190)),
    "MAM":    dict(skin=(238, 200, 172), hair=(74, 46, 38), hair_style="long", top=(124, 94, 156), top2=(98, 70, 130),
                   bottom=(70, 60, 90), shoes=(70, 50, 70), scarf=(252, 232, 206), glasses=True),
}
_cache = {}


def dark(col, k=0.75):
    return tuple(int(v * k) for v in col)


def dome(cx, cy, rx, ry, n=22):
    """Points of the upper half of an ellipse (used for caps)."""
    return [(cx + rx * math.cos(math.pi + math.pi * i / n), cy + ry * math.sin(math.pi + math.pi * i / n)) for i in range(n + 1)]


def dir_name(fx, fy):
    if abs(fy) > abs(fx):
        return "down" if fy > 0 else "up"
    return "right" if fx >= 0 else "left"


def person_surface(look, d="down", frame=0, scale=1.0):
    key = (look, d, frame % 4, round(scale, 2))
    if key not in _cache:
        base = _render(LOOKS[look], "right" if d == "left" else d, frame % 4, scale)
        _cache[key] = pygame.transform.flip(base, True, False) if d == "left" else base
    return _cache[key]


def draw_person(surf, look, x, y, facing, walk_t=0.0, moving=False, scale=1.0):
    """(x, y) = centre of the character's 22px collision box (feet end up at y + 12)."""
    spr = person_surface(look, dir_name(facing[0], facing[1]), int(walk_t) % 4 if moving else 0, scale)
    surf.blit(spr, (round(x - spr.get_width() / 2), round(y + 12 - FEET_Y * scale)))


def _render(L, d, frame, scale):
    c = Canvas(U_W, U_H, max(4, math.ceil(2 * scale)))
    a = (0, 1, 0, -1)[frame]
    lift_l, lift_r, bob = max(a, 0) * 2.6, max(-a, 0) * 2.6, -abs(a) * 1.0
    skin, hair, top, top2, bottom, shoes = L["skin"], L["hair"], L["top"], L["top2"], L["bottom"], L["shoes"]
    style, cap, phones = L.get("hair_style", "short"), L.get("cap"), L.get("phones")
    side, back = d == "right", d == "up"
    c.ellipse((7, 41, 22, 6), (30, 24, 40, 70))                           # ground shadow

    # ---- things behind the body
    if style == "long":
        c.rect((7 if not side else 6.6, 10 + bob, 22 if not side else 11, 24), hair, 9)
    if style == "ponytail":
        if d == "down":
            c.ellipse((25, 10 + bob, 6.5, 12), hair)
        elif side:
            c.ellipse((2.2, 9 + bob, 8, 14), hair)
    if side and L.get("pack"):
        c.rect((7, 25 + bob, 7.5, 12), L["pack"], 3)
    if L.get("hood") and not side:
        c.ellipse((11, 22 + bob, 14, 6), top2)

    # ---- legs
    if side:
        sw = a * 2.8
        for x, col in ((15.2 - sw, dark(bottom)), (15.2 + sw, bottom)):
            c.rect((x, 35, 5, 8.5), col, 2)
            c.rect((x - 0.6, 41, 7.8, 3.4), shoes, 1.7)
    else:
        for x, lf in ((12.5, lift_l), (18.5, lift_r)):
            c.rect((x, 35 - lf, 5, 8.5), bottom, 2)
            c.rect((x - 1, 41 - lf, 7, 3.4), shoes, 1.7)

    # ---- back arm (side view), body, arms
    if side:
        c.rect((15.2 + a * 2.4, 25.5 + bob, 4, 9.5), dark(top2), 2)
        c.rect((12, 24.5 + bob, 12, 12.5), top, 5)
        c.rect((12, 33.5 + bob, 12, 3.5), top2, 2.5)
    else:
        c.rect((11.5, 24.5 + bob, 13, 12.5), top, 5)
        c.rect((11.5, 33.5 + bob, 13, 3.5), top2, 2.5)
        if back and L.get("pack"):
            c.rect((10.5, 25 + bob, 15, 12.5), L["pack"], 5)
            c.rect((10.5, 31 + bob, 15, 2), dark(L["pack"]), 1)
        if d == "down":
            if L.get("shirt"):
                c.poly([(14.4, 24.5 + bob), (21.6, 24.5 + bob), (18, 30.5 + bob)], WHITE)
                if L.get("tie"):
                    c.poly([(17.2, 25.5 + bob), (18.8, 25.5 + bob), (19.6, 33 + bob), (18, 34.5 + bob), (16.4, 33 + bob)], L["tie"])
                c.line((14.4, 24.5 + bob), (17, 33 + bob), dark(top, .7), .8)
                c.line((21.6, 24.5 + bob), (19, 33 + bob), dark(top, .7), .8)
            else:
                c.ellipse((15.5, 23.2 + bob, 5, 3.4), skin)
            if L.get("scarf"):
                c.ellipse((13, 23 + bob, 10, 4.6), L["scarf"])
                c.circle((18, 27 + bob), 1.6, dark(L["scarf"], .85))
            if L.get("pack"):
                for x in (13, 21.2):
                    c.rect((x, 24.5 + bob, 1.9, 11), dark(L["pack"]), .8)
    if not side:                                                           # arms
        for x, dy, hx in ((7.3, -lift_r * 0.5, 9.2), (25, -lift_l * 0.5, 26.9)):
            c.rect((x, 25.2 + bob + dy, 3.8, 9), top2, 2)
            c.circle((hx, 34.4 + bob + dy), 1.9, skin)
    else:
        c.rect((15.2 - a * 2.4, 25.5 + bob, 4, 9.5), top2, 2)
        c.circle((17.2 - a * 2.4, 35 + bob), 1.9, skin)

    # ---- head
    hx = 17.5 if side else 18
    if back:
        c.circle((18, 15 + bob), 10.9, hair)
        if style == "long":
            c.rect((7.2, 12 + bob, 21.6, 22), hair, 8)
        if style == "ponytail":
            c.rect((15.3, 17 + bob, 5.4, 16), hair, 2.6)
            c.rect((15, 17 + bob, 6, 1.8), L.get("tie_hair", hair), .8)
    else:
        c.circle((hx, 14.7 + bob), 10.9, hair)
        if side:
            c.ellipse((10.6, 12.2 + bob, 18, 14.3), skin)
        else:
            c.ellipse((7.7, 12.2 + bob, 20.6, 14.3), skin)
        if L.get("beard"):
            c.poly([(11, 20 + bob), (25, 20 + bob), (23.2, 27 + bob), (18, 29 + bob), (12.8, 27 + bob)] if not side else
                   [(16, 20 + bob), (27.4, 20.6 + bob), (26, 26.6 + bob), (20, 28.4 + bob), (15, 24 + bob)], L["beard"])
        # bangs
        if side:
            c.poly([(12, 12.8 + bob), (16, 11 + bob), (21, 13 + bob), (25.2, 11.4 + bob), (27.4, 14.2 + bob), (26, 9.4 + bob), (12, 9.4 + bob)], hair)
        else:
            c.poly([(9.3, 13.6 + bob), (12.5, 11 + bob), (15.5, 13.4 + bob), (18.5, 10.8 + bob), (21.8, 13.6 + bob),
                    (24.8, 11 + bob), (26.7, 13.6 + bob), (26.7, 8 + bob), (9.3, 8 + bob)], hair)
        # face
        if side:
            ex, bx = 22.2, 23.4
            c.circle((15.4, 17.4 + bob), 1.8, dark(skin, .93))                    # ear
            c.ellipse((ex, 15.5 + bob, 2.5, 3.6), INK)
            c.circle((ex + .9, 16.2 + bob), .6, WHITE)
            c.circle((28.4, 18 + bob), 1.2, dark(skin, .96))                      # nose
            c.ellipse((bx, 19.4 + bob, 3.6, 2.2), (255, 140, 150, 110))
            c.line((24.6, 21.4 + bob), (26.6, 21.2 + bob), (150, 70, 70), .7)
            if L.get("mustache"):
                c.ellipse((23.4, 19.6 + bob, 5.4, 1.9), dark(hair, .85))
            if L.get("glasses"):
                c.circle((ex + 1.2, 17.3 + bob), 3, INK, .8)
                c.line((19.4, 17.2 + bob), (14.6, 16.8 + bob), INK, .7)
        else:
            for x in (13, 20.5):
                c.ellipse((x, 15.5 + bob, 2.5, 3.6), INK)
                c.circle((x + .9, 16.2 + bob), .6, WHITE)
            for x in (10.2, 22.2):
                c.ellipse((x, 19.6 + bob, 3.6, 2.2), (255, 140, 150, 110))
            if not L.get("beard"):
                c.arc((16.3, 19.2 + bob, 3.4, 2.6), math.pi, 2 * math.pi, (150, 70, 70), .7)
            if L.get("mustache"):
                c.ellipse((14.6, 19.3 + bob, 6.8, 1.9), dark(hair, .85))
            if L.get("glasses"):
                c.circle((14.3, 17.3 + bob), 3.1, INK, .8)
                c.circle((21.7, 17.3 + bob), 3.1, INK, .8)
                c.line((17.3, 17.2 + bob), (18.7, 17.2 + bob), INK, .8)

    # ---- hair / hat extras on top
    if style == "bun":
        c.circle(((14.2 if side else 18), 4.4 + bob), 4.3, hair)
    if style == "ponytail" and not back:
        c.rect(((24.6, 10.4 + bob, 2.2, 2.6) if d == "down" else (5.8, 12 + bob, 2.4, 2.6)), L.get("tie_hair", hair), .8)
    if cap:
        cx = 17.5 if side else 18
        c.poly(dome(cx, 12.4 + bob, 10.9, 9.6), cap)
        c.circle((cx, 2.9 + bob), 1.3, dark(cap, .8))
        if d == "down":
            c.ellipse((9.2, 10.6 + bob, 17.6, 4.8), dark(cap, .78))
            c.circle((18, 8 + bob), 1.5, WHITE)
        elif side:
            c.ellipse((19.2, 10.8 + bob, 12.6, 3.8), dark(cap, .78))
        else:
            c.rect((7.4, 10.6 + bob, 21.2, 2.2), dark(cap, .82), 1)
    if phones:
        for g in (0, .5, 1.0):
            c.arc((7 + g, 3.6 + bob + g, 22 - 2 * g, 20 - g), 0, math.pi, phones, 1.6)
        if side:
            c.rect((13.4, 13 + bob, 5, 8), phones, 2.2)
        else:
            c.rect((5.4, 13 + bob, 4.4, 8), phones, 2.2)
            c.rect((26.2, 13 + bob, 4.4, 8), phones, 2.2)
    return c.done((round(U_W * scale), round(U_H * scale)))