"""
Sulphur's Grammar Fixer (Windows and macOS)

A small desktop program with a Discord-style window. While Roblox is the active window and you
press Enter in the chat box, it
  1. selects and copies what you typed (Ctrl+A, Ctrl+C; Cmd on a Mac),
  2. cleans it up (see polish.py),
  3. pastes the result over it (Ctrl+V; Cmd on a Mac) and presses Enter for you.

It never touches the Roblox process. It only reads the clipboard right after you press Enter,
only while Roblox is in front, and it does not log or send anything anywhere.
Every change you make in this window is saved straight away.
"""

import datetime
import os
import shutil
import webbrowser
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image

import config
import taskbar
import updater
import logo as logolib
from config import APP_TITLE, load_config, resource_path, save_config
from version import VERSION
from engine import IS_MAC, IS_WIN, Engine
from polish import (
    DEFAULT_ABBREVIATIONS_TEXT,
    DEFAULT_ALWAYS_CAPS,
    DEFAULT_CUSTOM_WORDS,
    polish,
)
from effects import DISCORD_IN, SPRING, FxSwitch, animate, cancel_animation
from sounds import Sounds

TIKTOK_URL = "https://www.tiktok.com/@sulphur.ae"
DISCORD_URL = "https://discord.gg/2WvEp8CCYE"
DEFAULT_SIZE = (900, 580)
MIN_SIZE = (780, 500)
SCROLL_PIXELS = 120  # per mouse wheel notch (the default was only 20)
BOLD = "Arial"

# ---------------------------------------------------------------- Discord look

C_RAIL = "#1e1f22"
C_SIDE = "#2b2d31"
C_MAIN = "#313338"
C_PANEL = "#232428"
C_INPUT = "#383a40"
C_SELECT = "#404249"
C_HOVER = "#35373c"
C_TEXT = "#dbdee1"
C_WHITE = "#f2f3f5"
C_MUTED = "#949ba4"
C_DIVIDER = "#3f4147"
C_BLURPLE = "#5865f2"
C_BLURPLE_HOVER = "#4752c4"
C_GREEN = "#23a55a"
C_RED = "#f23f43"
C_YELLOW = "#f0b232"
C_GREY = "#80848e"

SWITCH_VARIANTS = {"grammar": "grammar", "abbreviations": "abbr"}

PAGES = [
    ("overview", "overview"),
    ("grammar", "grammar"),
    ("abbreviations", "abbreviations"),
    ("words", "words"),
    ("preview", "preview"),
    ("advanced", "advanced"),
]


