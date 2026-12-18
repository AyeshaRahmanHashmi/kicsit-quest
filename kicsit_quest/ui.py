"""ui.py - fonts, buttons, animated background, logo, MAIN MENU, SETUP (character + difficulty),
story pages, HUD, help and end screens."""
import math
import random
import pygame
from settings import *
import render
from characters import person_surface, draw_person, FEET_Y
from items import draw_item_icon

DIRS4 = ["down", "right", "up", "left"]


class Fonts:
    def __init__(self):
        serif, sans = "georgia,palatino,timesnewroman,serif", "verdana,dejavusans,arial"
        self.logo = pygame.font.SysFont(serif, 96, bold=True)
        self.title = pygame.font.SysFont(serif, 76, bold=True)
        self.big = pygame.font.SysFont(serif, 46, bold=True)
        self.mid = pygame.font.SysFont(sans, 24, bold=True)
        self.text = pygame.font.SysFont(sans, 18)
        self.label = pygame.font.SysFont(sans, 14, bold=True)
        self.small = pygame.font.SysFont(sans, 12, bold=True)


# ------------------------------------------------------------------ small helpers
def draw_text(surf, font, text, pos, color=C_CREAM, anchor="center", shadow=True):
    img = font.render(text, True, color)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        surf.blit(font.render(text, True, C_INK), rect.move(2, 3))
    surf.blit(img, rect)
    return rect


def draw_fancy(surf, font, text, center, fill, edge=C_INK, depth=0, depth_col=None, thick=3):
    """Big title text: outline + a 3D extrusion underneath."""
    base, rim, ext = font.render(text, True, fill), font.render(text, True, edge), font.render(text, True, depth_col or edge)
    rect = base.get_rect(center=center)
    for i in range(depth, 0, -1):
        for dx, dy in ((-thick, 0), (thick, 0), (0, thick)):
            surf.blit(rim, rect.move(dx, dy + i))
        surf.blit(ext, rect.move(0, i))
    for dx, dy in ((-thick, 0), (thick, 0), (0, -thick), (0, thick), (-thick, -thick), (thick, -thick), (-thick, thick), (thick, thick)):
        surf.blit(rim, rect.move(dx, dy))
    surf.blit(base, rect)


def draw_panel(surf, rect, alpha=225, border=C_CREAM):
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(layer, (*C_PANEL, alpha), layer.get_rect(), border_radius=20)
    pygame.draw.rect(layer, (*border, 255), layer.get_rect(), 3, border_radius=20)
    surf.blit(layer, rect)


def draw_speaker(surf, x, y, muted, color=C_CREAM):
    pygame.draw.polygon(surf, color, [(x, y - 5), (x + 6, y - 5), (x + 13, y - 11), (x + 13, y + 11), (x + 6, y + 5), (x, y + 5)])
    if muted:
        pygame.draw.line(surf, C_ACCENT2, (x + 17, y - 6), (x + 27, y + 6), 3)
        pygame.draw.line(surf, C_ACCENT2, (x + 17, y + 6), (x + 27, y - 6), 3)
    else:
        for r in (7, 13):
            pygame.draw.arc(surf, color, (x + 12 - r + 4, y - r, 2 * r, 2 * r), -0.9, 0.9, 3)


class Button:
    def __init__(self, text, center, size=(300, 54), color=C_ACCENT):
        self.text, self.color = text, color
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center

    def clicked(self, e):
        return e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos)

    def draw(self, surf, fonts, selected=False, label=None):
        r = self.rect.move(0, -4 if selected else 0)
        pygame.draw.rect(surf, C_INK, r.move(0, 6), border_radius=16)
        pygame.draw.rect(surf, self.color if selected else tuple(int(v * .86) for v in self.color), r, border_radius=16)
        pygame.draw.rect(surf, C_CREAM, r, 3, border_radius=16)
        if selected:
            pygame.draw.polygon(surf, C_INK, [(r.x + 16, r.centery - 9), (r.x + 16, r.centery + 9), (r.x + 30, r.centery)])
        draw_text(surf, fonts.mid, label or self.text, r.center, C_INK, shadow=False)


