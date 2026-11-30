#!/usr/bin/env python3
"""Cutest Cat Picture Showdown — entry generator (stdlib only).

Draws a cute orange tabby kitten peeking out of a cardboard box, 100%
with the Python standard library: a tiny software rasterizer (pixel
buffer, rect / ellipse / polygon / thick-line / soft-glow primitives)
plus a hand-rolled PNG encoder (zlib + struct + CRC32). No Pillow, no
external images, no network. Writes exactly one PNG to the resolved
output path.
"""

import math
import os
import random
import struct
import sys
import zlib

W = H = 1024

# --- palette -------------------------------------------------------------
TOP = (255, 236, 205)        # warm cream, top of the sky
MID = (255, 214, 176)        # peach middle
LOW = (255, 190, 150)        # warm rose, bottom
FUR = (245, 176, 105)        # orange tabby fur
FUR_DARK = (228, 148, 74)    # tabby stripes / outlines
FUR_PALE = (255, 214, 160)   # cheek fluff, light fur
EAR_PINK = (255, 170, 178)   # inner ear / toe beans
NOSE = (240, 120, 130)       # nose pink
BLUSH = (255, 150, 150)      # blush cheeks
BOX = (198, 142, 84)         # cardboard
BOX_DARK = (172, 118, 64)    # cardboard shade / outline
BOX_PALE = (219, 168, 108)   # cardboard light / flaps
TAPE = (232, 196, 138)       # packing tape
GOLD = (214, 138, 44)        # golden iris
GOLD_LITE = (232, 164, 62)   # iris inner glow
PUPIL = (40, 24, 12)         # pupil
PUPIL_CORE = (12, 8, 4)      # pupil core
BROWN = (110, 72, 32)        # lash line
MOUTH = (150, 90, 70)        # mouth line
WHISKER = (255, 250, 240)    # whiskers
TONGUE = (255, 150, 160)     # tongue
CHIN = (255, 232, 200)       # chin patch
STAMP_RED = (226, 110, 120)  # heart stamp
STAMP_BROWN = (120, 80, 44)  # paw-print stamp
WALL = (150, 100, 54)        # dark inner box wall


def mix(a, b, t):
    """Linear blend of two RGB triples."""
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


