"""assets.py - optional PNG / sound loader.

Drop PNGs into assets/ and the game uses them instead of the built-in drawing.
A missing file simply means the built-in drawing is used, so add them one by one.

PICTURES  (assets/<name>.png)
  tree  bush  bench  bench_v(vertical bench)  lamp  car  fountain  pillar  gate
  desk labtable shelf rack table cabinet      (furniture inside buildings)
  campus_reference                            (screenshot shown with F1)
  VARIANTS: tree.png, tree_2.png, tree_3.png ... the game mixes them randomly.
  SIZE: each picture is scaled to WIDTH_TILES[name] tiles wide (default: the prop's own
        width) keeping its shape.  The picture's BOTTOM-CENTRE is the spot where the
        prop touches the ground, so tall trees are fine.
  'gate.png' replaces the sign drawn across the entrance (not the collision pillars).

SOUNDS    (assets/sounds/<name>.ogg | .wav | .mp3)  - see sounds.py for all names
"""
import os
import pygame
from settings import ASSET_DIR

_BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ASSET_DIR)
_cache, _found = {}, {}

# picture width in TILES (None = use the prop's footprint width)
WIDTH_TILES = {"tree": 2.0, "bush": 1.3, "lamp": 1.0, "car": 3.0, "fountain": 4.0}


def path(name):
    return os.path.join(_BASE, name + ".png")


def variants(name):
    """List of existing files: name, name_2, name_3 ... (only those that exist)."""
    if name not in _found:
        _found[name] = [n for n in [name] + [f"{name}_{i}" for i in range(2, 10)] if os.path.exists(path(n))]
    return _found[name]


def load(name, variant=0, width=None, height=None, rotate=0):
    """Return a Surface (scaled to width OR height, optionally rotated) or None if there is no file."""
    found = variants(name)
    if not found:
        return None
    base = found[variant % len(found)]
    key = (base, width, height, rotate)
    if key not in _cache:
        img = pygame.image.load(path(base)).convert_alpha()
        if rotate:
            img = pygame.transform.rotate(img, rotate)
        w, h = img.get_size()
        if width:
            img = pygame.transform.smoothscale(img, (round(width), max(1, round(h * width / w))))
        elif height:
            img = pygame.transform.smoothscale(img, (max(1, round(w * height / h)), round(height)))
        _cache[key] = img
    return _cache[key]
