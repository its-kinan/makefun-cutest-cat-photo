#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry — a code-drawn kitten peeking over a blanket.

Pure stdlib. Deterministic: no randomness, no time, no network, no absolute
paths. Renders 1024x1024 PNG to /output/entry.png with 2x supersampling and
a hand-rolled PNG encoder (zlib + struct).
"""

import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
SW = W * SS
SH = H * SS

buf = bytearray(SW * SH * 3)


def _set(px, py, r, g, b):
    i = (py * SW + px) * 3
    buf[i] = r
    buf[i + 1] = g
    buf[i + 2] = b


def _blend(px, py, r, g, b, a):
    """Alpha-blend one supersampled pixel (a in 0..255)."""
    i = (py * SW + px) * 3
    ia = 255 - a
    buf[i] = (r * a + buf[i] * ia) // 255
    buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
    buf[i + 2] = (b * a + buf[i + 2] * ia) // 255


def fill_rect(x0, y0, x1, y1, col):
    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(SW, x1)
    y1 = min(SH, y1)
    r, g, b = col
    row = bytes((r, g, b)) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * SW + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, col, alpha=None):
    """Filled ellipse, centre/radii in supersampled pixels."""
    r, g, b = col
    y0 = max(0, cy - ry)
    y1 = min(SH, cy + ry + 1)
    for y in range(y0, y1):
        dy = (y - cy) / ry
        t = 1.0 - dy * dy
        if t <= 0:
            continue
        dx = int(rx * (t ** 0.5))
        x0 = max(0, cx - dx)
        x1 = min(SW, cx + dx + 1)
        if alpha is None:
            row = bytes((r, g, b)) * (x1 - x0)
            i = (y * SW + x0) * 3
            buf[i:i + len(row)] = row
        else:
            for x in range(x0, x1):
                _blend(x, y, r, g, b, alpha)


def circle(cx, cy, rad, col, alpha=None):
    ellipse(cx, cy, rad, rad, col, alpha)


def polygon(points, col):
    """Filled polygon (points in supersampled coords), scanline fill."""
    r, g, b = col
    ys = [p[1] for p in points]
    y0 = max(0, min(ys))
    y1 = min(SH, max(ys) + 1)
    n = len(points)
    for y in range(y0, y1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[k]))
            xb = min(SW, int(xs[k + 1]) + 1)
            if xb > xa:
                row = bytes((r, g, b)) * (xb - xa)
                j = (y * SW + xa) * 3
                buf[j:j + len(row)] = row


def disc_line(x0, y0, x1, y1, rad, col):
    """Thick line drawn as a chain of small discs (supersampled coords)."""
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy)) / max(1, rad)) + 1
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + dx * t), int(y0 + dy * t), rad, col)


def arc_points(cx, cy, rad, a0, a1, col, thick):
    """Draw an arc (angles in radians) as a chain of discs."""
    import math
    n = max(4, int(abs(a1 - a0) * rad / max(1, thick)) + 1)
    for s in range(n + 1):
        a = a0 + (a1 - a0) * s / n
        circle(int(cx + rad * math.cos(a)), int(cy + rad * math.sin(a)),
               thick, col)


# ---------------------------------------------------------------- palette
CREAM_TOP = (253, 240, 219)
CREAM_BOT = (247, 214, 168)
GLOW = (255, 248, 232)
BLANKET = (216, 106, 74)
BLANKET_DARK = (198, 88, 58)
BLANKET_LIGHT = (233, 141, 106)
STRIPE = (250, 235, 205)
FUR = (242, 166, 90)
FUR_DARK = (217, 123, 46)
FUR_LIGHT = (255, 227, 192)
MUZZLE = (255, 243, 224)
PINK = (242, 160, 160)
PINK_DARK = (232, 122, 122)
EYE = (74, 50, 38)
EYE_HI = (255, 255, 255)
NOSE = (232, 122, 122)
LINE = (138, 90, 59)
BLUSH = (244, 150, 130)
YARN = (201, 106, 138)
YARN_DARK = (172, 82, 112)

S = SS  # shorthand: coords below are in 1024-space, multiplied by S


def draw():
    # ---- background: warm vertical gradient --------------------------
    for y in range(SH):
        t = y / (SH - 1)
        r = int(CREAM_TOP[0] + (CREAM_BOT[0] - CREAM_TOP[0]) * t)
        g = int(CREAM_TOP[1] + (CREAM_BOT[1] - CREAM_TOP[1]) * t)
        b = int(CREAM_TOP[2] + (CREAM_BOT[2] - CREAM_TOP[2]) * t)
        row = bytes((r, g, b)) * SW
        i = y * SW * 3
        buf[i:i + len(row)] = row

    # ---- soft sun glow, upper left (wide + faint so no disc edge shows)
    ellipse(300 * S, 210 * S, 560 * S, 560 * S, GLOW, alpha=45)

    # ---- blanket: bottom third, gently curved top edge ---------------
    # lighter fold: a slightly higher, smaller ellipse leaves a thin
    # crescent of light visible along the blanket's top edge.
    ellipse(512 * S, 1530 * S, 960 * S, 880 * S, BLANKET_LIGHT)
    ellipse(512 * S, 1560 * S, 980 * S, 900 * S, BLANKET)
    # stripes
    fill_rect(0, 800 * S, SW, 836 * S, STRIPE)
    fill_rect(0, 920 * S, SW, 948 * S, STRIPE)

    # ---- yarn ball, lower right --------------------------------------
    circle(852 * S, 872 * S, 58 * S, YARN)
    arc_points(852 * S, 872 * S, 40 * S, 0.3, 2.4, YARN_DARK, 5 * S)
    arc_points(852 * S, 872 * S, 24 * S, 2.6, 5.2, YARN_DARK, 5 * S)
    arc_points(852 * S, 872 * S, 52 * S, 3.6, 5.6, YARN_DARK, 5 * S)
    # loose strand curling from the ball toward the kitten
    strand = [(800, 872), (762, 878), (726, 890), (696, 906), (676, 924)]
    for (x0, y0), (x1, y1) in zip(strand, strand[1:]):
        disc_line(x0 * S, y0 * S, x1 * S, y1 * S, 4 * S, YARN_DARK)

    # ---- ears --------------------------------------------------------
    polygon([(288 * S, 330 * S), (352 * S, 150 * S), (440 * S, 300 * S)], FUR)
    polygon([(736 * S, 330 * S), (672 * S, 150 * S), (584 * S, 300 * S)], FUR)
    polygon([(318 * S, 300 * S), (356 * S, 196 * S), (408 * S, 282 * S)], PINK)
    polygon([(706 * S, 300 * S), (668 * S, 196 * S), (616 * S, 282 * S)], PINK)

    # ---- head --------------------------------------------------------
    ellipse(512 * S, 470 * S, 262 * S, 232 * S, FUR)
    # forehead stripes
    ellipse(452 * S, 268 * S, 14 * S, 42 * S, FUR_DARK)
    ellipse(512 * S, 252 * S, 14 * S, 48 * S, FUR_DARK)
    ellipse(572 * S, 268 * S, 14 * S, 42 * S, FUR_DARK)
    # cheek stripes
    ellipse(292 * S, 470 * S, 34 * S, 10 * S, FUR_DARK)
    ellipse(732 * S, 470 * S, 34 * S, 10 * S, FUR_DARK)

    # ---- muzzle ------------------------------------------------------
    ellipse(512 * S, 566 * S, 152 * S, 98 * S, MUZZLE)
    # blush
    ellipse(392 * S, 540 * S, 34 * S, 20 * S, BLUSH, alpha=110)
    ellipse(632 * S, 540 * S, 34 * S, 20 * S, BLUSH, alpha=110)

    # ---- eyes: big, bright, sweet ------------------------------------
    for cx in (402, 622):
        circle(cx * S, 438 * S, 44 * S, EYE)
        circle((cx - 13) * S, (438 - 15) * S, 15 * S, EYE_HI)
        circle((cx + 12) * S, (438 + 14) * S, 6 * S, EYE_HI)

    # ---- nose + smile -------------------------------------------------
    polygon([(492 * S, 528 * S), (532 * S, 528 * S), (512 * S, 552 * S)], NOSE)
    circle(512 * S, 534 * S, 8 * S, NOSE)
    # gentle smile: two small upward arcs under the nose
    arc_points(492 * S, 556 * S, 20 * S, 0.15, 2.9, LINE, 4 * S)
    arc_points(532 * S, 556 * S, 20 * S, 0.25, 3.0, LINE, 4 * S)

    # ---- whiskers -----------------------------------------------------
    for (x0, y0, x1, y1) in (
        (392, 540, 268, 512), (392, 556, 272, 556), (392, 572, 280, 600),
        (632, 540, 756, 512), (632, 556, 752, 556), (632, 572, 744, 600),
    ):
        disc_line(x0 * S, y0 * S, x1 * S, y1 * S, 3 * S, LINE)

    # ---- tiny paws draped over the blanket edge -----------------------
    ellipse(382 * S, 668 * S, 72 * S, 46 * S, FUR_LIGHT)
    ellipse(642 * S, 668 * S, 72 * S, 46 * S, FUR_LIGHT)
    for cx in (382, 642):
        for dx in (-24, 0, 24):
            disc_line((cx + dx) * S, 668 * S, (cx + dx) * S, 700 * S,
                      3 * S, LINE)


def downsample():
    """Average 2x2 supersampled blocks into the final 1024x1024 RGB rows."""
    rows = []
    for y in range(H):
        src0 = (2 * y) * SW * 3
        src1 = (2 * y + 1) * SW * 3
        out = bytearray(W * 3)
        for x in range(W):
            i0 = src0 + x * 6
            i1 = src1 + x * 6
            o = x * 3
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) // 4
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] +
                          buf[i1 + 4] + 2) // 4
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] +
                          buf[i1 + 5] + 2) // 4
        rows.append(bytes(out))
    return rows


def write_png(rows, path):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
           chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    rows = downsample()
    os.makedirs("/output", exist_ok=True)
    n = write_png(rows, "/output/entry.png")
    print("wrote /output/entry.png", n, "bytes", W, "x", H)


if __name__ == "__main__":
    main()