class Canvas:
    """An RGB pixel buffer with small drawing primitives."""

    def __init__(self, w, h, base=TOP):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(base) * (w * h))

    # -- raw pixel ops ---------------------------------------------------
    def put(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def blend(self, x, y, rgb, a):
        """Alpha-blend one pixel; a in 0..255."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            inv = 255 - a
            self.px[i] = (rgb[0] * a + self.px[i] * inv) // 255
            self.px[i + 1] = (rgb[1] * a + self.px[i + 1] * inv) // 255
            self.px[i + 2] = (rgb[2] * a + self.px[i + 2] * inv) // 255

    def _span(self, y, x0, x1, rgb):
        """Fill one horizontal run, clipped to the canvas."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i0 = (y * self.w + x0) * 3
        self.px[i0:(y * self.w + x1 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)

    # -- filled shapes ----------------------------------------------------
    def rect(self, x0, y0, x1, y1, rgb):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self._span(y, x0, x1, rgb)

    def disc(self, cx, cy, rx, ry, rgb):
        """Filled ellipse centred at (cx, cy)."""
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self._span(y, int(cx - dx), int(cx + dx), rgb)

    def disc_edge(self, cx, cy, rx, ry, rgb, edge, ow):
        """Filled ellipse with a uniform outline of width ow."""
        self.disc(cx, cy, rx + ow, ry + ow, edge)
        self.disc(cx, cy, rx, ry, rgb)

    def poly(self, pts, rgb):
        """Scanline polygon fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = max(0, int(min(ys))), min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if yy0 == yy1:
                    continue
                lo, hi = (yy0, yy1) if yy0 < yy1 else (yy1, yy0)
                if lo <= y < hi:
                    xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self._span(y, int(math.ceil(xs[k])), int(xs[k + 1]), rgb)

    def rrect(self, x0, y0, x1, y1, r, rgb, edge=None, ow=3):
        """Rounded rectangle; optional uniform outline via a larger copy."""
        if edge is not None:
            self.rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, edge)
        self.rect(x0 + r, y0, x1 - r, y1, rgb)
        self.rect(x0, y0 + r, x1, y1 - r, rgb)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, r, rgb)

    # -- soft glow ---------------------------------------------------------
    def glow(self, cx, cy, rx, ry, rgb, peak):
        """Soft radial falloff ellipse; peak alpha at the centre."""
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            for x in range(max(0, cx - rx), min(self.w, cx + rx + 1)):
                dx = (x - cx) / rx
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    a = int(peak * (1.0 - d2) * (1.0 - d2))
                    if a > 0:
                        self.blend(x, y, rgb, a)

    # -- lines and arcs ------------------------------------------------------
    def thick_line(self, x0, y0, x1, y1, width, rgb):
        """Line drawn by stamping discs along its length."""
        length = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(length / max(1, width // 2)))
        rad = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            self.disc(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
                      rad, rad, rgb)

    def polyline(self, pts, width, rgb):
        for i in range(len(pts) - 1):
            self.thick_line(pts[i][0], pts[i][1], pts[i + 1][0],
                            pts[i + 1][1], width, rgb)

    def arc(self, cx, cy, rx, ry, a0, a1, rgb, width):
        """Elliptical arc; angles in degrees, y axis points down."""
        span = a1 - a0
        steps = max(4, int(abs(span) / 3))
        rad = max(1, width // 2)
        for s in range(steps + 1):
            ang = math.radians(a0 + span * s / steps)
            self.disc(int(cx + rx * math.cos(ang)),
                      int(cy + ry * math.sin(ang)), rad, rad, rgb)


# --- PNG encoder -----------------------------------------------------------
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def encode_png(cv, path):
    """Write the canvas as a 24-bit PNG (Sub filter, zlib level 9)."""
    w, h = cv.w, cv.h
    body = bytearray()
    for y in range(h):
        row = bytes(cv.px[y * w * 3:(y + 1) * w * 3])
        sub = bytearray(w * 3)
        sub[0:3] = row[0:3]
        for i in range(3, w * 3):
            sub[i] = (row[i] - row[i - 3]) & 0xFF
        body.append(1)
        body += sub
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(body), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --- scene: background -------------------------------------------------------
def paint_backdrop(cv):
    """Warm vertical gradient, sun glow, soft bokeh, sparkles, floor shadow."""
    for y in range(H):
        t = y / (H - 1)
        if t < 0.55:
            c = mix(TOP, MID, t / 0.55)
        else:
            c = mix(MID, LOW, (t - 0.55) / 0.45)
        cv._span(y, 0, W - 1, c)
    cv.glow(512, 300, 420, 420, (255, 244, 214), 90)
    cv.glow(512, 300, 260, 260, (255, 250, 230), 110)
    rng = random.Random(7)
    for _ in range(26):
        x = rng.randint(40, 984)
        y = rng.randint(40, 700)
        r = rng.randint(8, 42)
        cv.glow(x, y, r, r, (255, 240, 210), rng.randint(18, 55))
    for _ in range(18):
        x = rng.randint(60, 964)
        y = rng.randint(60, 640)
        r = rng.randint(2, 5)
        cv.glow(x, y, r, r, (255, 255, 255), 150)
    cv.glow(512, 920, 300, 40, (214, 140, 96), 120)
    cv.glow(512, 920, 260, 28, (226, 158, 112), 120)


# --- scene: cardboard box ----------------------------------------------------
def paint_box(cv):
    """Cardboard box: dark inner wall, front face, tape, flaps, stamps."""
    # back inner wall, darker, sits behind the kitten
    cv.poly([(250, 560), (774, 560), (774, 700), (250, 700)], WALL)
    # front face with outline
    cv.rrect(230, 640, 794, 930, 18, BOX, edge=BOX_DARK, ow=4)
    # front shading: soft vertical stripes
    for x0 in range(250, 790, 46):
        cv.rect(x0, 648, x0 + 10, 922, (206, 152, 94))
    # packing-tape strip down the middle
    cv.rect(492, 640, 532, 930, TAPE)
    cv.rect(492, 640, 500, 930, (214, 172, 112))
    # top rim highlight
    cv.rrect(230, 640, 794, 668, 14, BOX_PALE)
    cv.rect(492, 640, 532, 668, (240, 208, 156))
    # open flaps sticking out left and right
    cv.poly([(230, 650), (150, 590), (170, 690), (232, 700)], BOX_PALE)
    cv.polyline([(230, 650), (150, 590), (170, 690), (232, 700), (230, 650)],
                3, BOX_DARK)
    cv.poly([(794, 650), (874, 590), (854, 690), (792, 700)], BOX_PALE)
    cv.polyline([(794, 650), (874, 590), (854, 690), (792, 700), (794, 650)],
                3, BOX_DARK)
    # little heart stamp on the front
    hx, hy, s = 380, 800, 26
    cv.disc(hx - s // 2, hy - s // 2, s // 2, s // 2, STAMP_RED)
    cv.disc(hx + s // 2, hy - s // 2, s // 2, s // 2, STAMP_RED)
    cv.poly([(hx - s, hy), (hx + s, hy), (hx, hy + s + 8)], STAMP_RED)
    # "fragile" paw-print stamp
    cv.disc(656, 783, 16, 13, STAMP_BROWN)
    for dx, dy in ((-26, -16), (-8, -26), (12, -26), (30, -16)):
        cv.disc(648 + dx + 8, 758 + dy + 7, 8, 7, STAMP_BROWN)


# --- scene: kitten -----------------------------------------------------------
def paint_ear(cv, tip, base_left, base_right):
    """One pointed ear with a pink inner ear."""
    cv.poly([tip, base_left, base_right], FUR)
    cv.polyline([tip, base_left, base_right, tip], 4, FUR_DARK)
    cx = (tip[0] + base_left[0] + base_right[0]) / 3
    cy = (tip[1] + base_left[1] + base_right[1]) / 3
    inner = []
    for px, py in (tip, base_left, base_right):
        inner.append((int(cx + (px - cx) * 0.62), int(cy + (py - cy) * 0.62)))
    cv.poly(inner, EAR_PINK)


def paint_head(cv):
    """Big round head, ears, cheek fluff, forehead tabby stripes."""
    paint_ear(cv, (330, 210), (300, 330), (420, 320))
    paint_ear(cv, (694, 210), (604, 320), (724, 330))
    cv.disc_edge(512, 470, 224, 190, FUR, FUR_DARK, 4)
    for cx, cy in ((300, 560), (724, 560), (312, 600), (712, 600)):
        cv.disc(cx, cy, 26, 18, FUR_PALE)
    # forehead tabby stripes: small downward curves
    for x0 in range(430, 610, 36):
        cv.arc(x0 + 13, 340, 13, 40, 200, 340, FUR_DARK, 7)
    # chin patch
    cv.disc(512, 600, 60, 40, CHIN)


def paint_eye(cv, cx, cy):
    """One huge glossy eye: golden iris, big pupil, sparkle highlights."""
    cv.disc(cx, cy, 52, 62, (255, 255, 255))
    cv.disc(cx, cy, 46, 56, GOLD)
    cv.disc(cx, cy, 36, 46, GOLD_LITE)
    cv.disc(cx, cy, 26, 34, PUPIL)
    cv.disc(cx, cy, 12, 16, PUPIL_CORE)
    # sparkles: big top-left dot + small bottom-right dot
    cv.disc(cx - 21, cy - 33, 13, 13, (255, 255, 255))
    cv.disc(cx + 19, cy + 29, 7, 7, (255, 255, 255))
    # upper lash line
    cv.arc(cx, cy, 52, 62, 180, 360, BROWN, 6)


def paint_face(cv):
    """Eyes, blush, nose, 'w' mouth, tongue, whiskers."""
    paint_eye(cv, 420, 452)
    paint_eye(cv, 604, 452)
    # blush cheeks
    for cx in (350, 674):
        cv.glow(cx, 540, 42, 20, BLUSH, 150)
    # nose: tiny pink triangle-heart
    cv.poly([(496, 540), (528, 540), (512, 560)], NOSE)
    cv.disc(512, 543, 16, 9, NOSE)
    # mouth: little "w" cat mouth
    cv.arc(497, 573, 15, 17, 0, 180, MOUTH, 5)
    cv.arc(527, 573, 15, 17, 0, 180, MOUTH, 5)
    # whiskers
    for x0, y0, x1, y1 in (
            (330, 540, 200, 512), (332, 566, 206, 566), (334, 590, 214, 618),
            (694, 540, 824, 512), (692, 566, 818, 566), (690, 590, 810, 618)):
        cv.thick_line(x0, y0, x1, y1, 4, WHISKER)
    # tiny tongue peeking out
    cv.rrect(500, 586, 524, 614, 10, TONGUE)


def paint_paws(cv):
    """Two little paws gripping the box rim, toes and beans included."""
    for cx in (392, 632):
        cv.disc_edge(cx, 659, 62, 41, FUR, FUR_DARK, 3)
        for tx in (-30, 0, 30):
            cv.arc(cx + tx, 659, 14, 19, 270, 450, FUR_DARK, 3)
        cv.disc(cx, 678, 18, 10, EAR_PINK)


def paint_tail(cv):
    """Curly tabby tail sneaking out of the box on the right side.

    Spiral of tapering discs: a dark outline pass first, then the fur
    body with alternating dark tabby bands, and a pale tip.
    """
    pts = []
    for t in range(0, 101):
        ang = math.radians(200 + t * 1.9)
        r = 60 + t * 0.55
        pts.append((838 + r * math.cos(ang), 760 + r * math.sin(ang) * 0.55))
    # outline pass
    for i, (x, y) in enumerate(pts):
        rad = 22 - i * 0.07
        cv.disc(int(x), int(y), int(rad) + 3, int(rad) + 3, FUR_DARK)
    # fur body with tabby bands
    for i, (x, y) in enumerate(pts):
        rad = max(9, int(19 - i * 0.07))
        if i >= len(pts) - 6:
            tone = FUR_PALE
        elif (i // 9) % 2 == 0:
            tone = FUR_DARK
        else:
            tone = FUR
        cv.disc(int(x), int(y), rad, rad, tone)
    tip = pts[-1]
    cv.disc(int(tip[0]), int(tip[1]), 12, 12, FUR_PALE)


# --- output ------------------------------------------------------------------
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


def main():
    cv = Canvas(W, H)
    paint_backdrop(cv)
    paint_box(cv)
    paint_head(cv)
    paint_face(cv)
    paint_paws(cv)
    paint_tail(cv)
    out = resolve_output()
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    size = encode_png(cv, out)
    print(f"saved {out} {W}x{H} {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
