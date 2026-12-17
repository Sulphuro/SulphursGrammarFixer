#!/bin/bash
# Double-click to update the Discord plugin to the newest version.
cd "$(dirname "$0")" || exit 1
if [ -f ./update.sh ]; then bash ./update.sh; else curl -fsSL https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Mac/Discord-Plugin/update.sh | bash; fi
echo
read -r -p "Press Enter to close this window " _