# ------------------------------------------------------------------ animated background
def _extruded(surf, kind, rect, color, depth):
    wall = render.shade(color, .62)
    for k in range(depth):
        render.shape(surf, kind, rect.move(0, -k), wall)
    top = rect.move(0, -depth)
    render.shape(surf, kind, top, color)
    render.shape(surf, kind, top.inflate(-8, -8), render.shade(color, 1.08))
    render.shape(surf, kind, top, render.shade(color, 1.25), 2)


class MenuBackground:
    """Sky, sun, drifting clouds, hills (campus skyline on the intro screen), birds and fireflies."""
    def __init__(self):
        self.t = 0.0
        rng = random.Random(3)
        self.clouds = [[rng.uniform(0, SCREEN_W), rng.uniform(30, 250), rng.uniform(14, 34), rng.uniform(.6, 1.4)] for _ in range(8)]
        self.sparks = [[rng.uniform(0, SCREEN_W), rng.uniform(0, SCREEN_H), rng.uniform(1.5, 4)] for _ in range(26)]
        self.birds = [[rng.uniform(0, SCREEN_W), rng.uniform(60, 240), rng.uniform(30, 55), rng.uniform(0, 6)] for _ in range(5)]
        self.sky = pygame.Surface((SCREEN_W, SCREEN_H))
        for y in range(SCREEN_H):
            k = y / SCREEN_H
            pygame.draw.line(self.sky, [int(C_SKY_TOP[i] * (1 - k) + C_SKY_BOT[i] * k) for i in range(3)], (0, y), (SCREEN_W, y))
        glow = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        for r in range(170, 50, -14):
            pygame.draw.circle(glow, (255, 240, 190, 16), (840, 130), r)
        pygame.draw.circle(glow, (255, 244, 205, 255), (840, 130), 50)
        self.sky.blit(glow, (0, 0))
        mk = lambda: pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.far, self.buildings, self.near = mk(), mk(), mk()
        far = [(0, SCREEN_H)] + [(x, 500 + math.sin(x * .007 + 1) * 18) for x in range(0, SCREEN_W + 20, 20)] + [(SCREEN_W, SCREEN_H)]
        pygame.draw.polygon(self.far, (150, 196, 130), far)
        for kind, rect, col in (("heart", (40, 404, 220, 140), (232, 150, 120)), ("tblock", (330, 450, 150, 90), (120, 170, 220)),
                                ("circle", (560, 472, 70, 62), (240, 196, 110)), ("square", (690, 462, 110, 70), (150, 195, 150)),
                                ("square", (850, 476, 110, 56), (170, 135, 200))):
            _extruded(self.buildings, kind, pygame.Rect(rect), col, 14)
        g = self.near
        near = [(0, SCREEN_H)] + [(x, 560 + math.sin(x * .006 + 3) * 22) for x in range(0, SCREEN_W + 20, 20)] + [(SCREEN_W, SCREEN_H)]
        pygame.draw.polygon(g, (118, 170, 104), near)
        for x in range(30, SCREEN_W, 74):                                   # little trees on the near hill
            y = 566 + math.sin(x * .006 + 3) * 22 + rng.randint(-6, 14)
            pygame.draw.rect(g, (112, 78, 56), (x - 3, y - 4, 6, 16))
            pygame.draw.circle(g, (64, 130, 84), (x, y - 12), 15)
            pygame.draw.circle(g, (90, 158, 94), (x - 4, y - 16), 9)

    def update(self, dt):
        self.t += dt
        for c in self.clouds:
            c[0] = c[0] + c[3] * 18 * dt if c[0] < SCREEN_W + 100 else -100
        for b in self.birds:
            b[0] = b[0] + b[2] * dt if b[0] < SCREEN_W + 30 else -30
        for s in self.sparks:
            s[1] -= s[2] * 10 * dt
            if s[1] < -10:
                s[1], s[0] = SCREEN_H + 10, random.uniform(0, SCREEN_W)

    def draw(self, surf, skyline=False):
        surf.blit(self.sky, (0, 0))
        for x, y, r, _ in self.clouds:
            for dx, dy, k in ((0, 0, 1), (r * .9, -r * .3, .8), (-r * .9, r * .1, .7), (r * 1.7, r * .2, .6)):
                pygame.draw.circle(surf, (255, 250, 240), (int(x + dx), int(y + dy)), int(r * k))
        surf.blit(self.far, (0, 0))
        if skyline:                                      # campus silhouette (intro screen only)
            surf.blit(self.buildings, (0, 0))
        surf.blit(self.near, (0, 0))
        for x, y, _, ph in self.birds:
            w = math.sin(self.t * 9 + ph) * 5
            pygame.draw.lines(surf, C_INK, False, [(x - 9, y - w), (x, y + 2), (x + 9, y - w)], 2)
        for x, y, s in self.sparks:
            glow = pygame.Surface((12, 12), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 240, 170, int(120 + 100 * math.sin(self.t * 3 + x))), (6, 6), int(s + 2))
            surf.blit(glow, (x, y))


