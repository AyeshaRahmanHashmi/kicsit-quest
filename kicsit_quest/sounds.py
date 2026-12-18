"""sounds.py - all audio, generated in code (no sound files needed!).

  effects: click move pickup step_grass step_wood door stairs spot caught win lose tick
  music  : music_menu  music_game

If the computer has no audio device the game simply runs silently.
"""
import math
import random
from array import array
import pygame
from settings import *


RATE = 22050
TWO_PI = 2 * math.pi


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------------ tiny synth
def note(freq, dur, vol=0.4, kind="sine", attack=0.004, decay=3.0, release=0.0):
    """One note as a list of floats.  decay = how fast it fades (bigger = shorter)."""
    n, w, out = int(dur * RATE), TWO_PI * freq / RATE, []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / attack) * math.exp(-decay * t)
        if release and t > dur - release:
            env *= max(0.0, (dur - t) / release)
        ph = w * i
        if kind == "sine":
            s = math.sin(ph)
        elif kind == "pluck":
            s = math.sin(ph) + 0.4 * math.sin(2 * ph) * math.exp(-5 * t) + 0.12 * math.sin(3 * ph)
        elif kind == "square":
            s = 0.45 if math.sin(ph) > 0 else -0.45
        elif kind == "tri":
            s = 2 / math.pi * math.asin(math.sin(ph))
        else:
            s = (ph / math.pi) % 2 - 1                      # saw
        out.append(s * env * vol)
    return out


def sweep(f0, f1, dur, vol=0.4, kind="saw", decay=2.0):
    n, ph, out = int(dur * RATE), 0.0, []
    for i in range(n):
        t = i / n
        ph += TWO_PI * (f0 + (f1 - f0) * t) / RATE
        s = math.sin(ph) if kind == "sine" else ((ph / math.pi) % 2 - 1) * 0.6
        out.append(s * vol * math.exp(-decay * t * dur) * min(1, i / 100))
    return out


def noise(dur, vol=0.3, decay=40.0, smooth=0.5, seed=1):
    rng, n, last, out = random.Random(seed), int(dur * RATE), 0.0, []
    for i in range(n):
        last += (rng.uniform(-1, 1) - last) * smooth       # smaller smooth = duller sound
        out.append(last * vol * math.exp(-decay * i / RATE))
    return out


def mix(buf, wave, start=0.0, gain=1.0):
    s = int(start * RATE)
    for i, v in enumerate(wave):
        if s + i >= len(buf):
            break
        buf[s + i] += v * gain


def silence(dur):
    return [0.0] * int(dur * RATE)


def seq(*parts):
    """parts = (start_seconds, wave) ... -> one wave."""
    total = max(s + len(w) / RATE for s, w in parts)
    buf = silence(total)
    for s, w in parts:
        mix(buf, w, s)
    return buf


# ------------------------------------------------------------------ the sound effects
def build_sfx():
    s = {}
    s["click"] = seq((0, note(880, .07, .45, "tri", decay=30)), (.035, note(1320, .08, .35, "tri", decay=30)))
    s["move"] = note(660, .05, .22, "sine", decay=50)
    s["pickup"] = seq(*[(i * .07, note(f, .35, .4, "pluck", decay=7)) for i, f in enumerate((659.3, 784, 1046.5, 1318.5))])
    s["step_grass"] = [noise(.07, .28, 55, .35, seed=k) for k in (1, 2, 3)]
    s["step_wood"] = [seq((0, noise(.05, .22, 70, .7, seed=k)), (0, note(170 + 12 * k, .07, .3, "sine", decay=45))) for k in (4, 5, 6)]
    s["door"] = seq((0, note(330, .22, .4, "tri", decay=14)), (.09, note(247, .3, .4, "tri", decay=12)), (0, noise(.12, .12, 25, .15, seed=9)))
    s["stairs"] = seq(*[(i * .08, note(f, .12, .3, "tri", decay=16)) for i, f in enumerate((392, 440, 494, 523))])
    s["spot"] = seq(*[(i * .09, note(f, .09, .3, "square", decay=10)) for i, f in enumerate((740, 988, 740, 988))])
    s["caught"] = seq((0, sweep(520, 90, .6, .4, "saw", 2.5)), (0, noise(.15, .25, 14, .3, seed=11)))
    s["win"] = seq(*([(i * .12, note(f, .3, .4, "pluck", decay=6)) for i, f in enumerate((523.3, 659.3, 784, 1046.5))]
                     + [(.55, note(f, 1.4, .22, "sine", decay=2.2)) for f in (523.3, 659.3, 784, 1046.5)]))
    s["lose"] = seq(*[(i * .26, note(f, .7, .35, "sine", decay=3.2)) for i, f in enumerate((392, 349.2, 329.6, 261.6))])
    s["tick"] = note(1400, .035, .3, "square", decay=70)
    return s


