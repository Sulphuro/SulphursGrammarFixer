#!/bin/bash
# Sulphur's Grammar Fixer - updates the Discord plugin to the newest version (macOS / Linux terminal)
#
#   bash update.sh                 update + rebuild
#   bash update.sh --force         rebuild even if you already have the newest file
#   curl -fsSL https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Mac/Discord-Plugin/update.sh | bash
#
# It downloads the newest plugin file, puts it into your Vencord folder and rebuilds Vencord.
# Discord does not need to be patched again. Just reload it afterwards (Cmd+R).

URL="${SGF_URL:-https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/source/discord-plugin/index.tsx}"
PLUGIN_DIR_NAME="sulphursGrammarFixer"
PATH_FILE="$HOME/Library/Application Support/SulphursGrammarFixerInstaller/vencord_path.txt"
FORCE=0; [ "$1" = "--force" ] && FORCE=1

c_cyan=$'\033[36m'; c_green=$'\033[32m'; c_yellow=$'\033[33m'; c_red=$'\033[31m'; c_off=$'\033[0m'
say()  { echo "${c_cyan}[update]${c_off} $1"; }
good() { echo "${c_green}[ ok ]${c_off} $1"; }
warn() { echo "${c_yellow}[warn]${c_off} $1"; }
die()  { echo "${c_red}[fail]${c_off} $1"; echo "       Nothing was broken. You can run this again."; exit 1; }

export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/Library/pnpm:$HOME/.local/share/pnpm"
command -v curl >/dev/null 2>&1 || die "curl is missing."
command -v pnpm >/dev/null 2>&1 || die "pnpm is missing. Run the installer (Install-Discord-Plugin.command) once first."

is_vencord() { [ -f "$1/package.json" ] && [ -d "$1/src/plugins" ] && grep -q '"name"[[:space:]]*:[[:space:]]*"vencord"' "$1/package.json" 2>/dev/null; }

say "Looking for your Vencord folder..."
VENCORD=""
CANDIDATES=()
[ -f "$PATH_FILE" ] && CANDIDATES+=("$(cat "$PATH_FILE")")
for base in "$HOME/Documents" "$HOME/Desktop" "$HOME/Downloads" "$HOME" "$HOME/Developer" "$HOME/Projects" "$HOME/Code" "$HOME/GitHub" "$HOME/dev"; do
    for name in Vencord vencord Vencord-main Vencord-source; do CANDIDATES+=("$base/$name"); done
done
for c in "${CANDIDATES[@]}"; do
    if [ -n "$c" ] && is_vencord "$c"; then VENCORD="$c"; break; fi
done
[ -n "$VENCORD" ] || die "Couldn't find your Vencord folder. Run the installer once first (Install-Discord-Plugin.command)."
good "Vencord: $VENCORD"

say "Downloading the newest plugin..."
TMP="$(mktemp /tmp/sgf-plugin.XXXXXX)"
trap 'rm -f "$TMP"' EXIT
curl -fsSL "$URL" -o "$TMP" || die "Download failed. Check your internet connection."
grep -q "Sulphur's Grammar Fixer" "$TMP" || die "The downloaded file doesn't look like the plugin, so I didn't use it."
good "Downloaded ($(wc -c < "$TMP" | tr -d ' ') bytes)"

DEST_DIR="$VENCORD/src/userplugins/$PLUGIN_DIR_NAME"
DEST="$DEST_DIR/index.tsx"
if [ -f "$DEST" ] && cmp -s "$TMP" "$DEST" && [ "$FORCE" = "0" ]; then
    good "You already have the newest version. (Use --force to rebuild anyway.)"
    exit 0
fi
mkdir -p "$DEST_DIR" || die "Couldn't create $DEST_DIR"
cp "$TMP" "$DEST" || die "Couldn't copy the plugin into $DEST_DIR"
good "Plugin file updated"

say "Rebuilding Vencord (this takes a minute)..."
cd "$VENCORD" || die "Couldn't open $VENCORD"
pnpm build || die "pnpm build failed (see the red text above)."
if [ -f dist/renderer.js ] && ! grep -aq "Sulphur's Grammar Fixer" dist/renderer.js; then
    die "Build finished but the plugin isn't inside it. Run the installer again."
fi
good "Build finished"

echo
echo "${c_green}Done! Reload Discord with Cmd+R (or restart it) to get the new version.${c_off}"
