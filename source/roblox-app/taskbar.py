"""Keeps the icon of pinned / desktop / Start menu shortcuts in step with the logo you chose.

Windows shows a pinned taskbar button with the icon stored in the shortcut (which is the icon baked into the
exe), not with the icon the running window uses, so a logo picked inside the app would fall back to the
original one as soon as the app was pinned. This rewrites the icon of every shortcut that points at this exe.
Windows only, and only for the packaged app. Every failure is silent."""

import os
import subprocess
import sys
import tempfile
import threading

SCRIPT = r"""param([string]$Exe, [string]$Icon)
$ErrorActionPreference = 'SilentlyContinue'
$sh = New-Object -ComObject WScript.Shell
$dirs = @(
    (Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'),
    [Environment]::GetFolderPath('Desktop'),
    [Environment]::GetFolderPath('Programs'),
    [Environment]::GetFolderPath('CommonPrograms')
)
if ($Icon -and (Test-Path -LiteralPath $Icon)) { $want = "$Icon,0" } else { $want = "$Exe,0" }
$changed = $false
foreach ($d in $dirs) {
    if (-not $d -or -not (Test-Path -LiteralPath $d)) { continue }
    Get-ChildItem -LiteralPath $d -Filter *.lnk -Recurse -Depth 2 | ForEach-Object {
        try {
            $l = $sh.CreateShortcut($_.FullName)
            if ($l.TargetPath -ieq $Exe -and $l.IconLocation -ine $want) {
                $l.IconLocation = $want
                $l.Save()
                $changed = $true
            }
        } catch { }
    }
}
if ($changed) { & ie4uinit.exe -show }
"""

_lock = threading.Lock()


def applicable():
    return sys.platform.startswith("win") and bool(getattr(sys, "frozen", False))


def refresh_async(icon_path=None, exe=None):
    """icon_path: the .ico of the chosen logo, or None / missing file to go back to the exe's own icon."""
    if not applicable():
        return None
    t = threading.Thread(target=_run, args=(icon_path or "", exe or sys.executable), daemon=True)
    t.start()
    return t


def _run(icon_path, exe):
    try:
        with _lock:
            script = os.path.join(tempfile.gettempdir(), "sgf-taskbar-icon.ps1")
            with open(script, "w", encoding="utf-8-sig") as f:
                f.write(SCRIPT)
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", script,
                 "-Exe", exe, "-Icon", icon_path],
                creationflags=0x08000000, timeout=60, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL)
    except Exception:
        pass
