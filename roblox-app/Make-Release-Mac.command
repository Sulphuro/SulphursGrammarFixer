#!/bin/bash
# Builds the app and makes a zip you can share:  release/Sulphurs Grammar Fixer Mac v<version>.zip
VERSION="1.0"
cd "$(dirname "$0")" || exit 1
export NOPAUSE=1 SKIPLOGO=1
bash ./Build-Mac.command || { echo "Build failed."; exit 1; }
OUT="release/Sulphurs Grammar Fixer Mac v$VERSION"
rm -rf "${OUT:?}"; mkdir -p "$OUT"
cp -R dist/SulphursGrammarFixer.app "$OUT/"
[ -f "release_extras/READ ME FIRST (Mac).txt" ] && cp "release_extras/READ ME FIRST (Mac).txt" "$OUT/READ ME FIRST.txt"
ditto -c -k --keepParent "$OUT" "$OUT.zip" && echo "Made: $(pwd)/$OUT.zip"
[ -z "$CI" ] && open -R "$OUT.zip" 2>/dev/null
exit 0
