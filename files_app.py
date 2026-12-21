"""FILES - a pixel-style file browser he snoops through (and the Recycle Bin).

Entries are shown as big icons in a grid. Clicking one queues an event with
its name; the chapter script decides what that means. Characters in the
Recycle Bin are entries whose icon is their sprite.
"""
import pygame

from bubble import render_text
import guardian as g

FOLDER = (235, 190, 70)
FOLDER_DARK = (180, 135, 40)
PAPER = (236, 238, 244)
GAME = (90, 170, 230)


def draw_folder(screen, rect, s):
    tab = pygame.Rect(rect.x, rect.y + 2 * s, rect.w * 2 // 5, 3 * s)
    body = pygame.Rect(rect.x, rect.y + 4 * s, rect.w, rect.h - 4 * s)
    pygame.draw.rect(screen, FOLDER_DARK, tab)
    pygame.draw.rect(screen, FOLDER, body)
    pygame.draw.rect(screen, FOLDER_DARK, body, s)


def draw_padlock(screen, center, s):
    """A little pixel padlock."""
    x, y = center
    pygame.draw.rect(screen, (40, 40, 48), (x - 3 * s, y - 6 * s, 6 * s, 5 * s), s)   # shackle
    pygame.draw.rect(screen, (200, 170, 60), (x - 5 * s, y - 2 * s, 10 * s, 8 * s))  # body
    pygame.draw.rect(screen, (40, 40, 48), (x - s // 2 - 1, y, s + 2, 3 * s))         # keyhole


def draw_paper(screen, rect, s, color=PAPER):
    page = rect.inflate(-rect.w // 4, 0)
    pygame.draw.rect(screen, color, page)
    pygame.draw.rect(screen, (0, 0, 0), page, s)
    for i in range(3):
        pygame.draw.rect(screen, (150, 150, 160), (page.x + 2 * s, page.y + (4 + 3 * i) * s, page.w - 4 * s, s))


class FilesApp:
    def __init__(self, title="FILES"):
        self.title = title
        self.path = []
        self.entries = []      # {"name", "kind": folder|file|game|char, "label", "sprite"}
        self.events = []
        self.rects = {}        # entry name -> its icon rect (filled in by draw)
        self.window = pygame.Rect(0, 0, 0, 0)
        self.footer = ""
        self.highlight = None  # entry he's reaching for / opening

    def show(self, path, entries, footer=""):
        self.path = path
        self.entries = entries
        self.footer = footer

    def pop_event(self):
        return self.events.pop(0) if self.events else None

    def click(self, pos):
        for name, rect in self.rects.items():
            if rect.collidepoint(pos):
                self.events.append(name)
                return

    def layout(self, screen):
        w, h = screen.get_size()
        self.window = pygame.Rect(int(w * 0.06), int(h * 0.1), int(w * 0.52), int(h * 0.66))
        return max(2, h // 270)

    def draw(self, screen, sprite_for=None, hide=()):
        """sprite_for(entry) -> a surface for character entries; entries in `hide` aren't drawn."""
        s = self.layout(screen)
        win = self.window
        pygame.draw.rect(screen, g.PANEL, win)
        pygame.draw.rect(screen, g.TITLE_BAR, (win.x, win.y, win.w, 14 * s))
        draw_folder(screen, pygame.Rect(win.x + 5 * s, win.y + 2 * s, 10 * s, 9 * s), s // 2 or 1)
        screen.blit(render_text(self.title, g.TEXT, s), (win.x + 20 * s, win.y + 5 * s))
        path = pygame.Rect(win.x + 6 * s, win.y + 18 * s, win.w - 12 * s, 11 * s)
        pygame.draw.rect(screen, (10, 12, 20), path)
        screen.blit(render_text(" > ".join(self.path), g.DIM, s - 1), (path.x + 4 * s, path.y + 3 * s))
        pygame.draw.rect(screen, (0, 0, 0), win, s)

        cell_w, cell_h = 34 * s, 36 * s
        cols = max(1, (win.w - 12 * s) // cell_w)
        self.rects = {}
        for i, entry in enumerate(self.entries):
            x = win.x + 6 * s + (i % cols) * cell_w
            y = path.bottom + 6 * s + (i // cols) * cell_h
            icon = pygame.Rect(x + 7 * s, y, 20 * s, 18 * s)
            self.rects[entry["name"]] = pygame.Rect(x, y, cell_w - 2 * s, cell_h - 2 * s)
            if entry["name"] == self.highlight:
                pygame.draw.rect(screen, g.ROW_SELECTED, self.rects[entry["name"]])
            if entry["name"] in hide:
                continue
            kind = entry.get("kind", "folder")
            if kind == "folder":
                draw_folder(screen, icon, s)
            elif kind == "char" and sprite_for:
                img = sprite_for(entry)
                screen.blit(img, img.get_rect(center=icon.center))
            elif kind == "locked":
                draw_paper(screen, icon, s, (150, 152, 164))
                draw_padlock(screen, (icon.centerx, icon.centery + 2 * s), max(1, s // 2))
            else:
                draw_paper(screen, icon, s, {"game": GAME, "log": (190, 230, 195)}.get(kind, PAPER))
            label = entry.get("label", entry["name"])
            for j, part in enumerate(_wrap(label, 10)[:2]):
                text = render_text(part, g.TEXT, max(1, s - 1))
                screen.blit(text, text.get_rect(midtop=(x + cell_w // 2 - s, icon.bottom + 3 * s + j * 6 * s)))
        if self.footer:
            screen.blit(render_text(self.footer, g.DIM, s - 1), (win.x + 6 * s, win.bottom - 9 * s))


def _wrap(text, width):
    words, lines, line = text.split(), [], ""
    for word in words:
        while len(word) > width:  # very long names get chopped
            if line:
                lines.append(line)
                line = ""
            lines.append(word[:width])
            word = word[width:]
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + ([line] if line else [])
