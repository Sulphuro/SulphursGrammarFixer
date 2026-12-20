"""Looks up the newest GitHub release. Pure standard library; every failure just returns None."""

import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from version import REPO, VERSION

API = "https://api.github.com/repos/%s/releases/latest" % REPO
RELEASES_PAGE = "https://github.com/%s/releases/latest" % REPO


def parse_version(text):
    nums = [int(n) for n in re.findall(r"\d+", str(text).split("-")[0])][:3]
    return tuple(nums + [0] * (3 - len(nums)))


def is_newer(latest, current=VERSION):
    return parse_version(latest) > parse_version(current)


def _ssl_context():
    try:  # bundled apps (especially on macOS) often have no system certificates
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def latest_release(timeout=8):
    """{'tag': '1.0.3', 'url': '<release page>'} or None when offline / rate limited / anything else."""
    try:
        req = urllib.request.Request(API, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "SulphursGrammarFixer/" + VERSION,
        })
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        tag = str(data.get("tag_name") or "").lstrip("vV")
        if not tag or data.get("draft") or data.get("prerelease"):
            return None
        return {"tag": tag, "url": data.get("html_url") or RELEASES_PAGE}
    except Exception:
        return None


def download_url(tag, windows):
    """The zip of the newest release (works whether the tag is written v1.0.3 or 1.0.3)."""
    name = "Roblox-App-Windows.zip" if windows else "Roblox-App-Mac.zip"
    return "https://github.com/%s/releases/latest/download/%s" % (REPO, name)


# ---------------------------------------------------------------- update without leaving the app
# The app downloads the new zip itself, unpacks it, quits, and a tiny helper script swaps the files and
# starts the new version. Only works for the packaged app (not when running from the source code).

IS_WIN = sys.platform.startswith("win")
EXE_NAME = "SulphursGrammarFixer.exe"
HELPER_PS1 = r"""param([int]$ProcId, [string]$Src, [string]$Dst, [string]$Exe, [string]$Work)
$ErrorActionPreference = 'SilentlyContinue'
$deadline = (Get-Date).AddSeconds(60)
while ((Get-Process -Id $ProcId -ErrorAction SilentlyContinue) -and ((Get-Date) -lt $deadline)) { Start-Sleep -Milliseconds 300 }
Start-Sleep -Milliseconds 700
$ok = $false
for ($i = 0; $i -lt 20 -and -not $ok; $i++) {
    try { Copy-Item -Path (Join-Path $Src '*') -Destination $Dst -Recurse -Force -ErrorAction Stop; $ok = $true }
    catch { Start-Sleep -Seconds 1 }
}
Start-Process -FilePath $Exe
Start-Sleep -Seconds 2
Remove-Item -Recurse -Force $Work
"""
HELPER_SH = """#!/bin/sh
# usage: helper.sh <pid of the running app> <new .app> <old .app> <work folder>
PID="$1"; SRC="$2"; DST="$3"; WORK="$4"
i=0
while kill -0 "$PID" 2>/dev/null && [ "$i" -lt 120 ]; do sleep 0.5; i=$((i+1)); done
sleep 0.5
OLD="$DST.old-update"
rm -rf "$OLD"
if mv "$DST" "$OLD"; then
    if ditto "$SRC" "$DST"; then
        rm -rf "$OLD"
    else
        rm -rf "$DST"; mv "$OLD" "$DST"
    fi
fi
xattr -dr com.apple.quarantine "$DST" 2>/dev/null
open "$DST"
rm -rf "$WORK"
"""


class UpdateError(Exception):
    pass


def install_target(frozen=None, executable=None, windows=None):
    """The folder (Windows) or .app (Mac) that gets replaced, or None when we can't update ourselves."""
    frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    exe = sys.executable if executable is None else executable
    win = IS_WIN if windows is None else windows
    if not frozen:
        return None
    if win:
        folder = os.path.dirname(exe)
        ok = os.path.isfile(os.path.join(folder, EXE_NAME)) and os.access(folder, os.W_OK)
        return folder if ok else None
    i = exe.find(".app/")
    if i < 0:
        return None
    bundle = exe[:i + 4]
    return bundle if os.access(os.path.dirname(bundle), os.W_OK) else None


def can_self_update():
    return install_target() is not None


def _download(url, dest, progress, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "SulphursGrammarFixer/" + VERSION})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as resp, open(dest, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            got = 0
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                got += len(chunk)
                progress(got / total if total else None, "Downloading")
    except Exception as e:
        raise UpdateError("Couldn't download the update (%s)." % (getattr(e, "reason", None) or e))


def _find_payload(root, windows):
    for here, dirs, files in os.walk(root):
        if windows and EXE_NAME in files:
            return here
        if not windows:
            for d in dirs:
                if d.endswith(".app"):
                    return os.path.join(here, d)
    return None


def stage_update(tag, progress=lambda f, text: None, url=None, windows=None):
    """Downloads and unpacks the new version into a temp folder. Returns {'src': ..., 'work': ...}."""
    win = IS_WIN if windows is None else windows
    work = tempfile.mkdtemp(prefix="sgf-update-")
    try:
        zpath = os.path.join(work, "update.zip")
        _download(url or os.environ.get("SGF_UPDATE_URL") or download_url(tag, win), zpath, progress)
        if not zipfile.is_zipfile(zpath):
            raise UpdateError("The download wasn't a valid zip file.")
        progress(None, "Unpacking")
        unpack = os.path.join(work, "new")
        os.makedirs(unpack)
        if win:
            with zipfile.ZipFile(zpath) as z:
                z.extractall(unpack)
        else:  # ditto keeps the app's symlinks and permissions, zipfile doesn't
            r = subprocess.run(["ditto", "-x", "-k", zpath, unpack], capture_output=True)
            if r.returncode != 0:
                raise UpdateError("Couldn't unpack the update.")
        os.remove(zpath)
        src = _find_payload(unpack, win)
        if not src:
            raise UpdateError("The download didn't contain the app.")
        return {"src": src, "work": work}
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise


def start_helper(staged, target=None, windows=None, pid=None, exe=None):
    """Starts the script that waits for this app to quit, swaps the files and opens the new version.
    The caller must exit right after this."""
    win = IS_WIN if windows is None else windows
    target = target or install_target()
    if not target:
        raise UpdateError("This copy can't update itself.")
    pid = os.getpid() if pid is None else pid
    exe = exe or sys.executable
    work = staged["work"]
    if win:
        script = os.path.join(work, "apply-update.ps1")
        with open(script, "w", encoding="utf-8-sig") as f:   # BOM so PowerShell reads non-ASCII paths right
            f.write(HELPER_PS1)
        flags = 0x08000000 | 0x00000008 | 0x00000200   # no window, detached, own process group
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", script,
             "-ProcId", str(pid), "-Src", staged["src"], "-Dst", target, "-Exe", exe, "-Work", work],
            creationflags=flags, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
    else:
        script = os.path.join(work, "apply-update.sh")
        with open(script, "w") as f:
            f.write(HELPER_SH)
        os.chmod(script, 0o755)
        subprocess.Popen(["/bin/sh", script, str(pid), staged["src"], target, work], start_new_session=True,
                         close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
