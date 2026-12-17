"""
Writes a release version into the plugin and the app, then re-syncs the four download folders.

    python tools/stamp_version.py v1.0.3
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sync  # noqa: E402


def stamp(path, pattern, repl):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    new, n = re.subn(pattern, repl, text, count=1)
    if n != 1:
        raise SystemExit("could not find the version line in " + path)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(new)


def main():
    tag = (sys.argv[1] if len(sys.argv) > 1 else "").strip().lstrip("vV")
    if not re.fullmatch(r"\d+(\.\d+){0,2}", tag):
        raise SystemExit("usage: stamp_version.py v1.2.3 (got %r)" % tag)
    stamp(os.path.join(ROOT, "source", "discord-plugin", "index.tsx"),
          r'const VERSION = "[^"]*";', 'const VERSION = "%s";' % tag)
    stamp(os.path.join(ROOT, "source", "roblox-app", "version.py"),
          r'VERSION = "[^"]*"', 'VERSION = "%s"' % tag)
    sync.sync()
    print("stamped version", tag)


if __name__ == "__main__":
    main()