# ------------------------------------------------------------------ the music (cozy chord loops)
def build_music(kind):
    """kind 'menu' = calm,  'game' = a bit busier.  Returns a list of floats (one seamless loop)."""
    rng = random.Random(5 if kind == "menu" else 8)
    bpm = 84 if kind == "menu" else 112
    beat = 60.0 / bpm
    chords = ([(60, (0, 4, 7)), (57, (0, 3, 7)), (53, (0, 4, 7)), (55, (0, 4, 7))] if kind == "menu" else
              [(57, (0, 3, 7)), (53, (0, 4, 7)), (60, (0, 4, 7)), (55, (0, 4, 7))])
    bars = 8
    buf = silence(bars * 4 * beat)
    cache = {}

    def cached(key, fn):
        if key not in cache:
            cache[key] = fn()
        return cache[key]

    scale = [0, 2, 4, 7, 9]                                       # pentatonic for the melody
    for bar in range(bars):
        root, tones = chords[bar % 4]
        t0 = bar * 4 * beat
        for semis in tones:                                       # soft pad
            f = midi(root + 12 + semis)
            mix(buf, cached(("pad", f), lambda f=f: note(f, 4 * beat, .07, "sine", .35, 0.0, .35)), t0)
        b = midi(root - 12)                                       # bass
        for k in ((0, 2) if kind == "menu" else (0, 1, 2, 3)):
            mix(buf, cached(("bass", b, k), lambda: note(b if k % 2 == 0 else b * 1.5, beat * .9, .2, "sine", .01, 3.5)), t0 + k * beat)
        pattern = (0, 1, 2, 1, 0, 1, 2, 1) if kind == "menu" else (0, 2, 1, 2, 0, 2, 1, 2)
        for k, idx in enumerate(pattern):                         # arpeggio on 8th notes
            f = midi(root + 12 + tones[idx % 3] + (12 if k % 4 == 3 else 0))
            mix(buf, cached(("arp", f), lambda f=f: note(f, beat * .9, .13, "pluck", .004, 5.0)), t0 + k * beat / 2)
        if bar % 2 == 1 or kind == "game":                        # a sparse melody
            pos = 0.0
            while pos < 3.5:
                length = rng.choice((1, 1, 1.5, 2))
                if rng.random() < .75:
                    f = midi(72 + rng.choice(scale) + (0 if kind == "menu" else -12))
                    mix(buf, cached(("mel", f, length), lambda f=f, l=length: note(f, l * beat, .12, "tri", .01, 2.8)), t0 + pos * beat)
                pos += length
        if kind == "game":                                        # light shaker + soft kick
            for k in range(8):
                mix(buf, cached(("shake", k % 2), lambda k=k: noise(.04, .09 + .04 * (k % 2), 70, .8, seed=20 + k % 2)), t0 + k * beat / 2 + (beat / 4 if k % 2 else 0))
            for k in (0, 2):
                mix(buf, cached(("kick",), lambda: sweep(130, 45, .16, .3, "sine", 9)), t0 + k * beat)
    return buf


# ------------------------------------------------------------------ the manager used by main.py
class Sounds:
    def __init__(self):
        global RATE
        self.ok, self.muted, self.cur, self.chan = False, False, None, None
        self.sfx, self.music_tracks, self.step_t = {}, {}, 0.0
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            self.rate, self.fmt, self.channels = pygame.mixer.get_init()
            if self.fmt != -16:
                return
            pygame.mixer.set_num_channels(16)
            self.ok = True
        except pygame.error:
            return
        RATE = self.rate
        for name, wave in build_sfx().items():
            self.sfx[name] = [self._make(name, w, SFX_VOLUME) for w in wave] if isinstance(wave, list) and wave and isinstance(wave[0], list) \
                else [self._make(name, wave, SFX_VOLUME)]
        for kind in ("menu", "game"):
            self.music_tracks[kind] = self._make("music_" + kind, None, MUSIC_VOLUME, lambda k=kind: build_music(k))

    # turn floats into a pygame Sound (or load the user's file if there is one)
    def _make(self, name, wave, volume, builder=None):
        data = wave if wave is not None else builder()
        ints = array("h", [int(max(-1.0, min(1.0, v)) * 32000) for v in data])
        if self.channels == 2:
            stereo = array("h")
            for v in ints:
                stereo.extend((v, v))
            ints = stereo
        snd = pygame.mixer.Sound(buffer=ints.tobytes())
        snd.set_volume(volume)
        return snd

    def play(self, name):
        if self.ok and not self.muted and name in self.sfx:
            random.choice(self.sfx[name]).play()

    def music(self, kind):
        """Switch background music: 'menu', 'game' or None (silence)."""
        if kind == self.cur:
            return
        self.cur = kind
        if not self.ok:
            return
        if self.chan:
            self.chan.fadeout(600)
            self.chan = None
        if kind and not self.muted:
            self.chan = self.music_tracks[kind].play(loops=-1, fade_ms=900)

    def toggle_mute(self):
        self.muted = not self.muted
        if self.ok:
            if self.muted:
                pygame.mixer.stop()
                self.chan = None
            else:
                kind, self.cur = self.cur, None
                self.music(kind)
        return self.muted

    def footsteps(self, dt, moving, indoors):
        """Call every frame; plays a step sound every 0.3 s while walking."""
        self.step_t = self.step_t - dt if moving else 0.0
        if moving and self.step_t <= 0:
            self.step_t = 0.3
            self.play("step_wood" if indoors else "step_grass")