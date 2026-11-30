#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry generator.

Draws a cute kitten peeking out of a cardboard box, entirely in code
with Pillow: warm gradient background, soft bokeh, a cardboard box,
and a big-eyed orange tabby kitten with blush cheeks and whiskers.
Writes exactly one image to the resolved output path.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

W = H = 1024

# --- palette -------------------------------------------------------------
CREAM_TOP = (255, 236, 205)
PEACH_MID = (255, 214, 176)
WARM_LOW = (255, 190, 150)
FUR = (245, 176, 105)
FUR_DARK = (228, 148, 74)
FUR_LIGHT = (255, 214, 160)
PINK_INNER = (255, 170, 178)
PINK_NOSE = (240, 120, 130)
BLUSH = (255, 150, 150)
BOX = (198, 142, 84)
BOX_DARK = (172, 118, 64)
BOX_LIGHT = (219, 168, 108)
TAPE = (232, 196, 138)
EYE_BROWN = (110, 72, 32)
EYE_GOLD = (214, 138, 44)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def resolve_output():
    """ENTRY_OUT (file or dir) -> MAKEFUN_OUTPUT_DIR -> /output/entry.png
    -> cwd/entry.png (last resort)."""
    entry_out = os.environ.get("ENTRY_OUT")
    if entry_out:
        if os.path.isdir(entry_out) or entry_out.endswith(("/", os.sep)):
            return os.path.join(entry_out, "entry.png")
        return entry_out
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        return os.path.join(out_dir, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join(os.getcwd(), "entry.png")


def vertical_gradient(size, top, mid, bottom):
    img = Image.new("RGB", size)
    px = img.load()
    h = size[1]
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.55:
            c = lerp(top, mid, t / 0.55)
        else:
            c = lerp(mid, bottom, (t - 0.55) / 0.45)
        for x in range(size[0]):
            px[x, y] = c
    return img


def soft_circle(layer, cx, cy, r, color, alpha=70):
    """Draw a soft glowing circle on an RGBA layer."""
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    return layer


def draw_background(img):
    """Warm gradient + sun glow + soft bokeh dots + gentle floor shadow."""
    base = vertical_gradient(img.size, CREAM_TOP, PEACH_MID, WARM_LOW)
    img.paste(base, (0, 0))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    soft_circle(glow, 512, 300, 420, (255, 244, 214), 90)
    soft_circle(glow, 512, 300, 260, (255, 250, 230), 110)
    rng = random.Random(7)
    for _ in range(26):
        x = rng.randint(40, 984)
        y = rng.randint(40, 700)
        r = rng.randint(8, 42)
        soft_circle(glow, x, y, r, (255, 240, 210), rng.randint(18, 55))
    # a few tiny sparkles
    for _ in range(18):
        x = rng.randint(60, 964)
        y = rng.randint(60, 640)
        r = rng.randint(2, 5)
        soft_circle(glow, x, y, r, (255, 255, 255), 150)
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"),
              (0, 0))
    d = ImageDraw.Draw(img)
    # floor shadow under the box
    d.ellipse([212, 880, 812, 960], fill=(214, 140, 96))
    d.ellipse([252, 892, 772, 948], fill=(226, 158, 112))
    return img


