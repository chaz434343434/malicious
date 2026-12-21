"""Chapter 5's fight: GUARDIAN sends bugs crawling at him; click to squash them.

Drawn over a screenshot of the desktop (like the scan fight) so clicks can't
land on the real desktop. BugFight handles the bugs; the story script in
flipguy.py decides what a bite means.
"""
import math
import random

import pygame

from scan import MAX_INTEGRITY, draw_integrity

# Two frames of a little pixel bug (legs wiggle). R = body, D = dark, W = eye.
BUG_FRAMES = [
    [".D.....D.",
     "..D...D..",
     "..RRRRR..",
     "DRRWRWRRD",
     ".RRRRRRR.",
     "DRRRRRRRD",
     "..RRRRR..",
     ".D.....D."],
    ["..D...D..",
     "..D...D..",
     "..RRRRR..",
     ".RRWRWRR.",
     "DRRRRRRRD",
     ".RRRRRRR.",
     "D.RRRRR.D",
     "..D...D.."],
]
COLORS = {"R": (205, 40, 45), "D": (60, 10, 14), "W": (255, 240, 240)}


def bug_image(frame, scale, hurt=False):
    rows = BUG_FRAMES[frame]
    img = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                img.set_at((x, y), (255, 255, 255) if hurt and c == "R" else COLORS[c])
    return pygame.transform.scale(img, (img.get_width() * scale, img.get_height() * scale))


class Bug:
    def __init__(self, pos, speed, scale, hp):
        self.pos = pygame.Vector2(pos)
        self.speed = speed
        self.scale = scale
        self.hp = hp
        self.hurt = 0.0      # white flash after a click
        self.t = random.uniform(0, 1)

    def rect(self):
        w, h = len(BUG_FRAMES[0][0]) * self.scale, len(BUG_FRAMES[0]) * self.scale
        return pygame.Rect(self.pos.x - w / 2, self.pos.y - h / 2, w, h)


class BugFight:
    def __init__(self, background, screen_rect):
        self.bg = background
        self.screen = screen_rect
        self.bugs = []
        self.pops = []       # [pos, time left] little squash bursts
        self.pending = []    # [time until spawn, speed, scale, hp]
        self.integrity = MAX_INTEGRITY
        self.max_integrity = MAX_INTEGRITY  # a friend can raise this
        self.speed_mult = 1.0               # ...or slow the bugs down
        self.flash = 0.0

    def queue(self, count, speed, over, scale=5, hp=1, delay=0.0):
        """Spawn `count` bugs spread over `over` seconds."""
        for i in range(count):
            self.pending.append([delay + over * i / max(1, count), speed, scale, hp])

    def _edge_point(self):
        side = random.choice("lrtb")
        w, h = self.screen.size
        return {"l": (-30, random.uniform(0, h)), "r": (w + 30, random.uniform(0, h)),
                "t": (random.uniform(0, w), -30), "b": (random.uniform(0, w), h + 30)}[side]

    def busy(self):
        return bool(self.bugs or self.pending)

    def click(self, pos):
        """Squash whatever bug is under the click. True if one was hit."""
        for bug in reversed(self.bugs):
            if bug.rect().inflate(16, 16).collidepoint(pos):
                bug.hp -= 1
                bug.hurt = 0.12
                if bug.hp <= 0:
                    self.bugs.remove(bug)
                    self.pops.append([pygame.Vector2(bug.pos), 0.3, bug.scale])
                return True
        return False

    def update(self, dt, target):
        """Move bugs toward the target rect. Returns how many bit him this frame."""
        self.flash = max(0.0, self.flash - dt * 2.5)
        for p in self.pending:
            p[0] -= dt
        for p in [p for p in self.pending if p[0] <= 0]:
            self.pending.remove(p)
            self.bugs.append(Bug(self._edge_point(), p[1] * self.speed_mult, p[2], p[3]))
        bites = 0
        goal = pygame.Vector2(target.center)
        for bug in list(self.bugs):
            bug.t += dt
            bug.hurt = max(0.0, bug.hurt - dt)
            step = goal - bug.pos
            # a little side-to-side wobble so they skitter
            wobble = pygame.Vector2(-step.y, step.x)
            if wobble.length():
                wobble.scale_to_length(math.sin(bug.t * 9) * 40)
            direction = step + wobble
            if direction.length():
                bug.pos += direction.normalize() * bug.speed * dt
            if bug.rect().colliderect(target):
                self.bugs.remove(bug)
                self.pops.append([pygame.Vector2(bug.pos), 0.3, bug.scale])
                bites += 1
        for p in self.pops:
            p[1] -= dt
        self.pops = [p for p in self.pops if p[1] > 0]
        if bites:
            self.integrity -= bites
            self.flash = 1.0
        return bites

    def draw_background(self, screen):
        screen.blit(self.bg, (0, 0))

    def draw(self, screen):
        for bug in self.bugs:
            img = bug_image(int(bug.t * 8) % 2, bug.scale, bug.hurt > 0)
            angle = -math.degrees(math.atan2(self.screen.centery - bug.pos.y, self.screen.centerx - bug.pos.x)) - 90
            img = pygame.transform.rotate(img, angle)
            screen.blit(img, img.get_rect(center=bug.pos))
        for pos, left, scale in self.pops:  # squash burst: a ring of pixels flying out
            spread = (0.3 - left) * 200 + scale * 2
            for i in range(8):
                a = i * math.pi / 4
                pygame.draw.rect(screen, (230, 60, 60), (pos.x + math.cos(a) * spread, pos.y + math.sin(a) * spread,
                                                         scale, scale))
        if self.flash:
            glow = pygame.Surface(self.screen.size, pygame.SRCALPHA)
            glow.fill((255, 0, 0, int(80 * self.flash)))
            screen.blit(glow, (0, 0))
        draw_integrity(screen, self.integrity, self.max_integrity)
