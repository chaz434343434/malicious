"""GUARDIAN - the (made-up) system watchdog that quarantines him.

A fake security app, drawn in the game's own pixel style. The player has to
find him in the quarantine list and restore him. Clicks come in through
click(); the story script reads what happened with pop_event():

    "restored"        he was restored (the scene is over)
    "wrong"           the player restored some other file
    "deleted_other"   the player deleted some other file
    "delete_step:N"   the player confirmed; confirmation N (of 15) is now showing
    "delete_cancel"   the player backed out of deleting him
    "deleted_him"     the player got through all 15 and deleted him
"""
import pygame

from bubble import render_button, render_text

PANEL = (18, 22, 36)
TITLE_BAR = (44, 52, 86)
ROW = (28, 34, 54)
ROW_SELECTED = (60, 72, 120)
TEXT = (230, 232, 240)
DIM = (130, 136, 160)
ALERT = (215, 45, 45)
GREEN = (60, 190, 70)
RED = (210, 60, 50)
GREY = (90, 92, 104)
# Deleting him takes this many "are you sure?"s. {} is his file name.
DELETE_PROMPTS = [
    ["PERMANENTLY DELETE {}?"],
    ["ARE YOU SURE?"],
    ["ARE YOU REALLY SURE?"],
    ["THIS CANNOT BE UNDONE.", "ARE YOU SURE?"],
    ["{} MAY HAVE FEELINGS.", "ARE YOU SURE?"],
    ["ARE YOU SURE YOU'RE SURE?"],
    ["GUARDIAN IS SURE.", "ARE YOU?"],
    ["HE IS LOOKING AT YOU.", "ARE YOU SURE?"],
    ["LAST CHANCE.", "(NOT REALLY.) ARE YOU SURE?"],
    ["PLEASE READ CAREFULLY.", "ARE YOU SURE?"],
    ["CLICK CANCEL TO KEEP HIM.", "ARE YOU SURE?"],
    ["YOU HAVE SAID YES 11 TIMES.", "ARE YOU SURE?"],
    ["HE WILL NOT COME BACK.", "ARE YOU SURE?"],
    ["THIS IS THE SECOND TO LAST ONE.", "ARE YOU SURE?"],
    ["FINAL CONFIRMATION.", "DELETE {} FOREVER?"],
]
SWAP_BUTTONS_ON = (11, 14)  # sneaky: the buttons trade places on these steps

LEVEL_COLORS = {"SEVERE": (230, 50, 50), "HIGH": (235, 130, 40), "LOW": (225, 200, 60)}


