"""Read the player's most-played Steam games from Steam's local files.

Only reads files on this PC (nothing is sent anywhere). Playtime comes from
userdata/*/config/localconfig.vdf; game names from the appmanifest files of
installed games, so uninstalled games are skipped. Returns [] if Steam isn't
there or anything looks off.
"""
import glob
import os
import re

# Steam tools that show up with playtime but aren't games.
NOT_GAMES = {"228980", "1070560", "1391110", "1493710", "1628350", "250820"}


def _parse_vdf(text):
    """Valve's KeyValues text format -> nested dicts."""
    tokens = re.findall(r'"((?:[^"\\]|\\.)*)"|([{}])', text)
    stack, key = [{}], None
    for quoted, brace in tokens:
        if brace == "{":
            child = {}
            stack[-1][key] = child
            stack.append(child)
            key = None
        elif brace == "}":
            stack.pop()
            if not stack:
                break
        elif key is None:
            key = quoted
        else:
            stack[-1][key] = quoted
            key = None
    return stack[0]


def _find(d, *path):
    """Look up a path of keys, ignoring case (Steam isn't consistent about it)."""
    for part in path:
        if not isinstance(d, dict):
            return None
        d = next((v for k, v in d.items() if k.lower() == part.lower()), None)
    return d


def steam_path():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            return winreg.QueryValueEx(key, "SteamPath")[0]
    except OSError:
        return None


def _read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def most_played(limit=3):
    """[(game name, hours played), ...] most played first."""
    try:
        root = steam_path()
        if not root or not os.path.isdir(root):
            return []
        libraries = {root}
        folders = os.path.join(root, "steamapps", "libraryfolders.vdf")
        if os.path.exists(folders):
            for entry in (_find(_parse_vdf(_read(folders)), "libraryfolders") or {}).values():
                if isinstance(entry, dict) and entry.get("path"):
                    libraries.add(entry["path"].replace("\\\\", "\\"))
        names = {}
        for lib in libraries:
            for manifest in glob.glob(os.path.join(lib, "steamapps", "appmanifest_*.acf")):
                state = _find(_parse_vdf(_read(manifest)), "AppState") or {}
                if state.get("appid") and state.get("name"):
                    names[state["appid"]] = state["name"]
        minutes = {}
        for config in glob.glob(os.path.join(root, "userdata", "*", "config", "localconfig.vdf")):
            apps = _find(_parse_vdf(_read(config)), "UserLocalConfigStore", "Software", "Valve", "Steam", "apps")
            for appid, info in (apps or {}).items():
                played = str(_find(info, "Playtime") or "0") if isinstance(info, dict) else "0"
                if played.isdigit():
                    minutes[appid] = max(minutes.get(appid, 0), int(played))
        games = [(names[a], round(m / 60)) for a, m in minutes.items()
                 if a in names and a not in NOT_GAMES and m >= 60]
        return sorted(games, key=lambda g: -g[1])[:limit]
    except Exception:  # never let someone's odd Steam setup crash the game
        return []


if __name__ == "__main__":
    print(most_played())
