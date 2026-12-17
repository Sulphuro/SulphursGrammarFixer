"""
Run by Build-Exe.bat. Lets you pick a picture for the exe's icon and the in-app logo.
  python choose_logo.py            opens a file picker
  python choose_logo.py picture.png    uses that picture without asking
Cancel the picker and the previous choice is kept (or the built-in "Aa" badge on the first build).
"""

import os
import sys

import logo as logolib

HERE = os.path.dirname(os.path.abspath(__file__))
PNG = os.path.join(HERE, "assets", "logo.png")
ICO = os.path.join(HERE, "assets", "icon.ico")


def pick():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    messagebox.showinfo(
        "Sulphur's Grammar Fixer",
        "Pick the picture to use as the logo and as the icon of the exe.\n\n"
        "Press Cancel in the next window to keep the current logo.\n"
        "(You can also change the logo later inside the app: Advanced > Logo.)")
    path = filedialog.askopenfilename(title="Choose a logo", filetypes=logolib.PICTURE_TYPES)
    root.destroy()
    return path


def main():
    path = sys.argv[1].strip('"') if len(sys.argv) > 1 else pick()
    if path:
        try:
            logolib.save_png_and_ico(logolib.open_picture(path), PNG, ICO)
            print("Logo set from: " + path)
            return 0
        except Exception as e:
            print("Could not use that picture (%s)." % e)
    if os.path.exists(PNG) and os.path.exists(ICO):
        print("Keeping the current logo.")
        return 0
    logolib.save_png_and_ico(logolib.default_logo(), PNG, ICO)
    print("Using the built-in badge.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
