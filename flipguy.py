"""Flipguy - quick test of the "upside-down guy visits your desktop" idea.

On the desktop the game is a see-through window over your main monitor. The
guy moves real desktop icons around, then asks if he can rearrange them:
green = earthquake (icons really get shuffled), red = he puts everything back.

He secretly keeps a reputation score on the player across runs (memory.py):
hearing him out and saying yes raise it, skipping lines and saying no lower it.
`python flipguy.py --rep` shows it, `--rep-reset` clears it (for testing).

Before an earthquake the original layout is saved to %APPDATA%/Flipguy/desktop_backup.json;
`python flipguy.py --restore` puts it back. Press Esc to quit at any time
(icons he's still holding are put back).
"""
import ctypes
import ctypes.wintypes
import getpass
import json
import math
import os
import random
import sys
from pathlib import Path

import pygame
from PIL import ImageGrab

import cc_promo
import cc_update
from bubble import Bubbles, draw_text, render_button, render_text, text_width
from desktop_icons import DesktopIcons
import guardian
from guardian import ChoicePanel, Guardian
from files_app import FilesApp
from lines import CHARACTERS, GUARDIAN_LOG, GUARDIAN_NOTE, LOGS, NAME, line
from bugs import BugFight
import files_app
import steam_stats
import scan
from scan import ScanFight
from memory import SAVE, Memory
from sounds import Sounds

# Make screenshot pixels, window pixels and icon positions line up.
ctypes.windll.user32.SetProcessDPIAware()

HERE = Path(__file__).parent
BACKUP = SAVE.with_name("desktop_backup.json")  # not next to the code: a packaged game can't keep files there
PACKAGED = bool(getattr(sys, "frozen", False))
BG_COLOR = (90, 150, 210)
INTRO_SIZE = (800, 600)
INTRO_SCALE = 8      # sprite size multiplier in the intro window
DESKTOP_SCALE = 4    # sprite size multiplier on the desktop
WALK_SPEED = 260     # pixels per second
SHOW_DESKTOP = True  # minimize all windows so the desktop is visible
KEY_COLOR = (255, 0, 255)  # pixels this color are see-through on the desktop
ICON_LEFT_PAD = 8    # labels stick out a bit left of an icon's reported position
LEAVE_TIME = 5.0     # seconds he leaves the first icon before grabbing another
QUAKE_TIME = 3.0     # seconds of shaking
QUAKE_TICK = 0.08    # seconds between icon jiggles
QUAKE_SHAKE = 22     # max pixels the screen shakes
COME_BACK_TIME = 3.0 # seconds off screen before he comes back
TITLE = "malicious"
STORY_SCALE = 6      # his size in the story scenes
VAULT_SCALE = 6      # his size locked in GUARDIAN's vault
STORY_BUBBLE_SCALE = 5
FIGHT_SCALE = 3      # his size in the scan fight (a bit bigger than an icon)
DARK_BACKGROUND = 90 # below this brightness behind him, he's drawn white
# Type one of these then Enter to jump there (for testing). "menu" goes to the title.
JUMP_CODES = {"menu": None, "qur": "quarantine", "scan": "scan", "ch2": "scan",
              "ch3": "snoop", "ch4": "bin", "ch5": "system", "ch6": "finale", "end": "choice"}
# Type one of these then Enter to set your reputation (for testing endings).
REP_CODES = {"bad": -100, "good": 100}
BUG_FIGHT_SCALE = 4  # his size while the bugs come for him
# Bug waves: (what he says, how many, speed px/s, spread over seconds, big bug at the end?)
BUG_WAVES = [
    (None, 6, 110, 5.0, False),
    ("ch5_more", 10, 140, 7.0, False),
    ("ch5_big", 8, 170, 6.0, True),
]
# The finale throws both fights at you, harder.
FINAL_SCAN_WAVES = [
    {"beams": [("v", True, 4.0, 0.5), ("h", True, 4.0, 1.5)]},
    {"wander": True, "beams": [("v", False, 3.5, 0.5), ("v", True, 3.5, 1.2), ("h", False, 3.5, 2.0)]},
    {"wander": True, "spot": 10.0, "beams": [("v", True, 5.0, 3.0)]},
]
FINAL_BUG_WAVES = [
    (None, 12, 160, 6.0, False),
    (None, 16, 190, 7.0, True),
]
LOCKS = ["TEMP ACCESS", "PASSWORD", "FINAL DOOR"]  # guardian.sys's locks; Tempy, Cookie, Save each break one
FILES_SCALE = 3      # his size while he's walking around inside the FILES window
RESCUE_TIME = 10.0
KEY_SPRITE = 27      # the SYSTEM key Save gives him
KEY_SCALE = 4
LOG_TYPE_SPEED = 45  # letters per second in the memory log viewer   # seconds to drag the deleted characters out before the bin is emptied
# Folders he'll show in your user folder (and refuse to look inside).
HOME_FOLDERS = ["Desktop", "Documents", "Downloads", "Pictures", "Music", "Videos"]
TITLE_COLOR = (200, 20, 20)
TITLE_LETTER_TIME = 0.22  # seconds between title letters slamming in

INTRO_BUBBLE_SCALE = 5    # bubble/font pixel size in the intro window
DESKTOP_BUBBLE_SCALE = 4  # bubble/font pixel size on the desktop
TYPE_SPEED = 28      # letters per second in speech bubbles
REACH_FRAME_TIME = 0.12
MOUTH_RATE = 0.11    # seconds between mouth open/close while talking
SKIP_LIMIT = 3       # skip this many lines in a row (Space) and he storms off

# Sprite files (sprites/sprite_NN.png) that have no mouth-open version drawn;
# one is built at load time and stored as "NNo".
NEEDS_OPEN_MOUTH = (2, 3, 5, 13, 14, 17, 18)
# Pose -> (mouth closed sprite, mouth open sprite)
(WALK_A, WALK_B, FACE, FACE_UPSIDE, REACH_1, REACH_2, REACH_3, IDLE_1, IDLE_2,
 ANGRY_A, ANGRY_B, FLAIL_1, FLAIL_2, HIDE_1, HIDE_2) = range(15)
POSE_SPRITES = {
    WALK_A: (0, 1), WALK_B: (4, 6), FACE: (8, 7), FACE_UPSIDE: (10, 9),
    REACH_1: (2, "2o"), REACH_2: (3, "3o"), REACH_3: (5, "5o"),
    IDLE_1: (13, "13o"), IDLE_2: (14, "14o"),
    ANGRY_A: (15, 16), ANGRY_B: ("angry_b", "angry_b"),
    FLAIL_1: (17, "17o"), FLAIL_2: (18, "18o"),   # arms swinging in the earthquake
    HIDE_1: (19, 19), HIDE_2: (20, 20),           # crouched behind an icon, trembling
}
REACH_UP = [REACH_1, REACH_2, REACH_3]
IDLE_FRAME_TIME = 0.4  # seconds per idle frame
# Where a bubble's tail points, in sprite pixels (upper right of the head).
BUBBLE_ANCHOR = (19, 10)
# Where his hands meet in the arms-up frames, in sprite pixels (facing right).
HAND = (25, 13)
GRIP = 3             # how far (sprite pixels) his hands overlap the icon's edge

FLAIL_FRAME_TIME = 0.1
HIDE_FRAME_TIME = 0.25
GREEN = (60, 190, 70)
RED = (210, 60, 50)


class Rude(Exception):
    """Raised when the player skips too many lines in a row."""


def with_legs(frame, legs, from_row=23):
    """Frame with the rows from `from_row` down taken from another frame."""
    out = frame.copy()
    out.fill((0, 0, 0, 0), (0, from_row, 32, 32 - from_row))
    out.blit(legs, (0, from_row), (0, from_row, 32, 32 - from_row))
    return out


def with_open_mouth(frame, closed, opened):
    """Copy the mouth change between two walk frames onto another frame."""
    out = frame.copy()
    for x in range(32):
        for y in range(32):
            a, b = closed.get_at((x, y)), opened.get_at((x, y))
            if a != b:
                out.set_at((x, y), b)
    return out


