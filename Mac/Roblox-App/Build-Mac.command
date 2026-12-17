#!/bin/bash
# Builds "Sulphur's Grammar Fixer.app" on a Mac. Needs Python 3.10+ (https://www.python.org/downloads/macos/).
# Run:  right-click Build-Mac.command > Open.  Set SKIPLOGO=1 to keep the built-in logo, NOPAUSE=1 for no prompts.
cd "$(dirname "$0")" || exit 1
NAME="SulphursGrammarFixer"
APPNAME="Sulphur's Grammar Fixer"

PY=""
for p in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$p" >/dev/null 2>&1; then PY="$p"; break; fi
done
if [ -z "$PY" ]; then
    echo "Python was not found. Install it from https://www.python.org/downloads/macos/ and run this again."
    [ -z "$NOPAUSE" ] && read -r -p "Press Enter to close " _
    exit 1
fi
if ! "$PY" -c "import tkinter" >/dev/null 2>&1; then
    echo "This Python has no Tk. Install Python from python.org (it includes Tk) and run this again."
    [ -z "$NOPAUSE" ] && read -r -p "Press Enter to close " _
    exit 1
fi

[ -d .venv ] || "$PY" -m venv .venv || exit 1
VPY=".venv/bin/python"
echo; echo "[1/3] Installing the build tools (first time takes a minute)..."
"$VPY" -m pip install -q --upgrade pip
"$VPY" -m pip install -q -r requirements.txt pyinstaller || exit 1

echo; echo "[2/3] Logo..."
if [ -z "$SKIPLOGO" ]; then "$VPY" choose_logo.py ${1:+"$1"} || exit 1; else echo "Keeping the current logo."; fi
"$VPY" - <<'PY' || exit 1
from PIL import Image
im = Image.open("assets/logo.png").convert("RGBA")
im.resize((1024, 1024), Image.LANCZOS).save("assets/icon.icns")
PY

echo; echo "[3/3] Building the app (takes a minute or two)..."
"$VPY" -m PyInstaller --noconfirm --clean --windowed --name "$NAME" --icon assets/icon.icns \
    --osx-bundle-identifier com.sulphur.grammarfixer \
    --add-data "assets:assets" --collect-all customtkinter --collect-submodules pynput \
    --hidden-import PIL._tkinter_finder app.py || exit 1

# the app is named SulphursGrammarFixer (no apostrophe in file names); show the nice name in Finder / Dock
APP="dist/$NAME.app"
/usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string $APPNAME" "$APP/Contents/Info.plist" 2>/dev/null
/usr/libexec/PlistBuddy -c "Set :CFBundleName $APPNAME" "$APP/Contents/Info.plist" 2>/dev/null
/usr/libexec/PlistBuddy -c "Add :NSAppleEventsUsageDescription string Sulphur's Grammar Fixer sends Enter to Roblox for you." "$APP/Contents/Info.plist" 2>/dev/null
# ad-hoc signature: without any signature Apple Silicon Macs say the app is "damaged"
codesign --force --deep -s - "$APP" 2>/dev/null && echo "Signed (ad-hoc)."

echo
echo "=================================================================="
echo " Done! Your app is here:  $(pwd)/dist/$NAME.app"
echo " Drag it into Applications. First launch: right-click > Open."
echo " Then allow it under System Settings > Privacy & Security >"
echo " Accessibility and Input Monitoring, and reopen it."
echo " Want a zip to share? Run Make-Release-Mac.command."
echo "=================================================================="
[ -z "$NOPAUSE" ] && { open -R "$APP"; read -r -p "Press Enter to close " _; }
exit 0
