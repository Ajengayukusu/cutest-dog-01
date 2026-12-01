#!/usr/bin/env python3
"""Cutest Dog Picture Showdown entry.

Draws a happy golden puppy portrait from scratch with the Python
standard library only and writes it as a PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (768 x 768, well under the 1 MiB gate).

The picture is generated, never copied: every pixel comes from the
shapes drawn below, rendered at 2x supersampling and downsampled for
smooth edges. The output is fully deterministic: the same bytes on
every run.
"""

import math
import os
import shutil
import struct
import zlib

SS = 2                      # supersampling factor (smooth edges)
W, H = 768, 768             # final image size
SW, SH = W * SS, H * SS     # working buffer size

buf = bytearray(SW * SH * 3)

# Palette
GOLD = (240, 172, 78)
GOLD_DARK = (217, 143, 43)
GOLD_LIGHT = (247, 192, 106)
EAR = (168, 100, 31)
EAR_OUTLINE = (196, 124, 32)
EAR_INNER = (217, 154, 69)
CREAM = (255, 241, 220)
CREAM_DARK = (232, 196, 154)
BROW = (251, 224, 176)
EYE = (51, 32, 15)
NOSE = (46, 27, 16)
MOUTH = (107, 66, 38)
TONGUE = (242, 125, 125)
TONGUE_LINE = (217, 95, 95)
BLUSH = (248, 179, 160)
WHITE = (255, 255, 255)
PINK = (247, 168, 184)
FLOWER_PINK = (247, 168, 196)
FLOWER_YELLOW = (255, 211, 77)
PEACH = (249, 198, 168)


def _span(y, x0, x1, color):
    """Fill one horizontal run of the working buffer."""
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(SW - 1, int(math.floor(x1)))
    if x1 < x0 or y < 0 or y >= SH:
        return
    n = x1 - x0 + 1
    i = (y * SW + x0) * 3
    buf[i:i + n * 3] = bytes(color) * n


def _s(v):
    return v * SS


