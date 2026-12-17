"""
The part that watches the keyboard. While Roblox is the active window and you press Enter it
  1. selects + copies what you typed (Ctrl+A, Ctrl+C),
  2. cleans it up (polish.py),
  3. pastes the result (Ctrl+V) and presses Enter for you.
It never touches the Roblox process and never stores or sends what you type.
Works on Windows (keyboard hook through pynput) and on macOS (event tap through pynput + Quartz,
with Cmd instead of Ctrl). macOS asks for Accessibility and Input Monitoring permission first.
"""

import os
import queue
import sys
import threading
import time

from polish import polish

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

if IS_WIN:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    def foreground_exe():
        try:
            hwnd = user32.GetForegroundWindow()
            pid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            handle = kernel32.OpenProcess(0x1000, False, pid.value)
            if not handle:
                return ""
            try:
                buf = ctypes.create_unicode_buffer(1024)
                size = wintypes.DWORD(1024)
                if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                    return os.path.basename(buf.value).lower()
                return ""
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return ""

    def modifiers_down():
        return any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x10, 0x11, 0x12))
    def foreground_names():
        exe = foreground_exe()
        return [exe] if exe else []
elif IS_MAC:
    def foreground_names():
        """Lower-case names of the front app: program file, display name and bundle id."""
        try:
            from AppKit import NSWorkspace
            app = NSWorkspace.sharedWorkspace().frontmostApplication()
            if app is None:
                return []
            url = app.executableURL()
            vals = (url.lastPathComponent() if url is not None else None, app.localizedName(), app.bundleIdentifier())
            return [str(v).lower() for v in vals if v]
        except Exception:
            return []

    def foreground_exe():
        names = foreground_names()
        return names[0] if names else ""

    def modifiers_down():
        return False  # macOS reads the modifiers from the event itself

    def mac_permissions(prompt=False):
        """True when macOS lets this program watch and send keys (Accessibility + Input Monitoring)."""
        ok = True
        try:
            from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
            ok = bool(AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: bool(prompt)}))
        except Exception:
            pass
        try:
            import Quartz
            if not Quartz.CGPreflightListenEventAccess():
                if prompt:
                    Quartz.CGRequestListenEventAccess()
                ok = False
        except Exception:
            pass
        return ok
else:
    def foreground_names():
        return []

    def foreground_exe():
        return ""

    def modifiers_down():
        return False

VK_RETURN = 0x0D
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
LLKHF_INJECTED = 0x10
MAC_KEY_RETURN, MAC_KEY_ENTER = 36, 76
MAC_MOD_MASK = 0x20000 | 0x40000 | 0x80000 | 0x100000  # shift, control, option, command


