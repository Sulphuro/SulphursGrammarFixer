Sulphur's Grammar Fixer - Discord plugin installer for Mac
===========================================================

You do NOT need anything installed first. This sets everything up from scratch.

1. Extract this whole download (don't run it from inside the zip).
2. Right-click  Install-Discord-Plugin.command  and choose Open, then Open again.
   (macOS warns about files from the internet the first time. Right-click > Open is the way past it.)
   If it says "permission denied", open Terminal, type  chmod +x  and a space, drag the file into
   the window and press Enter. Then try again.
3. Follow the messages in the window. It will:
     - check for Homebrew, Git, Node.js and pnpm and install whatever is missing
       (macOS may ask for your password)
     - check for Discord and install it if it isn't there
     - look for Vencord in your Documents, Desktop, Downloads and home folder;
       if it can't find it, it downloads a fresh copy into Documents/Vencord
     - copy the plugin in, build Vencord (a few minutes the first time)
     - close Discord, patch it (first time only) and open it again
4. In Discord: Settings > Vencord > Plugins > search "Sulphur" > switch it on.

If the Vencord patcher menu appears, pick your Discord with the arrow keys and press Enter.
If macOS blocks the patch, allow Terminal under System Settings > Privacy & Security > App Management
and run the installer again.

Updating the plugin later: replace plugin/index.tsx and run the installer again.
To remove it: Remove-Discord-Plugin.command

Made by Sulphur - https://www.tiktok.com/@sulphur.ae


If the plugin doesn't show up in Discord
----------------------------------------
macOS must allow Terminal to modify apps:
System Settings > Privacy & Security > App Management > switch ON Terminal
(Cmd+Q Terminal, reopen it, run the installer again). The installer checks this for you.


Updating later
--------------
Double-click Update-Discord-Plugin.command, or in Terminal:
  curl -fsSL https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Mac/Discord-Plugin/update.sh | bash
Then press Cmd+R in Discord.
