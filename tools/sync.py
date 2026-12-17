"""
Copies the shared source into the four download folders:
    Windows/Discord-Plugin   Windows/Roblox-App   Mac/Discord-Plugin   Mac/Roblox-App

Edit the code in  source/  only, then run:   python tools/sync.py
(The GitHub release build runs this too, so the four folders can never drift apart.)
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_PLUGIN = os.path.join(ROOT, "source", "discord-plugin", "index.tsx")
SRC_NATIVE = os.path.join(ROOT, "source", "discord-plugin", "native.ts")
SRC_APP = os.path.join(ROOT, "source", "roblox-app")


def sync():
    for osname in ("Windows", "Mac"):
        dest = os.path.join(ROOT, osname, "Discord-Plugin", "plugin")
        os.makedirs(dest, exist_ok=True)
        shutil.copyfile(SRC_PLUGIN, os.path.join(dest, "index.tsx"))
        shutil.copyfile(SRC_NATIVE, os.path.join(dest, "native.ts"))

        app = os.path.join(ROOT, osname, "Roblox-App")
        os.makedirs(app, exist_ok=True)
        for name in os.listdir(SRC_APP):
            src = os.path.join(SRC_APP, name)
            dst = os.path.join(app, name)
            if os.path.isdir(src):
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                shutil.copyfile(src, dst)
        print("synced", osname)


if __name__ == "__main__":
    sync()
