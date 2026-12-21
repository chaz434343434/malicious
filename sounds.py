"""Sound made in code (no audio files): talk blips, title thuds, the
earthquake rumble and the title music.

If there's no audio device, everything here quietly does nothing.
"""
import array
import math
import random
import threading

import pygame

RATE = 22050
TALK_VOLUME = 0.35
DOM_VOLUME = 0.8
QUAKE_VOLUME = 0.9
MUSIC_VOLUME = 0.5

# Title music: 4 bars of 16 sixteenth-notes, looped. MIDI note numbers.
MUSIC_BPM = 116
MUSIC_CHORDS = [(57, 60, 64), (53, 57, 60), (50, 53, 57), (52, 56, 59)]  # Am F Dm E
MUSIC_BASS = [45, 41, 38, 40]                                            # A  F  D  E
# (step, note, length in steps) for the lead over the 64-step loop
MUSIC_LEAD = [(0, 76, 6), (6, 74, 2), (8, 72, 8),
              (16, 72, 6), (22, 69, 2), (24, 69, 8),
              (32, 74, 4), (36, 77, 4), (40, 76, 4), (44, 74, 4),
              (48, 71, 8), (56, 68, 8)]

# Base voice pitch (Hz) for each mood; each blip picks a pitch near this.
VOICE_PITCH = {"neutral": 240, "friend": 280, "annoyed": 170, "angry": 120,
               # the deleted characters in the Recycle Bin
               "tempy": 340, "cookie": 205, "save": 150}


