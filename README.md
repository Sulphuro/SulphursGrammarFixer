<div align="center">

<img src="docs/banner.png" alt="Sulphur's Grammar Fixer" width="100%">

<br>

[![Latest release](https://img.shields.io/github/v/release/Sulphuro/SulphursGrammarFixer?style=for-the-badge&color=d1181d&labelColor=18181b)](../../releases/latest)
[![License](https://img.shields.io/github/license/Sulphuro/SulphursGrammarFixer?style=for-the-badge&color=ffffff&labelColor=18181b)](LICENSE)
[![Windows](https://img.shields.io/badge/Windows-supported-ffffff?style=for-the-badge&labelColor=18181b)](#download)
[![macOS](https://img.shields.io/badge/macOS-supported-ffffff?style=for-the-badge&labelColor=18181b)](#download)
[![Discord](https://img.shields.io/badge/Join%20the%20Discord-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/2WvEp8CCYE)

**Type fast. Send clean.** Capital letters, full stops, `dont` to `don't`, `i` to `I`, typos and abbreviations, fixed for you the moment you press Enter.

<img src="docs/demo.png" alt="Before and after" width="85%">

</div>

<br>

## Download

Pick the one for your computer. Each button downloads the file straight from the latest release.

<div align="center">

| | Windows | Mac |
|:--|:--:|:--:|
| **Discord plugin**<br><sub>installs everything for you</sub> | [![Download](https://img.shields.io/badge/Download-Windows-ffffff?style=for-the-badge&logo=windows&logoColor=black&labelColor=18181b)](../../releases/latest/download/Discord-Plugin-Windows.zip) | [![Download](https://img.shields.io/badge/Download-Mac-ffffff?style=for-the-badge&logo=apple&logoColor=black&labelColor=18181b)](../../releases/latest/download/Discord-Plugin-Mac.zip) |
| **Roblox grammar fixer**<br><sub>desktop app</sub> | [![Download](https://img.shields.io/badge/Download-Windows-d1181d?style=for-the-badge&logo=windows&logoColor=white&labelColor=18181b)](../../releases/latest/download/Roblox-App-Windows.zip) | [![Download](https://img.shields.io/badge/Download-Mac-d1181d?style=for-the-badge&logo=apple&logoColor=white&labelColor=18181b)](../../releases/latest/download/Roblox-App-Mac.zip) |

</div>

<sub>Mac builds are for Apple Silicon. All downloads are also on the [Releases page](../../releases/latest).</sub>

## Discord plugin

A [Vencord](https://github.com/Vendicated/Vencord) plugin. It cleans your message when you send or edit it, adds a chat bar button (hover it and the toggles pop out), and has a settings window for everything.

<div align="center">
<img src="docs/plugin.png" alt="Plugin settings" width="80%">
</div>

<details>
<summary><b>Windows install</b></summary>

1. Download and extract `Discord-Plugin-Windows.zip`.
2. Double-click `Install-Discord-Plugin.bat`.
3. In Discord open **Settings > Vencord > Plugins** and switch on **Sulphur's Grammar Fixer**.

You don't need anything installed first. It sets up Git, Node.js, pnpm, Discord and Vencord if they are missing, and looks for Vencord on every drive.
</details>

<details>
<summary><b>Mac install</b></summary>

1. Download and extract `Discord-Plugin-Mac.zip`.
2. Right-click `Install-Discord-Plugin.command`, choose **Open**, then **Open** again.
3. In Discord open **Settings > Vencord > Plugins** and switch on **Sulphur's Grammar Fixer**.

It sets up Homebrew, Git, Node.js, pnpm, Discord and Vencord if they are missing. If macOS blocks the patch, allow Terminal under *System Settings > Privacy & Security > App Management* and run it again.
</details>

<details>
<summary><b>Manual install</b></summary>

Copy [`source/discord-plugin/index.tsx`](source/discord-plugin/index.tsx) to `Vencord/src/userplugins/sulphursGrammarFixer/index.tsx`, then run `pnpm build` and `pnpm inject`.
</details>

## Roblox grammar fixer

A small desktop app with a Discord-style window. While Roblox is in front, press Enter in the chat and it selects your text, fixes it, pastes it back and sends it.

<div align="center">
<img src="docs/app.png" alt="The app" width="80%">
</div>

<details>
<summary><b>Windows</b></summary>

1. Download and extract `Roblox-App-Windows.zip`.
2. Run `SulphursGrammarFixer.exe`. If SmartScreen warns you, click **More info > Run anyway**.
3. Open Roblox and chat as normal.
</details>

<details>
<summary><b>Mac (Apple Silicon)</b></summary>

1. Download and extract `Roblox-App-Mac.zip`, then drag the app into Applications.
2. Right-click it and choose **Open** the first time.
3. In *System Settings > Privacy & Security*, switch it on under **Accessibility** and **Input Monitoring**, then reopen it.
</details>

> [!NOTE]
> It only presses keys for you, like a keyboard macro (Ctrl on Windows, Cmd on Mac). It never touches or injects into Roblox. Use it at your own risk. Antivirus or SmartScreen may warn about it because it listens for the Enter key.

## What it fixes

- Capital letters and full stops, with `!` for ALL CAPS sentences
- `dont` to `don't`, `im` to `I'm`, `i` to `I`
- Common typos (`teh`, `recieve`, `a` / `an`)
- Abbreviations: `tbh` to `to be honest`, `u` to `you`, `bc` to `because`, and your own list
- Words that should always be written one way (`VC`, `iPhone`, `GitHub`, ...)

## Build it yourself

<details>
<summary><b>Show steps</b></summary>

- **Windows:** install Python 3.10+, open `Windows/Roblox-App`, double-click `Build-Exe.bat`.
- **Mac:** install Python 3.10+ from python.org, open `Mac/Roblox-App`, right-click `Build-Mac.command` > Open.
- **From source:** `pip install -r requirements.txt` then `python app.py` in either folder.

The code lives once in [`source/`](source). Edit it there and run `python tools/sync.py` to copy it into the four folders (`Windows/` and `Mac/`, each with `Discord-Plugin` and `Roblox-App`).

To make a release, publish a tag such as `v1.0.2` on GitHub. [The build](.github/workflows/release.yml) makes the four zips and attaches them.
</details>

<br>

<div align="center">

Made by **Sulphur** &nbsp;|&nbsp; [TikTok](https://www.tiktok.com/@sulphur.ae) &nbsp;|&nbsp; [Discord](https://discord.gg/2WvEp8CCYE)

<sub>Free and open source under the <a href="LICENSE">GPL-3.0</a> license. The Mac versions have not been tested on a real Mac by the author, so please open an issue if something doesn't work.</sub>

</div>
