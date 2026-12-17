"""Settings storage. Every change is written to disk straight away (atomic write)."""

import json
import os
import shutil
import sys
import threading

from polish import DEFAULTS

IS_MAC = sys.platform == "darwin"

APP_ID = "SulphursGrammarFixer"
APP_TITLE = "Sulphur's Grammar Fixer"

APP_DEFAULTS = dict(DEFAULTS)
APP_DEFAULTS.update({
    "enabled": True,
    "sounds": True,
    "effects": True,
    "volume": 60,
    "key_delay_ms": 45,
    "roblox_processes": "robloxplayer,roblox,com.roblox.robloxplayer" if IS_MAC else "robloxplayerbeta.exe",
    "last_page": "overview",
    "window_size": "900x580",
    "hide_discord_prompt": False,
    "check_updates": True,
    "skipped_version": "",
})


def app_dir():
    base = os.environ.get("APPDATA")
    if not base:
        home = os.path.expanduser("~")
        base = os.path.join(home, "Library", "Application Support") if IS_MAC else os.path.join(home, ".config")
    folder = os.path.join(base, APP_ID)
    os.makedirs(folder, exist_ok=True)
    return folder


def config_path():
    return os.path.join(app_dir(), "config.json")


def user_logo_png():
    return os.path.join(app_dir(), "logo.png")


def user_logo_ico():
    return os.path.join(app_dir(), "logo.ico")


def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def load_config():
    cfg = dict(APP_DEFAULTS)
    path = config_path()
    # carry settings over from the first version of the app
    old = os.path.join(os.path.dirname(app_dir()), "AutoPolish", "config.json")
    if not os.path.exists(path) and os.path.exists(old):
        try:
            shutil.copyfile(old, path)
        except Exception:
            pass
    try:
        with open(path, "r", encoding="utf-8") as f:
            saved = json.load(f)
        cfg.update({k: v for k, v in saved.items() if k in APP_DEFAULTS})
    except Exception:
        pass
    return cfg


_save_lock = threading.Lock()


def save_config(cfg):
    with _save_lock:
        return _save(cfg)


def _save(cfg):
    path = config_path()
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        return True
    except Exception:
        return False
