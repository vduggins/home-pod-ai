#!/usr/bin/env python3
"""Generate a few neutral placeholder "landscape" photos (gradient sky, sun, layered hills).

Used for the README screenshots and handy for trying the photo slideshow without your own pictures.
Usage: python3 make-demo-photos.py OUTPUT_DIR   (needs Pillow)"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter

PALETTES = [
    ((250, 190, 120), (90, 60, 110), [(60, 50, 90), (45, 40, 75), (30, 28, 55)]),
    ((140, 200, 240), (235, 245, 255), [(80, 140, 110), (55, 110, 90), (35, 80, 70)]),
    ((255, 150, 110), (70, 60, 120), [(90, 60, 90), (60, 45, 80), (35, 30, 60)]),
    ((120, 170, 220), (250, 225, 190), [(110, 150, 120), (80, 120, 100), (50, 90, 80)]),
]


def make(i, w=1600, h=1000):
    top, bottom, hills = PALETTES[i % len(PALETTES)]
    rnd = random.Random(i)
    img = Image.new("RGB", (w, h))
    px = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        px.line([(0, y), (w, y)], fill=tuple(int(top[k] * (1 - t) + bottom[k] * t) for k in range(3)))
    sun = Image.new("RGB", (w, h), (0, 0, 0))
    sd = ImageDraw.Draw(sun)
    sx, sy = rnd.randint(w // 4, 3 * w // 4), int(h * 0.52)
    sd.ellipse([sx - 90, sy - 90, sx + 90, sy + 90], fill=(255, 235, 190))
    sun = sun.filter(ImageFilter.GaussianBlur(40))
    img = Image.blend(img, Image.composite(sun, img, sun.convert("L")), 0.7)
    d = ImageDraw.Draw(img)
    for n, col in enumerate(hills):
        base = h * (0.60 + 0.12 * n)
        ph, amp, fr = rnd.uniform(0, 6), rnd.uniform(30, 70), rnd.uniform(0.004, 0.008)
        pts = [(x, base + amp * math.sin(x * fr + ph) + 0.4 * amp * math.sin(x * fr * 2.3 + ph)) for x in range(0, w + 8, 8)]
        d.polygon(pts + [(w, h), (0, h)], fill=col)
    return img


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "demo-photos"
    os.makedirs(out, exist_ok=True)
    for i in range(4):
        make(i).save(os.path.join(out, "demo-%d.jpg" % (i + 1)), quality=90)
    print("wrote 4 placeholder photos to", out)