def draw_box(d):
    """Cardboard box, slightly open flaps, tape strip, tiny heart stamp."""
    # back inner wall (darker, behind kitten)
    d.polygon([(250, 560), (774, 560), (774, 700), (250, 700)],
              fill=(150, 100, 54))
    # front face
    d.rounded_rectangle([230, 640, 794, 930], radius=18, fill=BOX,
                        outline=BOX_DARK, width=4)
    # front shading: vertical soft stripes
    for x0 in range(250, 790, 46):
        d.rectangle([x0, 648, x0 + 10, 922], fill=(206, 152, 94))
    # tape strip down the middle
    d.rectangle([492, 640, 532, 930], fill=TAPE)
    d.rectangle([492, 640, 500, 930], fill=(214, 172, 112))
    # top rim highlight
    d.rounded_rectangle([230, 640, 794, 668], radius=14, fill=BOX_LIGHT)
    d.rectangle([492, 640, 532, 668], fill=(240, 208, 156))
    # open flaps sticking out left and right
    d.polygon([(230, 650), (150, 590), (170, 690), (232, 700)], fill=BOX_LIGHT,
              outline=BOX_DARK)
    d.polygon([(794, 650), (874, 590), (854, 690), (792, 700)], fill=BOX_LIGHT,
              outline=BOX_DARK)
    # little heart stamp on the front
    hx, hy, s = 380, 800, 26
    d.ellipse([hx - s, hy - s, hx, hy + s // 2], fill=(226, 110, 120))
    d.ellipse([hx, hy - s, hx + s, hy + s // 2], fill=(226, 110, 120))
    d.polygon([(hx - s, hy), (hx + s, hy), (hx, hy + s + 8)],
              fill=(226, 110, 120))
    # "fragile" paw-print stamp
    d.ellipse([640, 770, 672, 796], fill=(120, 80, 44))
    for dx, dy in [(-26, -16), (-8, -26), (12, -26), (30, -16)]:
        d.ellipse([648 + dx, 758 + dy, 664 + dx, 772 + dy],
                  fill=(120, 80, 44))


def ear(d, tip, base_left, base_right, inner_scale=0.62):
    """One triangular ear with a pink inner ear."""
    d.polygon([tip, base_left, base_right], fill=FUR, outline=FUR_DARK)
    ix = (tip[0] + base_left[0] + base_right[0]) / 3
    iy = (tip[1] + base_left[1] + base_right[1]) / 3
    pts = []
    for (px, py) in (tip, base_left, base_right):
        pts.append((ix + (px - ix) * inner_scale,
                    iy + (py - iy) * inner_scale))
    d.polygon(pts, fill=PINK_INNER)


def draw_kitten_head(d):
    """Big round head, ears, tabby stripes on forehead."""
    # ears
    ear(d, (330, 210), (300, 330), (420, 320))
    ear(d, (694, 210), (604, 320), (724, 330))
    # head
    d.ellipse([288, 280, 736, 660], fill=FUR, outline=FUR_DARK, width=4)
    # cheek fluff tufts
    for cx, cy in [(300, 560), (724, 560), (312, 600), (712, 600)]:
        d.ellipse([cx - 26, cy - 18, cx + 26, cy + 18], fill=FUR_LIGHT)
    # forehead tabby stripes
    for i, x0 in enumerate(range(430, 610, 36)):
        d.arc([x0, 300, x0 + 26, 380], start=200, end=340, fill=FUR_DARK,
              width=7)
    # chin patch
    d.ellipse([452, 560, 572, 640], fill=(255, 232, 200))


def draw_eye(d, cx, cy, rx=52, ry=62):
    """One huge glossy eye: golden iris, big pupil, sparkle highlights."""
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(255, 255, 255))
    d.ellipse([cx - rx + 6, cy - ry + 6, cx + rx - 6, cy + ry - 6],
              fill=EYE_GOLD)
    # radial shading on the iris
    d.ellipse([cx - rx + 16, cy - ry + 16, cx + rx - 16, cy + ry - 16],
              fill=(232, 164, 62))
    d.ellipse([cx - 26, cy - 34, cx + 26, cy + 34], fill=(40, 24, 12))
    d.ellipse([cx - 12, cy - 16, cx + 12, cy + 16], fill=(12, 8, 4))
    # sparkles: big top-left dot + small bottom-right dot
    d.ellipse([cx - 34, cy - 46, cx - 8, cy - 20], fill=(255, 255, 255))
    d.ellipse([cx + 12, cy + 22, cx + 26, cy + 36], fill=(255, 255, 255))
    # upper lash line
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], start=180, end=360,
          fill=EYE_BROWN, width=6)


def draw_face(d):
    """Eyes, nose, mouth, blush, whiskers — the cute part."""
    # eyes
    draw_eye(d, 420, 452)
    draw_eye(d, 604, 452)
    # blush cheeks
    for cx in (350, 674):
        d.ellipse([cx - 42, 520, cx + 42, 560], fill=BLUSH)
    # nose: tiny pink triangle-heart
    d.polygon([(496, 540), (528, 540), (512, 560)], fill=PINK_NOSE)
    d.ellipse([496, 534, 528, 552], fill=PINK_NOSE)
    # mouth: little "w" cat mouth
    d.arc([482, 556, 512, 590], start=0, end=180, fill=(150, 90, 70),
          width=5)
    d.arc([512, 556, 542, 590], start=0, end=180, fill=(150, 90, 70),
          width=5)
    # whiskers
    for (x0, y0, x1, y1) in [
            (330, 540, 200, 512), (332, 566, 206, 566), (334, 590, 214, 618),
            (694, 540, 824, 512), (692, 566, 818, 566), (690, 590, 810, 618)]:
        d.line([(x0, y0), (x1, y1)], fill=(255, 250, 240), width=4)
    # tiny tongue peeking out
    d.rounded_rectangle([500, 586, 524, 614], radius=10,
                        fill=(255, 150, 160))


def draw_paws(d):
    """Two little paws gripping the box rim, toes included."""
    for cx in (392, 632):
        d.ellipse([cx - 62, 618, cx + 62, 700], fill=FUR, outline=FUR_DARK,
                  width=3)
        for i, tx in enumerate((-30, 0, 30)):
            d.arc([cx + tx - 14, 640, cx + tx + 14, 678], start=270,
                  end=90, fill=FUR_DARK, width=3)
        # toe beans
        d.ellipse([cx - 18, 668, cx + 18, 688], fill=PINK_INNER)


def draw_tail(d):
    """Curly tail sneaking out of the box on the right side."""
    pts = []
    for t in range(0, 101):
        ang = math.radians(200 + t * 1.9)
        r = 60 + t * 0.55
        pts.append((838 + r * math.cos(ang), 760 + r * math.sin(ang) * 0.55))
    d.line(pts, fill=FUR, width=34, joint="curve")
    d.line(pts, fill=FUR_DARK, width=34, joint="curve")
    # re-draw inner line thinner so the outline reads as fur edge
    inner = [(x, y) for (x, y) in pts]
    d.line(inner, fill=FUR, width=26, joint="curve")
    tip = pts[-1]
    d.ellipse([tip[0] - 18, tip[1] - 18, tip[0] + 18, tip[1] + 18],
              fill=FUR_LIGHT)


def main():
    img = Image.new("RGB", (W, H), CREAM_TOP)
    draw_background(img)
    d = ImageDraw.Draw(img)
    draw_box(d)
    draw_kitten_head(d)
    draw_face(d)
    draw_paws(d)
    draw_tail(d)
    out = resolve_output()
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out, format="PNG", optimize=True)
    size = os.path.getsize(out)
    print(f"saved {out} {W}x{H} {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
