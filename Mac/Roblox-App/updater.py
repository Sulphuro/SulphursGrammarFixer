"""Looks up the newest GitHub release. Pure standard library; every failure just returns None."""

import json
import re
import ssl
import urllib.request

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
