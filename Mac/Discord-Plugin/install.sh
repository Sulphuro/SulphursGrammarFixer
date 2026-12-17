#!/bin/bash
# Sulphur's Grammar Fixer - Discord plugin installer for macOS
# Installs what is missing (Homebrew, Git, Node.js, pnpm, Discord, Vencord), adds the plugin,
# builds Vencord and (first time only) patches Discord.
#   ./install.sh              install / update
#   ./install.sh --uninstall  remove the plugin

HERE="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_SRC="$HERE/plugin/index.tsx"
PLUGIN_DIR_NAME="sulphursGrammarFixer"
STATE_DIR="$HOME/Library/Application Support/SulphursGrammarFixerInstaller"
PATH_FILE="$STATE_DIR/vencord_path.txt"
INJECTED_FILE="$STATE_DIR/injected.txt"
UNINSTALL=0
[ "$1" = "--uninstall" ] && UNINSTALL=1

if [ "$UNINSTALL" = "1" ]; then TOTAL=4; else TOTAL=6; fi
STEP=0

c_cyan=$'\033[36m'; c_green=$'\033[32m'; c_yellow=$'\033[33m'; c_red=$'\033[31m'; c_mag=$'\033[35m'; c_off=$'\033[0m'
say()  { echo "$1"; }
warn() { echo "${c_yellow}   $1${c_off}"; }
good() { echo "${c_green}   OK  $1${c_off}"; }
step() { STEP=$((STEP+1)); echo; echo "${c_cyan}[$STEP/$TOTAL] $1${c_off}"; }
fail() { echo; echo "${c_red}  Something went wrong:${c_off}"; echo "${c_red}  $1${c_off}"; echo; echo "  You can just run the installer again."; echo; read -r -p "Press Enter to close this window " _; exit 1; }
finish_wait() { echo; read -r -p "Press Enter to close this window " _; }
ask() { # ask "question" default(y/n)
    local hint="[y/N]"; [ "$2" = "y" ] && hint="[Y/n]"
    read -r -p "$1 $hint " a; a="$(echo "$a" | tr '[:upper:]' '[:lower:]')"
    [ -z "$a" ] && a="$2"
    [ "$a" = "y" ] || [ "$a" = "yes" ]
}
has() { command -v "$1" >/dev/null 2>&1; }

load_brew() {
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
        if [ -x "$b" ]; then eval "$("$b" shellenv)"; return 0; fi
    done
    return 1
}

echo
echo "${c_mag}  ==================================================${c_off}"
echo "${c_mag}    Sulphur's Grammar Fixer  -  Discord plugin (Mac)${c_off}"
echo "${c_mag}    Made by Sulphur${c_off}"
echo "${c_mag}  ==================================================${c_off}"

[ "$(uname)" = "Darwin" ] || fail "This installer is for macOS. Windows users: use the Windows/Discord-Plugin folder."
if [ "$UNINSTALL" = "0" ] && [ ! -f "$PLUGIN_SRC" ]; then
    fail "I can't find plugin/index.tsx next to this script. Extract the whole download first."
fi
load_brew

# ---------------------------------------------------------------- 1. programs
step "Checking the programs we need..."
MISSING=""
has brew || MISSING="$MISSING Homebrew"
if [ "$UNINSTALL" = "0" ] && ! has git; then MISSING="$MISSING Git"; fi
has node || MISSING="$MISSING Node.js"
has pnpm || MISSING="$MISSING pnpm"
if [ -n "$MISSING" ]; then
    warn "Not installed yet:$MISSING"
    warn "I can install these for you. macOS may ask for your password."
    ask "   Install them now?" y || fail "Without those programs I can't continue. Run this again when you are ready."
fi

if ! has brew; then
    warn "Installing Homebrew (the Mac app installer). Follow the messages it shows..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || fail "Homebrew didn't install. See https://brew.sh and try again."
    load_brew
    has brew || fail "Homebrew was installed but I can't find it. Close this window and run the installer again."
