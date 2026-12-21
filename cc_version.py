"""Everything the build, the updater and the CC Game Launcher need to know about this game."""
GAME_ID = "malicious"               # the tag the launcher looks for; never change it
NAME = "Malicious"
VERSION = "1.0.0"
REPO = "chaz434343434/malicious"
EXE = "Malicious.exe"
ENTRY = "flipguy.py"
DATA = ["sprites"]
EXCLUDE = ["numpy", "tkinter", "matplotlib", "scipy", "PyInstaller"]
SELFTEST = ["--smoke"]
