"""Chapter 2's fight: GUARDIAN scans the desktop and you hide him behind icons.

The fight is drawn over a screenshot of the desktop. Scan beams sweep across
it and a spotlight hunts him; if one touches him while he isn't hidden
behind an icon, he takes a hit. ScanFight only handles the scan side (beams,
spotlight, hiding spots, the integrity meter); the story script in
flipguy.py moves him, talks, and decides what a hit means.
"""
import math
import random

import pygame

from bubble import render_text

BEAM_WIDTH = 34
BEAM_COLOR = (230, 40, 40)
SPOT_RADIUS = 110
SPOT_SPEED = 260          # px/s while it's chasing him
MAX_INTEGRITY = 3


class Beam:
    def __init__(self, kind, forward, seconds, screen):
        self.kind = kind                      # "v" sweeps sideways, "h" sweeps down/up
        self.forward = forward                # left->right / top->bottom
        length = screen.w if kind == "v" else screen.h
        self.speed = (length + BEAM_WIDTH * 2) / seconds
        self.pos = -BEAM_WIDTH if forward else length + BEAM_WIDTH
        self.end = length + BEAM_WIDTH if forward else -BEAM_WIDTH
        self.hit_him = False
        self.done = False

    def update(self, dt):
        self.pos += self.speed * dt * (1 if self.forward else -1)
        if (self.forward and self.pos >= self.end) or (not self.forward and self.pos <= self.end):
            self.done = True

    def rect(self, screen):
        if self.kind == "v":
            return pygame.Rect(self.pos - BEAM_WIDTH / 2, 0, BEAM_WIDTH, screen.h)
        return pygame.Rect(0, self.pos - BEAM_WIDTH / 2, screen.w, BEAM_WIDTH)


class Spotlight:
    def __init__(self, seconds, screen):
        self.pos = pygame.Vector2(random.choice([0, screen.w]), random.uniform(0, screen.h))
        self.time_left = seconds
        self.cooldown = 0.0
        self.wander_to = pygame.Vector2(screen.center)
        self.done = False

    def update(self, dt, target, hidden, screen):
        self.time_left -= dt
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.time_left <= 0:
            self.done = True
        if hidden:  # lost him: drift around looking
            if self.pos.distance_to(self.wander_to) < 20:
                self.wander_to = pygame.Vector2(random.uniform(0, screen.w), random.uniform(0, screen.h))
            goal, speed = self.wander_to, SPOT_SPEED * 0.6
        else:
            goal, speed = pygame.Vector2(target), SPOT_SPEED
        step = goal - self.pos
        if step.length() > speed * dt:
            step.scale_to_length(speed * dt)
        self.pos += step

    def touches(self, rect):
        return self.pos.distance_to(rect.center) < SPOT_RADIUS * 0.8