class Engine:
    def __init__(self, cfg):
        self.cfg = cfg
        self.events = queue.Queue()
        self.busy = threading.Lock()
        self.swallow_up = False
        self.listener = None
        self.kb = None
        self.pk = None
        self.error = ""
        self.sending = False  # True while we press Enter ourselves (macOS tells our own keys apart with this)

    def roblox_active(self):
        procs = self.processes()
        return any(n in procs for n in foreground_names())

    def processes(self):
        return {p.strip().lower() for p in self.cfg["roblox_processes"].split(",") if p.strip()}

    def start(self):
        if not (IS_WIN or IS_MAC):
            self.error = "This program only works on Windows and macOS."
            return False
        if IS_MAC and not mac_permissions(prompt=True):
            self.error = ("macOS needs your permission. Open System Settings > Privacy & Security and switch on "
                          "Sulphur's Grammar Fixer under Accessibility and under Input Monitoring, then quit and reopen it.")
            return False
        try:
            from pynput import keyboard as pk
            self.pk = pk
            self.kb = pk.Controller()
            if IS_MAC:
                self.listener = pk.Listener(darwin_intercept=self._intercept_mac)
            else:
                self.listener = pk.Listener(win32_event_filter=self._filter)
            self.listener.daemon = True
            self.listener.start()
            return True
        except Exception as e:
            self.error = "Could not start the keyboard hook: %s" % e
            return False

    def stop(self):
        try:
            if self.listener:
                self.listener.stop()
        except Exception:
            pass

    # macOS: runs inside the event tap. Return the event to let it through, None to swallow it.
    def _intercept_mac(self, event_type, event):
        try:
            if self._decide_mac(event_type, event):
                return None
        except Exception:
            pass
        return event

    def _decide_mac(self, event_type, event):
        import Quartz
        if event_type not in (Quartz.kCGEventKeyDown, Quartz.kCGEventKeyUp):
            return False
        code = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
        if code not in (MAC_KEY_RETURN, MAC_KEY_ENTER):
            return False
        mine = self.sending or Quartz.CGEventGetIntegerValueField(event, Quartz.kCGEventSourceUnixProcessID) == os.getpid()
        if mine:
            return False  # the Enter we send ourselves passes straight through
        if event_type == Quartz.kCGEventKeyUp:
            if self.swallow_up:
                self.swallow_up = False
                return True
            return False
        c = self.cfg
        if not c["enabled"] or not (c["grammar"] or c["abbreviations"]):
            return False
        if Quartz.CGEventGetFlags(event) & MAC_MOD_MASK:
            return False
        if not self.roblox_active():
            return False
        self.swallow_up = True
        if self.busy.acquire(blocking=False):
            threading.Thread(target=self._work, daemon=True).start()
        return True

    # runs inside the keyboard hook: must be quick, and suppress_event() must not be caught
    def _filter(self, msg, data):
        swallow = False
        try:
            swallow = self._decide(msg, data)
        except Exception:
            swallow = False
        if swallow:
            self.listener.suppress_event()
        return True

    def _decide(self, msg, data):
        if data.vkCode != VK_RETURN or (data.flags & LLKHF_INJECTED):
            return False  # other keys, and the Enter we send ourselves, pass straight through
        if msg in (WM_KEYUP, WM_SYSKEYUP):
            if self.swallow_up:
                self.swallow_up = False
                return True
            return False
        if msg not in (WM_KEYDOWN, WM_SYSKEYDOWN):
            return False
        c = self.cfg
        if not c["enabled"] or not (c["grammar"] or c["abbreviations"]):
            return False
        if modifiers_down():
            return False
        if not self.roblox_active():
            return False
        self.swallow_up = True
        if self.busy.acquire(blocking=False):
            threading.Thread(target=self._work, daemon=True).start()
        return True

    def _tap(self, key):
        self.sending = True
        try:
            self.kb.press(key)
            self.kb.release(key)
        finally:
            time.sleep(0.03)  # let the event tap see our own key before it is treated as yours again
            self.sending = False

    def _work(self):
        import pyperclip
        kb, pk = self.kb, self.pk
        mod = pk.Key.cmd if IS_MAC else pk.Key.ctrl  # Cmd on a Mac, Ctrl on Windows
        delay = max(0.01, self.cfg["key_delay_ms"] / 1000.0)
        saved = None
        try:
            try:
                saved = pyperclip.paste()
            except Exception:
                saved = None
            sentinel = "\u200b__stlgf_%d__" % time.time_ns()
            pyperclip.copy(sentinel)
            time.sleep(delay)
            with kb.pressed(mod):
                kb.press("a")
                kb.release("a")
                time.sleep(delay)
                kb.press("c")
                kb.release("c")

            copied = sentinel
            deadline = time.time() + 0.5
            while time.time() < deadline:
                time.sleep(0.02)
                try:
                    copied = pyperclip.paste()
                except Exception:
                    continue
                if copied != sentinel:
                    break

            if copied == sentinel or not copied.strip():
                self._tap(pk.Key.enter)  # chat box was empty: this Enter just opens the chat
                return

            result = polish(copied, self.cfg)
            if result != copied:
                pyperclip.copy(result)
                time.sleep(delay)
                with kb.pressed(mod):
                    kb.press("v")
                    kb.release("v")
                time.sleep(delay * 2)
            self._tap(pk.Key.enter)
            self.events.put(("sent", copied, result))
        except Exception as e:
            self.events.put(("error", str(e)))
            try:
                self._tap(pk.Key.enter)
            except Exception:
                pass
        finally:
            if saved is not None:
                time.sleep(0.15)
                try:
                    pyperclip.copy(saved)
                except Exception:
                    pass
            self.busy.release()
