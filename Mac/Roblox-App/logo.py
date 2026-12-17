"""
Logo handling. You can pick any picture (png, jpg, gif, bmp, webp, ico) and the app turns it into
a square logo + a Windows icon. Used by the app (Advanced > Logo) and by choose_logo.py (exe build).
"""

import os

from PIL import Image, ImageDraw, ImageFont

BLURPLE = (88, 101, 242, 255)
SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
PICTURE_TYPES = [("Pictures", "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.ico"), ("All files", "*.*")]


def square(img, size=256):
    """Centre-crop to a square (transparent padding kept) and resize."""
    img = img.convert("RGBA")
    w, h = img.size
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    img = img.crop((left, top, left + side, top + side))
    return img.resize((size, size), Image.LANCZOS)


def default_logo(size=256):
    """The built-in badge: a blurple rounded square with 'Aa'."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * 0.3), fill=BLURPLE)
    font = None
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(name, int(size * 0.46))
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    d.text((size / 2, size / 2), "Aa", font=font, fill="white", anchor="mm")
    return img


def open_picture(path):
    img = Image.open(path)
    try:
        img.seek(0)  # first frame of gifs / biggest-first icons
    except Exception:
        pass
    return square(img)


def save_png_and_ico(img, png_path, ico_path):
    folder = os.path.dirname(png_path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    img.save(png_path, "PNG")
    img.save(ico_path, format="ICO", sizes=SIZES)


def rounded(img, px, radius_ratio=0.3, background=None):
    """Logo at px size with rounded corners (like a Discord server icon)."""
    img = img.convert("RGBA").resize((px * 3, px * 3), Image.LANCZOS)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.size[0] - 1, img.size[1] - 1),
                                           radius=int(img.size[0] * radius_ratio), fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    out = out.resize((px, px), Image.LANCZOS)
    if background:
        base = Image.new("RGBA", (px, px), background)
        base.alpha_composite(out)
        return base
    return out


def circle(img, px):
    return rounded(img, px, radius_ratio=0.5)
