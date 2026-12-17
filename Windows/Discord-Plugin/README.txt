Sulphur's Grammar Fixer - Discord plugin installer
==================================================

You do NOT need anything installed first. This sets everything up from scratch.

1. Extract this whole zip (don't run it from inside the zip).
2. Double-click  Install-Discord-Plugin.bat
3. Follow the messages in the window. It will:
     - check for Git, Node.js and pnpm, and install whatever is missing
       (Windows will ask permission a few times: click Yes)
     - check for Discord, and install it if it isn't there
     - look for Vencord on ALL your drives (C:, D:, ... whatever you have);
       if it can't find it, it downloads a fresh copy into Documents\Vencord
     - copy the plugin in (and delete the old AutoPolish plugin if it's there)
     - build Vencord (a few minutes the first time)
     - close Discord, patch it (first time only) and start it again
4. In Discord: Settings > Vencord > Plugins > search "Sulphur" > switch it on.

If the window closes or something goes red, just run the installer again, it picks up where it left off.
If the Vencord patcher menu appears, pick your Discord with the arrow keys and press Enter.

Updating the plugin later: replace plugin\index.tsx with the new file and run the installer again.
To remove it: double-click Remove-Discord-Plugin.bat

Made by Sulphur - https://www.tiktok.com/@sulphur.ae


Updating later
--------------
Double-click Update-Discord-Plugin.bat, or in PowerShell:
  irm https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Windows/Discord-Plugin/update.ps1 | iex
Then press Ctrl+R in Discord.
