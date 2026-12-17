"""
Sound effects. They are synthesized in code (no audio files) with the same notes and waveforms as
the Discord buttons, written to small .wav files and played with winsound (Windows) or NSSound (macOS).
"""

import math
import os
import struct
import sys
import wave
from array import array

SR = 22050


def _osc(kind, phase):
    if kind == "sine":
        return math.sin(phase)
    if kind == "triangle":
        return 2.0 / math.pi * math.asin(math.sin(phase))
    if kind == "square":
        return 1.0 if math.sin(phase) >= 0 else -1.0
    return ((phase / math.pi) % 2.0) - 1.0  # sawtooth


def _render(events, volume):
    total = max(e["start"] + e["dur"] for e in events) + 0.05
    buf = [0.0] * int(total * SR)
    for e in events:
        g = e["gain"] * volume
        if g <= 0.0001:
            continue
        n = int(e["dur"] * SR)
        i0 = int(e["start"] * SR)
        f0 = e["freq"]
        f1 = e.get("end") or f0
        phase = 0.0
        attack = 0.012
        for i in range(n):
            t = i / SR
            f = f0 * (f1 / f0) ** (t / e["dur"])
            phase += 2 * math.pi * f / SR
            if t < attack:
                env = g * (t / attack)
            else:
                env = g * (0.0001 / g) ** ((t - attack) / max(1e-4, e["dur"] - attack))
            if i0 + i < len(buf):
                buf[i0 + i] += _osc(e["wave"], phase) * env
    return buf


def _ev(freq, start, dur, wave_, gain, end=None):
    return {"freq": freq, "start": start, "dur": dur, "wave": wave_, "gain": gain, "end": end}


def definitions():
    """name -> list of tones. Same recipes as the Discord plugin."""
    g = [523.25, 659.25, 783.99, 1046.5]
    a = [440, 554.37, 659.25, 880, 1108.73]
    return {
        "on_grammar": [_ev(f, i * 0.065, 0.22, "triangle", 0.16) for i, f in enumerate(g)]
        + [_ev(2093, 0.18, 0.4, "sine", 0.06, 3520), _ev(130, 0.0, 0.12, "sine", 0.18, 260)],
        "on_abbr": [_ev(f, i * 0.065, 0.22, "square", 0.07) for i, f in enumerate(a)]
        + [_ev(2093, 0.18, 0.4, "sine", 0.06, 3520), _ev(130, 0.0, 0.12, "sine", 0.18, 260)],
        "off": [_ev(700, 0.0, 0.3, "sawtooth", 0.08, 160), _ev(110, 0.0, 0.22, "sine", 0.2, 50)],
        "blip_on": [_ev(660, 0.0, 0.11, "triangle", 0.14), _ev(990, 0.06, 0.16, "triangle", 0.14),
                    _ev(2200, 0.08, 0.18, "sine", 0.04, 3000)],
        "blip_off": [_ev(520, 0.0, 0.17, "triangle", 0.13, 260)],
        "click": [_ev(784, 0.0, 0.09, "triangle", 0.15), _ev(1175, 0.05, 0.12, "triangle", 0.15),
                  _ev(1760, 0.08, 0.22, "sine", 0.05, 2637), _ev(150, 0.0, 0.1, "sine", 0.16, 230)],
    }


class Sounds:
    """Plays the effects. Nothing here ever blocks the window: the sounds ship pre-rendered inside the app
    (assets/sounds); only if those are missing are they rendered once in a background thread."""

    def __init__(self, folder, get_cfg, bundled=None):
        self.folder = os.path.join(folder, "sounds")
        os.makedirs(self.folder, exist_ok=True)
        self.bundled = bundled
        self.get_cfg = get_cfg
        self.defs = definitions()
        self.base = {}  # name -> array('h'), loudest sample = 90% of full scale

    # ---- base sounds (full volume)

    def _read(self, path):
        try:
            with wave.open(path, "rb") as w:
                if w.getsampwidth() != 2 or w.getnchannels() != 1:
                    return None
                data = array("h")
                data.frombytes(w.readframes(w.getnframes()))
                return data
        except Exception:
            return None

    def _write(self, path, samples):
        tmp = path + ".tmp"
        with wave.open(tmp, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(samples.tobytes())
        os.replace(tmp, path)

    def load_base(self, name):
        if name in self.base:
            return self.base[name]
        for folder in (self.bundled, self.folder):
            if folder:
                data = self._read(os.path.join(folder, name + ".wav"))
                if data:
                    self.base[name] = data
                    return data
        return None

    def render_all(self, target_folder=None):
        """Render every sound the way the Discord plugin does: the gains are absolute, so quiet sounds stay quiet.
        One shared scale keeps the loudest sound at 90% of full scale."""
        raw = {name: _render(events, 1.0) for name, events in self.defs.items()}
        peak = max(1e-9, max(abs(x) for samples in raw.values() for x in samples))
        k = 0.9 * 32767 / peak
        for name, samples in raw.items():
            data = array("h", [int(max(-32767, min(32767, x * k))) for x in samples])
            self._write(os.path.join(target_folder or self.folder, name + ".wav"), data)
            self.base[name] = data

    # ---- playback

    def scaled_path(self, name, volume):
        base = self.load_base(name)
        if base is None:
            return None
        step = int(round(volume / 10.0)) * 10
        path = os.path.join(self.folder, "%s_%d.wav" % (name, step))
        if not os.path.exists(path):
            k = step / 100.0
            self._write(path, array("h", [int(v * k) for v in base]))  # a few ms
        return path

    def play(self, name):
        cfg = self.get_cfg()
        vol = int(cfg.get("volume", 60))
        if not cfg.get("sounds") or vol <= 0 or sys.platform not in ("win32", "darwin"):
            return
        try:
            path = self.scaled_path(name, vol)
            if not path:
                return
            if sys.platform == "win32":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            else:
                self._play_mac(path)
        except Exception:
            pass

    def _play_mac(self, path):
        try:  # NSSound is instant and stays in this process
            from AppKit import NSSound
            snd = NSSound.alloc().initWithContentsOfFile_byReference_(path, True)
            if snd is not None:
                self._live = (getattr(self, "_live", []) + [snd])[-8:]  # keep them alive while they play
                snd.play()
                return
        except Exception:
            pass
        import subprocess
        subprocess.Popen(["afplay", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def warm_up(self):
        """Background thread: make sure every base sound exists (normally they are already bundled)."""
        try:
            if any(self.load_base(name) is None for name in self.defs):
                self.render_all()
        except Exception:
            pass