class ScanFight:
    def __init__(self, background, icon_rects, screen_rect):
        self.bg = background
        self.screen = screen_rect
        # Where he can hide: the picture part of each icon (not the label).
        self.hiding_spots = []
        for cell in icon_rects:
            size = int(cell.w * 0.72)
            self.hiding_spots.append(pygame.Rect(cell.centerx - size // 2, cell.y + 2, size, size))
        self.beams = []
        self.spot = None
        self.integrity = MAX_INTEGRITY
        self.max_integrity = MAX_INTEGRITY  # a friend can raise this
        self.flash = 0.0      # red screen flash after a hit
        self.time = 0.0

    # ---- hiding ----
    def hiding_spot(self, hitbox):
        """The icon he's hidden behind, if his middle is inside one."""
        for spot in self.hiding_spots:
            if spot.inflate(8, 8).collidepoint(hitbox.center):
                return spot
        return None

    def snap(self, point, reach=70):
        """Centre of the nearest icon within reach of point, or None."""
        best = min(self.hiding_spots, key=lambda r: pygame.Vector2(r.center).distance_to(point), default=None)
        if best and pygame.Vector2(best.center).distance_to(point) <= reach:
            return best.center
        return None

    def open_spot(self, size, avoid):
        """A random point out in the open, away from icons and from `avoid`."""
        for _ in range(200):
            rect = pygame.Rect(0, 0, *size)
            rect.center = (random.uniform(self.screen.w * 0.15, self.screen.w * 0.85),
                           random.uniform(self.screen.h * 0.2, self.screen.h * 0.8))
            if rect.inflate(40, 40).collidelist(self.hiding_spots) == -1 and \
                    pygame.Vector2(rect.center).distance_to(avoid) > 250:
                return rect.center
        return self.screen.center

    # ---- scanning ----
    def add_beam(self, kind, forward, seconds):
        self.beams.append(Beam(kind, forward, seconds, self.screen))

    def add_spotlight(self, seconds):
        self.spot = Spotlight(seconds, self.screen)

    def busy(self):
        return any(not b.done for b in self.beams) or (self.spot and not self.spot.done)

    def update(self, dt, hitbox, hidden):
        """Advance the scan. Returns True if it hit him this frame."""
        self.time += dt
        self.flash = max(0.0, self.flash - dt * 2.5)
        hit = False
        for beam in self.beams:
            if beam.done:
                continue
            beam.update(dt)
            if not beam.hit_him and not hidden and beam.rect(self.screen).colliderect(hitbox):
                beam.hit_him = True
                hit = True
        self.beams = [b for b in self.beams if not b.done]
        if self.spot and not self.spot.done:
            self.spot.update(dt, hitbox.center, hidden, self.screen)
            if not hidden and self.spot.cooldown == 0 and self.spot.touches(hitbox):
                self.spot.cooldown = 1.2
                hit = True
        if hit:
            self.integrity -= 1
            self.flash = 1.0
        return hit

    # ---- drawing ----
    def draw_background(self, screen):
        screen.blit(self.bg, (0, 0))

    def draw_scan(self, screen):
        glow = pygame.Surface(self.screen.size, pygame.SRCALPHA)
        for beam in self.beams:
            r = beam.rect(self.screen)
            pygame.draw.rect(glow, (*BEAM_COLOR, 70), r.inflate(40, 40) if beam.kind == "h" else r.inflate(40, 0))
            pygame.draw.rect(glow, (*BEAM_COLOR, 150), r)
            core = r.inflate(-r.w + 6, 0) if beam.kind == "v" else r.inflate(0, -r.h + 6)
            pygame.draw.rect(glow, (255, 220, 220, 255), core)
        if self.spot and not self.spot.done:
            p = (int(self.spot.pos.x), int(self.spot.pos.y))
            pulse = 1 + 0.06 * math.sin(self.time * 8)
            pygame.draw.circle(glow, (*BEAM_COLOR, 60), p, int(SPOT_RADIUS * pulse))
            pygame.draw.circle(glow, (*BEAM_COLOR, 200), p, int(SPOT_RADIUS * pulse), 6)
            pygame.draw.line(glow, (*BEAM_COLOR, 200), (p[0] - 16, p[1]), (p[0] + 16, p[1]), 4)
            pygame.draw.line(glow, (*BEAM_COLOR, 200), (p[0], p[1] - 16), (p[0], p[1] + 16), 4)
        if self.flash:  # red flash after a hit
            pygame.draw.rect(glow, (255, 0, 0, int(90 * self.flash)), glow.get_rect())
        screen.blit(glow, (0, 0))

    def draw_meter(self, screen):
        draw_integrity(screen, self.integrity, self.max_integrity)


def draw_integrity(screen, integrity, most=MAX_INTEGRITY):
    """The INTEGRITY meter in the top-left corner (shared by the fights)."""
    s = max(2, screen.get_height() // 270)
    panel = pygame.Rect(16, 16, 60 * s, 18 * s)
    pygame.draw.rect(screen, (18, 22, 36), panel)
    pygame.draw.rect(screen, (0, 0, 0), panel, s)
    screen.blit(render_text("INTEGRITY", (230, 232, 240), s - 1), (panel.x + 4 * s, panel.y + 3 * s))
    for i in range(most):
        block = pygame.Rect(panel.x + 4 * s + i * 12 * s, panel.y + 10 * s, 10 * s, 5 * s)
        pygame.draw.rect(screen, (60, 190, 70) if i < integrity else (70, 72, 84), block)
