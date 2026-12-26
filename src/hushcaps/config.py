"""The settings, in one file that every window that shows or edits them shares.

A wrong value is ignored, never a reason not to start.
"""

import json
import os
import sys
import time
from pathlib import Path

LANGS = ("de", "en", "es", "fr")
STAGES = ("list", "cover", "single", "word", "classic", "neon", "wave", "paper")
# name -> (what it is if nobody said, what is accepted)
SETTINGS = {
    "lang": ("es", lambda v: v in LANGS),
    "letters": (44, lambda v: type(v) is int and 20 <= v <= 100),
    "youtube": (False, lambda v: type(v) is bool),
    "lyrics": (False, lambda v: type(v) is bool),
    "translate": (False, lambda v: type(v) is bool),
    "captions_lang": ("", lambda v: isinstance(v, str)),
    "look": ("lyrics", lambda v: v in ("lyrics", "cinema", "island", "ai")),
    "glow": ("follow", lambda v: v in ("follow", "dawn", "arrive", "outline")),
    "stage": ("list", lambda v: v in STAGES),
    "size": (1.0, lambda v: type(v) in (int, float) and 0.6 <= v <= 1.6),
    "position": ("bottom", lambda v: v in ("bottom", "top")),
    "margin": (56, lambda v: type(v) is int and 0 <= v <= 600),
}


def path():
    if os.environ.get("HUSHCAPS_CONFIG"):
        return Path(os.environ["HUSHCAPS_CONFIG"])
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or Path.home() / "AppData/Roaming"
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "hushcaps" / "config.json"


def _insist(action):
    """Windows refuses while anybody else, an antivirus even, has the file open."""
    for wait in (0.01, 0.03, 0.06, 0.1, 0.2, 0.3):
        try:
            return action()
        except PermissionError:
            time.sleep(wait)
    return action()


def load():
    try:
        saved = json.loads(_insist(lambda: path().read_text(encoding="utf-8")))
    except FileNotFoundError:
        saved = {}
    except (OSError, ValueError) as e:
        print(f"hushcaps: {path()} cannot be read: {e}", file=sys.stderr)
        saved = {}
    if not isinstance(saved, dict):
        saved = {}
    values = {}
    for name, (default, good) in SETTINGS.items():
        value = saved.get(name, default)
        if not good(value):
            print(f"hushcaps: {path()}: {name} cannot be {value!r}", file=sys.stderr)
            value = default
        values[name] = value
    return values


def save(values):
    """Writes them whole or not at all, and keeps what it does not know."""
    file = path()
    try:
        saved = json.loads(_insist(lambda: file.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        saved = {}
    saved = {**(saved if isinstance(saved, dict) else {}), **values}
    file.parent.mkdir(parents=True, exist_ok=True)
    new = file.with_name(file.name + ".new")
    new.write_text(json.dumps(saved, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")
    _insist(lambda: new.replace(file))
