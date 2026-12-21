"""Pixel speech/thought bubbles that stretch to fit their text, plus a tiny pixel font.

Bubbles are built at native pixel size (outline + fill + text), then scaled up
with nearest-neighbour so everything shares one chunky pixel grid.
"""
from pathlib import Path

import pygame

HERE = Path(__file__).parent

LINE_COLOR = (0, 0, 0)
FILL_COLOR = (255, 255, 255)
TEXT_COLOR = (0, 0, 0)
WRAP_WIDTH = 64      # max text line width in native pixels
LINE_GAP = 2         # native pixels between text lines

# 5-pixel-tall font. Lowercase is drawn with these capitals.
_GLYPHS = """
A .#. #.# ### #.# #.#
B ##. #.# ##. #.# ##.
C .## #.. #.. #.. .##
D ##. #.# #.# #.# ##.
E ### #.. ##. #.. ###
F ### #.. ##. #.. #..
G .## #.. #.# #.# .##
H #.# #.# ### #.# #.#
I ### .#. .#. .#. ###
J ..# ..# ..# #.# .#.
K #.# #.# ##. #.# #.#
L #.. #.. #.. #.. ###
M #...# ##.## #.#.# #...# #...#
N #..# ##.# #.## #..# #..#
O .#. #.# #.# #.# .#.
P ##. #.# ##. #.. #..
Q .##. #..# #..# #.#. .#.#
R ##. #.# ##. #.# #.#
S .## #.. .#. ..# ##.
T ### .#. .#. .#. .#.
U #.# #.# #.# #.# ###
V #.# #.# #.# #.# .#.
W #...# #...# #.#.# ##.## #...#
X #.# #.# .#. #.# #.#
Y #.# #.# .#. .#. .#.
Z ### ..# .#. #.. ###
0 ### #.# #.# #.# ###
1 .#. ##. .#. .#. ###
2 ##. ..# .#. #.. ###
3 ##. ..# .#. ..# ##.
4 #.# #.# ### ..# ..#
5 ### #.. ##. ..# ##.
6 .## #.. ### #.# ###
7 ### ..# .#. .#. .#.
8 ### #.# ### #.# ###
9 ### #.# ### ..# ##.
. . . . . #
, .. .. .. .# #.
? ##. ..# .#. ... .#.
! # # # . #
' # # . . .
- ... ... ### ... ...
_ ... ... ... ... ###
( .# #. #. #. .#
> #.. .#. ..# .#. #..
< ..# .#. #.. .#. ..#
) #. .# .# .# #.
/ ..# ..# .#. #.. #..
: . # . # .
"""
FONT = {}
for _line in _GLYPHS.strip().splitlines():
    _ch, *_rows = _line.split(" ")
    FONT[_ch] = _rows
SPACE_WIDTH = 2


def _glyph(ch):
    return FONT.get(ch.upper(), FONT["?"])


def text_width(text):
    widths = [SPACE_WIDTH if c == " " else len(_glyph(c)[0]) for c in text]
    return sum(widths) + max(0, len(widths) - 1)


def wrap(text, max_width=WRAP_WIDTH):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}" if line else word
        if line and text_width(trial) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def render_text(text, color, scale):
    """A line of pixel-font text as a surface."""
    native = pygame.Surface((max(1, text_width(text)), 5), pygame.SRCALPHA)
    draw_text(native, [text], 0, 0, len(text), color=color)
    return pygame.transform.scale(native, (native.get_width() * scale, 5 * scale))