class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 256)  # matches sounds.py
        pygame.init()
        self.screen = pygame.display.set_mode(INTRO_SIZE)
        pygame.display.set_caption("Flipguy")
        self.clock = pygame.time.Clock()
        self.bubbles = Bubbles()
        self.sounds = Sounds(QUAKE_TIME)
        files = [n for pose in POSE_SPRITES.values() for n in pose if isinstance(n, int)]
        self.frames = {n: pygame.image.load(HERE / "sprites" / f"sprite_{n:02d}.png") for n in files}
        for n in NEEDS_OPEN_MOUTH:
            self.frames[f"{n}o"] = with_open_mouth(self.frames[n], self.frames[0], self.frames[1])
        self.frames["angry_b"] = with_legs(self.frames[15], self.frames[4])  # angry head, walk-B legs
        self.skip_pressed = False
        self.space_down = False
        self.skip_streak = 0
        self.angry = False
        self.current_part = None  # which part of the game after Start we're in
        self.toast = None        # [text, seconds left]: a little note at the top (test codes)
        self.memory = Memory()   # hidden reputation; memory.tier() is for branching later
        self.memory.new_run()
        self.idling = False
        self.idle_time = 0.0

        self.on_desktop = False
        self.hwnd = None
        self.shot = None         # desktop screenshot taken before the overlay appears
        self.icons = None        # DesktopIcons, once on the desktop
        self.origin = (0, 0)     # screen position of the icon view's (0, 0)
        self.cell = (76, 100)    # icon grid spacing
        self.original = {}       # icon name -> position when we arrived
        self.shot_icons = []     # icon rects at screenshot time
        self.moved = {}          # pidl -> home position, for icons not at home
        self.covers = []         # screen rects painted over from the screenshot
        self.carried = None      # picture of the icon he's holding
        self.shake = pygame.Vector2()
        self.quake_bg = None     # full-screen picture shown shaking during the quake
        self.capture_hidden = False
        self.hide_overlay = False
        self.quaked = False
        self.wrote_backup = False
        self.asking = False
        self.title_mode = False
        self.title_shown = 0
        self.title_hit = 0.0
        self.title_fade = 0.0
        self.show_start = False
        self.start_pressed = False
        self.start_rect = pygame.Rect(0, 0, 0, 0)
        self.stage = None        # "story" / "guardian" once the real game has started
        self.guardian = None
        self.caged = False
        self.alert = None        # (title, name, detail) for a GUARDIAN popup
        self.end_text = None
        self.white_frames = {}   # white copies of his sprites for the black scenes
        self.hidden = False      # he's not drawn at all
        self.fight = None        # ScanFight during chapter 2
        self.dragging = False
        self.drag_offset = pygame.Vector2()
        self.scan_hidden = False # he's tucked behind an icon right now
        self.told_hidden = False
        self.talk = None         # a line he's saying in the background
        self.last_wander = None
        self.files = None        # the FILES window (Chapters 3 and 4)
        self.npcs = {}           # deleted characters: id -> {"pos", "state", "scale", ...}
        self.npc_frames = {cid: [pygame.image.load(HERE / "sprites" / f"sprite_{n:02d}.png") for n in c["sprites"]]
                           for cid, c in CHARACTERS.items()}  # (mouth closed, mouth open)
        self.speaker = None      # an npc who's talking (None = him)
        self.rescuing = False
        self.shred = 0.0
        self.held_npc = None
        self.locked_folder = None  # the padlocked SYSTEM folder on the desktop
        self.folder_locked = True
        self.log_view = None     # [title, text, seconds shown] of an open memory log
        self.bugfight = None
        self.key_img = pygame.image.load(HERE / "sprites" / f"sprite_{KEY_SPRITE:02d}.png")
        self.key = None          # the SYSTEM key on screen: {"pos", "angle", "size", "follow"}
        self.key_time = 0.0
        self.bonus_integrity = 0 # finale help from rescued friends...
        self.bug_slow = 1.0
        self.revives = 0
        self.locks = None        # guardian.sys's locks: [broken?] per lock
        self.lock_progress = 0.0
        self.choice_panel = None
        self.end_card = None     # (title, subtitle, color)
        self.skip_card = False
        self.game_over = False
        self.typed = ""          # recent letters typed, for the menu shortcut
        self.keys_down = set()
        self.choice = None
        self.button_rects = {}
        self.promo = cc_promo.Promo(scale=1.4)

        self.sprite = FACE_UPSIDE
        self.scale = INTRO_SCALE
        self.pos = pygame.Vector2(INTRO_SIZE[0] / 2, INTRO_SIZE[1] / 2)
        self.facing = 1
        self.squash = 1.0
        self.bubble = None       # (kind, full text, characters shown)
        self.mouth_open = False

    # ---- script helpers (generators; each yield waits one frame, gets dt) ----
    def wait(self, secs):
        t = 0.0
        while t < secs:
            t += yield

    def say(self, text, secs=2.2, kind="speech", skippable=True, speaker=None):
        """Type the line out (mouth flapping if spoken), then hold it for secs.
        secs=None leaves the bubble up. Space skips the line. `speaker` is
        another character (an npc) saying it instead of him."""
        self.speaker = speaker
        t = 0.0
        type_time = len(text) / TYPE_SPEED
        hold = type_time + (secs or 0)
        skipped = False
        last_shown = 0
        while t < hold:
            t += yield
            if skippable and self.skip_pressed:
                skipped = True
                break
            shown = min(len(text), int(t * TYPE_SPEED) + 1)
            # Babble: a blip on every other new letter (spoken lines only).
            if kind == "speech" and any(text[i].isalnum() and i % 2 == 0 for i in range(last_shown, shown)):
                self.sounds.talk(speaker["voice"] if speaker else "angry" if self.angry else self.memory.tier())
            last_shown = shown
            self.bubble = (kind, text, shown)
            talking = kind == "speech" and shown < len(text) and int(t / MOUTH_RATE) % 2 == 0
            if speaker:
                speaker["mouth_open"] = talking
            else:
                self.mouth_open = talking
        self.mouth_open = False
        if speaker:
            speaker["mouth_open"] = False
        if speaker:  # skipping other characters doesn't count against you
            self.bubble = (kind, text, len(text)) if secs is None else None
            return
        if skippable:
            self.memory.change("skipped_line" if skipped else "heard_line")
        if skipped:
            self.skip_streak += 1
            if self.skip_streak >= SKIP_LIMIT:
                raise Rude
        else:
            self.skip_streak = 0
        self.bubble = (kind, text, len(text)) if secs is None else None

    def line(self, key, **fill):
        """His line for `key`, in the mood his opinion of the player puts him in,
        with {name} and any other {placeholders} filled in."""
        text = line(key, self.memory.tier())
        for k, v in dict(name=self.player_name(), **fill).items():
            text = text.replace("{" + k + "}", str(v))
        return text

    def player_name(self):
        return self.memory.name or getpass.getuser()

    def think(self, text, secs=1.8):
        yield from self.say(text, secs, kind="thought")

    def reach(self, poses):
        for pose in poses:
            self.sprite = pose
            yield from self.wait(REACH_FRAME_TIME)

    def flip_over(self, secs=0.7):
        half = secs / 2
        t = 0.0
        while t < half:
            t += yield
            self.squash = max(0.0, 1 - t / half)
        self.sprite = FACE if self.sprite == FACE_UPSIDE else self.sprite
        t = 0.0
        while t < half:
            t += yield
            self.squash = min(1.0, t / half)
        self.squash = 1.0

    def walk_to(self, x, y, face=None):
        """Walk to (x, y), then turn to `face` (1 right, -1 left) if given."""
        steps = ((ANGRY_A, ANGRY_B) if self.angry else
                 (REACH_1, REACH_2) if self.carried else (WALK_A, WALK_B))
        target = pygame.Vector2(x, y)
        anim = 0.0
        while True:
            dt = yield
            if self.dragging:
                break
            delta = target - self.pos
            if delta.length() <= WALK_SPEED * dt:
                self.pos = target
                break
            if abs(delta.x) > 1:
                self.facing = 1 if delta.x > 0 else -1
            self.pos += delta.normalize() * WALK_SPEED * dt
            anim += dt
            self.sprite = steps[int(anim / 0.15) % 2]
        self.sprite = steps[0]
        if face:
            self.facing = face

    # ---- hands ----
    def hand_offset(self, facing):
        hx = HAND[0] if facing > 0 else 32 - HAND[0]
        return pygame.Vector2((hx - 16) * self.scale, (HAND[1] - 16) * self.scale)

    def held_rect(self, size, pos=None, facing=None):
        """Where an icon of `size` sits when gripped at the hands."""
        pos = self.pos if pos is None else pos
        facing = facing or self.facing
        hand = pos + self.hand_offset(facing)
        rect = pygame.Rect((0, 0), size)
        if facing > 0:
            rect.midleft = (hand.x - GRIP * self.scale, hand.y)
        else:
            rect.midright = (hand.x + GRIP * self.scale, hand.y)
        return rect

    def grab_spot(self, rect):
        """(position, facing) that puts his hands on the edge of an icon rect.
        He reaches from the screen-centre side so he stays on screen."""
        facing = -1 if rect.centerx < self.screen.get_width() / 2 else 1
        held = self.held_rect(rect.size, pygame.Vector2(), facing)
        return pygame.Vector2(rect.topleft) - pygame.Vector2(held.topleft), facing

    # ---- icon handling ----
    def grab(self, pidl, at, img, stash):
        """Pick up the icon shown at `at`. The real icon is moved to `stash`
        (an empty spot in the screenshot) and hidden there under a cover."""
        spot, face = self.grab_spot(at)
        yield from self.walk_to(*spot, face=face)
        yield from self.wait(0.2)
        yield from self.reach(REACH_UP)
        self.moved.setdefault(pidl, self.view_pos(at))
        self.icons.move(pidl, *self.view_pos(stash))
        stash = self.icon_rect(self.icons.position(pidl))  # may snap to the grid
        self.covers.append(stash)
        self.carried = img
        self.sprite = REACH_1
        yield from self.wait(0.2)
        return stash

    def place(self, pidl, target, stash, home=False):
        """Put the held icon down at `target`: the real icon moves there from
        `stash` and the cover over the stash goes away."""
        spot, face = self.grab_spot(target)
        yield from self.walk_to(*spot, face=face)
        yield from self.reach(REACH_UP)
        self.icons.move(pidl, *self.view_pos(target))
        if stash in self.covers:
            self.covers.remove(stash)
        if home:
            self.moved.pop(pidl, None)
        self.carried = None
        yield from self.reach(REACH_UP[::-1])
        self.sprite = WALK_A
        return self.icon_rect(self.icons.position(pidl))

    # ---- the whole show ----
    def script(self):
        if self.memory.flag("deleted"):
            yield from self.he_is_gone()
            return
        yield from self.wait(1.0)
        yield from self.say(self.line("hey_named" if self.memory.name else "hey"))
        yield from self.say(self.line("funny"), 2.8)
        yield from self.wait(0.6)
        yield from self.say(self.line("see"))
        yield from self.flip_over()
        yield from self.wait(0.6)
        yield from self.say(self.line("look_desktop"), 3.0)

        # Minimize, show the desktop, then snapshot it.
        pygame.display.iconify()
        if SHOW_DESKTOP:
            DesktopIcons.show_desktop()
        yield from self.wait(1.5)
        self.enter_desktop()

        w, h = self.screen.get_size()
        self.pos = pygame.Vector2(w + 80, h * 0.6)
        yield from self.walk_to(w * 0.7, h * 0.6)
        yield from self.walk_to(w * 0.45, h * 0.45)
        yield from self.say(self.line("nice_desktop"))
        yield from self.walk_to(w * 0.3, h * 0.55)

        icons = self.on_screen_icons()
        if len(icons) < 2:
            yield from self.say(self.line("no_icons"))
            yield from self.walk_to(w + 100, self.pos.y)
            yield from self.finale()
            return
        # First the top-left icon (usually the Recycle Bin), then its nearest neighbour.
        pidl1, pos1 = min(icons, key=lambda t: (t[1][1], t[1][0]))
        pidl2, pos2 = min((t for t in icons if t[0] != pidl1),
                          key=lambda t: (t[1][0] - pos1[0]) ** 2 + (t[1][1] - pos1[1]) ** 2)
        home1, home2 = self.icon_rect(pos1), self.icon_rect(pos2)
        img1 = self.shot.subsurface(home1).copy()
        img2 = self.shot.subsurface(home2).copy()

        # Move the first icon to the middle and leave it there.
        middle = home1.copy()
        middle.center = (w * 0.5, h * 0.4)
        stash = yield from self.grab(pidl1, home1, img1, self.empty_spot(near=middle.center))
        middle = yield from self.place(pidl1, middle, stash)
        yield from self.walk_to(self.pos.x + 150 * self.facing, self.pos.y + 60)
        self.facing = -self.facing
        self.idling = True
        yield from self.think(self.line("hmm"))
        yield from self.wait(LEAVE_TIME - 1.8)
        self.idling = False
        self.sprite = WALK_A

        # Grab another one, then turn around and ask.
        stash2 = yield from self.grab(pidl2, home2, img2, self.empty_spot(avoid=[middle]))
        yield from self.walk_to(w * 0.3, h * 0.5)
        self.facing = -self.facing
        yield from self.wait(0.4)
        yield from self.say(self.line("ask"), None)
        want = yield from self.ask()
        self.memory.change("said_yes" if want else "said_no")
        self.bubble = None

        if want:
            yield from self.say(self.line("yes"), 0.8)
            yield from self.earthquake()
            yield from self.wait(0.5)
            yield from self.say(self.line("after_quake"), 2.5)
        else:
            yield from self.place(pidl2, home2, stash2, home=True)
            stash1 = yield from self.grab(pidl1, middle, img1, middle)
            yield from self.place(pidl1, home1, stash1, home=True)
            # Step away from the screen edge so the bubble has room.
            yield from self.walk_to(self.pos.x + 200, self.pos.y + 150, face=-1)
            yield from self.say(self.line("put_back"), 3.0)

        yield from self.walk_to(w + 100, self.pos.y)
        yield from self.finale()

    def storm_off(self):
        """He's had enough: drop everything, complain, and leave. In the intro
        that leads to the title; later on he comes back and redoes the chapter."""
        part = self.current_part
        if part:  # close whatever window or fight was going on
            self.reset_scene()
            self.stage = "story"
        self.idling = self.asking = False
        if self.on_desktop:
            self.set_click_through(True)
            self.put_icons_back()
        self.covers = []
        self.carried = None
        self.quake_bg = None
        self.shake = pygame.Vector2()
        self.squash = 1.0
        self.bubble = None
        self.angry = True
        self.sprite = ANGRY_A
        self.memory.change("made_him_leave")
        yield from self.wait(0.4)
        yield from self.say(self.line("rude"), 2.0, skippable=False)
        yield from self.walk_to(self.screen.get_width() + 32 * self.scale, self.pos.y)
        if part:
            yield from self.come_back(part)
        else:
            yield from self.finale()

    def come_back(self, part):
        """Mid-game: after a moment he comes back, grumbles, and the chapter restarts."""
        yield from self.wait(COME_BACK_TIME)
        self.skip_streak = 0
        w, h = self.screen.get_size()
        self.scale = STORY_SCALE
        self.pos = pygame.Vector2(w + 32 * self.scale, h * 0.62)
        yield from self.walk_to(w * 0.78, h * 0.62, face=-1)
        yield from self.say(self.line("back_after_rude"), 2.0, skippable=False)
        self.angry = False
        self.sprite = WALK_A
        yield from self.play_from(part)

    def finale(self):
        """He comes back after a moment, then the real game starts: title screen."""
        yield from self.wait(COME_BACK_TIME)
        w, h = self.screen.get_size()
        self.pos = pygame.Vector2(w + 32 * self.scale, h * 0.55)
        yield from self.walk_to(w * 0.7, h * 0.55, face=-1)
        yield from self.wait(0.3)
        yield from self.say(self.line("business"), 2.2, skippable=False)
        yield from self.title_screen()

    def title_screen(self):
        self.go_fullscreen()
        self.title_mode = True
        self.stage = self.guardian = self.end_text = self.alert = self.fight = self.talk = None
        self.caged = self.hidden = self.dragging = self.scan_hidden = False
        self.files = self.speaker = self.held_npc = None
        self.npcs = {}
        self.rescuing = False
        self.locked_folder = self.log_view = self.bugfight = self.key = None
        self.locks = self.choice_panel = self.end_card = None
        self.idling = False
        self.shred = 0.0
        yield  # draw one opaque frame first, so the icons snap back out of sight
        self.undo_earthquake()
        for i in range(len(TITLE)):
            self.title_shown = i + 1
            self.title_hit = 1.0
            self.sounds.dom(last=i == len(TITLE) - 1)
            yield from self.wait(TITLE_LETTER_TIME)
        self.sounds.start_music()
        yield from self.wait(0.5)
        self.start_pressed = False
        self.show_start = True
        while not self.start_pressed:
            yield
        self.show_start = False
        self.sounds.stop_music(600)
        t = 0.0
        while t < 0.6:  # fade to black
            t += yield
            self.title_fade = min(1.0, t / 0.6)
        yield from self.main_game()

    def main_game(self):
        """After Start: back on the desktop he tells the story, GUARDIAN grabs
        him, you free him (or delete him), then the scan."""
        yield from self.play_from("story")

    # The game after Start, in order. Jump codes can start partway through.
    PARTS = ["story", "quarantine", "after", "scan", "snoop", "bin", "system", "finale"]

    def play_from(self, start):
        yield from self.back_to_desktop()
        for part in self.PARTS[self.PARTS.index(start):]:
            self.current_part = part  # storming off mid-game restarts this part
            if part == "story":
                yield from self.story_intro()
            elif part == "quarantine":
                deleted = yield from self.guardian_scene()
                if deleted:
                    yield from self.deleted_ending()
                    return
            elif part == "after":
                yield from self.story_after()
            elif part == "scan":
                yield from self.chapter_two()
            elif part == "snoop":
                yield from self.chapter_three()
            elif part == "bin":
                yield from self.chapter_four()
            elif part == "system":
                yield from self.chapter_five()
            elif part == "finale":
                yield from self.chapter_six()
        self.current_part = None
        if self.game_over:
            return
        # The GUARDIAN finale comes next. For now:
        self.end_text = "to be continued"
        yield from self.wait(4.0)

    def back_to_desktop(self):
        """Leave the title screen and go back to playing on the real desktop."""
        self.title_mode = False
        if self.on_desktop:
            self.set_click_through(True)
        else:  # came to the title straight from the intro window
            pygame.display.iconify()
            if SHOW_DESKTOP:
                DesktopIcons.show_desktop()
            yield from self.wait(1.5)
            self.enter_desktop()
        yield

    def story_intro(self):
        self.stage = "story"
        self.angry = False
        self.scale = STORY_SCALE
        w, h = self.screen.get_size()
        self.pos = pygame.Vector2(-32 * self.scale, h * 0.6)
        yield from self.wait(0.8)
        yield from self.walk_to(w / 2, h * 0.6)
        yield from self.wait(0.4)
        yield from self.say(self.line("story_start"), 2.0)
        for key in ("story_1", "story_2", "story_3", "story_4", "story_5"):
            yield from self.say(self.line(key), 2.4)
        yield from self.say(self.line("story_6"), 0.05)

        # Caught mid-sentence.
        self.sounds.alarm()
        self.alert = ("THREAT DETECTED", f"{NAME}.exe", "QUARANTINING...")
        t = 0.0
        while t < 0.6:
            t += yield
            self.shake = pygame.Vector2(random.uniform(-8, 8), random.uniform(-8, 8))
        self.shake = pygame.Vector2()
        self.caged = True
        self.sounds.dom()
        yield from self.say(self.line("caught"), 1.6, skippable=False)
        yield from self.wait(0.6)

    def guardian_scene(self):
        """Free him from GUARDIAN. Returns True if the player deleted him instead."""
        self.stage = "guardian"
        self.alert = None
        self.caged = True   # already true coming from the story; set for jump codes
        self.hidden = False
        self.set_click_through(False)  # GUARDIAN needs clicks; see-through areas still pass them on
        self.guardian = Guardian(NAME)
        self.guardian.draw(self.screen)  # lays out the window, so we know where the vault is
        self.scale = VAULT_SCALE
        self.pos = pygame.Vector2(self.guardian.vault.centerx, self.guardian.vault.centery + 8 * self.scale)
        self.facing = -1
        self.sprite = WALK_A
        yield from self.wait(0.5)
        yield from self.say(self.line("vault_help"), 2.5, skippable=False)
        # He reacts to what the player does. A new reaction cuts off the old one,
        # so clicking fast through the "are you sure?"s doesn't queue up lines.
        pleas = {2: "delete_attempt", 4: "delete_plead_1", 7: "delete_plead_2",
                 10: "delete_plead_3", 13: "delete_plead_4", 15: "delete_plead_5"}
        talk = None
        while True:
            dt = yield
            if talk:
                try:
                    talk.send(dt)
                except StopIteration:
                    talk = None
                    self.sprite = WALK_A
            event = self.guardian.pop_event()
            if event == "restored":
                break
            if event == "deleted_him":
                self.set_click_through(True)
                return True
            key = None
            if event and event.startswith("delete_step:"):
                step = int(event.split(":")[1])
                if step == 2:
                    self.memory.change("tried_to_delete")
                key = pleas.get(step)
            elif event in ("wrong", "deleted_other", "delete_cancel"):
                key = {"wrong": "wrong_one"}.get(event, event)
            if key:
                self.sprite = ANGRY_A if key == "delete_attempt" else WALK_A
                talk = self.say(self.line(key), 2.0, skippable=False)
                next(talk)
        self.bubble = None
        self.mouth_open = False
        self.sprite = WALK_A
        self.set_click_through(True)
        self.memory.change("freed_him")
        self.caged = False
        self.sounds.dom()
        yield from self.flip_over(0.4)  # a little celebratory spin
        yield from self.wait(0.6)

    def deleted_ending(self):
        """He's gone. The game remembers."""
        self.memory.change("deleted_him")
        self.memory.set_flag("deleted")
        self.bubble = None
        self.caged = False
        self.sounds.alarm()
        t = 0.0
        while t < 1.4:  # glitch out
            t += yield
            self.shake = pygame.Vector2(random.uniform(-20, 20), random.uniform(-6, 6))
            self.squash = random.uniform(0.1, 1.3)
            self.sprite = random.choice([WALK_A, WALK_B, FACE_UPSIDE, ANGRY_A, FLAIL_1])
        self.shake = pygame.Vector2()
        self.squash = 1.0
        self.hidden = True
        self.sounds.dom(last=True)
        yield from self.wait(3.0)       # GUARDIAN: "...WAS PERMANENTLY DELETED."
        self.stage = "story"             # window closes; just your desktop now
        self.guardian = None
        yield from self.wait(4.0)

    def he_is_gone(self):
        """What the game does after he's been deleted: nothing's there."""
        self.stage = "story"
        self.hidden = True
        yield from self.wait(1.5)
        self.sounds.alarm()
        self.alert = ("FILE NOT FOUND", f"{NAME}.exe", "COULD NOT BE FOUND.")
        yield from self.wait(5.0)

    # ---- chapter 2: the scan ----
    def chapter_two(self):
        """GUARDIAN scans the desktop; drag him behind your icons to hide him."""
        self.stage = "story"
        self.scale = STORY_SCALE
        self.hidden = False
        w, h = self.screen.get_size()
        self.pos = pygame.Vector2(w / 2, h * 0.6)
        yield from self.wait(1.0)
        self.sounds.alarm()
        self.alert = ("SCHEDULED SCAN", "SCANNING THIS PC", "THREATS WILL BE REMOVED.")
        yield from self.say(self.line("ch2_start"), 1.8)
        self.alert = None

        self.start_scan()
        yield from self.say(self.line("ch2_hide"), 1.2, skippable=False)

        # (kind, forward, seconds to cross, start delay)
        waves = [
            {"beams": [("v", True, 9.0, 1.5)]},
            {"line": "ch2_fast", "wander": True, "beams": [("v", False, 5.0, 1.0)]},
            {"line": "ch2_sideways", "wander": True, "beams": [("h", True, 4.5, 1.0)]},
            {"line": "ch2_double", "wander": True, "beams": [("v", True, 4.0, 1.0), ("v", False, 4.0, 2.2)]},
            {"line": "ch2_spotlight", "wander": True, "spot": 14.0},
        ]
        self.told_hidden = False
        yield from self.scan_battle(waves)
        self.memory.change("protected_him")
        yield from self.say(self.line("ch2_win"), 2.0)
        yield from self.say(self.line("ch2_after"), 2.4)
        self.end_scan()

    def start_scan(self):
        """Set up the scan fight over a fresh picture of the desktop (we're left
        out of screenshots), so clicks can't grab or select the real icons."""
        w, h = self.screen.get_size()
        background = self.grab_screen() if self.capture_hidden else self.shot
        icons = [self.icon_rect(pos) for _, pos in self.on_screen_icons()]
        self.fight = ScanFight(background, icons, self.screen.get_rect())
        self.fight.max_integrity = self.fight.integrity = scan.MAX_INTEGRITY + self.bonus_integrity
        self.stage = "scan"
        self.set_click_through(False)
        if self.hwnd:
            ctypes.windll.user32.SetForegroundWindow(self.hwnd)
        self.scale = FIGHT_SCALE
        self.pos = pygame.Vector2(w / 2, h / 2)

    def scan_battle(self, waves):
        wave = 0
        while wave < len(waves):
            caught = yield from self.scan_wave(waves[wave])
            if caught:
                if self.revives:
                    yield from self.revive()
                else:
                    yield from self.scan_caught()
                continue  # try the same wave again
            wave += 1
            yield from self.wait(0.8)
        self.dragging = False
        self.talk = None
        self.sprite = WALK_A

    def end_scan(self):
        self.fight = None
        self.scan_hidden = False
        self.stage = "story"
        self.set_click_through(True)

    def scan_wave(self, spec):
        """One wave of the scan. Returns True if he got caught."""
        if spec.get("wander"):
            self.start_talk(self.wander_line())
            yield from self.walk_to(*self.fight.open_spot(self.hitbox().size, self.pos))
        if spec.get("line"):
            self.start_talk(spec["line"])
        if spec.get("spot"):
            self.fight.add_spotlight(spec["spot"])
        pending = sorted(spec.get("beams", []), key=lambda b: b[3])
        t = 0.0
        while pending or self.fight.busy():
            dt = yield
            t += dt
            while pending and pending[0][3] <= t:
                kind, forward, seconds, _ = pending.pop(0)
                self.fight.add_beam(kind, forward, seconds)
            self.scan_hidden = not self.dragging and self.fight.hiding_spot(self.hitbox()) is not None
            if self.scan_hidden and not self.told_hidden:
                self.told_hidden = True
                self.start_talk("ch2_hidden")
            if self.dragging:  # held up in the air: flailing, and exposed
                self.sprite = (FLAIL_1, FLAIL_2)[int(t / FLAIL_FRAME_TIME) % 2]
            elif self.scan_hidden:  # crouched behind an icon, trembling
                self.sprite = (HIDE_1, HIDE_2)[int(t / HIDE_FRAME_TIME) % 2]
            elif self.sprite in (FLAIL_1, FLAIL_2, HIDE_1, HIDE_2):
                self.sprite = WALK_A
            if self.fight.update(dt, self.hitbox(), self.scan_hidden):
                self.sounds.dom()
                self.start_talk(random.choice(["ch2_hit_1", "ch2_hit_2"]))
                if self.fight.integrity <= 0:
                    self.fight.beams = []
                    self.fight.spot = None
                    return True
        return False

    # ---- chapter 3: snooping ----
    def chapter_three(self):
        """He climbs into a FILES window, opens folders himself, learns your name,
        and checks your Steam games. You just watch."""
        self.story_setup()
        yield from self.wait(0.8)
        yield from self.say(self.line("ch3_start"), 2.2)
        yield from self.say(self.line("ch3_open"), 1.8)

        me = getpass.getuser()
        users = [u for u in sorted(os.listdir("C:/Users"), key=str.lower)
                 if os.path.isdir(os.path.join("C:/Users", u))
                 and u.lower() not in ("all users", "default", "default user")]
        users.sort(key=lambda u: u.lower() == me.lower())  # yours last: he checks the others first
        self.open_files("FILES", ["THIS PC", "C:", "USERS"], [{"name": u} for u in users], interactive=False)
        yield from self.say(self.line("ch3_hop_in"), 0.8)
        yield from self.hop_into_files()

        for folder in users:
            if folder.lower() == me.lower():
                break
            yield from self.go_to_entry(folder)
            if folder.lower() == "public":
                yield from self.say(self.line("ch3_skip_public"), 1.4)
            else:
                yield from self.say(self.line("ch3_someone_else", other=folder), 1.6)
        yield from self.go_to_entry(folder)
        yield from self.say(self.line("ch3_this_one"), 1.0)
        yield from self.press_entry(folder)

        self.memory.set_name(folder)
        yield from self.say(self.line("ch3_name_1"), 1.8, skippable=False)
        yield from self.say(self.line("ch3_name_2"), 2.0)

        home = os.path.expanduser("~")
        games = steam_stats.most_played(3)
        folders = [f for f in HOME_FOLDERS if os.path.isdir(os.path.join(home, f))]
        entries = [{"name": f} for f in folders]
        if games:
            entries.append({"name": "steam", "kind": "game", "label": "steam"})
        self.files.show(["THIS PC", "C:", "USERS", folder.upper()], entries)
        self.draw()  # lay out the new icons so he knows where they are
        yield from self.say(self.line("ch3_look"), 1.5)
        for i, private in enumerate(folders[:2]):  # he reaches for them... and thinks better of it
            yield from self.go_to_entry(private)
            yield from self.press_entry(private, chicken_out=True)
            yield from self.say(self.line(f"ch3_private_{i + 1}"), 1.4)

        if games:
            yield from self.go_to_entry("steam")
            yield from self.press_entry("steam")
            self.files.show(["STEAM", "MOST PLAYED"],
                            [{"name": g, "kind": "game", "label": f"{g} {h}h"} for g, h in games])
            yield from self.say(self.line("ch3_steam_found"), 1.5)
            yield from self.say(self.line("ch3_top_game", game=games[0][0], hours=games[0][1]), 2.8)
            if len(games) > 1:
                yield from self.say(self.line("ch3_second_game", game=games[1][0]), 2.2)
        else:
            yield from self.say(self.line("ch3_no_steam"), 2.4)
        yield from self.say(self.line("ch3_done"), 2.2)
        yield from self.hop_out_of_files()
        self.close_files()

    def hop_into_files(self):
        """Walk up to the FILES window and pop into it at a smaller size."""
        win = self.files.window
        yield from self.walk_to(win.right + 18 * self.scale, self.pos.y, face=-1)
        yield from self.pop_to(FILES_SCALE, (win.right - 22 * FILES_SCALE, win.bottom - 18 * FILES_SCALE))

    def hop_out_of_files(self):
        w, h = self.screen.get_size()
        yield from self.pop_to(STORY_SCALE, (w * 0.78, h * 0.62))
        self.facing = -1

    def pop_to(self, scale, pos, secs=0.18):
        """Squash out, change size and place, squash back in."""
        t = 0.0
        while t < secs:
            t += yield
            self.squash = max(0.05, 1 - t / secs)
        self.scale = scale
        self.pos = pygame.Vector2(pos)
        self.sounds.dom()
        t = 0.0
        while t < secs:
            t += yield
            self.squash = min(1.0, t / secs)
        self.squash = 1.0

    def go_to_entry(self, name):
        """Walk over to an icon in the FILES window, hands at its edge."""
        spot, face = self.grab_spot(self.files.rects[name])
        yield from self.walk_to(*spot, face=face)

    def press_entry(self, name, chicken_out=False):
        """Reach up and 'click' an icon (or reach for it and pull back)."""
        self.files.highlight = name
        yield from self.reach(REACH_UP)
        if chicken_out:
            yield from self.wait(0.25)
        else:
            self.sounds.talk("neutral")
        yield from self.reach(REACH_UP[::-1])
        self.sprite = WALK_A
        self.files.highlight = None
        yield from self.wait(0.2)

    # ---- chapter 4: the recycle bin ----
    def chapter_four(self):
        """Meet the deleted characters, then drag them out before the bin is emptied."""
        self.story_setup()
        yield from self.wait(0.8)
        yield from self.say(self.line("ch4_start"), 1.8)
        yield from self.say(self.line("ch4_open"), 2.0)
        entries = [{"name": cid, "kind": "char", "label": c["file"]} for cid, c in CHARACTERS.items()]
        entries[1:1] = [{"name": "junk1", "kind": "file", "label": "old_resume.doc"}]
        entries.append({"name": "junk2", "kind": "file", "label": "untitled (3).png"})
        self.open_files("RECYCLE BIN", ["RECYCLE BIN"], entries,
                        footer="ITEMS IN THE RECYCLE BIN ARE DELETED AUTOMATICALLY")
        self.npcs = {cid: {"id": cid, "voice": c["voice"], "bubble_at": c["bubble_at"],
                           "state": "bin", "pos": pygame.Vector2(),
                           "scale": STORY_SCALE, "squash": 1.0}
                     for cid, c in CHARACTERS.items()}
        self.start_talk("ch4_click", 3.0)
        met = set()
        while len(met) < len(CHARACTERS):
            yield
            picked = self.files.pop_event()
            if picked in CHARACTERS and picked not in met:
                self.talk = None
                yield from self.meet(picked)
                met.add(picked)
                self.files.events.clear()
                if len(met) < len(CHARACTERS):
                    self.start_talk("ch4_more")
            elif picked and picked.startswith("junk"):
                self.start_talk("ch4_junk")
        self.memory.set_flag("system_key")
        yield from self.rescue()
        yield from self.say(self.line("ch4_end"), 2.2)
        self.npcs = {}
        self.close_files()

    # ---- chapter 5: the system folder ----
    def chapter_five(self):
        """The SYSTEM key opens a hidden folder: his old memories, a bug attack, the truth."""
        self.story_setup()
        w, h = self.screen.get_size()
        yield from self.wait(0.8)
        yield from self.key_action("key_out")
        yield from self.say(self.line("ch5_start"), 1.8)
        yield from self.say(self.line("ch5_sense"), 2.2)

        # A padlocked SYSTEM folder appears on the desktop. He unlocks it.
        s = max(2, h // 270)
        self.locked_folder = pygame.Rect(0, 0, 30 * s, 26 * s)
        self.locked_folder.center = (w * 0.42, h * 0.55)
        self.folder_locked = True
        self.sounds.dom()
        yield from self.say(self.line("ch5_found"), 0.8)
        spot, face = self.grab_spot(self.locked_folder)
        yield from self.walk_to(*spot, face=face)
        yield from self.reach(REACH_UP)
        yield from self.key_action("key_unlock")
        self.folder_locked = False
        self.sounds.dom(last=True)
        yield from self.reach(REACH_UP[::-1])
        self.sprite = WALK_A
        yield from self.say(self.line("ch5_unlocked"), 1.2)
        self.locked_folder = None
        yield from self.walk_to(w * 0.78, h * 0.62, face=-1)

        entries = [{"name": name, "kind": "log"} for name, _ in LOGS[:4]]
        entries.append({"name": "guardian.sys", "kind": "locked"})
        self.open_files("SYSTEM", ["THIS PC", "C:", "SYSTEM"], entries, footer="PROTECTED OPERATING SYSTEM FILES")
        yield from self.say(self.line("ch5_logs"), 1.8)
        self.start_talk("ch5_click_logs", 2.5)
        read = set()
        while len(read) < 4:
            yield
            picked = self.files.pop_event()
            index = next((i for i, (name, _) in enumerate(LOGS[:4]) if name == picked), None)
            if index is not None and picked not in read:
                self.talk = None
                yield from self.read_log(index)
                read.add(picked)
                yield from self.say(self.line(f"ch5_react_{index + 1}"), 1.8)
                self.files.events.clear()
            elif picked == "guardian.sys":
                self.files.footer = "ACCESS DENIED: GUARDIAN.SYS"
                self.start_talk("ch5_guardian_locked")

        yield from self.bug_fight()

        # The last memory unlocks: the truth.
        self.files.entries.insert(4, {"name": LOGS[4][0], "kind": "log"})
        self.files.footer = "PROTECTED OPERATING SYSTEM FILES"
        yield from self.say(self.line("ch5_last_log"), 1.6)
        self.start_talk("ch5_click_logs", 2.5)
        while self.files.pop_event() != LOGS[4][0]:
            yield
        self.talk = None
        yield from self.read_log(4)
        self.memory.set_flag("knows_truth")
        yield from self.say(self.line("ch5_reveal"), 2.6)
        yield from self.say(self.line("ch5_note"), 2.8)
        self.close_files()
        yield from self.say(self.line("ch5_end_1"), 2.4)
        yield from self.say(self.line("ch5_end_2"), 2.4)

    def read_log(self, index):
        """Show one of his memory logs until the player clicks it closed."""
        title, text = LOGS[index]
        if index == 4:
            note = GUARDIAN_NOTE.get(self.memory.tier(), GUARDIAN_NOTE["neutral"])
            text = f"{text}. . . {note.replace('{name}', self.player_name().upper())}"
        yield from self.read_log_text(title, text)

    def read_log_text(self, title, text):
        self.log_view = [title, text, 0.0]
        self.sounds.dom()
        while self.log_view:
            self.log_view[2] += yield

    def log_click(self):
        """First click finishes the typing, the next one closes the log."""
        title, text, shown = self.log_view
        if shown * LOG_TYPE_SPEED < len(text):
            self.log_view[2] = len(text) / LOG_TYPE_SPEED
        else:
            self.log_view = None

    def bug_fight(self):
        """GUARDIAN sends bugs at him; click them before they reach him."""
        yield from self.start_bugs(("INTRUDER DETECTED", "SYSTEM FOLDER", "DEPLOYING COUNTERMEASURES"))
        yield from self.say(self.line("ch5_bugs"), 1.0, skippable=False)
        yield from self.bug_battle(BUG_WAVES)
        self.memory.change("protected_him")
        yield from self.say(self.line("ch5_bugs_done"), 1.8)
        self.end_bugs()
        self.stage = "files"

    def start_bugs(self, alert):
        self.sounds.alarm()
        self.alert = alert
        yield from self.wait(1.6)
        self.alert = None
        # Fight over a picture of the desktop, so clicks can't reach the real one.
        background = self.grab_screen() if self.capture_hidden else self.shot
        self.bugfight = BugFight(background, self.screen.get_rect())
        self.bugfight.max_integrity = self.bugfight.integrity = scan.MAX_INTEGRITY + self.bonus_integrity
        self.bugfight.speed_mult = self.bug_slow
        self.stage = "bugs"
        self.set_click_through(False)
        if self.hwnd:
            ctypes.windll.user32.SetForegroundWindow(self.hwnd)
        w, h = self.screen.get_size()
        self.scale = BUG_FIGHT_SCALE
        self.pos = pygame.Vector2(w / 2, h / 2)
        self.facing = 1
        self.idling = True

    def bug_battle(self, waves):
        wave = 0
        while wave < len(waves):
            key, count, speed, over, big = waves[wave]
            if key:
                self.start_talk(key)
            self.bugfight.queue(count, speed, over)
            if big:
                self.bugfight.queue(1, 55, 0, scale=12, hp=8, delay=over * 0.5)
            while self.bugfight.busy() and self.bugfight.integrity > 0:
                dt = yield
                if self.bugfight.update(dt, self.hitbox()):
                    self.sounds.dom()
                    self.start_talk("ch5_bite", 1.0)
            if self.bugfight.integrity <= 0:  # caught: clear the bugs and try the wave again
                self.bugfight.bugs, self.bugfight.pending = [], []
                self.talk = None
                if self.revives:
                    yield from self.revive()
                else:
                    self.memory.change("let_him_get_caught")
                    yield from self.say(self.line("ch5_caught"), 1.6, skippable=False)
                    self.bugfight.integrity = self.bugfight.max_integrity
                continue
            wave += 1
            yield from self.wait(1.0)
        self.talk = None

    def end_bugs(self):
        self.idling = False
        self.bugfight = None
        self.story_setup()

    # ---- friends helping out ----
    def revive(self):
        """Save's one-time rescue when he'd otherwise be caught."""
        self.revives -= 1
        self.talk = None
        self.dragging = False
        yield from self.cameo("save", CHARACTERS["save"]["revive"])
        fight = self.fight or self.bugfight
        fight.integrity = fight.max_integrity

    def cameo(self, cid, text):
        """A rescued character pops up next to him, says something, and pops away."""
        c = CHARACTERS[cid]
        w, h = self.screen.get_size()
        side = -1 if self.pos.x > w / 2 else 1
        spot = self.pos + pygame.Vector2(side * 150, -40)
        spot.x = min(max(spot.x, 100), w - 100)
        spot.y = min(max(spot.y, 150), h - 100)
        npc = {"id": cid, "voice": c["voice"], "bubble_at": c["bubble_at"], "state": "out",
               "pos": spot, "scale": 4, "squash": 0.0}
        self.npcs[cid] = npc
        t = 0.0
        while t < 0.2:
            t += yield
            npc["squash"] = min(1.0, t / 0.2)
        self.sounds.dom()
        yield from self.say(text, 1.3, speaker=npc)
        t = 0.0
        while t < 0.2:
            t += yield
            npc["squash"] = max(0.05, 1 - t / 0.2)
        del self.npcs[cid]

    # ---- chapter 6: GUARDIAN ----
    def chapter_six(self):
        """The finale: both fights at once-ish, crack guardian.sys, then the choice."""
        rescued = self.memory.data.get("rescued", [])
        self.bonus_integrity = 1 if "tempy" in rescued else 0
        self.bug_slow = 0.8 if "cookie" in rescued else 1.0
        self.revives = 1 if "save" in rescued else 0
        self.story_setup()
        yield from self.wait(0.8)
        self.sounds.alarm()
        self.alert = ("FULL LOCKDOWN", "GUARDIAN", "REMOVING ALL THREATS.")
        yield from self.say(self.line("ch6_start"), 2.0)
        self.alert = None
        if rescued:
            yield from self.say(self.line("ch6_help"), 1.4)
            for cid in rescued:
                yield from self.cameo(cid, CHARACTERS[cid]["help"])
        else:
            yield from self.say(self.line("ch6_alone"), 2.0)

        # Part one: the scan, harder.
        self.start_scan()
        yield from self.say(self.line("ch6_scan"), 1.0, skippable=False)
        self.told_hidden = True
        yield from self.scan_battle(FINAL_SCAN_WAVES)
        self.end_scan()
        # Part two: the bugs, more of them.
        yield from self.start_bugs(("FULL LOCKDOWN", "GUARDIAN", "DEPLOYING EVERYTHING."))
        yield from self.say(self.line("ch6_bugs"), 1.0, skippable=False)
        yield from self.bug_battle(FINAL_BUG_WAVES)
        self.end_bugs()
        self.memory.change("protected_him")
        yield from self.say(self.line("ch6_fight_done"), 2.0)

        # guardian.sys: three locks. Friends you rescued each break one.
        self.open_files("SYSTEM", ["THIS PC", "C:", "SYSTEM"], [{"name": "guardian.sys", "kind": "locked"}],
                        footer="GUARDIAN.SYS")
        self.locks = [False] * len(LOCKS)
        yield from self.say(self.line("ch6_locks"), 1.6)
        for i, cid in enumerate(["tempy", "cookie", "save"]):
            if cid in rescued:
                yield from self.cameo(cid, CHARACTERS[cid]["lock"])
            else:
                yield from self.say(self.line("ch6_crack_self"), 0.6)
                t = 0.0
                while t < 2.5:
                    t += yield
                    self.lock_progress = t / 2.5
                self.lock_progress = 0.0
            self.locks[i] = True
            self.sounds.dom()
            yield from self.wait(0.3)
        yield from self.wait(0.5)
        self.locks = None
        self.files.entries = [{"name": "guardian.sys", "kind": "log"}]
        self.files.footer = "GUARDIAN.SYS: UNLOCKED"
        while self.files.pop_event() != "guardian.sys":
            yield
        yield from self.read_log_text(*GUARDIAN_LOG)
        yield from self.say(self.line("ch6_log_react"), 2.4)
        self.close_files()

        yield from self.ending_choice()

    def ending_choice(self):
        """The choice. What's allowed depends on how he feels about you."""
        self.story_setup()
        yield from self.say(self.line("ch6_choose"), 0.6)
        tier = self.memory.tier()
        self.choice_panel = ChoicePanel([
            {"id": "helper", "label": "restore helper", "color": GREEN,
             "locked": None if tier == "friend" else "HE DOESN'T TRUST YOU ENOUGH"},
            {"id": "truce", "label": "let them both stay", "color": (80, 130, 220), "locked": None},
            {"id": "malicious", "label": "delete guardian", "color": RED,
             "locked": None if tier == "annoyed" else "HE WON'T DO THAT"},
        ])
        self.stage = "choice"
        self.set_click_through(False)
        if self.hwnd:
            ctypes.windll.user32.SetForegroundWindow(self.hwnd)
        while not self.choice_panel.picked:
            yield
        ending = self.choice_panel.picked
        self.choice_panel = None
        self.stage = "story"
        self.set_click_through(True)
        yield from self.ending(ending)
        self.game_over = True

    def ending(self, name):
        self.memory.set_flag(f"ending_{name}")
        self.memory.data["last_ending"] = name
        self.memory.save()
        if name == "helper":
            self.sounds.dom(last=True)
            self.alert = ("GUARDIAN.SYS", "HELPER.EXE", "STATUS: TRUSTED")
            yield from self.wait(1.6)
            self.alert = None
            for key in ("end_helper_1", "end_helper_2", "end_helper_3"):
                yield from self.say(self.line(key), 2.4)
            card = ("THE END", "ENDING: HELPER", (90, 210, 110))
        elif name == "truce":
            self.sounds.dom(last=True)
            self.alert = ("GUARDIAN.SYS", "HELPER.EXE", "STATUS: MONITORED")
            yield from self.wait(1.6)
            self.alert = None
            for key in ("end_truce_1", "end_truce_2"):
                yield from self.say(self.line(key), 2.4)
            card = ("THE END", "ENDING: TRUCE", (110, 160, 235))
        else:
            self.sounds.alarm()
            self.alert = ("GUARDIAN.SYS", "DELETED", "NOBODY IS WATCHING.")
            t = 0.0
            while t < 1.5:
                t += yield
                self.shake = pygame.Vector2(random.uniform(-14, 14), random.uniform(-6, 6))
            self.shake = pygame.Vector2()
            self.alert = None
            self.angry = True
            self.sprite = ANGRY_A
            for key in ("end_mal_1", "end_mal_2", "end_mal_3"):
                yield from self.say(self.line(key), 2.4)
            card = ("THE END", "ENDING: MALICIOUS", (225, 40, 40))
        self.end_card = card
        self.skip_card = False
        t = 0.0
        while t < 8.0 and not self.skip_card:
            t += yield

    # ---- the SYSTEM key ----
    def key_action(self, action, npc=None):
        """The key's little moments: Save shows it, gives it to him, he takes it
        out, and it unlocks the SYSTEM folder."""
        if action == "key_appear":  # pops up beside Save
            self.key = {"pos": npc["pos"] + pygame.Vector2(0, -20 * npc["scale"]),
                        "angle": 0, "size": 0.0, "follow": False}
            self.sounds.dom()
            yield from self.key_grow(1.0)
        elif action == "key_give":  # floats over to him, into his pocket
            yield from self.key_glide(self.key_above_him(), 0.7)
            yield from self.key_grow(0.0)
            self.key = None
        elif action == "key_out":  # he holds it up; it bobs along above his head
            self.key = {"pos": self.key_above_him(), "angle": 0, "size": 0.0, "follow": True}
            self.sounds.dom()
            yield from self.key_grow(1.0)
        elif action == "key_unlock":  # into the padlock, turn, click
            self.key["follow"] = False
            yield from self.key_glide(pygame.Vector2(self.locked_folder.center), 0.35)
            t = 0.0
            while t < 0.3:
                t += yield
                self.key["angle"] = -90 * min(1.0, t / 0.3)
            self.sounds.talk("save")  # click
            yield from self.wait(0.2)
            self.key = None

    def key_above_him(self):
        bob = math.sin(self.key_time * 5) * 2 * self.scale
        return self.pos + pygame.Vector2(0, -22 * self.scale + bob)

    def key_glide(self, target, secs):
        start = pygame.Vector2(self.key["pos"])
        t = 0.0
        while t < secs:
            t += yield
            k = min(1.0, t / secs)
            k = k * k * (3 - 2 * k)  # ease in and out
            self.key["pos"] = start.lerp(target, k)

    def key_grow(self, size, secs=0.2):
        start = self.key["size"]
        t = 0.0
        while t < secs:
            t += yield
            self.key["size"] = start + (size - start) * min(1.0, t / secs)

    def draw_key(self):
        size = int(32 * KEY_SCALE * self.key["size"])
        if size <= 0:
            return
        img = self.key_img
        rect = pygame.Rect(0, 0, size, size)
        rect.center = self.key["pos"]
        if self.wants_white(rect):
            img = img.copy()
            img.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
        img = pygame.transform.rotate(pygame.transform.scale(img, (size, size)), self.key["angle"])
        self.screen.blit(img, img.get_rect(center=self.key["pos"]))

    def meet(self, cid):
        """A deleted character pops out of the bin and talks with him."""
        npc = self.npcs[cid]
        win = self.files.window
        npc["pos"] = pygame.Vector2(win.right + (self.pos.x - win.right) * 0.4, self.pos.y)
        npc["state"] = "out"
        t = 0.0
        while t < 0.25:  # pop!
            t += yield
            npc["squash"] = min(1.0, t / 0.25)
        self.sounds.dom()
        for who, text in CHARACTERS[cid]["talk"]:
            if who == "do":
                yield from self.key_action(text, npc)
            elif who == "them":
                yield from self.say(text, 2.4, speaker=npc)
            else:
                yield from self.say(self.line(text), 1.8)
        yield from self.wait(0.3)
        npc["state"] = "bin"

    def rescue(self):
        """GUARDIAN empties the bin: drag them out of the window before it's done."""
        self.sounds.alarm()
        self.alert = ("RECYCLE BIN", "EMPTYING...", "ALL ITEMS WILL BE DESTROYED.")
        yield from self.say(self.line("ch4_shred"), 0.8, skippable=False)
        self.alert = None
        self.rescuing = True
        self.shred = 0.0
        while self.shred < 1.0 and any(n["state"] != "out" for n in self.npcs.values()):
            self.shred += (yield) / RESCUE_TIME
        self.rescuing = False
        self.held_npc = None
        saved = [cid for cid, n in self.npcs.items() if n["state"] == "out"]
        lost = [cid for cid in self.npcs if cid not in saved]
        for cid in lost:
            self.npcs[cid]["state"] = "shredded"
        self.files.entries = [e for e in self.files.entries if e["name"] in saved]
        self.sounds.dom(last=True)
        self.shred = 1.0
        for cid in saved:
            self.memory.change("rescued_file")
        for cid in lost:
            self.memory.change("lost_file")
        self.memory.data["rescued"] = saved
        self.memory.save()
        yield from self.wait(0.8)
        key = "ch4_saved_all" if not lost else "ch4_saved_some" if saved else "ch4_saved_none"
        yield from self.say(self.line(key), 2.4)
        for cid in saved:
            yield from self.say("thank you!!", 1.0, speaker=self.npcs[cid])
        self.shred = 0.0

    def files_mouse(self, e):
        """Clicks in the FILES window, or dragging characters out during the rescue."""
        if self.log_view:
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.log_click()
            return
        if not self.rescuing:
            if e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                self.files.click(e.pos)
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for cid, npc in self.npcs.items():
                icon = self.files.rects.get(cid)
                if npc["state"] == "bin" and icon and icon.collidepoint(e.pos):
                    self.held_npc = cid
                    npc["state"] = "held"
                    npc["pos"] = pygame.Vector2(e.pos)
        elif e.type == pygame.MOUSEMOTION and self.held_npc:
            self.npcs[self.held_npc]["pos"] = pygame.Vector2(e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.held_npc:
            npc = self.npcs[self.held_npc]
            npc["state"] = "bin" if self.files.window.collidepoint(e.pos) else "out"
            if npc["state"] == "out":
                self.sounds.dom()
            self.held_npc = None

    def story_setup(self):
        """He stands on the right of the desktop, ready to talk."""
        self.stage = "story"
        self.scale = STORY_SCALE
        self.hidden = False
        w, h = self.screen.get_size()
        self.pos = pygame.Vector2(w * 0.78, h * 0.62)
        self.facing = -1
        self.sprite = WALK_A

    def open_files(self, title, path, entries, footer="", interactive=True):
        """Open a FILES window. interactive=False: he does the clicking, you watch."""
        self.files = FilesApp(title)
        self.files.show(path, entries, footer)
        self.stage = "files"
        self.draw()  # lay out the icons
        if interactive:
            self.set_click_through(False)
            if self.hwnd:
                ctypes.windll.user32.SetForegroundWindow(self.hwnd)

    def close_files(self):
        self.files = None
        self.scale = STORY_SCALE
        self.stage = "story"
        self.set_click_through(True)

    def wander_line(self):
        options = [f"ch2_wander_{i}" for i in range(1, 6) if f"ch2_wander_{i}" != self.last_wander]
        self.last_wander = random.choice(options)
        return self.last_wander

    def scan_caught(self):
        self.memory.change("let_him_get_caught")
        self.dragging = False
        self.talk = None
        self.sprite = WALK_A
        self.sounds.alarm()
        self.alert = ("THREAT FOUND", f"{NAME}.exe", "QUARANTINING...")
        self.caged = True
        yield from self.say(self.line("ch2_caught"), 1.8, skippable=False)
        self.caged = False
        self.alert = None
        self.fight.integrity = self.fight.max_integrity
        yield from self.wait(0.5)

    def hitbox(self):
        """The part of his sprite that's actually him (not empty space)."""
        s = self.scale
        left, top = self.pos.x - 16 * s, self.pos.y - 16 * s
        return pygame.Rect(left + 7 * s, top + 11 * s, 15 * s, 19 * s)

    def scan_mouse(self, e):
        """Pick him up, carry him, drop him (snapping onto a nearby icon)."""
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.hitbox().inflate(30, 30).collidepoint(e.pos):
                self.dragging = True
                self.drag_offset = self.pos - pygame.Vector2(e.pos)
        elif e.type == pygame.MOUSEMOTION and self.dragging:
            self.pos = pygame.Vector2(e.pos) + self.drag_offset
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.dragging:
            self.dragging = False
            spot = self.fight.snap(self.hitbox().center)
            if spot:
                self.pos += pygame.Vector2(spot) - pygame.Vector2(self.hitbox().center)

    def start_talk(self, key, secs=1.6):
        """Say a line in the background (cuts off any line already going)."""
        self.talk = self.say(self.line(key), secs, skippable=False)
        next(self.talk)

    def step_talk(self, dt):
        if self.talk:
            try:
                self.talk.send(dt)
            except StopIteration:
                self.talk = None

    def story_after(self):
        self.stage = "story"
        self.guardian = None
        self.scale = STORY_SCALE
        w, h = self.screen.get_size()
        self.pos = pygame.Vector2(w / 2, h * 0.6)
        self.sprite = WALK_A
        self.facing = 1
        yield from self.wait(0.5)
        for key in ("freed_1", "freed_2", "freed_3", "freed_4", "freed_5"):
            yield from self.say(self.line(key), 2.4)

    def go_fullscreen(self):
        """Turn the window into an opaque, borderless window over the main monitor."""
        user32 = ctypes.windll.user32
        w, h = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        if self.on_desktop:
            self.set_click_through(False)
        else:
            pygame.display.quit()
            os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"
            pygame.display.init()
            self.screen = pygame.display.set_mode((w, h), pygame.NOFRAME)
            pygame.display.set_caption("Malicious")
            self.hwnd = pygame.display.get_wm_info().get("window")
            if self.hwnd:
                user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x1 | 0x2)  # topmost
        if self.hwnd:
            user32.SetForegroundWindow(self.hwnd)

    def ask(self):
        """Show the green/red buttons and wait for a click. Returns True for green."""
        self.choice = None
        self.asking = True
        self.set_click_through(False)
        while self.choice is None:
            yield
        self.asking = False
        self.set_click_through(True)
        return self.choice

    def earthquake(self):
        # Safety net in case the game dies before it can put things back.
        if not BACKUP.exists():
            BACKUP.parent.mkdir(parents=True, exist_ok=True)
            BACKUP.write_text(json.dumps(self.original, indent=1))
            self.wrote_backup = True
        self.quaked = True

        # Snapshot the desktop as it looks right now, without us on it.
        if not self.capture_hidden:
            self.hide_overlay = True
            yield from self.wait(0.1)
        self.quake_bg = self.grab_screen()
        self.hide_overlay = False
        self.sounds.quake()

        icons = self.on_screen_icons()
        self.carried = None
        self.covers = []
        self.moved.clear()
        cells = self.grid_cells()
        random.shuffle(cells)
        targets = {pidl: self.view_pos(self.icon_rect(cell, screen=True)) for (pidl, _), cell in zip(icons, cells)}
        start = {pidl: pos for pidl, pos in icons}

        t = tick = 0.0
        while t < QUAKE_TIME:
            dt = yield
            t += dt
            tick += dt
            power = QUAKE_SHAKE * min(1.0, (QUAKE_TIME - t) / 0.6)  # settle down at the end
            self.shake = pygame.Vector2(random.uniform(-power, power), random.uniform(-power, power))
            self.sprite = (FLAIL_1, FLAIL_2)[int(t / FLAIL_FRAME_TIME) % 2]
            self.mouth_open = True  # yelling
            if self.capture_hidden:  # live picture of the icons sliding around
                self.quake_bg = self.grab_screen()
            if tick >= QUAKE_TICK:
                tick = 0.0
                k = min(1.0, t / QUAKE_TIME)
                jiggle = 40 * (1 - k)
                self.icons.move_many([
                    (pidl, (start[pidl][0] + (targets[pidl][0] - start[pidl][0]) * k + random.uniform(-jiggle, jiggle),
                            start[pidl][1] + (targets[pidl][1] - start[pidl][1]) * k + random.uniform(-jiggle, jiggle)))
                    for pidl in targets])
        self.icons.move_many(list(targets.items()))
        self.sprite = WALK_A
        self.mouth_open = False
        self.shake = pygame.Vector2()
        self.quake_bg = None

    def grab_screen(self):
        w, h = self.screen.get_size()
        shot = ImageGrab.grab(bbox=(0, 0, w, h))
        return pygame.image.fromstring(shot.tobytes(), shot.size, shot.mode).convert()

    def undo_earthquake(self):
        """Put every icon back where it was when he arrived."""
        if self.quaked:
            self.icons.apply_layout(self.original)
            self.quaked = False
            if self.wrote_backup:
                BACKUP.unlink(missing_ok=True)

    def enter_desktop(self):
        user32 = ctypes.windll.user32
        w, h = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
        shot = ImageGrab.grab(bbox=(0, 0, w, h))
        self.icons = DesktopIcons()
        self.origin = self.icons.origin()
        self.cell = self.icons.spacing()
        self.original = {self.icons.name(pidl): pos for pidl, pos in self.icons.icons()}
        self.shot_icons = [self.icon_rect(pos) for _, pos in self.icons.icons()]

        # Recreate the window as a borderless, see-through overlay on the main monitor.
        pygame.display.quit()
        os.environ["SDL_VIDEO_WINDOW_POS"] = "0,0"
        pygame.display.init()
        self.screen = pygame.display.set_mode((w, h), pygame.NOFRAME)
        pygame.display.set_caption("Flipguy")
        self.hwnd = pygame.display.get_wm_info()["window"]
        GWL_EXSTYLE, WS_EX_LAYERED, WS_EX_TOOLWINDOW = -20, 0x80000, 0x80
        style = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TOOLWINDOW)
        self.set_click_through(True)
        r, g, b = KEY_COLOR
        user32.SetLayeredWindowAttributes(self.hwnd, r | g << 8 | b << 16, 0, 1)  # LWA_COLORKEY
        user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x1 | 0x2 | 0x10)  # topmost, no move/size/activate
        # Leave us out of screenshots, so we can capture the desktop underneath
        # live while shaking it (WDA_EXCLUDEFROMCAPTURE, Windows 10 2004+).
        self.capture_hidden = bool(user32.SetWindowDisplayAffinity(self.hwnd, 0x11))

        self.shot = pygame.image.fromstring(shot.tobytes(), shot.size, shot.mode).convert()
        self.scale = DESKTOP_SCALE
        self.on_desktop = True

    def set_click_through(self, on):
        user32 = ctypes.windll.user32
        GWL_EXSTYLE, WS_EX_TRANSPARENT = -20, 0x20
        style = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
        style = style | WS_EX_TRANSPARENT if on else style & ~WS_EX_TRANSPARENT
        user32.SetWindowLongW(self.hwnd, GWL_EXSTYLE, style)

    # ---- real desktop icons ----
    def icon_rect(self, pos, screen=False):
        """Screen rect of an icon (image + label) from its icon-view position
        (or from a screen position if screen=True)."""
        x, y = pos if screen else (pos[0] + self.origin[0], pos[1] + self.origin[1])
        return pygame.Rect(x - ICON_LEFT_PAD, y, self.cell[0], self.cell[1] - 4)

    def view_pos(self, rect):
        return rect.x - self.origin[0] + ICON_LEFT_PAD, rect.y - self.origin[1]

    def on_screen_icons(self):
        """(pidl, view position) for icons fully on the main monitor."""
        screen = self.screen.get_rect()
        return [(pidl, pos) for pidl, pos in self.icons.icons()
                if screen.contains(self.icon_rect(pos))]

    def grid_cells(self):
        """Screen positions of every icon slot on the main monitor's work area."""
        user32 = ctypes.windll.user32
        work = ctypes.wintypes.RECT()
        user32.SystemParametersInfoW(0x30, 0, ctypes.byref(work), 0)  # SPI_GETWORKAREA
        # Line the slots up with the existing icon grid.
        screen = self.screen.get_rect()
        mine = [r for r in self.shot_icons if screen.contains(r)]
        sample = mine[0].move(ICON_LEFT_PAD, 0) if mine else pygame.Rect(14, 2, 0, 0)
        x0 = sample.x % self.cell[0]
        y0 = sample.y % self.cell[1]
        return [(x, y)
                for x in range(x0, work.right - self.cell[0] + 1, self.cell[0])
                for y in range(y0, work.bottom - self.cell[1] + 1, self.cell[1])]

    def empty_spot(self, near=None, avoid=()):
        """An icon slot with nothing on it in the screenshot."""
        # Must be empty now AND in the screenshot, since covers come from the screenshot.
        now = [self.icon_rect(pos) for _, pos in self.icons.icons()]
        taken = [r.inflate(-4, -4) for r in now + self.shot_icons + list(avoid)]
        free = [self.icon_rect(c, screen=True) for c in self.grid_cells()]
        free = [r for r in free if r.collidelist(taken) == -1]
        if near:
            return min(free, key=lambda r: (r.centerx - near[0]) ** 2 + (r.centery - near[1]) ** 2)
        return free[-1]  # bottom-right-most: well away from the action

    def put_icons_back(self):
        if self.moved:
            self.icons.move_many(list(self.moved.items()))
            self.moved.clear()

    def cleanup(self):
        if self.icons:
            self.put_icons_back()
            self.undo_earthquake()
            self.icons.close()
        pygame.quit()
        if self.on_desktop and SHOW_DESKTOP:
            DesktopIcons.restore_windows()

    # ---- drawing ----
    def draw(self):
        self.draw_scene()
        if self.toast:
            s = max(2, self.screen.get_height() // 270)
            text = render_text(self.toast[0], (255, 230, 120), s)
            box = text.get_rect(midtop=(self.screen.get_width() / 2, 12 * s)).inflate(8 * s, 6 * s)
            pygame.draw.rect(self.screen, (0, 0, 0), box)
            self.screen.blit(text, text.get_rect(center=box.center))

    def draw_scene(self):
        if self.stage:
            self.draw_stage()
            return
        if self.title_mode:
            self.draw_title()
            return
        self.screen.fill(KEY_COLOR if self.on_desktop else BG_COLOR)
        if self.hide_overlay:
            return
        if self.quake_bg:  # the whole screen, shaken; black shows at the edges
            self.screen.fill((0, 0, 0))
            self.screen.blit(self.quake_bg, self.shake)
        for rect in self.covers:
            self.screen.blit(self.shot, rect, rect)

        pos = self.pos + self.shake
        size = 32 * self.scale
        if self.carried:  # behind him, so his hands overlap its edge
            self.screen.blit(self.carried, self.held_rect(self.carried.get_size(), pos))

        char_rect = self.draw_character(pos)
        if self.bubble:
            self.draw_bubble(char_rect)
        if self.asking:
            self.draw_buttons(char_rect)

    def wants_white(self, rect):
        """True if whatever is behind him is dark, so black lines would vanish."""
        if self.stage == "guardian" or (self.stage and not self.on_desktop):
            return True  # GUARDIAN's vault, or a black screen
        if self.stage == "files" and self.files and self.files.window.collidepoint(rect.center):
            return True  # inside the dark FILES window
        bg = (self.fight.bg if self.fight else self.bugfight.bg if self.bugfight else
              self.shot if self.on_desktop else None)
        if bg is None:
            return False
        area = rect.clip(bg.get_rect())
        if area.w <= 0 or area.h <= 0:
            return False
        r, g, b = pygame.transform.average_color(bg, area)[:3]
        return 0.3 * r + 0.59 * g + 0.11 * b < DARK_BACKGROUND

    def draw_character(self, pos, alpha=255):
        size = 32 * self.scale
        key = POSE_SPRITES[self.sprite][self.mouth_open]
        img = self.frames[key]
        if self.wants_white(pygame.Rect(0, 0, size, size).move(pos.x - size / 2, pos.y - size / 2)):
            if key not in self.white_frames:
                white = img.copy()
                white.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
                self.white_frames[key] = white
            img = self.white_frames[key]
        img = pygame.transform.scale(img, (size, max(1, int(size * self.squash))))
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        char_rect = img.get_rect(center=pos)
        if alpha < 255:
            img = img.copy()
            img.set_alpha(alpha)
        self.screen.blit(img, char_rect)
        return char_rect

    def draw_stage(self):
        """The story scenes and GUARDIAN: on the desktop, or on black if we're not there."""
        if self.stage == "scan":
            self.fight.draw_background(self.screen)
        elif self.stage == "bugs":
            self.bugfight.draw_background(self.screen)
        else:
            self.screen.fill(KEY_COLOR if self.on_desktop else (0, 0, 0))
        w, h = self.screen.get_size()
        if self.end_card:
            self.draw_end_card()
            return
        if self.end_text:
            img = render_text(self.end_text, (200, 200, 200), max(2, h // 180))
            box = img.get_rect(center=(w / 2, h / 2)).inflate(img.get_height() * 2, img.get_height() * 2)
            pygame.draw.rect(self.screen, (0, 0, 0), box)
            self.screen.blit(img, img.get_rect(center=box.center))
            return
        if self.stage == "guardian":
            self.guardian.draw(self.screen)
        if self.stage == "files":
            self.draw_files()
        if self.locked_folder:
            self.draw_locked_folder()
        if self.hidden:
            char_rect = pygame.Rect(self.pos, (0, 0))
        else:  # tucked behind an icon: faint, peeking out
            char_rect = self.draw_character(self.pos + self.shake, 170 if self.scan_hidden else 255)
        if self.stage == "scan":
            self.fight.draw_scan(self.screen)
            self.fight.draw_meter(self.screen)
        self.draw_npcs()
        if self.stage == "bugs":
            self.bugfight.draw(self.screen)
        if self.locks is not None:
            self.draw_locks()
        if self.stage == "choice" and self.choice_panel:
            self.choice_panel.draw(self.screen)
        if self.key:
            self.draw_key()
        if self.log_view:
            self.draw_log_view()
        if self.caged:
            self.draw_bars(char_rect)
        if self.alert:
            self.draw_alert()
        if self.bubble and self.speaker and self.speaker.get("rect"):
            self.draw_bubble(self.speaker["rect"], self.speaker["scale"], self.speaker["bubble_at"])
        elif self.bubble and not self.hidden:
            self.draw_bubble(char_rect)

    def draw_files(self):
        s = self.files.layout(self.screen)
        hide = [cid for cid, n in self.npcs.items() if n["state"] != "bin"]
        self.files.draw(self.screen, lambda entry: self.npc_image(entry["name"], max(1, s - 1), True), hide)
        if self.shred:  # the shredder bar along the bottom of the window
            win = self.files.window
            bar = pygame.Rect(win.x + 6 * s, win.bottom - 20 * s, win.w - 12 * s, 7 * s)
            pygame.draw.rect(self.screen, (10, 12, 20), bar)
            pygame.draw.rect(self.screen, guardian.ALERT, (bar.x, bar.y, int(bar.w * min(1, self.shred)), bar.h))
            label = render_text("EMPTYING RECYCLE BIN", guardian.TEXT, s - 1)
            self.screen.blit(label, label.get_rect(center=bar.center))

    def draw_npcs(self):
        for cid, npc in self.npcs.items():  # characters out on the desktop (or being dragged)
            if npc["state"] in ("out", "held"):
                sc = npc.get("scale", STORY_SCALE) if npc["state"] == "out" else STORY_SCALE - 2
                img = self.npc_image(cid, sc, None, npc["squash"], npc.get("mouth_open", False))
                npc["rect"] = img.get_rect(center=npc["pos"])
                self.screen.blit(img, npc["rect"])

    def draw_locks(self):
        """guardian.sys's three locks, breaking one by one."""
        w, h = self.screen.get_size()
        s = max(2, h // 270)
        win = self.files.window
        box = pygame.Rect(win.x + 10 * s, win.y + 60 * s, win.w - 20 * s, 40 * s)
        pygame.draw.rect(self.screen, (8, 10, 16), box)
        pygame.draw.rect(self.screen, (0, 0, 0), box, s)
        step = box.w // len(LOCKS)
        current = self.locks.index(False) if False in self.locks else None
        for i, name in enumerate(LOCKS):
            cx = box.x + step * i + step // 2
            if self.locks[i]:
                pygame.draw.rect(self.screen, (60, 190, 70), (cx - 5 * s, box.y + 8 * s, 10 * s, 8 * s))
            else:
                files_app.draw_padlock(self.screen, (cx, box.y + 12 * s), s)
            label = render_text(name, guardian.TEXT if not self.locks[i] else (60, 190, 70), s - 1)
            self.screen.blit(label, label.get_rect(midtop=(cx, box.y + 22 * s)))
            if i == current and self.lock_progress:
                bar = pygame.Rect(cx - 20 * s, box.y + 31 * s, 40 * s, 4 * s)
                pygame.draw.rect(self.screen, (40, 44, 60), bar)
                pygame.draw.rect(self.screen, guardian.ALERT, (bar.x, bar.y, int(bar.w * self.lock_progress), bar.h))

    def draw_end_card(self):
        title, subtitle, color = self.end_card
        self.screen.fill((0, 0, 0))
        w, h = self.screen.get_size()
        s = max(2, h // 270)
        big = render_text(title, (240, 240, 240), s * 4)
        self.screen.blit(big, big.get_rect(center=(w / 2, h * 0.4)))
        sub = render_text(subtitle, color, s * 2)
        self.screen.blit(sub, sub.get_rect(center=(w / 2, h * 0.55)))
        thanks = render_text("THANKS FOR PLAYING", (140, 140, 150), s)
        self.screen.blit(thanks, thanks.get_rect(center=(w / 2, h * 0.68)))

    def draw_locked_folder(self):
        s = max(2, self.screen.get_height() // 270)
        files_app.draw_folder(self.screen, self.locked_folder, s)
        label = render_text("SYSTEM", (240, 240, 240), s - 1)
        back = label.get_rect(midtop=(self.locked_folder.centerx, self.locked_folder.bottom + 2 * s)).inflate(2 * s, 2 * s)
        pygame.draw.rect(self.screen, (0, 0, 0), back)
        self.screen.blit(label, label.get_rect(center=back.center))
        if self.folder_locked:
            files_app.draw_padlock(self.screen, self.locked_folder.center, s)

    def draw_log_view(self):
        """A memory log, typing itself out in a little window."""
        title, text, shown = self.log_view
        w, h = self.screen.get_size()
        s = max(2, h // 270)
        visible = text[:int(shown * LOG_TYPE_SPEED)]
        lines = files_app._wrap(visible, 34) or [""]
        box = pygame.Rect(0, 0, 150 * s, (len(files_app._wrap(text, 34)) * 9 + 38) * s)
        box.center = (w * 0.32, h * 0.43)
        pygame.draw.rect(self.screen, (8, 10, 16), box)
        pygame.draw.rect(self.screen, guardian.TITLE_BAR, (box.x, box.y, box.w, 12 * s))
        self.screen.blit(render_text(title, guardian.TEXT, s), (box.x + 5 * s, box.y + 4 * s))
        for i, part in enumerate(lines):
            self.screen.blit(render_text(part, (140, 230, 150), s), (box.x + 6 * s, box.y + (18 + i * 9) * s))
        hint = render_text("CLICK TO CLOSE", guardian.DIM, s - 1)
        self.screen.blit(hint, hint.get_rect(bottomright=(box.right - 5 * s, box.bottom - 4 * s)))
        pygame.draw.rect(self.screen, (0, 0, 0), box, s)

    def npc_image(self, cid, scale, white=None, squash=1.0, mouth_open=False):
        """A deleted character's sprite; white on dark backgrounds."""
        img = self.npc_frames[cid][mouth_open]
        size = 32 * scale
        if white is None:
            white = self.wants_white(pygame.Rect(0, 0, size, size).move(
                self.npcs[cid]["pos"].x - size / 2, self.npcs[cid]["pos"].y - size / 2))
        if white:
            img = img.copy()
            img.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
        return pygame.transform.scale(img, (size, max(1, int(size * squash))))

    def draw_bars(self, rect):
        s = self.scale
        cage = rect.inflate(-8 * s, -6 * s)
        color = (120, 124, 150)
        for x in range(cage.x, cage.right + 1, 4 * s):
            pygame.draw.rect(self.screen, color, (x, cage.y, s, cage.h))
        pygame.draw.rect(self.screen, color, (cage.x, cage.y, cage.w + s, s))
        pygame.draw.rect(self.screen, color, (cage.x, cage.bottom - s, cage.w + s, s))

    def draw_alert(self):
        w, h = self.screen.get_size()
        s = max(2, h // 270)
        top, middle, bottom = self.alert
        lines = [render_text(top, guardian.ALERT, s + 1),
                 render_text(middle, guardian.TEXT, s),
                 render_text(bottom, guardian.DIM, s - 1)]
        box = pygame.Rect(0, 0, max(l.get_width() for l in lines) + 30 * s, 60 * s)
        box.midtop = (w / 2, h * 0.08)
        pygame.draw.rect(self.screen, guardian.PANEL, box)
        pygame.draw.rect(self.screen, guardian.TITLE_BAR, (box.x, box.y, box.w, 12 * s))
        guardian.draw_eye(self.screen, (box.x + 10 * s, box.y + 6 * s), s)
        self.screen.blit(render_text("GUARDIAN", guardian.TEXT, s), (box.x + 20 * s, box.y + 4 * s))
        y = box.y + 18 * s
        for l in lines:
            self.screen.blit(l, (box.x + 15 * s, y))
            y += l.get_height() + 5 * s
        pygame.draw.rect(self.screen, (0, 0, 0), box, s)

    def draw_title(self):
        self.screen.fill((0, 0, 0))
        w, h = self.screen.get_size()
        text = TITLE[:self.title_shown]
        native = pygame.Surface((text_width(TITLE), 5), pygame.SRCALPHA)
        draw_text(native, [text], 0, 0, len(text), color=TITLE_COLOR)
        scale = max(1, int(w * 0.6) // native.get_width())
        img = pygame.transform.scale(native, (native.get_width() * scale, 5 * scale))
        # Each letter lands with a little jolt.
        jolt = self.title_hit * scale * 0.6
        self.title_hit = max(0.0, self.title_hit - 0.12)
        offset = (random.uniform(-jolt, jolt), random.uniform(-jolt, jolt))
        title_rect = img.get_rect(center=(w / 2 + offset[0], h / 2 + offset[1]))
        self.screen.blit(img, title_rect)

        if self.show_start:
            bscale = max(2, scale // 3)
            held = pygame.mouse.get_pressed()[0] and self.start_rect.collidepoint(pygame.mouse.get_pos())
            button = render_button("start", GREEN, bscale, pressed=held)
            self.start_rect = button.get_rect(midtop=(w / 2, title_rect.bottom + scale * 3))
            self.screen.blit(button, self.start_rect)
            self.promo.draw(self.screen)

        if self.title_fade:
            fade = pygame.Surface((w, h))
            fade.set_alpha(int(255 * self.title_fade))
            self.screen.blit(fade, (0, 0))

    def draw_bubble(self, char_rect, sprite_scale=None, anchor=None):
        """Bubble with its tail at `anchor` (sprite pixels). Without one it's his
        head, which moves to the other side when the bubble flips."""
        sprite_scale = sprite_scale or self.scale
        kind, text, shown = self.bubble
        scale = (STORY_BUBBLE_SCALE if self.stage and self.stage != "scan" else
                 DESKTOP_BUBBLE_SCALE if self.on_desktop else INTRO_BUBBLE_SCALE)
        screen = self.screen.get_rect()
        ax, ay = anchor or BUBBLE_ANCHOR
        # Tail goes to the upper right of the head; flip to the left side if no room.
        for mirror in (False, True):
            img, tip = self.bubbles.render(kind, text, shown, scale, mirror)
            anchor_x = char_rect.x + (32 - ax if mirror and not anchor else ax) * sprite_scale
            rect = img.get_rect(topleft=(anchor_x - tip[0], char_rect.y + ay * sprite_scale - tip[1]))
            if screen.contains(rect):
                break
        rect.clamp_ip(screen)
        self.screen.blit(img, rect)

    def draw_buttons(self, char_rect):
        scale = DESKTOP_BUBBLE_SCALE
        mouse = pygame.mouse.get_pos()
        held = pygame.mouse.get_pressed()[0]
        yes = render_button("yes", GREEN, scale)
        no = render_button("no", RED, scale)
        gap = 6 * scale
        total = yes.get_width() + gap + no.get_width()
        x = char_rect.centerx - total // 2
        y = char_rect.bottom + 4 * scale
        self.button_rects = {True: yes.get_rect(topleft=(x, y)),
                             False: no.get_rect(topleft=(x + yes.get_width() + gap, y))}
        for choice, (label, color) in {True: ("yes", GREEN), False: ("no", RED)}.items():
            rect = self.button_rects[choice]
            pressed = held and rect.collidepoint(mouse)
            self.screen.blit(render_button(label, color, scale, pressed), rect)

    def typed_code(self):
        """The jump code just typed (on the frame Enter is pressed), else None.
        Reads keys straight from Windows so it works without focus.
        Off in the packaged game: typing "end" in another program would skip the story."""
        if PACKAGED:
            return None
        state = ctypes.windll.user32.GetAsyncKeyState
        fired = None
        for vk in list(range(0x30, 0x3A)) + list(range(0x41, 0x5B)) + [0x0D]:  # 0-9, A-Z, Enter
            down = bool(state(vk) & 0x8000)
            if down and vk not in self.keys_down:
                if vk == 0x0D:
                    fired = next((c for c in [*JUMP_CODES, *REP_CODES] if self.typed.endswith(c)), None)
                    self.typed = ""
                else:
                    self.typed = (self.typed + chr(vk).lower())[-20:]
            (self.keys_down.add if down else self.keys_down.discard)(vk)
        return fired

    def jump_to(self, code):
        """Drop whatever is going on (putting icons back) and jump to a part of the game."""
        self.reset_scene()
        part = JUMP_CODES[code]
        if part == "choice":
            script = self.jump_to_choice()
        else:
            script = self.play_from(part) if part else self.title_screen()
        next(script)
        return script

    def jump_to_choice(self):
        yield from self.back_to_desktop()
        yield from self.ending_choice()

    def set_rep(self, value):
        """Testing shortcut: force the player's reputation."""
        self.memory.data["rep"] = value
        self.memory.save()
        self.toast = [f"REP SET TO {value} ({self.memory.tier().upper()})", 2.5]

    def reset_scene(self):
        self.idling = self.asking = False
        if self.on_desktop:
            self.set_click_through(True)
            self.put_icons_back()
        self.covers = []
        self.carried = None
        self.quake_bg = None
        self.hide_overlay = False
        self.shake = pygame.Vector2()
        self.bubble = None
        self.mouth_open = False
        self.show_start = False
        self.title_fade = 0.0
        self.title_shown = 0
        self.stage = self.guardian = self.end_text = self.alert = self.fight = self.talk = None
        self.caged = self.hidden = self.dragging = self.scan_hidden = False
        self.files = self.speaker = self.held_npc = None
        self.npcs = {}
        self.rescuing = False
        self.locked_folder = self.log_view = self.bugfight = self.key = None
        self.locks = self.choice_panel = self.end_card = None
        self.idling = False
        self.shred = 0.0
        self.angry = False
        self.scale = STORY_SCALE if self.on_desktop else self.scale

    def run(self):
        cc_update.start()
        script = self.script()
        next(script)
        while True:
            dt = self.clock.tick(60) / 1000
            code = self.typed_code()
            if code in REP_CODES:
                self.set_rep(REP_CODES[code])
                code = None
            if code:
                pygame.event.clear()
                script = self.jump_to(code)
                continue
            for e in pygame.event.get():
                if self.show_start and self.promo.handle(e):
                    continue
                if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                    return
                if self.show_start and (
                        (e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.start_rect.collidepoint(e.pos))
                        or (e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN)):
                    self.start_pressed = True
                if self.stage == "guardian" and e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.guardian.click(e.pos)
                if self.stage == "scan" and self.fight:
                    self.scan_mouse(e)
                if self.stage == "files" and self.files:
                    self.files_mouse(e)
                if self.stage == "choice" and self.choice_panel and e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    self.choice_panel.click(e.pos)
                if self.end_card and e.type == pygame.MOUSEBUTTONUP:
                    self.skip_card = True
                if self.stage == "bugs" and self.bugfight and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if self.bugfight.click(e.pos):
                        self.sounds.talk("angry")  # squish
                if self.asking and e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                    for choice, rect in self.button_rects.items():
                        if rect.collidepoint(e.pos):
                            self.choice = choice
            # The desktop overlay usually doesn't have focus, so check keys directly.
            if (self.on_desktop or self.title_mode or self.stage) and ctypes.windll.user32.GetAsyncKeyState(0x1B) & 0x8000:
                return
            if self.show_start and ctypes.windll.user32.GetAsyncKeyState(0x0D) & 0x8000:
                self.start_pressed = True
            space = bool(ctypes.windll.user32.GetAsyncKeyState(0x20) & 0x8000)
            self.skip_pressed = space and not self.space_down
            self.space_down = space
            self.step_talk(dt)  # a line he's saying in the background, if any
            if self.toast:
                self.toast[1] -= dt
                if self.toast[1] <= 0:
                    self.toast = None
            self.key_time += dt
            if self.key and self.key["follow"]:
                self.key["pos"] = self.key_above_him()
            try:
                script.send(dt)
            except StopIteration:
                return
            except Rude:
                script = self.storm_off()
                next(script)
            if self.idling:
                self.idle_time += dt
                self.sprite = (IDLE_1, IDLE_2)[int(self.idle_time / IDLE_FRAME_TIME) % 2]
            self.draw()
            pygame.display.flip()


def smoke():
    """Check that everything loads and the first scene plays (3 seconds, stops well before the desktop part)."""
    game = Game()
    script = game.script()
    next(script)
    for _ in range(180):
        script.send(1 / 60)
        game.draw()
    assert game.bubble, "he never said anything"
    pygame.quit()
    print("SMOKE OK")


def restore():
    if not BACKUP.exists():
        print("No desktop_backup.json here - nothing to restore.")
        return
    icons = DesktopIcons()
    n = icons.restore_layout(BACKUP)
    icons.close()
    BACKUP.unlink()
    print(f"Put {n} icons back where they were.")


if __name__ == "__main__":
    if "--restore" in sys.argv:
        restore()
        sys.exit()
    if "--smoke" in sys.argv:
        smoke()
        sys.exit()
    if "--rep" in sys.argv:
        m = Memory()
        print(f"rep {m.rep} ({m.tier()}), runs {m.runs}")
        sys.exit()
    if "--rep-reset" in sys.argv:
        Memory().reset()
        print("reputation reset")
        sys.exit()
    game = Game()
    try:
        game.run()
    finally:
        game.cleanup()
    sys.exit()