fi
good "Homebrew found"
if [ "$UNINSTALL" = "0" ] && ! has git; then
    warn "Installing Git..."
    brew install git || fail "Installing Git failed."
fi
if ! has node; then
    warn "Installing Node.js..."
    brew install node || fail "Installing Node.js failed."
fi
if ! has pnpm; then
    warn "Installing pnpm..."
    brew install pnpm || npm install -g pnpm || fail "Installing pnpm failed."
fi
if ! has node || ! has pnpm; then fail "Node.js or pnpm still can't be found. Close this window and run the installer again."; fi
if [ "$UNINSTALL" = "0" ] && ! has git; then fail "Git still can't be found. Close this window and run the installer again."; fi
good "Node.js and pnpm found"

# ---------------------------------------------------------------- 2. Discord
discord_app() {
    for d in "Discord" "Discord PTB" "Discord Canary"; do
        for base in /Applications "$HOME/Applications"; do
            if [ -d "$base/$d.app" ]; then echo "$d"; return 0; fi
        done
    done
    return 1
}
DISCORD_NAME="$(discord_app)"
if [ "$UNINSTALL" = "0" ]; then
    step "Checking Discord..."
    if [ -n "$DISCORD_NAME" ]; then
        good "Discord found ($DISCORD_NAME)"
    else
        warn "Discord is not installed on this Mac."
        ask "   Install Discord now?" y || fail "The plugin needs Discord. Get it from https://discord.com/download and run this again."
        brew install --cask discord || fail "Installing Discord failed. Get it from https://discord.com/download and run this again."
        DISCORD_NAME="$(discord_app)"
        [ -n "$DISCORD_NAME" ] || DISCORD_NAME="Discord"
        good "Discord installed"
        warn "Open Discord once and sign in when you are ready. I'll close it for the next step."
    fi
fi

# ---------------------------------------------------------------- Vencord
step "Looking for Vencord..."
is_vencord() { [ -f "$1/package.json" ] && [ -d "$1/src/plugins" ] && grep -q '"name"[[:space:]]*:[[:space:]]*"vencord"' "$1/package.json" 2>/dev/null; }
VENCORD=""
CANDIDATES=()
if [ -f "$PATH_FILE" ]; then CANDIDATES+=("$(cat "$PATH_FILE")"); fi
for base in "$HOME/Documents" "$HOME/Desktop" "$HOME/Downloads" "$HOME" "$HOME/Developer" "$HOME/Projects" "$HOME/Code" "$HOME/GitHub" "$HOME/dev"; do
    for name in Vencord vencord Vencord-main Vencord-source; do CANDIDATES+=("$base/$name"); done
done
for c in "${CANDIDATES[@]}"; do
    if [ -n "$c" ] && is_vencord "$c"; then VENCORD="$c"; break; fi
done
if [ -n "$VENCORD" ]; then
    good "Found it: $VENCORD"
else
    if [ "$UNINSTALL" = "1" ]; then fail "I couldn't find your Vencord folder, so there is nothing to remove."; fi
    warn "Vencord isn't on this Mac yet (or I couldn't find it)."
    if ask "   Download a fresh copy of Vencord now? (say N to type the folder yourself)" y; then
        TARGET="$HOME/Documents/Vencord"
        if [ -e "$TARGET" ]; then TARGET="$HOME/Documents/Vencord-source"; fi
        warn "Downloading Vencord into $TARGET (about a minute)..."
        git clone https://github.com/Vendicated/Vencord.git "$TARGET" || fail "Downloading Vencord failed. Check your internet connection and run this again."
        VENCORD="$TARGET"
    else
        read -r -p "   Drag your Vencord folder into this window and press Enter: " typed
        typed="${typed%\"}"; typed="${typed#\"}"; typed="$(echo "$typed" | sed 's/\\ / /g; s/ *$//')"
        is_vencord "$typed" || fail "That folder doesn't look like Vencord's source (it needs package.json and src/plugins)."
        VENCORD="$typed"
    fi
    good "Using: $VENCORD"
