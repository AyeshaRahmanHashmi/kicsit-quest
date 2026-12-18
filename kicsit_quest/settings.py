"""settings.py - every tweakable number, colour and text line lives here."""

# ---------------------------------------------------------------- window / camera
TILE = 32                          # one map tile = 32 x 32 pixels
VIEW_W, VIEW_H = 1024, 640         # the part of the screen that shows the world
HUD_H = 56                         # HUD strip on top
SCREEN_W, SCREEN_H = VIEW_W, VIEW_H + HUD_H
FPS = 60
TITLE, VERSION = "KICSIT Quest", "v2.0"
CREDITS = "Made with pygame  |  KICSIT Quest " + VERSION + "  |  Dr. A.Q. Khan Institute of CS & IT"
ASSET_DIR = "assets"               # put your .png files in this folder (see assets.py)

# ---------------------------------------------------------------- gameplay
PLAYER_SPEED = 175                 # pixels / second
PLAYER_SIZE = 22
PICKUP_RANGE = 44
ITEM_NAMES = ["Book", "Laptop", "Snack", "Wifi Router", "Headphones"]
SHOW_ITEM_CLUES = True             # checklist shows which building each item is in
INVULN_AFTER_CATCH = 3.0
TEACHER_STUN_TIME = 2.5
FADE_TIME = 0.30                   # screen fade when walking through a door / stairs

# ---------------------------------------------------------------- audio / save
MUSIC_VOLUME = 0.35                # 0.0 - 1.0
SFX_VOLUME = 0.75
SAVE_FILE = "savedata.json"        # remembers your character, difficulty and mute setting

# ---------------------------------------------------------------- playable characters
#   look    : how teachers describe you ("Hey, you with the {look}!")
#   speed / stealth / reach : perks.  stealth < 1 = teachers see you from less far,
#                             reach > 1 = you can pick items up from further away
CHARACTERS = {
    "ali":    dict(name="Ali",    look="red cap",        tagline="The lucky cap kid",   color=(224, 100, 92),
                   bio=["3rd-semester CS student.", "Lucky RED CAP, always late,", "lives on snacks and Wifi."],
                   perk="Balanced - no weakness", speed=1.0, stealth=1.0, reach=1.0),
    "sara":   dict(name="Sara",   look="ponytail",       tagline="Fast and focused",    color=(76, 178, 166),
                   bio=["Top of the class, never late.", "Runs the 100m between", "lectures for fun."],
                   perk="Sprinter: +12% speed", speed=1.12, stealth=1.0, reach=1.0),
    "hamza":  dict(name="Hamza",  look="green hoodie",   tagline="The campus ninja",    color=(96, 168, 104),
                   bio=["Headphones always on.", "Somehow teachers never", "notice him until it is too late."],
                   perk="Ninja: 20% harder to spot", speed=1.0, stealth=0.8, reach=1.0),
    "zainab": dict(name="Zainab", look="purple backpack", tagline="Eagle-eyed finder",  color=(176, 110, 204),
                   bio=["Finds lost things in seconds.", "Her backpack holds", "a little of everything."],
                   perk="Eagle eyes: +40% pickup reach", speed=1.0, stealth=1.0, reach=1.4),
}
CHARACTER_ORDER = ["ali", "sara", "hamza", "zainab"]

# The map is big and has 2 floors per building, so timers are longer than v1.
#   teachers     : who patrols (keys of TEACHER_TYPES below) - more teachers on harder modes
#   speed/chase  : patrol / chase speed in px/s      vision_*: cone length (px) and width (deg)
#   hard_catch   : True = caught means instant game over,  else lose `penalty` seconds
DIFFICULTIES = {
    "Easy":         dict(time=300, teachers=["HOD", "SIR"], speed=75, chase=110,
                         vision_range=140, vision_angle=55, hard_catch=False, penalty=10),
    "Intermediate": dict(time=210, teachers=["HOD", "SIR", "PROF"], speed=88, chase=128,
                         vision_range=165, vision_angle=65, hard_catch=False, penalty=15),
    "Hard":         dict(time=150, teachers=["HOD", "SIR", "PROF", "MAM"], speed=100, chase=148,
                         vision_range=190, vision_angle=75, hard_catch=True, penalty=0),
}
DIFFICULTY_ORDER = ["Easy", "Intermediate", "Hard"]

# Each teacher type has its own look and its own random dialogue lines.
#   catch = said when they catch you     spot = shouted when they first notice you
TEACHER_TYPES = {
    "HOD": dict(tag="HOD", title="Head of Department", tag_color=(255, 183, 94),
                catch=["Why aren't you in class?!", "Hey, you with the {look}!",
                       "Attendance is NOT optional!", "Show me your ID card. Now.",
                       "My office. After this. Walk."],
                spot=["Stop right there!", "You! {look}! Halt!", "Where do you think you're going?"]),
    "SIR": dict(tag="SIR", title="Lab Instructor", tag_color=(150, 214, 150),
                catch=["Bunking again, are we?", "Submit your assignment first!",
                       "This is not cafeteria hour!", "Lab file. Where is it?"],
                spot=["Oi! Come here!", "Is that a student I see?"]),
    "PROF": dict(tag="PROF", title="Strict Professor", tag_color=(240, 150, 150),
                 catch=["Have you even read the syllabus?", "Quiz tomorrow. Remember?",
                        "Explain yourself. In writing."],
                 spot=["Young man, a moment!", "Why are you wandering about?"]),
    "MAM": dict(tag="MAM", title="Discipline Committee", tag_color=(210, 170, 240),
                catch=["Where is your assignment?", "Lectures are that way, dear.",
                       "Phone away! Eyes on the board!"],
                spot=["Excuse me, you there!", "Not so fast!"]),
}

# ---------------------------------------------------------------- cozy palette
C_GRASS_A, C_GRASS_B = (126, 178, 108), (116, 168, 100)
C_PATH, C_PATH_EDGE = (226, 205, 164), (205, 183, 142)
C_WALL, C_HEDGE, C_HEDGE_DARK = (92, 84, 96), (78, 128, 84), (58, 100, 66)
C_INK, C_CREAM, C_PANEL = (58, 46, 56), (255, 244, 222), (66, 52, 70)
C_ACCENT, C_ACCENT2, C_GOOD = (255, 183, 94), (240, 113, 103), (140, 214, 140)
C_SKY_TOP, C_SKY_BOT = (255, 214, 170), (150, 190, 230)
C_RED_CAP = (222, 64, 64)
C_VOID = (40, 34, 46)              # colour outside a building's walls