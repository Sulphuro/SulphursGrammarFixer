"""Small animation helpers + the animated switch (same ring / sparks / ON-OFF pop as the Discord buttons)."""

import math
import time
import tkinter as tk

# colours of the sparks per switch type, same as the Discord plugin
FX_COLORS = {
    "grammar": ["#43e6a0", "#4dd0ff", "#ffe066", "#ffffff"],
    "abbr": ["#c77dff", "#ff6bd6", "#ffd166", "#ffffff"],
    "tune": ["#5865f2", "#00b0f4", "#ffd166", "#ffffff"],
    "off": ["#f04747", "#b9bbbe", "#7a7d85"],
}

TRACK_OFF = "#80848e"
TRACK_ON = "#23a55a"

PARTICLES = [
    ((i / 14.0) * math.tau + (0.22 if i % 2 else 0.0), 24 + (i % 3) * 9, 3 + (i % 3), (i % 4) * 0.03)
    for i in range(14)
]


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def _rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a, b, t):
    t = clamp(t)
    ar, ag, ab = _rgb(a)
    br, bg, bb = _rgb(b)
    return "#%02x%02x%02x" % (round(ar + (br - ar) * t), round(ag + (bg - ag) * t), round(ab + (bb - ab) * t))


def ease_out(t):
    return 1 - (1 - t) ** 3


def ease_back(t):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def bezier(x1, y1, x2, y2):
    """CSS cubic-bezier(x1, y1, x2, y2) as an easing function (same curves the Discord plugin uses)."""
    def sample(a, b, t):
        return ((1 - 3 * b + 3 * a) * t ** 3 + (3 * b - 6 * a) * t ** 2 + 3 * a * t)

    def ease(x):
        if x <= 0:
            return 0.0
        if x >= 1:
            return 1.0
        t = x
        for _ in range(8):  # Newton
            err = sample(x1, x2, t) - x
            d = (3 * (1 - 3 * x2 + 3 * x1) * t * t + 2 * (3 * x2 - 6 * x1) * t + 3 * x1)
            if abs(err) < 1e-5 or abs(d) < 1e-6:
                break
            t -= err / d
        t = clamp(t)
        return sample(y1, y2, t)
    return ease


DISCORD_IN = bezier(0.2, 0.9, 0.3, 1.0)   # .apm-body: fade + slide in, .3s
SPRING = bezier(0.3, 1.4, 0.5, 1.0)       # .apm-tab: little overshoot when hovered / selected


def animate(widget, ms, update, ease=ease_out, done=None, key="default", fps=60):
    """Call update(progress) about `fps` times a second for `ms` milliseconds (a new animation with the
    same key on the same widget replaces the old one)."""
    store = widget.__dict__.setdefault("_anims", {})
    old = store.get(key)
    if old:
        old["cancel"] = True
    state = {"cancel": False}
    store[key] = state
    start = time.perf_counter()
    gap = int(1000 / fps)

    def step():
        if state["cancel"]:
            return
        try:
            if not widget.winfo_exists():
                return
            p = min(1.0, (time.perf_counter() - start) * 1000.0 / max(1, ms))
            update(ease(p))
            if p < 1.0:
                widget.after(gap, step)
            else:
                if store.get(key) is state:
                    store.pop(key, None)
                if done:
                    done()
        except Exception:
            return

    step()


def cancel_animation(widget, key="default"):
    state = widget.__dict__.get("_anims", {}).get(key)
    if state:
        state["cancel"] = True


def round_rect(c, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return c.create_polygon(pts, smooth=True, **kw)


class FxSwitch(tk.Canvas):
    """Toggle switch. The knob slides with a little overshoot, the track changes colour, and every click
    sets off the ring, sparks and floating ON / OFF label."""

    W, H = 104, 62
    DURATION = 0.9

    def __init__(self, parent, bg, value=False, command=None, variant="tune", fx_enabled=None):
        super().__init__(parent, width=self.W, height=self.H, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.bg = bg
        self.value = bool(value)
        self.p = 1.0 if self.value else 0.0
        self.pop = 0.0
        self.variant = variant
        self.command = command
        self.fx_enabled = fx_enabled or (lambda: True)
        self.cx, self.cy = self.W - 34, self.H // 2 + 3
        self.burst = None
        self.bind("<Button-1>", self._click)
        self._draw()

    def set_value(self, value, animated=True):
        value = bool(value)
        if value == self.value:
            return
        self.value = value
        goal = 1.0 if value else 0.0
        if animated:
            start = self.p
            animate(self, 320, lambda e: self._set_p(start + (goal - start) * e), ease=ease_back, key="slide")
        else:
            self.p = goal
            self._draw()

    def _set_p(self, p):
        self.p = p
        self._draw()

    def _click(self, _event=None):
        new = not self.value
        if self.command:  # first, so the sound starts at once
            self.command(new)
        self.set_value(new)
        if self.fx_enabled():
            animate(self, 280, self._set_pop, key="pop")
            colors = FX_COLORS[self.variant] if new else FX_COLORS["off"]
            self.burst = {"t0": time.perf_counter(), "on": new, "colors": colors, "n": 14 if new else 6}
            self._burst_loop()

    def _set_pop(self, e):
        self.pop = math.sin(e * math.pi)
        self._draw()

    def _burst_loop(self):
        try:
            if not self.burst:
                return
            if time.perf_counter() - self.burst["t0"] > self.DURATION:
                self.burst = None
                self._draw()
                return
            self._draw()
            self.after(16, self._burst_loop)
        except Exception:
            self.burst = None

    def _draw(self):
        c = self
        c.delete("all")
        x1, x2 = self.cx - 20, self.cx + 20
        y1, y2 = self.cy - 11, self.cy + 11
        pc = clamp(self.p)
        col = mix(TRACK_OFF, TRACK_ON, pc)
        round_rect(c, x1, y1, x2, y2, 11, fill=col, outline="")
        kx = x1 + 11 + (x2 - x1 - 22) * self.p
        r = 7.5 + 2.6 * self.pop
        c.create_oval(kx - r + 1, self.cy - r + 1.5, kx + r + 1, self.cy + r + 1.5, fill=mix(col, "#000000", 0.3), outline="")
        c.create_oval(kx - r, self.cy - r, kx + r, self.cy + r, fill="#ffffff", outline="")
        if self.burst:
            self._draw_burst()

    def _draw_burst(self):
        st = self.burst
        c, bg, k = self, self.bg, 0.58
        t = time.perf_counter() - st["t0"]
        cx, cy, colors = self.cx, self.cy, st["colors"]
        accent = colors[0]
        q = clamp(t / 0.6)
        if q < 1:
            r = (9 + 34 * ease_out(q)) * k
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=mix(accent, bg, q ** 1.3), width=2)
        for i, (ang, dist, size, delay) in enumerate(PARTICLES[: st["n"]]):
            q = clamp((t - delay) / 0.65)
            if q <= 0 or q >= 1:
                continue
            e = ease_out(q)
            x = cx + math.cos(ang) * dist * e * k
            y = cy + math.sin(ang) * dist * e * k
            r = size * 0.5 * (1.25 - q)
            if r > 0.3:
                c.create_oval(x - r, y - r, x + r, y + r, fill=mix(colors[i % len(colors)], bg, q ** 1.6), outline="")
        q = clamp(t / 0.9)
        if q < 1:
            rise = ease_out(clamp(q / 0.7)) * 14
            fade = clamp((q - 0.35) / 0.65)
            c.create_text(cx, cy - 20 - rise, text="ON" if st["on"] else "OFF", fill=mix(accent, bg, fade),
                          font=("Arial", 9, "bold"))
