#!/usr/bin/env python3
"""Pre-render photos for the round Home Pod screen.

Reads <data_dir>/photos, writes 800x800 JPEGs to <data_dir>/photos-cache:
each photo fitted inside the circle (corners inside radius ~372) over a blurred,
darkened, cover-cropped copy of itself (or, with "photo_fill": true in config.json, cover-cropped to fill the
whole circle). Incremental: skips up-to-date files,
deletes cache entries whose source is gone. Runs with low priority."""
import os, sys, hashlib
try:
    os.nice(10)
except Exception:
    pass
from PIL import Image, ImageOps, ImageFilter, ImageEnhance

BASE = os.environ.get("HOMEPOD_DATA") or os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "photos")
DST = os.path.join(BASE, "photos-cache")
S = 800
FIT_R = 372          # photo corners must stay within this radius of the centre
EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif")
FILL = os.environ.get("HOMEPOD_PHOTO_FILL") == "1"
VERSION = "v1-fill" if FILL else "v1"


def fit_size(w, h):
    # scale so the photo's diagonal fits in the circle
    k = (2 * FIT_R) / ((w * w + h * h) ** 0.5)
    k = min(k, 760.0 / w, 760.0 / h)
    return max(1, int(round(w * k))), max(1, int(round(h * k)))


def render(src, dst):
    im = Image.open(src)
    im = ImageOps.exif_transpose(im)
    if getattr(im, "is_animated", False):
        im.seek(0)
    im = im.convert("RGB")
    if FILL:
        out = ImageOps.fit(im, (S, S), Image.LANCZOS, centering=(0.5, 0.35))
        tmp = dst + ".tmp"
        out.save(tmp, "JPEG", quality=90, optimize=True)
        os.replace(tmp, dst)
        return
    # background: cover crop, blur, darken
    bg = ImageOps.fit(im, (S, S), Image.LANCZOS)
    bg = bg.resize((S // 4, S // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((S, S), Image.BICUBIC)
    bg = ImageEnhance.Brightness(bg).enhance(0.45)
    bg = ImageEnhance.Color(bg).enhance(0.8)
    fw, fh = fit_size(*im.size)
    fg = im.resize((fw, fh), Image.LANCZOS)
    x, y = (S - fw) // 2, (S - fh) // 2
    # soft shadow behind the photo
    sh = Image.new("L", (S, S), 0)
    sh.paste(110, (x - 4, y + 2, x + fw + 4, y + fh + 10))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    bg = Image.composite(Image.new("RGB", (S, S), (0, 0, 0)), bg, sh)
    bg.paste(fg, (x, y))
    tmp = dst + ".tmp"
    bg.save(tmp, "JPEG", quality=88, optimize=True)
    os.replace(tmp, dst)


def main():
    os.makedirs(SRC, exist_ok=True)
    os.makedirs(DST, exist_ok=True)
    want = {}
    for name in sorted(os.listdir(SRC)):
        p = os.path.join(SRC, name)
        if name.startswith(".") or not name.lower().endswith(EXTS) or not os.path.isfile(p):
            continue
        st = os.stat(p)
        key = hashlib.sha1(("%s|%d|%d|%s" % (name, st.st_size, int(st.st_mtime), VERSION)).encode()).hexdigest()[:12]
        stem = os.path.splitext(name)[0][:60].replace("/", "_")
        want["%s-%s.jpg" % (stem, key)] = p
    have = set(f for f in os.listdir(DST) if f.endswith(".jpg"))
    changed = False
    for out, p in want.items():
        if out in have:
            continue
        try:
            render(p, os.path.join(DST, out))
            changed = True
            print("rendered", os.path.basename(p), "->", out)
        except Exception as e:
            print("skip", p, e, file=sys.stderr)
    for f in have - set(want):
        try:
            os.remove(os.path.join(DST, f))
            changed = True
            print("removed", f)
        except OSError:
            pass
    for f in os.listdir(DST):
        if f.endswith(".tmp"):
            os.remove(os.path.join(DST, f))


if __name__ == "__main__":
    main()