def draw_logo(surf, fonts, cx, cy, t):
    bob = math.sin(t * 2) * 4
    draw_fancy(surf, fonts.logo, "KICSIT", (cx, cy + bob), C_CREAM, C_INK, depth=8, depth_col=(232, 150, 120), thick=4)
    rb = pygame.Rect(0, 0, 250, 50)
    rb.center = (cx, cy + bob + 78)
    for sgn in (-1, 1):
        x = rb.left if sgn < 0 else rb.right
        pts = [(x, rb.top + 10), (x + sgn * 38, rb.top + 10), (x + sgn * 20, rb.centery + 5), (x + sgn * 38, rb.bottom), (x, rb.bottom)]
        pygame.draw.polygon(surf, (214, 120, 70), pts)
        pygame.draw.polygon(surf, C_INK, pts, 3)
    pygame.draw.rect(surf, C_ACCENT, rb, border_radius=8)
    pygame.draw.rect(surf, C_INK, rb, 3, border_radius=8)
    draw_text(surf, fonts.big, "QUEST", rb.center, C_INK, shadow=False)


# ------------------------------------------------------------------ intro + story
def draw_intro(surf, fonts, bg):
    bg.draw(surf, skyline=True)
    draw_logo(surf, fonts, SCREEN_W // 2, 160, bg.t)
    draw_text(surf, fonts.mid, "Dr. A.Q. Khan Institute of Computer Science & Information Technology",
              (SCREEN_W // 2, 280), C_INK, shadow=False)
    run = (bg.t * 150) % (SCREEN_W + 500) - 250                      # the HOD chases a student along the hill
    who = ["ali", "sara", "hamza", "zainab"][int(bg.t * 150 // (SCREEN_W + 500)) % 4]
    draw_person(surf, who, run, 626, (1, 0), bg.t * 9, True, 2.2)
    draw_person(surf, "HOD", run - 150, 626, (1, 0), bg.t * 8, True, 2.2)
    if int(bg.t * 2) % 2 == 0:
        draw_text(surf, fonts.big, "[ Press ENTER to continue ]", (SCREEN_W // 2, 340), C_CREAM)
    draw_text(surf, fonts.small, CREDITS, (SCREEN_W // 2, SCREEN_H - 16), C_CREAM)


STORY_PAGES = 2


def draw_story(surf, fonts, bg, page):
    bg.draw(surf)
    box = pygame.Rect(50, 34, SCREEN_W - 100, 580)
    draw_panel(surf, box, 238)
    if page == 0:                                                       # ---- meet the crew
        draw_text(surf, fonts.big, "Meet the Students", (box.centerx, box.y + 44), C_ACCENT)
        for i, cid in enumerate(CHARACTER_ORDER):
            ch, x = CHARACTERS[cid], box.x + 118 + i * 229
            pygame.draw.circle(surf, tuple(int(v * .55) for v in ch["color"]), (x, box.y + 190), 70)
            spr = person_surface(cid, "down", 0, 3.4)
            surf.blit(spr, (x - spr.get_width() // 2, box.y + 245 - FEET_Y * 3.4))
            draw_text(surf, fonts.mid, ch["name"], (x, box.y + 282), ch["color"])
            for j, line in enumerate(ch["bio"]):
                draw_text(surf, fonts.label, line, (x, box.y + 318 + j * 20), C_CREAM, shadow=False)
            draw_text(surf, fonts.small, ch["perk"], (x, box.y + 394), C_ACCENT, shadow=False)
        draw_text(surf, fonts.text, "Exam week. Everyone is late. Nothing is where it should be.",
                  (box.centerx, box.y + 470), C_CREAM, shadow=False)
    else:                                                               # ---- the mission
        draw_text(surf, fonts.big, "The Mission", (box.centerx, box.y + 44), C_ACCENT)
        for i, ln in enumerate(["5 things were left scattered around campus - inside the buildings",
                                "(2 floors each!) and out on the grounds. Find them all before time runs out."]):
            draw_text(surf, fonts.text, ln, (box.centerx, box.y + 100 + i * 26), C_CREAM, shadow=False)
        for i, name in enumerate(ITEM_NAMES):
            x = box.x + 120 + i * 171
            pygame.draw.circle(surf, C_CREAM, (x, box.y + 190), 32)
            draw_item_icon(surf, name, x, box.y + 190)
            draw_text(surf, fonts.label, name, (x, box.y + 238), C_CREAM)
        draw_text(surf, fonts.mid, "Beware the faculty - they patrol indoors too!", (box.centerx, box.y + 295), C_ACCENT2, shadow=False)
        for i, key in enumerate(["HOD", "SIR", "PROF", "MAM"]):
            st, x = TEACHER_TYPES[key], box.x + 140 + i * 215
            spr = person_surface(key, "down", 0, 2.6)
            surf.blit(spr, (x - spr.get_width() // 2, box.y + 440 - FEET_Y * 2.6))
            draw_text(surf, fonts.label, f"{st['tag']} - {st['title']}", (x, box.y + 462), st["tag_color"])
        draw_text(surf, fonts.text, "P = pick up    Tab = mini-map    M = sound    H = help", (box.centerx, box.y + 525), C_CREAM, shadow=False)
    if int(bg.t * 2) % 2 == 0:
        draw_text(surf, fonts.mid, "Press ENTER to continue", (SCREEN_W // 2, SCREEN_H - 38), C_INK, shadow=False)


# ------------------------------------------------------------------ main menu
class MainMenu:
    ITEMS = [("Play", "play", C_ACCENT), ("How to Play", "help", (150, 190, 230)), ("Story", "story", (190, 160, 230)),
             ("Sound", "mute", (150, 214, 150)), ("Quit", "quit", (240, 130, 120))]

    def __init__(self):
        self.buttons = [Button(lbl, (290, 300 + i * 66), (300, 54), col) for i, (lbl, _, col) in enumerate(self.ITEMS)]
        self.sel = 0
        self.sound_rect = pygame.Rect(SCREEN_W - 80, 14, 62, 46)

    def handle(self, e):
        """Returns an action ('play', 'help', 'story', 'mute', 'quit'), 'move', or None."""
        n = len(self.buttons)
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % n
                return "move"
            if e.key in (pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % n
                return "move"
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.ITEMS[self.sel][1]
        elif e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(e.pos) and self.sel != i:
                    self.sel = i
                    return "move"
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(e.pos):
                    self.sel = i
                    return self.ITEMS[i][1]
            if self.sound_rect.collidepoint(e.pos):
                return "mute"
        return None

    def draw(self, surf, fonts, bg, char_id, muted):
        bg.draw(surf)
        draw_logo(surf, fonts, SCREEN_W // 2, 98, bg.t)
        draw_text(surf, fonts.label, "Dr. A.Q. Khan Institute of Computer Science & IT", (SCREEN_W // 2, 218), C_INK, shadow=False)
        for i, b in enumerate(self.buttons):
            b.draw(surf, fonts, i == self.sel, ("Sound: Off" if muted else "Sound: On") if self.ITEMS[i][1] == "mute" else None)
        # preview of the chosen student
        ch, panel = CHARACTERS[char_id], pygame.Rect(625, 250, 330, 360)
        draw_panel(surf, panel, 215)
        pygame.draw.circle(surf, tuple(int(v * .6) for v in ch["color"]), (panel.centerx, panel.y + 140), 96)
        d, frame = DIRS4[int(bg.t / 1.4) % 4], int(bg.t * 7) % 4
        spr = person_surface(char_id, d, frame, 5.0)
        surf.blit(spr, (panel.centerx - spr.get_width() // 2, panel.y + 250 - FEET_Y * 5.0))
        draw_text(surf, fonts.mid, ch["name"], (panel.centerx, panel.y + 286), ch["color"])
        draw_text(surf, fonts.label, ch["tagline"], (panel.centerx, panel.y + 314), C_CREAM, shadow=False)
        draw_text(surf, fonts.small, "Choose your student in  Play", (panel.centerx, panel.y + 340), C_ACCENT, shadow=False)
        pygame.draw.rect(surf, C_PANEL, self.sound_rect, border_radius=12)
        pygame.draw.rect(surf, C_CREAM, self.sound_rect, 2, border_radius=12)
        draw_speaker(surf, self.sound_rect.x + 14, self.sound_rect.centery, muted)
        draw_text(surf, fonts.small, "W/S or arrows + Enter, or use the mouse", (290, 640), C_INK, shadow=False)
        draw_text(surf, fonts.small, CREDITS, (SCREEN_W // 2, SCREEN_H - 14), C_CREAM)


# ------------------------------------------------------------------ setup: character + difficulty
class SetupScreen:
    def __init__(self):
        x0 = (SCREEN_W - (4 * 210 + 3 * 22)) // 2
        self.cards = [pygame.Rect(x0 + i * 232, 92, 210, 292) for i in range(4)]
        self.diffs = [pygame.Rect(x0 + i * 310, 434, 286, 90) for i in range(3)]
        self.start = Button("Start Game", (SCREEN_W // 2, 598), (300, 58))
        self.back = Button("Back", (150, 598), (150, 48), (150, 190, 230))
        self.ci, self.di = 0, 0

    @property
    def char_id(self):
        return CHARACTER_ORDER[self.ci]

    @property
    def difficulty(self):
        return DIFFICULTY_ORDER[self.di]

    def set(self, char_id, difficulty):
        self.ci, self.di = CHARACTER_ORDER.index(char_id), DIFFICULTY_ORDER.index(difficulty)

    def handle(self, e):
        """Returns 'start', 'back', 'move', 'click' or None."""
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                self.ci = (self.ci + (1 if k in (pygame.K_RIGHT, pygame.K_d) else -1)) % 4
                return "move"
            if k in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                self.di = (self.di + (1 if k in (pygame.K_DOWN, pygame.K_s) else -1)) % 3
                return "move"
            if k in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.di = k - pygame.K_1
                return "move"
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return "start"
            if k == pygame.K_BACKSPACE:
                return "back"
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.cards):
                if r.collidepoint(e.pos):
                    self.ci = i
                    return "click"
            for i, r in enumerate(self.diffs):
                if r.collidepoint(e.pos):
                    self.di = i
                    return "click"
            if self.start.rect.collidepoint(e.pos):
                return "start"
            if self.back.rect.collidepoint(e.pos):
                return "back"
        return None

    def draw(self, surf, fonts, bg):
        bg.draw(surf)
        veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        veil.fill((40, 30, 60, 120))
        surf.blit(veil, (0, 0))
        draw_fancy(surf, fonts.big, "Choose Your Student", (SCREEN_W // 2, 48), C_CREAM, C_INK, depth=3, thick=2)
        for i, r in enumerate(self.cards):
            cid, sel = CHARACTER_ORDER[i], i == self.ci
            ch = CHARACTERS[cid]
            card = r.move(0, -10 if sel else 0)
            pygame.draw.rect(surf, C_INK, card.move(0, 7), border_radius=18)
            pygame.draw.rect(surf, (82, 66, 88) if sel else (66, 52, 70), card, border_radius=18)
            pygame.draw.rect(surf, ch["color"] if sel else (150, 140, 156), card, 4 if sel else 2, border_radius=18)
            pygame.draw.circle(surf, tuple(int(v * (.7 if sel else .45)) for v in ch["color"]), (card.centerx, card.y + 110), 74)
            d, frame = (DIRS4[int(bg.t / 1.2) % 4], int(bg.t * 7) % 4) if sel else ("down", 0)
            spr = person_surface(cid, d, frame, 3.6)
            surf.blit(spr, (card.centerx - spr.get_width() // 2, card.y + 200 - FEET_Y * 3.6))
            draw_text(surf, fonts.mid, ch["name"], (card.centerx, card.y + 224), ch["color"] if sel else C_CREAM)
            draw_text(surf, fonts.label, ch["tagline"], (card.centerx, card.y + 250), C_CREAM, shadow=False)
            head, _, rest = ch["perk"].partition(": ")
            draw_text(surf, fonts.small, head if rest else ch["perk"], (card.centerx, card.y + 270), C_ACCENT, shadow=False)
            if rest:
                draw_text(surf, fonts.small, rest, (card.centerx, card.y + 285), C_CREAM, shadow=False)
        draw_text(surf, fonts.label, "DIFFICULTY", (SCREEN_W // 2, 412), C_CREAM)
        cols = [C_GOOD, C_ACCENT, C_ACCENT2]
        for i, r in enumerate(self.diffs):
            name, sel, cfg = DIFFICULTY_ORDER[i], i == self.di, DIFFICULTIES[DIFFICULTY_ORDER[i]]
            box = r.move(0, -4 if sel else 0)
            pygame.draw.rect(surf, C_INK, box.move(0, 6), border_radius=16)
            pygame.draw.rect(surf, cols[i] if sel else (66, 52, 70), box, border_radius=16)
            pygame.draw.rect(surf, C_CREAM if sel else cols[i], box, 3, border_radius=16)
            ink = C_INK if sel else C_CREAM
            draw_text(surf, fonts.mid, name, (box.centerx, box.y + 24), ink, shadow=False)
            m, s = divmod(cfg["time"], 60)
            draw_text(surf, fonts.label, f"{m}:{s:02d} min   |   {len(cfg['teachers'])} teachers", (box.centerx, box.y + 52), ink, shadow=False)
            rule = "Caught: GAME OVER" if cfg["hard_catch"] else f"Caught: -{cfg['penalty']} seconds"
            draw_text(surf, fonts.label, rule, (box.centerx, box.y + 72), ink, shadow=False)
        self.start.draw(surf, fonts, True)
        self.back.draw(surf, fonts, False)
        draw_text(surf, fonts.small, "A/D or arrows: student     W/S or 1-3: difficulty     Enter: start     Backspace: back",
                  (SCREEN_W // 2, 666), C_CREAM)


# ------------------------------------------------------------------ in-game
def draw_hud(surf, fonts, time_left, collected, total, difficulty, penalty_flash, location, look, muted):
    pygame.draw.rect(surf, C_PANEL, (0, 0, SCREEN_W, HUD_H))
    pygame.draw.line(surf, C_ACCENT, (0, HUD_H - 2), (SCREEN_W, HUD_H - 2), 3)
    spr = person_surface(look, "down", 0, 1.15)
    surf.blit(spr, (8, 6), (0, 0, spr.get_width(), 40))                  # little face portrait
    hot = (time_left <= 20 and int(time_left * 3) % 2 == 0) or penalty_flash > 0
    mins, secs = divmod(max(0, int(math.ceil(time_left))), 60)
    draw_text(surf, fonts.mid, f"Time {mins}:{secs:02d}", (62, HUD_H // 2), C_ACCENT2 if hot else C_CREAM, "midleft")
    if penalty_flash > 0:
        draw_text(surf, fonts.mid, "PENALTY!", (245, HUD_H // 2), C_ACCENT2, "midleft")
    draw_text(surf, fonts.mid, f"Items {collected}/{total}", (470, HUD_H // 2), C_GOOD if collected == total else C_CREAM)
    draw_text(surf, fonts.label, location, (700, HUD_H // 2), C_CREAM)
    draw_speaker(surf, SCREEN_W - 230, HUD_H // 2, muted)
    draw_text(surf, fonts.mid, difficulty, (SCREEN_W - 20, HUD_H // 2), C_ACCENT, "midright")


def draw_checklist(surf, fonts, items):
    h = 14 + 22 * len(items)
    box = pygame.Rect(10, SCREEN_H - h - 10, 410 if SHOW_ITEM_CLUES else 170, h)
    layer = pygame.Surface(box.size, pygame.SRCALPHA)
    pygame.draw.rect(layer, (*C_PANEL, 205), layer.get_rect(), border_radius=10)
    surf.blit(layer, box)
    for i, it in enumerate(items):
        label = ("[x] " if it.collected else "[ ] ") + it.name + (f"  -  {it.where}" if SHOW_ITEM_CLUES and not it.collected else "")
        draw_text(surf, fonts.label, label, (box.x + 12, box.y + 18 + i * 22), C_GOOD if it.collected else C_CREAM, "midleft", False)


def draw_minimap(surf, scene, player):
    m = scene.mini
    pos = (SCREEN_W - m.get_width() - 14, HUD_H + 12)
    pygame.draw.rect(surf, C_CREAM, (pos[0] - 4, pos[1] - 4, m.get_width() + 8, m.get_height() + 8), border_radius=8)
    surf.blit(m, pos)
    k = scene.mini_k
    px, py = pos[0] + player.rect.centerx / TILE * k, pos[1] + player.rect.centery / TILE * k
    pygame.draw.circle(surf, C_RED_CAP, (int(px), int(py)), 4)
    pygame.draw.circle(surf, C_CREAM, (int(px), int(py)), 4, 1)


def draw_hint(surf, fonts, text):
    img = fonts.label.render(text, True, C_INK)
    r = img.get_rect(midbottom=(SCREEN_W // 2, SCREEN_H - 14)).inflate(22, 12)
    pygame.draw.rect(surf, C_ACCENT, r, border_radius=10)
    pygame.draw.rect(surf, C_INK, r, 2, border_radius=10)
    surf.blit(img, img.get_rect(center=r.center))


HELP_LINES = [
    ("Goal", "Find all 5 items (some are inside buildings, up on floor 2!)\nbefore the timer hits zero."),
    ("Move", "WASD or Arrow keys.  Walk into a door or onto stairs to use it."),
    ("Pick up", "Stand near an item and press P."),
    ("Beware", "Faculty patrol inside and outside. Their yellow cone is their\neyesight - get seen and they chase you. Caught = time penalty\n(Hard: game over)."),
    ("Keys", "Tab = mini-map   M = sound   F1 = tile grid   H = help   Esc = quit"),
]


def draw_help(surf, fonts):
    box = pygame.Rect(0, 0, 800, 500)
    box.center = (SCREEN_W // 2, SCREEN_H // 2)
    draw_panel(surf, box, 245)
    draw_text(surf, fonts.big, "How to Play", (box.centerx, box.y + 48), C_ACCENT)
    y = box.y + 100
    for head, body in HELP_LINES:
        draw_text(surf, fonts.mid, head, (box.x + 36, y), C_ACCENT, "topleft", False)
        for i, line in enumerate(body.split("\n")):
            draw_text(surf, fonts.text, line, (box.x + 170, y + 4 + i * 24), C_CREAM, "topleft", False)
        y += 36 + 24 * body.count("\n") + 20
    draw_text(surf, fonts.text, "Press H or click to close", (box.centerx, box.bottom - 26), C_GOOD, shadow=False)


def draw_end_screen(surf, fonts, won, collected, total, reason, time_left, difficulty, look):
    veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    veil.fill((30, 20, 40, 170))
    surf.blit(veil, (0, 0))
    box = pygame.Rect(0, 0, 760, 340)
    box.center = (SCREEN_W // 2, SCREEN_H // 2 + 60)
    draw_panel(surf, box, 245)
    draw_text(surf, fonts.title, "YOU WIN!" if won else "GAME OVER", (box.centerx, box.y + 75), C_GOOD if won else C_ACCENT2)
    draw_text(surf, fonts.mid, reason, (box.centerx, box.y + 150), C_CREAM, shadow=False)
    draw_text(surf, fonts.text, f"Items {collected}/{total}   |   Time left {max(0, int(time_left))}s   |   {difficulty}",
              (box.centerx, box.y + 195), C_CREAM, shadow=False)
    draw_person(surf, look, box.x + 80, box.y + 250, (0, 1), 0, False, 2.2)
    draw_person(surf, "HOD", box.right - 80, box.y + 250, (0, -1) if won else (-1, 0), 0, False, 2.2)
    draw_text(surf, fonts.text, "Enter = play again    Space = menu    Esc = quit", (box.centerx, box.bottom - 30), C_ACCENT, shadow=False)