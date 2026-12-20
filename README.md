# Sulphur's Grammar Fixer

Cleans up your messages as you send them: capital letters, full stops, `dont` -> `don't`, `i` -> `I`, typos, abbreviations (`tbh` -> `to be honest`) and more.

Made by [Sulphur](https://www.tiktok.com/@sulphur.ae). Join the [Discord](https://discord.gg/2WvEp8CCYE) for updates.

Free and open source ([GPL-3.0](LICENSE)).

## Download

Choose what you want to fix, then click the button for your computer. It downloads straight away.

| What do you want? | On Windows | On a Mac |
|---|---|---|
| **Fix my messages in Discord**<br>the Discord plugin, installs itself | **[Download for Windows](https://github.com/Sulphuro/SulphursGrammarFixer/releases/latest/download/Discord-Plugin-Windows.zip)** | **[Download for Mac](https://github.com/Sulphuro/SulphursGrammarFixer/releases/latest/download/Discord-Plugin-Mac.zip)** |
| **Fix my chat in Roblox**<br>a small app that runs next to Roblox | **[Download for Windows](https://github.com/Sulphuro/SulphursGrammarFixer/releases/latest/download/Roblox-App-Windows.zip)** | **[Download for Mac](https://github.com/Sulphuro/SulphursGrammarFixer/releases/latest/download/Roblox-App-Mac.zip)** |

Want both? Download one of each. Mac downloads are for Apple Silicon. Everything is also on the [Releases page](https://github.com/Sulphuro/SulphursGrammarFixer/releases/latest).

After downloading: extract the zip, then follow the steps for it below.

## Discord plugin

Needs nothing installed first. The installer sets up Git, Node.js, pnpm, Discord and [Vencord](https://github.com/Vendicated/Vencord) if they are missing.

- **Windows:** extract `Discord-Plugin-Windows.zip`, double-click `Install-Discord-Plugin.bat`.
- **Mac:** extract `Discord-Plugin-Mac.zip`, right-click `Install-Discord-Plugin.command` > Open.

Then in Discord: **Settings > Vencord > Plugins > Sulphur's Grammar Fixer**.

**Updating the Roblox app:** when a new version is out, the app shows a pop-up with an **Update now** button. It downloads the new version, closes the app, swaps the files and opens it again, and your settings are kept. (The very first update to a version that has this button still needs one manual download.) If the app can't write to its own folder, the pop-up falls back to opening the download in your browser.

**Updating the plugin:** when a new version is out, the plugin shows a yellow warning mark and an **Update now** button that downloads it and rebuilds Vencord for you. If you'd rather do it by hand (this also installs the helper behind that button), use the scripts below, then quit and reopen Discord:

- **Windows:** double-click `Update-Discord-Plugin.bat`, or in PowerShell:
  `irm https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Windows/Discord-Plugin/update.ps1 | iex`
- **Mac:** double-click `Update-Discord-Plugin.command`, or in Terminal:
  `curl -fsSL https://raw.githubusercontent.com/Sulphuro/SulphursGrammarFixer/main/Mac/Discord-Plugin/update.sh | bash`

Manual install: copy `source/discord-plugin/index.tsx` and `source/discord-plugin/native.ts` into `Vencord/src/userplugins/sulphursGrammarFixer/`, then run `pnpm build` and `pnpm inject`. (`native.ts` is optional; it powers the **Update now** button in the update pop-up.)

## Roblox grammar fixer

Cleans your Roblox chat message when you press Enter.

- **Windows:** extract `Roblox-App-Windows.zip`, run `SulphursGrammarFixer.exe`. SmartScreen may warn: click *More info* > *Run anyway*.
- **Mac (Apple Silicon):** extract `Roblox-App-Mac.zip`, drag the app to Applications, right-click > Open the first time, then allow it under *System Settings > Privacy & Security > Accessibility* and *Input Monitoring* and reopen it.

> [!NOTE]
> It only presses keys for you, like a keyboard macro (Ctrl on Windows, Cmd on Mac). It never touches or injects into Roblox. Use it at your own risk. Antivirus or SmartScreen may warn about it because it listens for the Enter key.

### Build it yourself

- **Windows:** install Python 3.10+, open `Windows/Roblox-App`, double-click `Build-Exe.bat` (or `Make-Release.bat` for a shareable zip).
- **Mac:** install Python 3.10+ from python.org, open `Mac/Roblox-App`, right-click `Build-Mac.command` > Open (or `Make-Release-Mac.command` for a shareable zip).

## For developers

The code lives once, in [`source/`](source). Edit it there, then run `python tools/sync.py` to copy it into the four folders above.

To make a release, publish a tag (for example `v1.0.0`) on GitHub. The build in `.github/workflows/release.yml` makes the four zips and attaches them.

## Notes

- The macOS version could not be tested by its author on a real Mac before release. Please open an issue if something does not work.
- Each new Mac build is ad-hoc signed, so macOS asks for the two permissions again after an update.

## License

[GPL-3.0](LICENSE). Vencord is GPL-3.0, so plugins for it are shared under the same license.