def ellipse(cx, cy, rx, ry, color):
    """Filled ellipse, coordinates in final-image space."""
    cx, cy, rx, ry = _s(cx), _s(cy), _s(rx), _s(ry)
    y0 = max(0, int(math.ceil(cy - ry)))
    y1 = min(SH - 1, int(math.floor(cy + ry)))
    for y in range(y0, y1 + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _span(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    """Filled polygon (even-odd scanline), points in final-image space."""
    pts = [(_s(x), _s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(SH - 1, int(math.floor(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1_ = pts[i]
            x2, y2_ = pts[(i + 1) % n]
            if (y1_ <= yc < y2_) or (y2_ <= yc < y1_):
                xs.append(x1 + (yc - y1_) * (x2 - x1) / (y2_ - y1_))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            _span(y, xs[k], xs[k + 1], color)


def rotated_ellipse(cx, cy, rx, ry, angle_deg, color, steps=64):
    """Filled rotated ellipse, drawn as a polygon."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(steps):
        t = 2.0 * math.pi * i / steps
        x = rx * math.cos(t)
        y = ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    polygon(pts, color)


def bezier(p0, p1, p2, width, color, steps=80):
    """Thick quadratic bezier stroke, drawn as overlapping discs."""
    for i in range(steps + 1):
        t = i / steps
        u = 1.0 - t
        x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
        circle(x, y, width / 2.0, color)


def line(x0, y0, x1, y1, width, color):
    bezier((x0, y0), ((x0 + x1) / 2.0, (y0 + y1) / 2.0), (x1, y1),
           width, color)


def heart(cx, cy, s, color):
    circle(cx - 0.34 * s, cy - 0.12 * s, 0.40 * s, color)
    circle(cx + 0.34 * s, cy - 0.12 * s, 0.40 * s, color)
    polygon([(cx - 0.70 * s, cy + 0.02 * s),
             (cx + 0.70 * s, cy + 0.02 * s),
             (cx, cy + 0.78 * s)], color)


def draw_background():
    top = (255, 239, 217)
    bottom = (255, 211, 174)
    for y in range(SH):
        t = y / (SH - 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * t)
                      for i in range(3))
        _span(y, 0, SW - 1, color)
    # Soft glow behind the dog.
    ellipse(384, 380, 330, 330, (255, 246, 232))
    # Ground shadow.
    ellipse(384, 742, 250, 26, (232, 184, 138))
    # Floating hearts and dots.
    heart(90, 120, 18, PINK)
    heart(688, 140, 14, PINK)
    heart(110, 640, 14, PINK)
    heart(668, 625, 18, PINK)
    circle(150, 200, 7, PEACH)
    circle(620, 90, 6, PEACH)
    circle(700, 300, 7, PEACH)
    circle(60, 420, 6, PEACH)
    circle(705, 470, 6, PEACH)


def draw_ear(side):
    """One floppy ear. side is -1 (left) or +1 (right)."""
    cx = 384 + side * 194
    angle = -20 * side
    rotated_ellipse(cx, 380, 86, 166, angle, EAR_OUTLINE)
    rotated_ellipse(cx, 380, 80, 160, angle, EAR)
    rotated_ellipse(384 + side * 182, 395, 44, 108, angle, EAR_INNER)


def draw_flower(cx, cy):
    for k in range(5):
        a = math.radians(90 + k * 72)
        circle(cx + 19 * math.cos(a), cy + 19 * math.sin(a), 13,
               FLOWER_PINK)
    circle(cx, cy, 10, FLOWER_YELLOW)


def draw_dog():
    # Floppy ears behind the head.
    draw_ear(-1)
    draw_ear(1)
    # Head with a slightly darker rim for definition.
    ellipse(384, 400, 222, 202, GOLD_DARK)
    ellipse(384, 400, 215, 195, GOLD)
    # Lighter forehead.
    ellipse(384, 325, 125, 62, GOLD_LIGHT)
    # Cream muzzle.
    ellipse(384, 500, 130, 95, CREAM)
    # Blush cheeks.
    circle(272, 478, 24, BLUSH)
    circle(496, 478, 24, BLUSH)
    # Big round eyes with highlights.
    circle(305, 375, 30, EYE)
    circle(463, 375, 30, EYE)
    circle(294, 363, 10, WHITE)
    circle(452, 363, 10, WHITE)
    circle(313, 384, 4, WHITE)
    circle(471, 384, 4, WHITE)
    # Raised happy eyebrows.
    ellipse(300, 322, 24, 10, BROW)
    ellipse(468, 322, 24, 10, BROW)
    # Nose with a shine.
    ellipse(384, 472, 46, 32, NOSE)
    ellipse(368, 460, 11, 6, WHITE)
    # Smile: a line down from the nose, then two curves.
    line(384, 500, 384, 530, 5, MOUTH)
    bezier((384, 528), (352, 566), (318, 544), 6, MOUTH)
    bezier((384, 528), (416, 566), (450, 544), 6, MOUTH)
    # Happy pink tongue hanging out.
    ellipse(384, 598, 42, 48, TONGUE)
    line(384, 566, 384, 630, 4, TONGUE_LINE)
    # Paws tucked under the chin.
    ellipse(262, 645, 88, 56, CREAM_DARK)
    ellipse(262, 645, 82, 50, CREAM)
    ellipse(506, 645, 88, 56, CREAM_DARK)
    ellipse(506, 645, 82, 50, CREAM)
    line(240, 612, 240, 645, 4, CREAM_DARK)
    line(268, 610, 268, 645, 4, CREAM_DARK)
    line(484, 612, 484, 645, 4, CREAM_DARK)
    line(512, 610, 512, 645, 4, CREAM_DARK)
    # A little flower on the ear.
    draw_flower(520, 250)


def draw():
    draw_background()
    draw_dog()


def downsample():
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return out


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode_png(pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            _chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    # Clean only the contents of the output directory, never the
    # directory itself.
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.unlink(path)
    draw()
    png = encode_png(downsample())
    entry_path = os.path.join(out_dir, "entry.png")
    with open(entry_path, "wb") as f:
        f.write(png)
    # The grader reads outputs as a different user, so the file must
    # be world-readable regardless of the process umask.
    os.chmod(entry_path, 0o644)


if __name__ == "__main__":
    main()
