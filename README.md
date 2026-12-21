# MALICIOUS

A little upside-down guy moves onto your desktop. He picks up your **real desktop icons**, asks if he can
shake things up, and tells a story across six chapters. He remembers how you treat him.

Everything he moves goes back where it was when the game ends (press Esc at any time). If the game is ever
closed mid-shake, run `Malicious.exe --restore` to put the icons back. It only reads files on this PC
(your Steam playtime, for a joke) and never sends anything anywhere.

**Play:** download `Malicious.exe` from the [latest release](../../releases/latest), or get it with the
[CC Game Launcher](https://github.com/chaz434343434/cc-game-launcher). It updates itself. Windows only.

From source: `py -3.9 flipguy.py` (needs pygame and Pillow). Quick check: `py -3.9 flipguy.py --smoke`.
Release: `py -3.9 release.py 1.0.1 "What changed"`.