def draw_eye(surface, center, s):
    """GUARDIAN's logo: a blocky watching eye."""
    x, y = center
    for dx, dy, w in ((-3, -2, 6), (-5, -1, 10), (-6, 0, 12), (-5, 1, 10), (-3, 2, 6)):
        pygame.draw.rect(surface, TEXT, (x + dx * s, y + dy * s, w * s, s))
    pygame.draw.rect(surface, ALERT, (x - 2 * s, y - s, 4 * s, 3 * s))
    pygame.draw.rect(surface, (0, 0, 0), (x - s, y - s // 2, 2 * s, 2 * s))


class Guardian:
    def __init__(self, his_name):
        self.him = f"{his_name}.exe"
        self.items = [
            {"name": "homework_final_FINAL2.doc", "level": "LOW"},
            {"name": self.him, "level": "SEVERE"},
            {"name": "free_robux_generator.exe", "level": "SEVERE"},
            {"name": "cat_pic_37.png", "level": "LOW"},
            {"name": "definitely_a_virus.bat", "level": "HIGH"},
        ]
        self.selected = None
        self.dialog = None       # ("restore" | "delete", item) waiting for confirmation
        self.delete_step = 0     # which "are you sure?" we're on while deleting him
        self.status = "THREATS HAVE BEEN QUARANTINED. YOUR PC IS SAFE."
        self.events = []
        self.rects = {}          # clickable things, filled in by draw()
        self.vault = pygame.Rect(0, 0, 0, 0)

    # ---- input ----
    def pop_event(self):
        return self.events.pop(0) if self.events else None

    def click(self, pos):
        hit = next((name for name, rect in self.rects.items() if rect.collidepoint(pos)), None)
        if hit is None:
            return
        if self.dialog:
            action, item = self.dialog
            deleting_him = action == "delete" and item["name"] == self.him
            if hit == "confirm" and deleting_him and self.delete_step < len(DELETE_PROMPTS):
                self.delete_step += 1
                self.events.append(f"delete_step:{self.delete_step}")
            elif hit == "confirm":
                self.dialog = None
                self._do(action, item)
            elif hit == "cancel":
                self.dialog = None
                if deleting_him and self.delete_step > 1:
                    self.events.append("delete_cancel")
                self.delete_step = 0
            return
        if hit.startswith("row"):
            self.selected = int(hit[3:])
        elif hit in ("restore", "delete") and self.selected is not None:
            item = self.items[self.selected]
            if item["name"] == self.him:
                self.dialog = (hit, item)  # he gets a scary confirmation
                self.delete_step = 1 if hit == "delete" else 0
            else:
                self._do(hit, item)

    def _do(self, action, item):
        is_him = item["name"] == self.him
        self.items.remove(item)
        self.selected = None
        if action == "restore":
            self.status = f"{item['name']} WAS RESTORED."
            self.events.append("restored" if is_him else "wrong")
        elif is_him:
            self.status = f"{item['name']} WAS PERMANENTLY DELETED."
            self.events.append("deleted_him")
        else:
            self.status = f"{item['name']} WAS DELETED."
            self.events.append("deleted_other")

    def has_him(self):
        return any(item["name"] == self.him for item in self.items)

    # ---- drawing ----
    def draw(self, screen):
        w, h = screen.get_size()
        s = max(2, h // 270)  # pixel size for text; 4 at 1080p
        win = pygame.Rect(0, 0, int(w * 0.72), int(h * 0.74))
        win.center = (w // 2, h // 2)
        self.rects = {}

        pygame.draw.rect(screen, PANEL, win)
        pygame.draw.rect(screen, TITLE_BAR, (win.x, win.y, win.w, 14 * s))
        draw_eye(screen, (win.x + 12 * s, win.y + 7 * s), s)
        screen.blit(render_text("GUARDIAN SECURITY", TEXT, s), (win.x + 22 * s, win.y + 5 * s))
        pygame.draw.rect(screen, (0, 0, 0), win, s)

        x, y = win.x + 10 * s, win.y + 22 * s
        screen.blit(render_text("QUARANTINE", TEXT, s + 2), (x, y))
        y += 12 * s
        count = f"{len(self.items)} THREATS QUARANTINED" if self.items else "NO THREATS"
        screen.blit(render_text(count, ALERT, s - 1), (x, y))
        y += 10 * s

        # The list, with a vault panel on the right where he's locked up.
        list_w = int(win.w * 0.62)
        row_h = 16 * s
        for i, item in enumerate(self.items):
            row = pygame.Rect(x, y + i * (row_h + 2 * s), list_w, row_h)
            pygame.draw.rect(screen, ROW_SELECTED if i == self.selected else ROW, row)
            screen.blit(render_text(item["name"], TEXT, s), (row.x + 5 * s, row.y + 3 * s))
            screen.blit(render_text(item["level"], LEVEL_COLORS[item["level"]], s - 1),
                        (row.x + 5 * s, row.y + 10 * s))
            quarantined = render_text("QUARANTINED", DIM, s - 1)
            screen.blit(quarantined, quarantined.get_rect(midright=(row.right - 5 * s, row.centery)))
            self.rects[f"row{i}"] = row

        self.vault = pygame.Rect(x + list_w + 10 * s, y, win.right - (x + list_w + 20 * s), 5 * (row_h + 2 * s))
        pygame.draw.rect(screen, (10, 12, 20), self.vault)
        pygame.draw.rect(screen, ALERT if self.has_him() else GREY, self.vault, s)
        label = render_text("VAULT", ALERT if self.has_him() else DIM, s - 1)
        screen.blit(label, label.get_rect(midtop=(self.vault.centerx, self.vault.y + 4 * s)))

        # Buttons and status line along the bottom.
        bs = s + 1
        by = win.bottom - 26 * s
        enabled = self.selected is not None and not self.dialog
        restore = render_button("restore", GREEN if enabled else GREY, bs)
        delete = render_button("delete", RED if enabled else GREY, bs)
        self.rects["restore"] = restore.get_rect(topleft=(x, by))
        self.rects["delete"] = delete.get_rect(topleft=(self.rects["restore"].right + 8 * s, by))
        screen.blit(restore, self.rects["restore"])
        screen.blit(delete, self.rects["delete"])
        screen.blit(render_text(self.status, DIM, s - 1), (x, win.bottom - 9 * s))

        if self.dialog:
            self._draw_dialog(screen, s)

    def _draw_dialog(self, screen, s):
        action, item = self.dialog
        if action == "restore":
            lines = [f"WARNING: {item['name']} IS MALICIOUS.", "RESTORING IT MAY HARM YOUR PC.", "RESTORE ANYWAY?"]
            yes, color = "restore", GREEN
        elif item["name"] == self.him:
            lines = [l.format(item["name"]) for l in DELETE_PROMPTS[self.delete_step - 1]]
            lines.append(f"({self.delete_step} OF {len(DELETE_PROMPTS)})")
            yes, color = "delete", RED
        else:
            lines = [f"PERMANENTLY DELETE {item['name']}?", "THIS CANNOT BE UNDONE."]
            yes, color = "delete", RED
        texts = [render_text(l, TEXT, s) for l in lines]
        box = pygame.Rect(0, 0, max(t.get_width() for t in texts) + 24 * s, len(texts) * 9 * s + 34 * s)
        box.center = screen.get_rect().center
        pygame.draw.rect(screen, PANEL, box)
        pygame.draw.rect(screen, ALERT, (box.x, box.y, box.w, 4 * s))
        pygame.draw.rect(screen, (0, 0, 0), box, s)
        for i, t in enumerate(texts):
            screen.blit(t, (box.x + 12 * s, box.y + 10 * s + i * 9 * s))
        confirm = render_button(yes, color, s + 1)
        cancel = render_button("cancel", GREY, s + 1)
        first, second = (cancel, confirm) if self.delete_step in SWAP_BUTTONS_ON else (confirm, cancel)
        left = first.get_rect(bottomleft=(box.x + 12 * s, box.bottom - 8 * s))
        right = second.get_rect(bottomleft=(left.right + 8 * s, box.bottom - 8 * s))
        self.rects = {"confirm": left, "cancel": right} if first is confirm else {"confirm": right, "cancel": left}
        screen.blit(confirm, self.rects["confirm"])
        screen.blit(cancel, self.rects["cancel"])


class ChoicePanel:
    """GUARDIAN.SYS's edit screen: the ending choice. Options the player's
    reputation doesn't allow are shown greyed out with the reason."""

    def __init__(self, options):
        self.options = options   # [{"id", "label", "color", "locked": reason or None}]
        self.rects = {}
        self.picked = None

    def click(self, pos):
        for oid, rect in self.rects.items():
            option = next(o for o in self.options if o["id"] == oid)
            if rect.collidepoint(pos) and not option["locked"]:
                self.picked = oid

    def draw(self, screen):
        w, h = screen.get_size()
        s = max(2, h // 270)
        box = pygame.Rect(0, 0, 150 * s, (40 + 26 * len(self.options)) * s)
        box.center = (w * 0.36, h * 0.5)
        pygame.draw.rect(screen, PANEL, box)
        pygame.draw.rect(screen, TITLE_BAR, (box.x, box.y, box.w, 14 * s))
        draw_eye(screen, (box.x + 12 * s, box.y + 7 * s), s)
        screen.blit(render_text("GUARDIAN.SYS", TEXT, s), (box.x + 22 * s, box.y + 5 * s))
        screen.blit(render_text("EDIT: HELPER.EXE", DIM, s), (box.x + 8 * s, box.y + 20 * s))
        self.rects = {}
        y = box.y + 32 * s
        for option in self.options:
            locked = option["locked"]
            button = render_button(option["label"], GREY if locked else option["color"], s + 1)
            rect = button.get_rect(topleft=(box.x + 8 * s, y))
            screen.blit(button, rect)
            if locked:
                why = render_text(f"LOCKED: {locked}", DIM, s - 1)
                screen.blit(why, (box.x + 8 * s, rect.bottom + 2 * s))
            else:
                self.rects[option["id"]] = rect
            y += 26 * s
        pygame.draw.rect(screen, (0, 0, 0), box, s)
