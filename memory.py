"""What Flipguy remembers about the player between runs (hidden from them).

Saved to %APPDATA%/Flipguy/save.json the moment anything changes, so quitting
mid-game doesn't undo it.
"""
import json
import os
from pathlib import Path

SAVE = Path(os.environ.get("APPDATA", Path.home())) / "Flipguy" / "save.json"

# How much each thing the player does changes their reputation.
REP_CHANGES = {
    "heard_line": 1,      # let one of his lines play all the way through
    "skipped_line": -2,   # skipped a line with Space
    "said_yes": 5,        # let him shake up the desktop
    "said_no": -5,        # told him no
    "made_him_leave": -3, # skipped so much he stormed off
    "freed_him": 3,       # restored him from GUARDIAN's quarantine
    "tried_to_delete": -5,  # tried to delete him in GUARDIAN
    "deleted_him": -30,   # went through all 15 "are you sure?"s
    "protected_him": 3,   # got him through a GUARDIAN scan
    "let_him_get_caught": -1,  # a scan caught him (you retry)
    "rescued_file": 2,    # dragged a deleted character out of the bin in time
    "lost_file": -1,      # a deleted character got shredded
}


class Memory:
    def __init__(self):
        self.data = {"rep": 0, "runs": 0}
        try:
            self.data.update(json.loads(SAVE.read_text()))
        except (OSError, ValueError):
            pass

    @property
    def rep(self):
        return self.data["rep"]

    @property
    def runs(self):
        """How many times the game has been started, including this one."""
        return self.data["runs"]

    @property
    def name(self):
        """The player's name, once he's found it (Chapter 3)."""
        return self.data.get("name")

    def set_name(self, name):
        self.data["name"] = name
        self.save()

    def tier(self):
        """Rough mood for branching the game on later."""
        if self.rep >= 10:
            return "friend"
        if self.rep <= -10:
            return "annoyed"
        return "neutral"

    def flag(self, name):
        """One-off facts that stick forever (like having deleted him)."""
        return self.data.get("flags", {}).get(name, False)

    def set_flag(self, name, value=True):
        self.data.setdefault("flags", {})[name] = value
        self.save()

    def change(self, event):
        self.data["rep"] += REP_CHANGES[event]
        self.save()

    def new_run(self):
        self.data["runs"] += 1
        self.save()

    def save(self):
        try:
            SAVE.parent.mkdir(parents=True, exist_ok=True)
            SAVE.write_text(json.dumps(self.data, indent=1))
        except OSError:
            pass  # never let a save problem crash the game

    def reset(self):
        self.data = {"rep": 0, "runs": 0}
        self.save()
