"""KICSIT Quest v3 - main.py   (run:  python main.py)

Flow:  intro -> story (2 pages) -> MAIN MENU -> SETUP (character + difficulty) -> playing -> win / lose
The player lives in a Scene (outdoor campus or one floor of a building).
A Camera follows the player; only the current scene is ever drawn.
"""
import json
import os
import random
import sys
import pygame

pygame.mixer.pre_init(22050, -16, 1, 512)          # must happen before pygame.init()

from settings import *
import assets
import campus
import render
import ui
from camera import Camera
from player import Player
from teacher import Teacher
from items import spawn_items
from sounds import Sounds

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), SAVE_FILE)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(f"{TITLE} {VERSION}")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.view = pygame.Surface((VIEW_W, VIEW_H))
        self.clock = pygame.time.Clock()
        self.fonts = ui.Fonts()
        self.loading("Loading campus...")
        self.world = campus.build_world()
        render.prepare_world(self.world)
        self.loading("Composing music...")
        self.snd = Sounds()
        self.bg, self.menu, self.setup = ui.MenuBackground(), ui.MainMenu(), ui.SetupScreen()
        self.char_id, self.difficulty = "ali", "Easy"
        self.load_save()
        self.player, self.cam = Player(self.char_id), Camera()
        self.state, self.page, self.show_help, self.show_map, self.show_grid = "intro", 0, False, True, False
        self.t = self.fade = 0.0
        self.items, self.teachers = [], []
        self.time_left = self.penalty_flash = 0.0
        self.last_sec = 99
        self.end_reason = ""
        self.set_state("intro")

    # ------------------------------------------------------------ helpers
    def loading(self, text):
        self.screen.fill(C_PANEL)
        ui.draw_text(self.screen, self.fonts.big, TITLE, (SCREEN_W // 2, SCREEN_H // 2 - 40), C_CREAM)
        ui.draw_text(self.screen, self.fonts.text, text, (SCREEN_W // 2, SCREEN_H // 2 + 30), C_ACCENT, shadow=False)
        pygame.display.flip()
        pygame.event.pump()

    def load_save(self):
        try:
            with open(SAVE_PATH) as f:
                data = json.load(f)
            if data.get("char") in CHARACTERS:
                self.char_id = data["char"]
            if data.get("difficulty") in DIFFICULTIES:
                self.difficulty = data["difficulty"]
            self.snd.muted = bool(data.get("muted", False))
        except (OSError, ValueError):
            pass
        self.setup.set(self.char_id, self.difficulty)

    def save(self):
        try:
            with open(SAVE_PATH, "w") as f:
                json.dump({"char": self.char_id, "difficulty": self.difficulty, "muted": self.snd.muted}, f)
        except OSError:
            pass                                                # read-only folder: just skip saving

    def set_state(self, state):
        self.state = state
        self.snd.music({"playing": "game", "win": None, "lose": None}.get(state, "menu"))

    @property
    def cfg(self):
        return DIFFICULTIES[self.difficulty]

    # ------------------------------------------------------------ new game
    def new_game(self):
        self.char_id, self.difficulty = self.setup.char_id, self.setup.difficulty
        self.save()
        self.player.set_character(self.char_id)
        self.items = spawn_items(self.world)
        self.player.place(self.world.outdoor, self.world.spawn)
        self.player.invuln = 0.0
        self.teachers = self.make_teachers()
        self.cam.snap(self.player.rect.center, self.player.scene.size_px)
        self.time_left, self.penalty_flash, self.last_sec = float(self.cfg["time"]), 0.0, 99
        self.show_help, self.fade = False, FADE_TIME
        self.set_state("playing")

    def make_teachers(self):
        """Alternate: outdoors, indoors, outdoors... never close to the spawn point."""
        w, out, found = self.world, self.world.outdoor, []
        interiors = [s for b in w.buildings for s in b.scenes]
        for i, kind in enumerate(self.cfg["teachers"]):
            if i % 2 == 0:
                tile = random.choice([t for t in out.floor if abs(t[0] - w.spawn[0]) + abs(t[1] - w.spawn[1]) > 14])
                found.append(Teacher(kind, out, tile, self.cfg))
            else:
                scene = random.choice(interiors)
                found.append(Teacher(kind, scene, random.choice(scene.floor), self.cfg))
        return found

    def collected(self):
        return sum(i.collected for i in self.items)

    def nearest_item(self):
        p = self.player
        near = [i for i in self.items if not i.collected and i.scene is p.scene and p.pos.distance_to(i.rect.center) <= p.reach]
        return min(near, key=lambda i: p.pos.distance_to(i.rect.center)) if near else None

    def finish(self, won, reason):
        self.end_reason = reason
        self.set_state("win" if won else "lose")
        self.snd.play("win" if won else "lose")

    # ------------------------------------------------------------ events
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.quit()
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.quit()
            if e.key == pygame.K_m:
                self.snd.toggle_mute()
                self.save()
                return
            if e.key == pygame.K_h and self.state in ("menu", "setup", "playing"):
                self.show_help = not self.show_help
                return
        if self.show_help:
            if e.type == pygame.MOUSEBUTTONDOWN:
                self.show_help = False
            return
        enter = e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        key = e.key if e.type == pygame.KEYDOWN else None
        if self.state == "intro":
            if enter:
                self.snd.play("click")
                self.state, self.page = "story", 0
        elif self.state == "story":
            if enter:
                self.snd.play("click")
                self.page += 1
                if self.page >= ui.STORY_PAGES:
                    self.state = "menu"
            elif key == pygame.K_BACKSPACE and self.page > 0:
                self.page -= 1
        elif self.state == "menu":
            act = self.menu.handle(e)
            if act:
                self.snd.play("move" if act == "move" else "click")
            if act == "play":
                self.setup.set(self.char_id, self.difficulty)
                self.state = "setup"
            elif act == "help":
                self.show_help = True
            elif act == "story":
                self.state, self.page = "story", 0
            elif act == "mute":
                self.snd.toggle_mute()
                self.save()
            elif act == "quit":
                self.quit()
        elif self.state == "setup":
            act = self.setup.handle(e)
            if act in ("move", "click"):
                self.snd.play(act)
            elif act == "start":
                self.snd.play("click")
                self.new_game()
            elif act == "back":
                self.snd.play("click")
                self.state = "menu"
        elif self.state == "playing":
            if key == pygame.K_p and (it := self.nearest_item()):
                it.collected = True
                self.snd.play("pickup")
                if self.collected() == len(self.items):
                    self.finish(True, "Everything found. Exam saved!")
            elif key == pygame.K_TAB:
                self.show_map = not self.show_map
            elif key == pygame.K_F1:
                self.show_grid = not self.show_grid
        elif self.state in ("win", "lose"):
            if enter or key == pygame.K_r:
                self.snd.play("click")
                self.new_game()
            elif key == pygame.K_SPACE:
                self.snd.play("click")
                self.set_state("menu")

    # ------------------------------------------------------------ update
    def update(self, dt):
        self.t += dt
        self.fade = max(0.0, self.fade - dt)
        if self.state in ("intro", "story", "menu", "setup"):
            self.bg.update(dt)
            return
        if self.state != "playing" or self.show_help:
            return
        p = self.player
        p.update(dt, pygame.key.get_pressed())
        self.snd.footsteps(dt, p.moving, p.scene is not self.world.outdoor)
        portal = p.check_portal()
        if portal:                                             # went through a door / stairs
            self.snd.play(portal)
            self.cam.snap(p.rect.center, p.scene.size_px)
            self.fade = FADE_TIME
        caught = [t for t in self.teachers if t.update(dt, p)]
        for t in self.teachers:
            if t.spotted_now and t.scene is p.scene:
                self.snd.play("spot")
        self.cam.follow(p.rect.center, p.scene.size_px, dt)
        self.time_left -= dt
        self.penalty_flash = max(0.0, self.penalty_flash - dt)
        sec = int(self.time_left) + 1
        if self.time_left <= 10 and sec != self.last_sec:      # countdown ticks
            self.snd.play("tick")
        self.last_sec = sec
        if caught:
            t = caught[0]
            t.scold(random.choice(t.style["catch"]).format(look=p.cfg["look"]))
            self.snd.play("caught")
            if self.cfg["hard_catch"]:
                self.finish(False, "Caught! No second chances.")
                return
            self.time_left -= self.cfg["penalty"]
            self.penalty_flash = 1.5
            p.place(self.world.outdoor, self.world.spawn)      # marched back to the gate
            p.invuln = INVULN_AFTER_CATCH
            self.cam.snap(p.rect.center, p.scene.size_px)
            self.fade = FADE_TIME
        if self.time_left <= 0:
            self.time_left = 0
            self.finish(False, "Time's up! The exam has started.")

    # ------------------------------------------------------------ drawing
    def draw_world(self):
        v, p, scene = self.view, self.player, self.player.scene
        off = self.cam.offset
        v.fill(C_VOID)
        v.blit(scene.surface, (-off[0], -off[1]))
        if scene is self.world.outdoor:
            render.draw_cloud_shadows(v, off, self.t, scene.size_px)
        if self.show_grid:
            self.draw_grid(v, scene, off)
        here = [t for t in self.teachers if t.scene is scene]
        cones = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        for t in here:                                          # vision cones under everyone
            col = (255, 90, 80, 90) if t.state == "chase" else (255, 230, 120, 75)
            pts = t.cone_points(off)
            pygame.draw.polygon(cones, col, pts)
            pygame.draw.polygon(cones, (*col[:3], 150), pts, 2)
        v.blit(cones, (0, 0))
        view_rect = pygame.Rect(off, (VIEW_W, VIEW_H)).inflate(200, 240)
        drawables = [(d.sort_y if d.kind != "bush" else d.sort_y - 8, lambda d=d: render.draw_decor(v, d, off))
                     for d in scene.decor if d.rect.colliderect(view_rect)]
        drawables += [(i.rect.bottom, lambda i=i: i.draw(v, self.t, self.fonts.small, off))
                      for i in self.items if not i.collected and i.scene is scene]
        drawables += [(t.rect.bottom, lambda t=t: t.draw(v, self.t, self.fonts.label, self.fonts.small, off)) for t in here]
        drawables.append((p.rect.bottom, lambda: p.draw(v, self.t, off)))
        for _, fn in sorted(drawables, key=lambda d: d[0]):     # back-to-front = natural overlap
            fn()
        for t in here:
            t.draw_dialogue(v, self.fonts.label, off)
        self.screen.blit(v, (0, HUD_H))

    def draw_grid(self, v, scene, off):
        """F1 map-making helper: tile lines, coordinates every 4 tiles, optional reference image."""
        ref = assets.load("campus_reference") if scene is self.world.outdoor else None
        if ref:
            img = pygame.transform.smoothscale(ref, scene.size_px)
            img.set_alpha(110)
            v.blit(img, (-off[0], -off[1]))
        for c in range(off[0] // TILE, (off[0] + VIEW_W) // TILE + 2):
            pygame.draw.line(v, (255, 255, 255), (c * TILE - off[0], 0), (c * TILE - off[0], VIEW_H), 2 if c % 4 == 0 else 1)
        for r in range(off[1] // TILE, (off[1] + VIEW_H) // TILE + 2):
            pygame.draw.line(v, (255, 255, 255), (0, r * TILE - off[1]), (VIEW_W, r * TILE - off[1]), 2 if r % 4 == 0 else 1)
        for c in range(off[0] // TILE, (off[0] + VIEW_W) // TILE + 2):
            for r in range(off[1] // TILE, (off[1] + VIEW_H) // TILE + 2):
                if c % 4 == 0 and r % 4 == 0:
                    v.blit(self.fonts.small.render(f"{c},{r}", True, (40, 30, 60)), (c * TILE - off[0] + 3, r * TILE - off[1] + 3))

    def draw(self):
        s, f = self.screen, self.fonts
        if self.state == "intro":
            ui.draw_intro(s, f, self.bg)
        elif self.state == "story":
            ui.draw_story(s, f, self.bg, self.page)
        elif self.state == "menu":
            self.menu.draw(s, f, self.bg, self.char_id, self.snd.muted)
        elif self.state == "setup":
            self.setup.draw(s, f, self.bg)
        else:
            s.fill(C_PANEL)
            self.draw_world()
            if self.show_map:
                ui.draw_minimap(s, self.player.scene, self.player)
            ui.draw_hud(s, f, self.time_left, self.collected(), len(self.items), self.difficulty,
                        self.penalty_flash, self.player.scene.title, self.char_id, self.snd.muted)
            ui.draw_checklist(s, f, self.items)
            near = self.nearest_item()
            if self.state == "playing" and near:
                ui.draw_hint(s, f, f"Press P to pick up the {near.name}")
            if self.fade > 0:
                veil = pygame.Surface((VIEW_W, VIEW_H))
                veil.set_alpha(int(255 * self.fade / FADE_TIME))
                s.blit(veil, (0, HUD_H))
            if self.state in ("win", "lose"):
                ui.draw_end_screen(s, f, self.state == "win", self.collected(), len(self.items), self.end_reason,
                                   self.time_left, self.difficulty, self.char_id)
        if self.show_help:
            ui.draw_help(s, f)
        pygame.display.flip()

    # ------------------------------------------------------------ loop
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)       # seconds since last frame (capped)
            for e in pygame.event.get():
                self.handle_event(e)
            self.update(dt)
            self.draw()

    @staticmethod
    def quit():
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()