class FastScrollFrame(ctk.CTkScrollableFrame):
    """Scrollable page with a much stronger (and smoothly eased) mouse wheel."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._parent_canvas.configure(yscrollincrement=1)
        self._pending = 0.0
        self._gliding = False

    def _mouse_wheel_all(self, event):
        if not self._check_if_valid_scroll(event.widget):
            return
        w = event.widget
        try:  # a text box that can still scroll itself keeps the wheel
            if isinstance(w, tk.Text) and w.yview() != (0.0, 1.0):
                return
        except Exception:
            pass
        if getattr(event, "num", 0) in (4, 5):
            notches = 1 if event.num == 4 else -1
        else:
            notches = max(-6.0, min(6.0, event.delta / 4.0)) if IS_MAC else event.delta / 120.0
        scale = self._get_widget_scaling()
        self._pending -= notches * SCROLL_PIXELS * scale
        if not self._gliding:
            self._gliding = True
            self._glide()

    def _glide(self):
        step = self._pending * 0.32
        if abs(step) < 1:
            step = 1.0 if self._pending > 0 else -1.0
        step = int(step)
        if abs(step) > abs(self._pending):
            step = int(self._pending)
        if step == 0 or abs(self._pending) < 1:
            self._pending = 0.0
            self._gliding = False
            return
        try:
            if self._parent_canvas.yview() != (0.0, 1.0):
                self._parent_canvas.yview_scroll(step, "units")
        except Exception:
            self._pending = 0.0
            self._gliding = False
            return
        self._pending -= step
        self.after(16, self._glide)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title(APP_TITLE)
        self.cfg = load_config()
        self.minsize(*MIN_SIZE)
        self.geometry("%dx%d" % self.fit_size(self.cfg.get("window_size")))
        self.after(10, self.center_on_screen)
        self.configure(fg_color=C_MAIN)

        self.sounds = Sounds(config.app_dir(), lambda: self.cfg,
                             bundled=resource_path(os.path.join("assets", "sounds")))
        threading.Thread(target=self.sounds.warm_up, daemon=True).start()
        self.engine = Engine(self.cfg)
        self.hook_ok = self.engine.start()
        self.switches = {}
        self.nav_hover = {}
        self.fade_token = 0
        self.cover = None
        self.nav_selected = None
        self.nav_off = {}
        self._save_job = None
        self._dirty = False
        self.last_status = None
        self.pages = {}
        self.nav = {}
        self.current = "overview"
        self.text_timers = {}
        self.boxes = {}
        self.logo_refs = []
        self.logo_img = None
        self.discord_win = None
        self.update_win = None
        self.discord_img = None

        fam = "Segoe UI" if IS_WIN else None
        self.f_title = ctk.CTkFont(family=fam, size=16, weight="bold")
        self.f_head = ctk.CTkFont(family=fam, size=20, weight="bold")
        self.f_bold = ctk.CTkFont(family=fam, size=14, weight="bold")
        self.f_body = ctk.CTkFont(family=fam, size=14)
        self.f_small = ctk.CTkFont(family=fam, size=12)
        self.f_tiny = ctk.CTkFont(family=fam, size=11, weight="bold")
        self.f_name = ctk.CTkFont(family=fam, size=17, weight="bold")
        self.f_status = ctk.CTkFont(family=fam, size=12)
        self.f_mono = ctk.CTkFont(family="Consolas" if IS_WIN else None, size=13)

        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.logo_img = self.load_logo()
        self._build_rail()
        self._build_sidebar()
        self._build_main()
        start = self.cfg.get("last_page")
        self.show_page(start if start in self.pages else "overview", first=True)

        self._make_cover()
        self.protocol("WM_DELETE_WINDOW", self._close)
        if IS_WIN:
            self.after(300, self.apply_window_icon)  # customtkinter swaps the icon at ~200 ms
        self.after(150, self._tick)
        self.after(900, self.show_discord_prompt_auto)
        self.after(3000, self.start_update_check)
        self.after(2500, self.sync_taskbar_icon)  # pinned shortcuts keep the chosen logo

    # ---- window size

    def fit_size(self, saved):
        """Default is a small window. Never bigger than 85% of the screen, even with display scaling."""
        w, h = DEFAULT_SIZE
        try:
            sw, sh = [int(v) for v in str(saved).lower().split("x")]
            w, h = sw, sh
        except Exception:
            pass
        try:
            scale = self._get_window_scaling() or 1.0
            max_w = int(self.winfo_screenwidth() / scale * 0.85)
            max_h = int(self.winfo_screenheight() / scale * 0.85)
        except Exception:
            max_w, max_h = 1400, 900
        w = max(MIN_SIZE[0], min(w, max_w))
        h = max(MIN_SIZE[1], min(h, max_h))
        return w, h

    def center_on_screen(self):
        try:
            self.update_idletasks()
            w, h = self.winfo_width(), self.winfo_height()
            x = max(0, (self.winfo_screenwidth() - w) // 2)
            y = max(0, (self.winfo_screenheight() - h) // 3)
            self.geometry("+%d+%d" % (x, y))
        except Exception:
            pass

    # ---- logo

    def load_logo(self):
        """Your chosen logo, else the one picked when the exe was built, else the built-in badge."""
        for path in (config.user_logo_png(), resource_path(os.path.join("assets", "logo.png"))):
            if os.path.exists(path):
                try:
                    return logolib.square(Image.open(path))
                except Exception:
                    continue
        return logolib.default_logo()

    def apply_window_icon(self):
        for path in (config.user_logo_ico(), resource_path(os.path.join("assets", "icon.ico"))):
            if os.path.exists(path):
                try:
                    self.iconbitmap(path)
                    return
                except Exception:
                    continue
        try:  # nothing saved yet: write the default badge as an icon
            ico = os.path.join(config.app_dir(), "default.ico")
            if not os.path.exists(ico):
                logolib.save_png_and_ico(logolib.default_logo(), os.path.join(config.app_dir(), "default.png"), ico)
            self.iconbitmap(ico)
        except Exception:
            pass

    def _logo_image(self, px, circle=False):
        pil = logolib.circle(self.logo_img, px * 2) if circle else logolib.rounded(self.logo_img, px * 2)
        img = ctk.CTkImage(light_image=pil, dark_image=pil, size=(px, px))
        self.logo_refs.append(img)
        return img

    def refresh_logo(self):
        self.logo_refs = []
        self.rail_icon.configure(image=self._logo_image(48))
        self.avatar.configure(image=self._logo_image(38, circle=True))
        self.logo_preview.configure(image=self._logo_image(64))
        self.apply_window_icon()
        self.sync_taskbar_icon()

    def sync_taskbar_icon(self):
        """Pinned taskbar buttons use the icon stored in the shortcut, so update the shortcuts too (Windows)."""
        ico = config.user_logo_ico()
        taskbar.refresh_async(ico if os.path.exists(ico) else None)

    def choose_logo(self):
        path = filedialog.askopenfilename(parent=self, title="Choose a logo", filetypes=logolib.PICTURE_TYPES)
        if not path:
            return
        self.use_logo_file(path)

    def use_logo_file(self, path):
        try:
            img = logolib.open_picture(path)
            logolib.save_png_and_ico(img, config.user_logo_png(), config.user_logo_ico())
        except Exception as e:
            self.flash("Could not use that picture: %s" % e, C_RED)
            return False
        self.logo_img = img
        self.refresh_logo()
        self.flash("Logo changed")
        self.play("click")
        return True

    def remove_logo(self):
        for path in (config.user_logo_png(), config.user_logo_ico()):
            try:
                os.remove(path)
            except OSError:
                pass
        self.logo_img = self.load_logo()
        self.refresh_logo()
        self.flash("Logo removed")
        self.play("click")

    # ---- updates

    def start_update_check(self, manual=False):
        """Asks GitHub for the newest release in the background (never blocks the window)."""
        if not manual and not self.cfg.get("check_updates"):
            return
        box = []
        threading.Thread(target=lambda: box.append(updater.latest_release()), daemon=True).start()

        def poll(tries=0):
            if box:
                self._update_result(box[0], manual)
            elif tries < 60:
                self.after(250, lambda: poll(tries + 1))
            elif manual:
                self.flash("Couldn't check for updates", C_MUTED)
        poll()

    def _update_result(self, info, manual, tries=0):
        if info is None:
            if manual:
                self.flash("Couldn't reach GitHub", C_MUTED)
            return
        if not updater.is_newer(info["tag"]):
            if manual:
                self.flash("You're up to date (v%s)" % VERSION)
            return
        if not manual and info["tag"] == self.cfg.get("skipped_version"):
            return
        if self.discord_win is not None and not manual and tries < 20:  # don't stack on the Discord pop-up
            self.after(2000, lambda: self._update_result(info, manual, tries + 1))
            return
        self.show_update_prompt(info)

    def show_update_prompt(self, info):
        if self.update_win is not None:
            try:
                self.update_win.lift()
                self.update_win.focus_force()
                return
            except Exception:
                self.update_win = None
        win = ctk.CTkToplevel(self)
        self.update_win = win
        win.withdraw()
        win.title("Update available")
        win.resizable(False, False)
        win.configure(fg_color=C_MAIN)
        skip = tk.BooleanVar(value=False)

        can_self = updater.can_self_update()
        state = {"busy": False, "closed": False, "frac": None, "msg": "", "done": None, "err": None}

        def close():
            state["closed"] = True
            self.update_win = None
            win.destroy()

        def later():
            # only "Later" saves the checkbox; the X and Esc just close
            if skip.get():
                self.cfg["skipped_version"] = info["tag"]
                self.persist()
            close()

        def download():
            self.play("click")
            webbrowser.open(updater.download_url(info["tag"], IS_WIN))

        def notes():
            self.play("click")
            webbrowser.open(info["url"])

        def show_status(text, color=C_MUTED):
            try:
                status.configure(text=text, text_color=color)
            except Exception:
                pass

        def update_now():
            """Downloads the new version, quits, and a helper script swaps the files and reopens the app."""
            if state["busy"]:
                return
            self.play("click")
            state.update(busy=True, frac=None, msg="Downloading", done=None, err=None)
            try:
                now_btn.configure(state="disabled", text="Updating...")
            except Exception:
                pass

            def work():
                def prog(frac, text):
                    state["frac"], state["msg"] = frac, text
                try:
                    state["done"] = updater.stage_update(info["tag"], prog)
                except Exception as e:
                    state["err"] = str(e) if isinstance(e, updater.UpdateError) else "Something went wrong (%s)." % e
            threading.Thread(target=work, daemon=True).start()
            poll()

        def finish_failed(text):
            state["busy"] = False
            show_status(text, "#f23f43")
            try:
                now_btn.configure(state="normal", text="Try again")
            except Exception:
                pass

        def poll():
            if state["done"] is not None:
                staged, state["done"] = state["done"], None
                if state["closed"]:      # the window was closed while downloading: drop it
                    shutil.rmtree(staged["work"], ignore_errors=True)
                    state["busy"] = False
                    return
                show_status("Restarting...")
                self.after(400, lambda: apply(staged))
            elif state["err"]:
                err, state["err"] = state["err"], None
                if not state["closed"]:
                    finish_failed(err)
                else:
                    state["busy"] = False
            else:
                frac = state["frac"]
                show_status("%s%s" % (state["msg"] or "Working", "... %d%%" % int(frac * 100) if frac is not None else "..."))
                self.after(150, poll)

        def apply(staged):
            try:
                updater.start_helper(staged, log=os.path.join(config.app_dir(), "update.log"))
            except Exception as e:
                finish_failed(str(e))
                return
            self._close()
            os._exit(0)

        win.protocol("WM_DELETE_WINDOW", close)
        win.bind("<Escape>", lambda e: close())

        ctk.CTkLabel(win, text="A new version is out", font=ctk.CTkFont(
            family=self.f_bold.cget("family"), size=20, weight="bold"), text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=22, pady=(22, 0))
        ctk.CTkLabel(win, text="Sulphur's Grammar Fixer v%s is available. You have v%s." % (info["tag"], VERSION),
                     font=self.f_body, text_color=C_TEXT, anchor="w", justify="left", wraplength=400).pack(
            fill="x", padx=22, pady=(6, 0))
        big = ctk.CTkFont(family=self.f_bold.cget("family"), size=16, weight="bold")
        now_btn = status = None
        if can_self:
            now_btn = ctk.CTkButton(win, text="Update now", height=44, corner_radius=6, font=big,
                                    fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, command=update_now)
            now_btn.pack(fill="x", padx=22, pady=(18, 0))
            status = ctk.CTkLabel(win, text="Downloads the update, closes the app and opens the new version. "
                                  "Your settings are kept.", font=self.f_small, text_color=C_MUTED, anchor="w",
                                  justify="left", wraplength=400)
            status.pack(fill="x", padx=22, pady=(8, 0))
            ctk.CTkButton(win, text="Download in the browser instead", height=30, corner_radius=4,
                          font=self.f_small, fg_color="#4e5058", hover_color="#6d6f78", command=download).pack(
                anchor="w", padx=22, pady=(10, 0))
        else:
            ctk.CTkButton(win, text="Download the update", height=44, corner_radius=6, font=big,
                          fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, command=download).pack(
                fill="x", padx=22, pady=(18, 0))
            ctk.CTkLabel(win, text="Close this app, extract the new zip and open it. Your settings are kept.",
                         font=self.f_small, text_color=C_MUTED, anchor="w", justify="left", wraplength=400).pack(
                fill="x", padx=22, pady=(8, 0))
        ctk.CTkButton(win, text="What's new", height=30, corner_radius=4, font=self.f_small,
                      fg_color="#4e5058", hover_color="#6d6f78", command=notes).pack(anchor="w", padx=22, pady=(10, 0))
        ctk.CTkCheckBox(win, text="Don't remind me about this version", variable=skip, font=self.f_body,
                        text_color=C_TEXT, fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, border_color="#80848e",
                        checkbox_width=20, checkbox_height=20, corner_radius=4).pack(anchor="w", padx=22, pady=(16, 0))
        foot = ctk.CTkFrame(win, fg_color="transparent")
        foot.pack(fill="x", padx=22, pady=(16, 20))
        ctk.CTkButton(foot, text="Later", width=100, height=34, corner_radius=4, font=self.f_bold,
                      fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, command=later).pack(side="right")
        win.later_cmd, win.download_cmd, win.update_now_cmd = later, download, update_now

        win.update_idletasks()
        try:
            scale = win._get_window_scaling() or 1.0
            w, h = 440, win.winfo_reqheight() / scale
            x = self.winfo_rootx() + (self.winfo_width() - w * scale) // 2
            y = self.winfo_rooty() + (self.winfo_height() - h * scale) // 3
            win.geometry("%dx%d+%d+%d" % (w, h, max(0, x), max(0, y)))
        except Exception:
            pass
        win.deiconify()
        win.transient(self)
        self.play("blip_on")

    # ---- Discord invite

    def _discord_image(self, px):
        """The white Discord icon (assets/discord.png)."""
        try:
            pil = Image.open(resource_path(os.path.join("assets", "discord.png"))).convert("RGBA")
            return ctk.CTkImage(light_image=pil, dark_image=pil, size=(px, px))
        except Exception:
            return None

    def show_discord_prompt_auto(self):
        """Shown every time the app starts, unless 'Don't ask again' was saved with Understood."""
        if not self.cfg.get("hide_discord_prompt"):
            self.show_discord_prompt()

    def show_discord_prompt(self):
        if self.discord_win is not None:
            try:
                self.discord_win.lift()
                self.discord_win.focus_force()
                return
            except Exception:
                self.discord_win = None
        win = ctk.CTkToplevel(self)
        self.discord_win = win
        win.withdraw()
        win.title("Join the Discord")
        win.resizable(False, False)
        win.configure(fg_color=C_MAIN)
        var = tk.BooleanVar(value=bool(self.cfg.get("hide_discord_prompt")))
        win.dont_ask = var

        def close():
            self.discord_win = None
            try:
                win.grab_release()
            except Exception:
                pass
            win.destroy()

        def understood():
            # the only place the choice is saved: Cancel, the X and Esc never change it
            self.cfg["hide_discord_prompt"] = bool(var.get())
            self.persist()
            close()

        def join():
            self.play("click")
            webbrowser.open(DISCORD_URL)

        win.protocol("WM_DELETE_WINDOW", close)
        win.bind("<Escape>", lambda e: close())

        top = ctk.CTkFrame(win, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(22, 0))
        tile = ctk.CTkFrame(top, width=56, height=56, corner_radius=14, fg_color=C_BLURPLE)
        tile.pack(side="left")
        tile.pack_propagate(False)
        ctk.CTkLabel(tile, text="", image=self._discord_image(34)).place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(top, text="Join the Discord to get updates, new features\nand fixes for Sulphur's Grammar Fixer.",
                     font=self.f_body, text_color=C_TEXT, justify="left", anchor="w").pack(
            side="left", padx=(14, 0), fill="x", expand=True)

        ctk.CTkButton(win, text="  Join the Discord", image=self._discord_image(22), compound="left", height=44,
                      corner_radius=6, font=ctk.CTkFont(family=self.f_bold.cget("family"), size=16, weight="bold"),
                      fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, command=join).pack(
            fill="x", padx=22, pady=(18, 0))

        ctk.CTkCheckBox(win, text="Don't ask again", variable=var, font=self.f_body, text_color=C_TEXT,
                        fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, border_color="#80848e",
                        checkbox_width=20, checkbox_height=20, corner_radius=4).pack(
            anchor="w", padx=22, pady=(18, 0))

        foot = ctk.CTkFrame(win, fg_color="transparent")
        foot.pack(fill="x", padx=22, pady=(18, 20))
        ctk.CTkButton(foot, text="Understood", width=110, height=34, corner_radius=4, font=self.f_bold,
                      fg_color=C_BLURPLE, hover_color=C_BLURPLE_HOVER, command=understood).pack(side="right")
        ctk.CTkButton(foot, text="Cancel", width=90, height=34, corner_radius=4, font=self.f_bold,
                      fg_color="#4e5058", hover_color="#6d6f78", command=close).pack(side="right", padx=(0, 10))
        win.understood_cmd, win.cancel_cmd, win.join_cmd = understood, close, join

        # centre over the main window
        win.update_idletasks()
        try:
            scale = win._get_window_scaling() or 1.0
            w, h = 440, win.winfo_reqheight() / scale
            x = self.winfo_rootx() + (self.winfo_width() - w * scale) // 2
            y = self.winfo_rooty() + (self.winfo_height() - h * scale) // 3
            win.geometry("%dx%d+%d+%d" % (w, h, max(0, x), max(0, y)))
        except Exception:
            pass
        win.deiconify()
        win.transient(self)
        self.play("blip_on")

        def finish():
            if self.discord_win is not win:
                return
            try:
                win.grab_set()
                win.focus_force()
            except Exception:
                pass
            if IS_WIN:  # customtkinter swaps a toplevel's icon shortly after it opens
                for path in (config.user_logo_ico(), resource_path(os.path.join("assets", "icon.ico"))):
                    if os.path.exists(path):
                        try:
                            win.iconbitmap(path)
                            break
                        except Exception:
                            continue
        win.after(260, finish)

    # ---- layout pieces

    def _build_rail(self):
        rail = ctk.CTkFrame(self, width=72, fg_color=C_RAIL, corner_radius=0)
        rail.grid(row=0, column=0, sticky="ns")
        rail.grid_propagate(False)
        pill = ctk.CTkFrame(rail, width=6, height=40, fg_color=C_WHITE, corner_radius=3)
        pill.place(x=-3, y=18)
        self.rail_icon = ctk.CTkLabel(rail, text="", width=48, height=48, image=self._logo_image(48))
        self.rail_icon.place(x=12, y=14)
        ctk.CTkFrame(rail, width=32, height=2, fg_color=C_SIDE, corner_radius=1).place(x=20, y=74)

    def _build_sidebar(self):
        side = ctk.CTkFrame(self, width=232, fg_color=C_SIDE, corner_radius=0)
        side.grid(row=0, column=1, sticky="ns")
        side.grid_propagate(False)
        side.grid_columnconfigure(0, weight=1)
        side.grid_rowconfigure(2, weight=1)
        side.grid_rowconfigure(3, weight=0)

        ctk.CTkLabel(side, text="Sulphur's Grammar Fixer", font=self.f_bold, text_color=C_WHITE, anchor="w").grid(
            row=0, column=0, sticky="ew", padx=16, ipady=13)
        ctk.CTkFrame(side, height=1, fg_color=C_RAIL, corner_radius=0).grid(row=1, column=0, sticky="ew")

        lst = ctk.CTkFrame(side, fg_color="transparent")
        lst.grid(row=2, column=0, sticky="new", pady=(14, 0))
        ctk.CTkLabel(lst, text="SETTINGS", font=self.f_tiny, text_color=C_MUTED, anchor="w").pack(
            fill="x", padx=18, pady=(0, 4))
        for key, label in PAGES:
            b = ctk.CTkButton(
                lst, text="#   " + label, anchor="w", height=34, corner_radius=6,
                fg_color="transparent", hover_color=C_HOVER, text_color=C_MUTED,
                font=self.f_body, command=lambda k=key: self.show_page(k))
            b.pack(fill="x", padx=(8, 8), pady=1)
            self.nav[key] = b
            self.nav_hover[key] = False
            self.nav_off[key] = 0.0
            b.bind("<Enter>", lambda e, k=key: self._nav_hover(k, True), add="+")
            b.bind("<Leave>", lambda e, k=key: self._nav_hover(k, False), add="+")

        self._build_credit(side)

        # user panel, like the one in the bottom-left corner of Discord
        panel = ctk.CTkFrame(side, height=62, fg_color=C_PANEL, corner_radius=0)
        panel.grid(row=4, column=0, sticky="ew")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(1, weight=1)
        self.avatar = ctk.CTkLabel(panel, text="", width=38, height=38, image=self._logo_image(38, circle=True))
        self.avatar.grid(row=0, column=0, padx=(12, 10), pady=12)
        self.status_dot = ctk.CTkFrame(panel, width=14, height=14, fg_color=C_GREY, corner_radius=7,
                                       border_width=3, border_color=C_PANEL)
        self.status_dot.place(x=38, y=36)
        texts = ctk.CTkFrame(panel, fg_color="transparent")
        texts.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(texts, text="Sulphur", font=self.f_name, text_color=C_WHITE, anchor="w").pack(fill="x")
        self.status_text = ctk.CTkLabel(texts, text="starting...", font=self.f_status, text_color=C_MUTED, anchor="w")
        self.status_text.pack(fill="x")
        self.power_btn = ctk.CTkButton(panel, text="ON", width=44, height=28, corner_radius=14,
                                       font=self.f_tiny, command=self.toggle_power)
        self.power_btn.grid(row=0, column=2, padx=(0, 12))

    def _build_credit(self, side):
        """White TikTok logo + 'Made by Sulphur', both open the TikTok page when clicked."""
        row = ctk.CTkFrame(side, fg_color="transparent", height=40, cursor="hand2")
        row.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 8))
        try:
            pil = Image.open(resource_path(os.path.join("assets", "tiktok.png"))).convert("RGBA")
            self.tiktok_img = ctk.CTkImage(light_image=pil, dark_image=pil, size=(18, 18))
            icon = ctk.CTkLabel(row, text="", image=self.tiktok_img, cursor="hand2")
        except Exception:
            icon = ctk.CTkLabel(row, text="TikTok", font=ctk.CTkFont(family=BOLD, size=12, weight="bold"),
                                text_color="white", cursor="hand2")
        icon.pack(side="left", padx=(6, 8), pady=8)
        text = ctk.CTkLabel(row, text="Made by Sulphur", font=ctk.CTkFont(family=BOLD, size=13, weight="bold"),
                            text_color="white", cursor="hand2")
        text.pack(side="left", pady=8)

        def hover(on):
            row.configure(fg_color=C_HOVER if on else "transparent")

        for w in (row, icon, text):
            w.bind("<Button-1>", lambda e: webbrowser.open(TIKTOK_URL))
            w.bind("<Enter>", lambda e: hover(True))
            w.bind("<Leave>", lambda e: hover(False))

    def _build_main(self):
        main = ctk.CTkFrame(self, fg_color=C_MAIN, corner_radius=0)
        main.grid(row=0, column=2, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(2, weight=1)

        bar = ctk.CTkFrame(main, height=56, fg_color=C_MAIN, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(1, weight=1)
        bar.grid_rowconfigure(0, weight=1)
        ctk.CTkLabel(bar, text="#", font=self.f_head, text_color=C_MUTED).grid(row=0, column=0, padx=(20, 6), sticky="")
        self.page_title = ctk.CTkLabel(bar, text="overview", font=self.f_title, text_color=C_WHITE, anchor="w")
        self.page_title.grid(row=0, column=1, sticky="w")
        self.toast = ctk.CTkLabel(bar, text="", font=self.f_small, text_color=C_GREEN)
        self.toast.grid(row=0, column=2, padx=(0, 6))
        self.discord_btn = ctk.CTkButton(
            bar, text="", width=38, height=38, corner_radius=8, fg_color="transparent", hover_color=C_HOVER,
            image=self._discord_image(22), command=self.show_discord_prompt)
        self.discord_btn.grid(row=0, column=3, padx=(0, 14))
        ctk.CTkFrame(main, height=1, fg_color=C_RAIL, corner_radius=0).grid(row=1, column=0, sticky="ew")

        body = ctk.CTkFrame(main, fg_color=C_MAIN, corner_radius=0)
        body.grid(row=2, column=0, sticky="nsew")
        self.body = body
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)

        for key, _ in PAGES:
            page = FastScrollFrame(body, fg_color=C_MAIN, corner_radius=0,
                                          scrollbar_button_color="#1a1b1e", scrollbar_button_hover_color="#111214")
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

        self._page_overview(self.pages["overview"])
        self._page_grammar(self.pages["grammar"])
        self._page_abbreviations(self.pages["abbreviations"])
        self._page_words(self.pages["words"])
        self._page_preview(self.pages["preview"])
        self._page_advanced(self.pages["advanced"])

    # ---- small widgets

    def heading(self, parent, title, sub=None, first=False):
        ctk.CTkLabel(parent, text=title, font=self.f_head, text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=24, pady=(24 if first else 28, 2))
        if sub:
            ctk.CTkLabel(parent, text=sub, font=self.f_body, text_color=C_MUTED, anchor="w",
                         justify="left", wraplength=520).pack(fill="x", padx=24, pady=(0, 6))

    def switch_row(self, parent, title, desc, key):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(4, 0))
        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True, pady=10)
        ctk.CTkLabel(left, text=title, font=self.f_bold, text_color=C_WHITE, anchor="w").pack(fill="x")
        ctk.CTkLabel(left, text=desc, font=self.f_small, text_color=C_MUTED, anchor="w",
                     justify="left", wraplength=440).pack(fill="x")
        sw = FxSwitch(row, C_MAIN, value=bool(self.cfg[key]), variant=SWITCH_VARIANTS.get(key, "tune"),
                      fx_enabled=lambda: bool(self.cfg.get("effects")),
                      command=lambda value, k=key: self.set_flag(k, value))
        sw.pack(side="right")
        self.switches[key] = sw
        ctk.CTkFrame(parent, height=1, fg_color=C_DIVIDER, corner_radius=0).pack(fill="x", padx=24, pady=(4, 0))

    def card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=C_SIDE, corner_radius=8)
        card.pack(fill="x", padx=24, pady=(14, 0))
        return card

    def text_box(self, parent, height, value, key):
        """A text box that saves itself half a second after you stop typing."""
        box = ctk.CTkTextbox(parent, height=height, fg_color=C_RAIL, text_color=C_TEXT, font=self.f_mono,
                             corner_radius=8, border_width=0, wrap="word")
        box.pack(fill="x", padx=24, pady=(6, 0))
        box.insert("1.0", value)
        self.boxes[key] = box
        box._textbox.bind("<KeyRelease>", lambda e: self.schedule_commit(key), add="+")
        return box

    def entry(self, parent, key, value):
        e = ctk.CTkEntry(parent, height=38, corner_radius=8, fg_color=C_RAIL, border_width=0,
                         font=self.f_mono, text_color=C_TEXT)
        e.pack(fill="x", padx=24, pady=(6, 0))
        e.insert(0, value)
        self.boxes[key] = e
        e._entry.bind("<KeyRelease>", lambda ev: self.schedule_commit(key), add="+")
        return e

    def button(self, parent, text, command, primary=True):
        return ctk.CTkButton(parent, text=text, command=command, height=34, corner_radius=4, font=self.f_bold,
                             fg_color=C_BLURPLE if primary else "#4e5058",
                             hover_color=C_BLURPLE_HOVER if primary else "#6d6f78")

    # ---- pages

    def _page_overview(self, p):
        self.heading(p, "Overview", "Cleans up your Roblox chat messages when you press Enter.", first=True)

        card = self.card(p)
        self.ov_status = ctk.CTkLabel(card, text="", font=self.f_bold, text_color=C_WHITE, anchor="w")
        self.ov_status.pack(fill="x", padx=16, pady=(14, 0))
        self.ov_sub = ctk.CTkLabel(card, text="", font=self.f_small, text_color=C_MUTED, anchor="w",
                                   justify="left", wraplength=480)
        self.ov_sub.pack(fill="x", padx=16, pady=(2, 14))

        self.switch_row(p, "Enabled", "Master switch. Also the ON / OFF button in the bottom left corner.", "enabled")
        self.switch_row(p, "Grammar cleanup", "Capital letters, full stops, don't / I'm, typos, a / an and more.", "grammar")
        self.switch_row(p, "Expand abbreviations", "tbh becomes to be honest, u becomes you, and so on.", "abbreviations")

        self.heading(p, "Last message")
        card = self.card(p)
        self.last_raw = ctk.CTkLabel(card, text="Nothing yet. Press Enter in the Roblox chat.", font=self.f_body,
                                     text_color=C_MUTED, anchor="w", justify="left", wraplength=480)
        self.last_raw.pack(fill="x", padx=16, pady=(14, 2))
        self.last_new = ctk.CTkLabel(card, text="", font=self.f_body, text_color=C_WHITE, anchor="w",
                                     justify="left", wraplength=480)
        self.last_new.pack(fill="x", padx=16, pady=(0, 14))

        self.heading(p, "How it works")
        ctk.CTkLabel(
            p, justify="left", anchor="w", wraplength=520, font=self.f_body, text_color=C_TEXT,
            text=("1.  Type your message in the Roblox chat like normal.\n"
                  "2.  Press Enter. Sulphur's Grammar Fixer holds that Enter for a split second, selects and "
                  "copies your text, cleans it up, pastes it back and sends it for you.\n"
                  "3.  If the chat box is empty, Enter just opens the chat like usual.\n\n"
                  "It only does this while Roblox is the active window. Your clipboard is put back afterwards.")
        ).pack(fill="x", padx=24, pady=(4, 24))

    def _page_grammar(self, p):
        self.heading(p, "Grammar", "Turn individual fixes on or off. The master switch is on the overview page.", first=True)
        rows = [
            ("capitalize", "Capital letters", "The first letter of every sentence."),
            ("add_punctuation", "Add a full stop", "Ends a message with . when you left it off. Your own ? and ! are kept."),
            ("guess_questions", "Detect questions", "\"what is that\" or \"do you know\" end with ? instead of ."),
            ("all_caps_exclaim", "Shouting gets !", "A sentence in ALL CAPS ends with ! instead of ."),
            ("contractions", "Contractions", "dont becomes don't, im becomes I'm, its a becomes it's a."),
            ("fix_i", "Capital I", "A lone i becomes I (also in i'll, i've)."),
            ("typos", "Common typos", "teh, recieve, definately and friends. Checked locally, nothing is sent anywhere."),
            ("fix_articles", "a / an", "\"a apple\" becomes \"an apple\"."),
            ("fix_repeats", "Repeated words", "\"the the\" becomes \"the\"."),
            ("fix_spacing", "Spacing", "Removes double spaces and fixes \"hello,world\"."),
            ("proper_nouns", "Days, months, languages", "monday becomes Monday, english becomes English."),
            ("slang", "Slang", "js becomes just, ima becomes I'm going to, yh / ye become yeah, smt / sum become "
                               "something, em becomes them, gng becomes gang, whatevs becomes whatever, lwk becomes low-key, d2 becomes D2, till becomes until, wsp becomes What's poppin', ez becomes easy, asw becomes as well, apps becomes applications, pd becomes Police Department, p-ops becomes Police Operations Staff, cause becomes because, boutta becomes about to, ykw becomes you know what, lyk becomes let you know, tbf becomes to be fair, RIP (capitals) becomes R.I.P., cgs becomes congrats, vet con / vetcon becomes VET/CON, lowk becomes low-key, yea becomes yeah, etc becomes etcetera."),
            ("ranks", "Police ranks", "For police roleplay. Works in any case (sgt, SGT). Short ones that are also normal words (con, com, ac, dc, po, rec, col, maj, ins) need capitals, to be on a line by themselves, or something like \"a con\" / \"was a con\" before them: REC Recruit, PO Police "
                                      "Officer, CON Constable, CPL Corporal, SGT Sergeant, LT Lieutenant, CPT Captain, MAJ Major, "
                                      "COL Colonel, CDR Commander, D/COM Deputy Commissioner, COM Commissioner, SUPT "
                                      "Superintendent, CR Chief Rank, CRS Chief Ranks, C/SUPT or CSUPT Chief Superintendent, D/INS Deputy Inspector, INS Inspector, "
                                      "C/INS or CINS Chief Inspector, DC Deputy Chief, AC Assistant Chief, CoP Chief of Police (CoP only "
                                      "with exactly that capitalization)."),
            ("commas", "Smart grammar (beta)", "Rewrites run-on sentences: adds commas (\"Updated it now I got it\" "
                                               "becomes \"Updated it now, I've got it\") and fixes mistakes like should of, "
                                               "your welcome and better then. Can be wrong sometimes, so it starts off."),
        ]
        for key, title, desc in rows:
            self.switch_row(p, title, desc, key)
        ctk.CTkFrame(p, height=20, fg_color="transparent").pack()

    def _page_abbreviations(self, p):
        self.heading(p, "Abbreviations", "One per line, written as  abbreviation=full text.  Used when \"Expand abbreviations\" is on. "
                                         "Changes are saved as you type.", first=True)
        self.text_box(p, 380, self.cfg["abbreviation_list"], "abbreviation_list")
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=14)
        self.button(row, "Reset to default", self.reset_abbr, primary=False).pack(side="left")

    def _page_words(self, p):
        self.heading(p, "Words", "Words that should always be written one way. Changes are saved as you type.", first=True)
        ctk.CTkLabel(p, text="Always ALL CAPS  (separate with commas)", font=self.f_bold, text_color=C_WHITE,
                     anchor="w").pack(fill="x", padx=24, pady=(14, 0))
        self.text_box(p, 90, self.cfg["always_caps"], "always_caps")
        ctk.CTkLabel(p, text="Always written like this  (typed=Result, one per line)", font=self.f_bold,
                     text_color=C_WHITE, anchor="w").pack(fill="x", padx=24, pady=(18, 0))
        self.text_box(p, 200, self.cfg["custom_words"], "custom_words")
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=14)
        self.button(row, "Reset to default", self.reset_words, primary=False).pack(side="left")

    def _page_preview(self, p):
        self.heading(p, "Preview", "Try it here without opening Roblox. Type a message and press Enter.", first=True)
        self.chat = ctk.CTkFrame(p, fg_color="transparent")
        self.chat.pack(fill="x", padx=12, pady=(8, 0))
        self.preview_entry = ctk.CTkEntry(p, placeholder_text="Message #preview", height=44, corner_radius=8,
                                          fg_color=C_INPUT, border_width=0, font=self.f_body,
                                          text_color=C_TEXT, placeholder_text_color=C_MUTED)
        self.preview_entry.pack(fill="x", padx=24, pady=(14, 24))
        self.preview_entry.bind("<Return>", self.preview_send)
        self._chat_message("Grammar Fixer", "Type something like  i dont know what teh problem is  and press Enter.", C_BLURPLE)

    def _page_advanced(self, p):
        self.heading(p, "Advanced", first=True)

        # logo
        ctk.CTkLabel(p, text="Logo", font=self.f_bold, text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=24, pady=(14, 0))
        ctk.CTkLabel(p, text="Shown in the top left corner, next to your name and as the window icon. "
                             "Any picture works (png, jpg, gif, bmp, webp, ico).",
                     font=self.f_small, text_color=C_MUTED, anchor="w", justify="left", wraplength=500).pack(
            fill="x", padx=24)
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(10, 0))
        self.logo_preview = ctk.CTkLabel(row, text="", width=64, height=64, image=self._logo_image(64))
        self.logo_preview.pack(side="left", padx=(0, 16))
        self.button(row, "Choose logo...", self.choose_logo).pack(side="left")
        self.button(row, "Remove logo", self.remove_logo, primary=False).pack(side="left", padx=10)
        ctk.CTkFrame(p, height=1, fg_color=C_DIVIDER, corner_radius=0).pack(fill="x", padx=24, pady=(18, 0))

        self.switch_row(p, "Check for updates", "Looks for a newer version on GitHub when the app starts and tells you.", "check_updates")
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(10, 0))
        self.button(row, "Check now", lambda: self.start_update_check(manual=True), primary=False).pack(side="left")
        ctk.CTkLabel(row, text="  You have v%s" % VERSION, font=self.f_small, text_color=C_MUTED).pack(side="left")
        self.switch_row(p, "Button effects", "The ring, sparks and ON / OFF pop when you flip a switch, plus the page transitions.", "effects")
        self.switch_row(p, "Sound effects", "A short sound when you switch things on or off and when you change tabs.", "sounds")

        ctk.CTkLabel(p, text="Volume", font=self.f_bold, text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=24, pady=(18, 0))
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(8, 0))
        self.volume_label = ctk.CTkLabel(row, text="%d%%" % self.cfg["volume"], font=self.f_bold,
                                         text_color=C_WHITE, width=70, anchor="e")
        self.volume_label.pack(side="right")
        self.volume_slider = ctk.CTkSlider(row, from_=0, to=100, number_of_steps=20, progress_color=C_BLURPLE,
                                           button_color="#ffffff", button_hover_color="#e6e6e6", fg_color=C_GREY,
                                           command=self.set_volume)
        self.volume_slider.pack(side="left", fill="x", expand=True)
        self.volume_slider.set(self.cfg["volume"])
        self.volume_slider.bind("<ButtonRelease-1>", lambda e: self.play("click"), add="+")

        ctk.CTkLabel(p, text="Key delay", font=self.f_bold, text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=24, pady=(22, 0))
        ctk.CTkLabel(p, text="Pause between the simulated key presses. Raise it if text sometimes goes through "
                             "unchanged, lower it for a faster send.", font=self.f_small, text_color=C_MUTED,
                     anchor="w", justify="left", wraplength=500).pack(fill="x", padx=24)
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(8, 0))
        self.delay_label = ctk.CTkLabel(row, text="%d ms" % self.cfg["key_delay_ms"], font=self.f_bold,
                                        text_color=C_WHITE, width=70, anchor="e")
        self.delay_label.pack(side="right")
        slider = ctk.CTkSlider(row, from_=15, to=150, number_of_steps=27, progress_color=C_BLURPLE,
                               button_color="#ffffff", button_hover_color="#e6e6e6", fg_color=C_GREY,
                               command=self.set_delay)
        slider.pack(side="left", fill="x", expand=True)
        slider.set(self.cfg["key_delay_ms"])

        ctk.CTkLabel(p, text="Roblox program names", font=self.f_bold, text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=24, pady=(22, 0))
        ctk.CTkLabel(p, text="The grammar fixer only acts when one of these is the active program. Comma separated.",
                     font=self.f_small, text_color=C_MUTED, anchor="w").pack(fill="x", padx=24)
        self.entry(p, "roblox_processes", self.cfg["roblox_processes"])

        ctk.CTkLabel(p, text="Ignored message starts", font=self.f_bold, text_color=C_WHITE, anchor="w").pack(
            fill="x", padx=24, pady=(22, 0))
        ctk.CTkLabel(p, text="Messages starting with one of these are left alone (chat commands such as /mute). Comma separated.",
                     font=self.f_small, text_color=C_MUTED, anchor="w", wraplength=500, justify="left").pack(fill="x", padx=24)
        self.entry(p, "ignore_prefixes", self.cfg["ignore_prefixes"])

        ctk.CTkLabel(p, text="Everything is saved automatically in %APPDATA%\\SulphursGrammarFixer\\config.json",
                     font=self.f_small, text_color=C_MUTED, anchor="w").pack(fill="x", padx=24, pady=(18, 24))

    # ---- preview chat

    def _chat_message(self, author, text, color):
        row = ctk.CTkFrame(self.chat, fg_color="transparent")
        row.pack(fill="x", pady=6, padx=8)
        av = ctk.CTkFrame(row, width=40, height=40, fg_color=color, corner_radius=20)
        av.pack(side="left", anchor="n", padx=(0, 14))
        av.pack_propagate(False)
        ctk.CTkLabel(av, text=author[:1].upper(), font=self.f_bold, text_color="white").place(
            relx=0.5, rely=0.5, anchor="center")
        col = ctk.CTkFrame(row, fg_color="transparent")
        col.pack(side="left", fill="x", expand=True)
        head = ctk.CTkFrame(col, fg_color="transparent")
        head.pack(fill="x")
        ctk.CTkLabel(head, text=author, font=self.f_bold, text_color=C_WHITE).pack(side="left")
        ctk.CTkLabel(head, text="  " + datetime.datetime.now().strftime("Today at %H:%M"),
                     font=self.f_small, text_color=C_MUTED).pack(side="left")
        ctk.CTkLabel(col, text=text, font=self.f_body, text_color=C_TEXT, anchor="w", justify="left",
                     wraplength=430).pack(fill="x")

    def preview_send(self, _event=None):
        raw = self.preview_entry.get().strip()
        if not raw:
            return
        self.preview_entry.delete(0, "end")
        try:
            result = polish(raw, self.cfg)
        except Exception as e:
            result = "(error: %s)" % e
        self._chat_message("You (typed)", raw, C_GREY)
        self._chat_message("You (sent)", result, C_GREEN)

    # ---- actions

    def play(self, name):
        self.sounds.play(name)

    def show_page(self, key, first=False):
        if key == self.current and not first:
            return
        if not first:
            self.play("blip_on")  # first thing, so the sound is not late (same sound as the Discord tabs)
        # 1. hide the old page behind a cover (instantly, nothing flickers), 2. swap the pages underneath,
        # 3. fade the cover away so the new page fades in
        covered = (not first) and bool(self.cfg.get("effects")) and self._cover_show()
        self.current = key
        for k, page in self.pages.items():
            if k != key:
                page.grid_remove()
        page = self.pages[key]
        page.grid()
        try:
            page._parent_canvas.yview_moveto(0)
        except Exception:
            pass
        self.page_title.configure(text=key)
        old = self.nav_selected
        self.nav_selected = key
        for k in {old, key}:
            if k in self.nav:
                sel = k == key
                self.nav[k].configure(fg_color=C_SELECT if sel else "transparent",
                                      text_color=C_WHITE if sel else C_MUTED)
                self._nav_nudge(k)
        if covered:
            self.update_idletasks()
            self.after(12, self._cover_fade)
        if self.cfg.get("last_page") != key:
            self.cfg["last_page"] = key
            self.persist()

    # the Discord window's tab hover: a small slide to the right with a springy overshoot
    def _nav_hover(self, key, on):
        self.nav_hover[key] = on
        self._nav_nudge(key)

    def _nav_nudge(self, key):
        if not self.cfg.get("effects"):
            return
        b = self.nav[key]
        target = 4.0 if (self.nav_hover.get(key) or key == self.current) else 0.0
        start = self.nav_off.get(key, 0.0)
        if abs(start - target) < 0.01:
            return

        def update(e):
            off = start + (target - start) * e
            self.nav_off[key] = off
            try:
                b.pack_configure(padx=(8 + max(0, round(off)), 8))
            except Exception:
                pass

        animate(b, 260, update, ease=SPRING, key="nudge", fps=60)

    # ---- page fade (the Discord window's page animation: the new page fades in over 0.3 s)
    # A borderless window the colour of the page sits on top and fades out. It is a real see-through window,
    # so the page underneath is never captured, redrawn or moved: no flicker, and it is cheap.

    def _make_cover(self):
        if IS_MAC:  # borderless see-through windows are unreliable on macOS: tabs just switch instantly
            self.cover = None
            return
        try:
            cv = tk.Toplevel(self)
            cv.withdraw()
            cv.overrideredirect(True)
            cv.configure(bg=C_MAIN)
            cv.attributes("-alpha", 0.999)
            self.cover = cv
            self.after(500, self._warm_cover)
        except Exception:
            self.cover = None

    def _warm_cover(self):
        """Create the cover's real window once, invisibly, so the first tab change is as quick as the rest."""
        try:
            self.cover.attributes("-alpha", 0.0)
            self.cover.geometry("1x1+0+0")
            self.cover.deiconify()
            self.cover.update_idletasks()
            self.cover.withdraw()
            self.cover.attributes("-alpha", 0.999)
        except Exception:
            pass

    def _cover_hide(self):
        cancel_animation(self.body, "fade")
        if self.cover is not None:
            try:
                self.cover.withdraw()
            except Exception:
                pass

    def _cover_show(self):
        cv = self.cover
        if cv is None or self.state() == "iconic":
            return False
        try:
            cancel_animation(self.body, "fade")  # clicking again while fading: start over, nothing stays behind
            self.fade_token += 1
            body = self.body
            w, h = body.winfo_width(), body.winfo_height()
            x, y = body.winfo_rootx(), body.winfo_rooty()
            cv.attributes("-alpha", 0.999)
            cv.geometry("%dx%d+%d+%d" % (w, h, x, y))
            cv.deiconify()
            cv.update_idletasks()
            return True
        except Exception:
            self._cover_hide()
            return False

    def _cover_fade(self):
        token = self.fade_token
        cv = self.cover
        if cv is None:
            return

        def update(e):
            if token != self.fade_token:
                return
            try:
                cv.attributes("-alpha", max(0.0, 0.999 * (1.0 - e)))
            except Exception:
                pass

        def done():
            if token == self.fade_token:
                try:
                    cv.withdraw()
                except Exception:
                    pass

        animate(self.body, 300, update, ease=DISCORD_IN, done=done, key="fade", fps=60)

    def flash(self, text, color=C_GREEN):
        self.toast.configure(text=text, text_color=color)
        self.after(2200, lambda: self.toast.configure(text=""))

    def persist(self):
        """Save soon, in the background (writing the file on the UI thread made switches stutter)."""
        self._dirty = True
        if self._save_job is None:
            self._save_job = self.after(250, self._flush)

    def _flush(self):
        self._save_job = None
        if not self._dirty:
            return
        self._dirty = False
        threading.Thread(target=save_config, args=(dict(self.cfg),), daemon=True).start()

    def set_flag(self, key, value):
        if key == "grammar":
            self.play("on_grammar" if value else "off")
        elif key == "abbreviations":
            self.play("on_abbr" if value else "off")
        else:
            self.play("blip_on" if value else "blip_off")
        self.cfg[key] = bool(value)
        self.persist()

    def toggle_power(self):
        value = not self.cfg["enabled"]
        self.switches["enabled"].set_value(value)
        self.set_flag("enabled", value)

    def set_delay(self, value):
        v = int(round(float(value)))
        self.cfg["key_delay_ms"] = v
        self.delay_label.configure(text="%d ms" % v)
        self.persist()

    def set_volume(self, value):
        v = int(round(float(value)))
        self.cfg["volume"] = v
        self.volume_label.configure(text="%d%%" % v)
        self.persist()

    # text boxes / entries save themselves

    def schedule_commit(self, key):
        job = self.text_timers.pop(key, None)
        if job:
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self.text_timers[key] = self.after(500, lambda: self.commit_text(key))

    def commit_text(self, key, toast=True):
        self.text_timers.pop(key, None)
        widget = self.boxes.get(key)
        if widget is None:
            return
        if isinstance(widget, ctk.CTkTextbox):
            value = widget.get("1.0", "end").strip()
        else:
            value = widget.get().strip()
            if key == "roblox_processes":
                value = value.lower()
        self.cfg[key] = value
        self.persist()
        if toast:
            self.flash("Saved")

    def _set_box(self, key, value):
        box = self.boxes[key]
        box.delete("1.0", "end")
        box.insert("1.0", value)
        self.commit_text(key)

    def reset_abbr(self):
        self.play("blip_on")
        self._set_box("abbreviation_list", DEFAULT_ABBREVIATIONS_TEXT)

    def reset_words(self):
        self.play("blip_on")
        self._set_box("always_caps", DEFAULT_ALWAYS_CAPS)
        self._set_box("custom_words", DEFAULT_CUSTOM_WORDS)

    # ---- periodic update

    def _tick(self):
        try:
            while True:
                ev = self.engine.events.get_nowait()
                if ev[0] == "sent":
                    self.last_raw.configure(text="You typed:  " + ev[1])
                    self.last_new.configure(
                        text=("Sent:  " + ev[2]) if ev[1] != ev[2] else "Sent unchanged (already clean).")
                elif ev[0] == "error":
                    self.flash("Error: " + ev[1], C_RED)
        except queue.Empty:
            pass

        enabled = self.cfg["enabled"]
        in_roblox = self.engine.roblox_active()

        if not self.hook_ok:
            dot, line, sub = C_RED, "Not running", self.engine.error or "The keyboard hook did not start."
        elif not enabled:
            dot, line, sub = C_RED, "Turned off", "Messages are sent exactly as you type them."
        elif in_roblox:
            dot, line, sub = C_GREEN, "Roblox is active", "Press Enter in the chat and the grammar fixer does the rest."
        else:
            dot, line, sub = C_YELLOW, "Waiting for Roblox", "Switch to the Roblox window. Other programs are never touched."

        text_color = C_WHITE if in_roblox is False and enabled and self.hook_ok else dot
        status = (dot, line, sub, enabled, text_color)
        if status != self.last_status:  # redrawing widgets every tick is what makes Tk laggy
            self.last_status = status
            self.status_dot.configure(fg_color=dot)
            self.status_text.configure(text=line, text_color=C_WHITE if text_color == C_WHITE else C_MUTED)
            self.ov_status.configure(text=line, text_color=text_color)
            self.ov_sub.configure(text=sub)
            self.power_btn.configure(text="ON" if enabled else "OFF",
                                     fg_color=C_GREEN if enabled else C_RED,
                                     hover_color="#1a8a4a" if enabled else "#c93235")
        self.after(200, self._tick)

    def _close(self):
        for key in list(self.text_timers):
            self.commit_text(key, toast=False)
        try:
            scale = self._get_window_scaling() or 1.0
            self.cfg["window_size"] = "%dx%d" % (round(self.winfo_width() / scale), round(self.winfo_height() / scale))
        except Exception:
            pass
        save_config(self.cfg)
        self.engine.stop()
        self.destroy()


def single_instance():
    """True if this is the only copy running (two copies would both hook the keyboard)."""
    if not IS_WIN:
        try:
            import fcntl
            global _lock_file
            _lock_file = open(os.path.join(config.app_dir(), "running.lock"), "w")
            fcntl.flock(_lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except ImportError:
            return True
        except OSError:
            return False
    import ctypes
    ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\SulphursGrammarFixer")
    return ctypes.windll.kernel32.GetLastError() != 183


if __name__ == "__main__":
    if not single_instance():
        import tkinter.messagebox as mb
        mb.showinfo(APP_TITLE, "Sulphur's Grammar Fixer is already running. Look for it in the taskbar (Windows) or the Dock (Mac).")
        sys.exit(0)
    App().mainloop()
