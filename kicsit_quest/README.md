# KICSIT Quest

A cozy top-down campus game made with **pygame**. You are a CS student (red cap!)
who must collect 5 items before the timer ends, while the strict **HOD** patrols
the campus with a vision cone.

## Run
```
pip install -r requirements.txt
python main.py
```

## Controls
| Key | Action |
|---|---|
| WASD / Arrows | Move |
| P | Pick up a nearby item |
| Enter | Start / play again |
| H | Help |
| Esc | Quit |

## Difficulty (edit in `settings.py`)
| Mode | Time | When caught |
|---|---|---|
| Easy | 150s | -10 seconds |
| Intermediate | 100s | -10 seconds |
| Hard | 60s | Game over |

Set `hard_catch` and `penalty` per difficulty in `DIFFICULTIES` to change the rule.

## Files
- `main.py` - Game class, state machine, delta-time loop
- `settings.py` - constants, difficulty table, colours, HOD dialogues
- `map.py` - campus layout, fake-3D drawing, collision, BFS pathfinding, line of sight
- `player.py` - student movement and wall sliding
- `teacher.py` - HOD patrol/chase AI, vision cone, name tag, speech bubble
- `items.py` - the 5 items and random spawning on reachable walkable tiles
- `ui.py` - buttons, animated menu, HUD, help and win/lose screens

## Note on VPython
VPython opens its own browser-based 3D window and cannot be embedded in a pygame
window, so the 3D look (raised roofs, front walls, drop shadows) is drawn in pygame.