def _sound(samples):
    data = array.array("h", (int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    return pygame.mixer.Sound(buffer=data.tobytes())


def _blip(freq, rough):
    """A short 'ba': square-ish wave that drops in pitch with a fast fade."""
    n = int(RATE * 0.07)
    out, phase = [], 0.0
    for i in range(n):
        t = i / n
        f = freq * (1.15 - 0.3 * t)          # slides down: "baa" not "beep"
        phase += f / RATE
        wave = 1.0 if phase % 1 < 0.5 else -1.0
        wave = 0.6 * wave + 0.4 * math.sin(phase * 2 * math.pi)  # soften the square
        if rough:
            wave += random.uniform(-0.3, 0.3)
        env = min(1.0, i / (RATE * 0.004)) * (1 - t) ** 1.5
        out.append(wave * env * TALK_VOLUME)
    return _sound(out)


def _dom(freq, length):
    """A deep thud: low sine sweeping down, a click on the hit, long fade."""
    n = int(RATE * length)
    out, phase = [], 0.0
    for i in range(n):
        t = i / n
        f = freq * (1.0 - 0.45 * t)
        phase += f / RATE
        wave = math.sin(phase * 2 * math.pi)
        wave = math.tanh(2.5 * wave)          # a bit of grit
        if i < RATE * 0.01:
            wave += random.uniform(-1, 1) * (1 - i / (RATE * 0.01))
        env = min(1.0, i / (RATE * 0.002)) * math.exp(-5 * t)
        out.append(wave * env * DOM_VOLUME)
    return _sound(out)


def _hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def _add_note(buf, start, length, freq, volume, shape):
    """Mix one note into buf (wrapping at the end so the loop is seamless)."""
    n = len(buf)
    phase = 0.0
    step = freq / RATE
    for i in range(length):
        phase += step
        p = phase % 1
        if shape == "square":
            wave = 1.0 if p < 0.5 else -1.0
        elif shape == "pulse":
            wave = 1.0 if p < 0.125 else -1.0
        else:  # triangle
            wave = 4 * abs(p - 0.5) - 1
        env = min(1.0, i / 110) * math.exp(-3.0 * i / length)
        buf[(start + i) % n] += wave * env * volume


def _title_music():
    step = int(RATE * 60 / MUSIC_BPM / 4)  # one sixteenth note
    buf = [0.0] * (step * 64)
    for bar in range(4):
        base = bar * 16 * step
        for eighth in range(8):  # bass: eighth notes, jumping an octave on the offbeats
            note = MUSIC_BASS[bar] + (12 if eighth % 2 else 0)
            _add_note(buf, base + eighth * 2 * step, 2 * step, _hz(note), 0.22, "pulse")
        for i in range(16):  # arpeggio: chord tones up and down, an octave up
            chord = MUSIC_CHORDS[bar]
            note = (chord + tuple(c + 12 for c in chord))[[0, 1, 2, 3, 4, 3, 2, 1][i % 8]]
            _add_note(buf, base + i * step, step, _hz(note + 12), 0.07, "triangle")
        for beat in range(4):  # soft kick on every beat
            start = base + beat * 4 * step
            for i in range(int(RATE * 0.15)):
                f = 110 * (1 - i / (RATE * 0.15)) + 40
                buf[(start + i) % len(buf)] += math.sin(2 * math.pi * f * i / RATE) * 0.35 * math.exp(-i / (RATE * 0.04))
    for at, note, length in MUSIC_LEAD:
        _add_note(buf, at * step, length * step, _hz(note), 0.12, "square")
    peak = max(abs(x) for x in buf) or 1
    return _sound(x / peak * MUSIC_VOLUME for x in buf)


def _rumble(length):
    """Earthquake: low brown-noise rumble with random crashes, fading in and out."""
    n = int(RATE * length)
    out, low, crash = [], 0.0, 0.0
    for i in range(n):
        t = i / RATE
        low = (low + random.uniform(-1, 1) * 0.05) * 0.996     # deep rumble
        if random.random() < 3 / RATE:                           # ~3 crashes a second
            crash = 1.0
        crash *= 0.9993
        wobble = 0.7 + 0.3 * math.sin(2 * math.pi * 3.5 * t)
        wave = low * 4 * wobble + random.uniform(-1, 1) * crash * 0.4
        wave += math.sin(2 * math.pi * 38 * t) * 0.3 * wobble    # sub-bass hum
        env = min(1.0, t / 0.25) * min(1.0, (length - t) / 0.8)
        out.append(math.tanh(wave) * env)
    peak = max(abs(x) for x in out) or 1
    return _sound(x / peak * QUAKE_VOLUME for x in out)


def _alarm():
    """Two-tone warning siren, played twice."""
    out = []
    for _ in range(2):
        for freq in (880, 660):
            n = int(RATE * 0.22)
            for i in range(n):
                wave = 1.0 if (i * freq / RATE) % 1 < 0.5 else -1.0
                env = min(1.0, i / 80) * min(1.0, (n - i) / 200)
                out.append(wave * env * 0.25)
    return _sound(out)


class Sounds:
    def __init__(self, quake_time=3.0):
        # The sounds are built as 16-bit mono at RATE, so the mixer must match.
        if pygame.mixer.get_init() != (RATE, -16, 1):
            pygame.mixer.quit()
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 256)
            self.ok = True
        except pygame.error:
            self.ok = False
            return
        self.voices = {mood: [_blip(base * random.uniform(0.9, 1.12), mood == "angry") for _ in range(6)]
                       for mood, base in VOICE_PITCH.items()}
        self.dom_hit = _dom(90, 0.45)
        self.dom_last = _dom(70, 0.9)
        self.alarm_sound = _alarm()
        self.talk_channel = pygame.mixer.Channel(0)
        self.music_channel = pygame.mixer.Channel(1)
        pygame.mixer.set_reserved(2)
        # The long sounds take a moment to build, so make them in the background.
        self.music = self.rumble = None
        self.want_music = False
        threading.Thread(target=self._build_long, args=(quake_time,), daemon=True).start()

    def _build_long(self, quake_time):
        try:
            self.rumble = _rumble(quake_time + 0.3)
            self.music = _title_music()
        except pygame.error:  # audio went away (e.g. during shutdown): just stay quiet
            return
        if self.want_music:
            self.start_music()

    def talk(self, mood):
        if self.ok:
            self.talk_channel.play(random.choice(self.voices.get(mood, self.voices["neutral"])))

    def dom(self, last=False):
        if self.ok:
            (self.dom_last if last else self.dom_hit).play()

    def alarm(self):
        if self.ok:
            self.alarm_sound.play()

    def quake(self):
        if self.ok and self.rumble:
            self.rumble.play()

    def start_music(self):
        """Loop the title music (starts as soon as it's built, if it isn't yet)."""
        if not self.ok:
            return
        self.want_music = True
        if self.music and not self.music_channel.get_busy():
            self.music_channel.play(self.music, loops=-1, fade_ms=1500)

    def stop_music(self, fade_ms=600):
        if self.ok:
            self.want_music = False
            self.music_channel.fadeout(fade_ms)
