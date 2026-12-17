# Sulphur's Grammar Fixer

Cleans up your messages as you send them: capital letters, full stops, `dont` -> `don't`, `i` -> `I`, typos, abbreviations (`tbh` -> `to be honest`) and more.

Made by [Sulphur](https://www.tiktok.com/@sulphur.ae). Join the [Discord](https://discord.gg/2WvEp8CCYE) for updates.

Free and open source ([GPL-3.0](LICENSE)). Works on **Windows and macOS**.

| Folder | What it is |
|---|---|
| `discord-plugin/` | A [Vencord](https://github.com/Vendicated/Vencord) userplugin for Discord (works on Windows and Mac). |
| `installer-windows/` | Windows installer for the plugin. Installs Git, Node.js, pnpm, Discord and Vencord if they are missing. |
| `installer-mac/` | The same for Mac (uses Homebrew). |
| `roblox-app/` | Desktop app that cleans your Roblox chat message when you press Enter (Windows and Mac). |

## Downloads

Go to **[Releases](../../releases/latest)** and download:

- `DiscordPluginInstaller-Windows.zip` or `DiscordPluginInstaller-Mac.zip` for the Discord plugin
- `SulphursGrammarFixer-Windows.zip` or `SulphursGrammarFixer-Mac.zip` for the Roblox app

## Discord plugin

**Windows:** extract `DiscordPluginInstaller-Windows.zip`, double-click `Install-Discord-Plugin.bat`.

**Mac:** extract `DiscordPluginInstaller-Mac.zip`, right-click `Install-Discord-Plugin.command` > Open.

Then in Discord: **Settings > Vencord > Plugins > Sulphur's Grammar Fixer**.

Manual install: copy `discord-plugin/index.tsx` to `Vencord/src/userplugins/sulphursGrammarFixer/index.tsx`, then run `pnpm build` and `pnpm inject`.

## Roblox app

**Windows:** extract the zip and run `SulphursGrammarFixer.exe`. Windows SmartScreen may warn: click *More info* > *Run anyway*.

**Mac (Apple Silicon):** drag the app to Applications, right-click > Open the first time, then allow it under *System Settings > Privacy & Security > Accessibility* and *Input Monitoring* and reopen it.

It only presses keys for you, like a keyboard macro (Ctrl on Windows, Cmd on Mac). It does not touch or inject into Roblox, but use it at your own risk. Antivirus or SmartScreen may warn about it because it listens for the Enter key.

### Build it yourself

- Windows: install Python 3.10+, run `roblox-app/Build-Exe.bat` (or `Make-Release.bat` for a shareable zip).
- Mac: install Python 3.10+ from python.org, run `roblox-app/Build-Mac.command` (or `Make-Release-Mac.command`).
- Both: `pip install -r roblox-app/requirements.txt` and `python roblox-app/app.py` runs it from source.

### Making a release (maintainers)

Push a tag and GitHub builds everything and attaches it to a release:

```
git tag v1.0.0
git push origin v1.0.0
```

## Notes

- The macOS version could not be tested by its author on a real Mac before release. Please open an issue if something does not work.
- Each new Mac build is ad-hoc signed, so macOS asks for the two permissions again after an update.

## License

[GPL-3.0](LICENSE). Vencord is GPL-3.0, so plugins for it are shared under the same license.