fi
mkdir -p "$STATE_DIR"; echo "$VENCORD" > "$PATH_FILE"
USERPLUGINS="$VENCORD/src/userplugins"
mkdir -p "$USERPLUGINS"

# ---------------------------------------------------------------- plugin
if [ "$UNINSTALL" = "1" ]; then step "Removing the plugin..."; else step "Putting the plugin in Vencord..."; fi
for old in autoPolish autopolish AutoPolish; do
    if [ -d "${USERPLUGINS:?}/${old:?}" ]; then rm -rf "${USERPLUGINS:?}/${old:?}"; good "Removed the old plugin folder: $old"; fi
done
DEST="${USERPLUGINS:?}/${PLUGIN_DIR_NAME:?}"
if [ "$UNINSTALL" = "1" ]; then
    if [ -d "$DEST" ]; then rm -rf "$DEST"; good "Plugin removed"; else warn "The plugin wasn't installed."; fi
else
    mkdir -p "$DEST"
    rm -f "$DEST"/index.* 2>/dev/null
    cp "$PLUGIN_SRC" "$DEST/index.tsx" || fail "Couldn't copy the plugin."
    good "Plugin copied to src/userplugins/$PLUGIN_DIR_NAME"
fi

# ---------------------------------------------------------------- build
step "Building Vencord (a few minutes the first time)..."
cd "$VENCORD" || fail "Couldn't open the Vencord folder."
if [ ! -d node_modules ]; then
    warn "First time: downloading Vencord's packages..."
    pnpm install --frozen-lockfile || fail "pnpm install failed (see the messages above)."
fi
pnpm build || fail "The build failed (see the messages above). Nothing else was changed."
good "Build finished"

if [ "$UNINSTALL" = "1" ]; then
    echo; echo "${c_green}  Done. Press Cmd+R in Discord (or restart it) and the plugin is gone.${c_off}"
    finish_wait; exit 0
fi

# ---------------------------------------------------------------- patch Discord + restart
step "Patching Discord..."
WAS_RUNNING=0
if pgrep -f "/$DISCORD_NAME.app/" >/dev/null 2>&1; then
    WAS_RUNNING=1
    warn "Discord is open. Closing it for a moment..."
    osascript -e "tell application \"$DISCORD_NAME\" to quit" >/dev/null 2>&1
    sleep 3
    pkill -f "/$DISCORD_NAME.app/" >/dev/null 2>&1
    sleep 1
fi
DEFAULT_INJECT="y"; [ -f "$INJECTED_FILE" ] && DEFAULT_INJECT="n"
echo
say "   Patching Discord with Vencord is only needed the FIRST time."
say "   If you can already see a 'Vencord' section in Discord's settings, answer N."
if ask "   Run the Vencord patcher now?" "$DEFAULT_INJECT"; then
    warn "The Vencord installer opens next: pick your Discord (arrow keys + Enter) and choose Install / Patch."
    warn "If macOS says Terminal needs permission to modify apps, allow it in System Settings > Privacy & Security > App Management."
    pnpm inject || fail "The Vencord patcher reported a problem (see above)."
    echo yes > "$INJECTED_FILE"
    good "Discord patched"
fi
if [ "$WAS_RUNNING" = "1" ] || ask "   Open Discord now?" y; then
    open -a "$DISCORD_NAME" >/dev/null 2>&1 && good "Started $DISCORD_NAME again"
fi

echo
echo "${c_green}  ==================================================${c_off}"
echo "${c_green}   All done!${c_off}"
echo "${c_green}   In Discord open:  Settings > Vencord > Plugins${c_off}"
echo "${c_green}   search  Sulphur  and switch on  Sulphur's Grammar Fixer.${c_off}"
echo "${c_green}   (If Discord was already open, press Cmd+R first.)${c_off}"
echo "${c_green}  ==================================================${c_off}"
finish_wait
exit 0