def render_button(label, fill, scale, pressed=False):
    """Blocky pixel button: outline with cut corners, a darker bottom lip, label."""
    tw = text_width(label)
    w, h = max(tw + 8, 20), 11
    dark = tuple(c * 3 // 5 for c in fill)
    surf = pygame.Surface((w, h + 1), pygame.SRCALPHA)
    top = 1 if pressed else 0
    body = pygame.Rect(1, top + 1, w - 2, h - 2)
    surf.fill(dark, (1, 2, w - 2, h - 1))              # lip under the button
    surf.fill(fill, body)
    for x in range(1, w - 1):                             # outline, corners cut
        surf.set_at((x, top), LINE_COLOR)
        surf.set_at((x, h), LINE_COLOR)
    for y in range(top + 1, h):
        surf.set_at((0, y), LINE_COLOR)
        surf.set_at((w - 1, y), LINE_COLOR)
    draw_text(surf, [label], (w - tw) // 2, top + 3, len(label), color=(255, 255, 255))
    return pygame.transform.scale(surf, (w * scale, (h + 1) * scale))


def draw_text(surface, lines, x, y, max_chars, color=TEXT_COLOR):
    """Draw centered lines inside width starting at (x, y); stop after max_chars."""
    for line in lines:
        cx = x
        for ch in line:
            if max_chars <= 0:
                return
            max_chars -= 1
            if ch == " ":
                cx += SPACE_WIDTH + 1
                continue
            rows = _glyph(ch)
            for gy, row in enumerate(rows):
                for gx, px in enumerate(row):
                    if px == "#":
                        surface.set_at((cx + gx, y + gy), color)
            cx += len(rows[0]) + 1
        max_chars -= 1  # the space eaten by wrapping
        y += 5 + LINE_GAP


class BubbleStyle:
    def __init__(self, filename, stretch_col, stretch_row, safe, tip):
        img = pygame.image.load(HERE / "sprites" / filename)
        w, h = img.get_size()
        self.outline = [[img.get_at((x, y)).a > 0 for x in range(w)] for y in range(h)]
        self.stretch_col = stretch_col    # this column is repeated to widen
        self.stretch_row = stretch_row    # this row is repeated to heighten
        self.safe = pygame.Rect(safe)     # where text can go (native pixels)
        self.tip = tip                    # tail end, anchored near the head


class Bubbles:
    def __init__(self):
        self.styles = {
            "speech": BubbleStyle("bubble_speech.png", 14, 15, (4, 11, 19, 10), (3, 27)),
            "thought": BubbleStyle("bubble_thought.png", 22, 7, (5, 5, 21, 6), (5, 24)),
        }
        self._cache = {}

    def render(self, kind, text, shown, scale, mirror=False):
        """Return (surface, tip) with the first `shown` characters of text drawn."""
        key = (kind, text, shown, scale, mirror)
        if key not in self._cache:
            if len(self._cache) > 200:
                self._cache.clear()
            self._cache[key] = self._build(self.styles[kind], text, shown, scale, mirror)
        return self._cache[key]

    def _build(self, style, text, shown, scale, mirror):
        lines = wrap(text)
        tw = max(text_width(l) for l in lines)
        th = len(lines) * 5 + (len(lines) - 1) * LINE_GAP
        dx = max(0, tw + 2 - style.safe.w)
        dy = max(0, th + 2 - style.safe.h)

        # Stretch the outline by repeating one column and one row.
        grid = []
        for y, row in enumerate(style.outline):
            row = row[:style.stretch_col + 1] + [row[style.stretch_col]] * dx + row[style.stretch_col + 1:]
            grid.append(row)
            if y == style.stretch_row:
                grid.extend([list(row) for _ in range(dy)])
        h, w = len(grid), len(grid[0])

        # Anything not reachable from the edge (without crossing outline) is inside.
        outside = [[False] * w for _ in range(h)]
        stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
        while stack:
            x, y = stack.pop()
            if 0 <= x < w and 0 <= y < h and not outside[y][x] and not grid[y][x]:
                outside[y][x] = True
                stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]

        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                if grid[y][x]:
                    surf.set_at((x, y), LINE_COLOR)
                elif not outside[y][x]:
                    surf.set_at((x, y), FILL_COLOR)

        safe = style.safe.inflate(dx, dy)
        safe.topleft = style.safe.topleft
        tip = style.tip[0], style.tip[1] + dy
        if mirror:
            surf = pygame.transform.flip(surf, True, False)
            safe.x = w - safe.right
            tip = (w - 1 - tip[0], tip[1])

        tx = safe.x + (safe.w - tw) // 2
        ty = safe.y + (safe.h - th) // 2
        draw_text(surf, lines, tx, ty, shown)

        surf = pygame.transform.scale(surf, (w * scale, h * scale))
        return surf, (tip[0] * scale, tip[1] * scale)
