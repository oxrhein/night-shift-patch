#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch.

One bold sleeve-patch emblem, painted with flat shapes only:
a cream-and-burnt-orange roundel on deep midnight navy, a gold
crescent moon and four-point stars, a tilted orbit ring, and a
small helmeted robot operator at a glowing console -- headset on,
visor eyes lit, one hand on the controls. A ribbon banner across
the foot of the patch reads NIGHT SHIFT in block letters, with
OPERATOR lettered above the moon. High contrast, chunky
silhouettes, nothing that needs zooming to read.

Stdlib only (zlib + struct PNG encoder, no PIL: the grader may
not have it). The scene is drawn at twice size into an RGB buffer
and box-downsampled to 1024x1024, which softens the shape edges
the way stitched patch artwork softens. Output goes to
$MAKEFUN_OUTPUT_DIR/entry.png, falling back to /output; that
folder is created if missing and never deleted.
"""

import os
import struct
import zlib
from math import cos, pi, sin, sqrt

SS = 2                      # supersample factor
W = H = 1024 * SS           # internal buffer; design space is 1024
buf = bytearray(W * H * 3)

# Deliberate retro palette: midnight, cream, burnt orange, gold, teal.
NAVY = (10, 16, 38)
NAVY2 = (16, 26, 58)
CREAM = (245, 233, 200)
ORANGE = (224, 102, 38)
ORANGE_D = (172, 66, 26)
GOLD = (242, 183, 64)
TEAL = (46, 196, 182)
TEAL_D = (18, 96, 104)
SLATE = (52, 66, 96)
INK = (8, 12, 28)


def px(x, y, color):
    x, y = int(x * SS), int(y * SS)
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(color)


def span(y, x0, x1, color):
    y = int(y * SS)
    x0, x1 = int(x0 * SS), int(x1 * SS)
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y / SS, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        y = yy / SS
        t = (y - cy) / ry
        if -1 <= t <= 1:
            dx = rx * sqrt(1 - t * t)
            span(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, r, width, color):
    for yy in range(int((cy - r) * SS), int((cy + r) * SS) + 1):
        y = yy / SS
        dy = y - cy
        if abs(dy) > r:
            continue
        outer = sqrt(r * r - dy * dy)
        inner_r = r - width
        if abs(dy) < inner_r:
            inner = sqrt(inner_r * inner_r - dy * dy)
            span(y, cx - outer, cx - inner, color)
            span(y, cx + inner, cx + outer, color)
        else:
            span(y, cx - outer, cx + outer, color)


def line(x0, y0, x1, y1, width, color):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)


def tri(x0, y0, x1, y1, x2, y2, color):
    for yy in range(int(min(y0, y1, y2) * SS),
                    int(max(y0, y1, y2) * SS) + 1):
        y = yy / SS
        xs = []
        for ax, ay, bx, by in ((x0, y0, x1, y1), (x1, y1, x2, y2),
                               (x2, y2, x0, y0)):
            if ay != by and min(ay, by) <= y <= max(ay, by):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        if len(xs) >= 2:
            span(y, min(xs), max(xs), color)


def poly(points, color):
    for i in range(1, len(points) - 1):
        tri(points[0][0], points[0][1], points[i][0], points[i][1],
            points[i + 1][0], points[i + 1][1], color)


def sparkle(cx, cy, r, color):
    """Four-point star: two slim diamonds crossed."""
    poly([(cx, cy - r), (cx + r * 0.22, cy), (cx, cy + r),
          (cx - r * 0.22, cy)], color)
    poly([(cx - r, cy), (cx, cy - r * 0.22), (cx + r, cy),
          (cx, cy + r * 0.22)], color)


# 5x7 block font, only the glyphs this patch letters.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    " ": ["....."] * 7,
}


def text_width(word, cell, tracking):
    return len(word) * (5 * cell + tracking) - tracking


def draw_text(word, cx, top, cell, tracking, color):
    x = cx - text_width(word, cell, tracking) / 2
    for ch in word:
        glyph = FONT[ch]
        for row, line_bits in enumerate(glyph):
            for col, bit in enumerate(line_bits):
                if bit == "#":
                    rect(x + col * cell, top + row * cell,
                         x + (col + 1) * cell,
                         top + (row + 1) * cell, color)
        x += 5 * cell + tracking


def paint():
    # Midnight field with a scatter of pin stars outside the patch.
    rect(0, 0, 1024, 1024, NAVY)
    seeds = [(70, 90), (150, 40), (900, 70), (960, 180), (60, 300),
             (970, 420), (90, 760), (940, 800), (180, 960), (850, 955),
             (40, 540), (985, 620), (300, 35), (720, 30)]
    for x, y in seeds:
        sparkle(x, y, 9, (120, 140, 190))

    cx, cy = 512, 500
    # Patch roundel: cream edge, orange band, stitched inner field.
    circle(cx, cy, 468, CREAM)
    circle(cx, cy, 440, ORANGE)
    circle(cx, cy, 408, NAVY2)
    ring(cx, cy, 392, 5, (90, 110, 165))          # stitching circle
    for i in range(72):                            # stitch dashes
        a = i * 2 * pi / 72
        if i % 2 == 0:
            circle(cx + 424 * cos(a), cy + 424 * sin(a), 5, CREAM)

    # Gold crescent moon, upper left, cut by the field colour.
    circle(296, 372, 106, GOLD)
    circle(344, 342, 94, NAVY2)
    sparkle(700, 340, 22, CREAM)
    sparkle(268, 478, 20, GOLD)
    sparkle(742, 300, 24, CREAM)
    sparkle(788, 430, 15, GOLD)
    sparkle(238, 352, 14, CREAM)

    # Tilted orbit ring sweeping behind the operator, with a planet.
    for i in range(720):
        a = i * 2 * pi / 720
        ex, ey = 348 * cos(a), 128 * sin(a)
        tilt = -0.32
        x = cx + ex * cos(tilt) - ey * sin(tilt)
        y = 520 + ex * sin(tilt) + ey * cos(tilt)
        if 120 < x < 904 and 110 < y < 890:
            circle(x, y, 7, TEAL)
    circle(806, 386, 30, ORANGE)                   # ringed planet bead
    ring(806, 386, 30, 6, CREAM)
    line(762, 404, 850, 368, 9, GOLD)

    # OPERATOR lettering across the top of the field.
    draw_text("OPERATOR", cx, 162, 8, 12, CREAM)
    line(330, 246, 694, 246, 5, ORANGE)
    circle(312, 246, 9, GOLD)
    circle(712, 246, 9, GOLD)

    # --- The operator: helmeted robot at its console. ---
    # Torso / flight suit with cream chest panel and mission stripe.
    poly([(392, 800), (424, 612), (600, 612), (632, 800)], SLATE)
    poly([(452, 800), (470, 640), (554, 640), (572, 800)], CREAM)
    rect(452, 706, 572, 730, ORANGE)
    circle(512, 672, 17, TEAL)
    ring(512, 672, 17, 5, ORANGE)
    # Arms reaching to the console.
    line(428, 648, 330, 772, 54, SLATE)
    line(596, 648, 694, 772, 54, SLATE)
    circle(326, 780, 30, CREAM)                    # gloves
    circle(698, 780, 30, CREAM)
    # Helmet shell, then the dark visor with two lit eyes.
    circle(512, 470, 138, CREAM)
    circle(512, 470, 138, CREAM)
    ring(512, 470, 138, 10, ORANGE)
    ellipse(512, 486, 104, 88, INK)
    ellipse(474, 478, 17, 26, TEAL)                # eyes, awake
    ellipse(550, 478, 17, 26, TEAL)
    circle(474, 468, 6, CREAM)
    circle(550, 468, 6, CREAM)
    line(484, 540, 540, 540, 10, TEAL)             # calm mouth line
    # Headset: ear cups and a boom microphone to the visor edge.
    rect(360, 438, 402, 522, ORANGE)
    rect(622, 438, 664, 522, ORANGE)
    circle(381, 480, 13, GOLD)
    circle(643, 480, 13, GOLD)
    line(648, 516, 580, 562, 11, GOLD)
    circle(574, 564, 13, ORANGE)
    # Antenna with its signal bead.
    line(512, 338, 512, 282, 10, CREAM)
    circle(512, 268, 17, ORANGE)
    ring(512, 268, 30, 6, TEAL)

    # Console desk across the foot of the emblem.
    poly([(268, 812), (756, 812), (806, 902), (218, 902)], TEAL_D)
    poly([(268, 812), (756, 812), (772, 842), (252, 842)], TEAL)
    rect(408, 756, 616, 828, INK)                  # monitor
    rect(408, 756, 616, 828, INK)
    ring(512, 792, 2, 2, INK)
    for x0, x1, y0, y1 in [(408, 616, 756, 764), (408, 616, 820, 828),
                           (408, 416, 756, 828), (608, 616, 756, 828)]:
        rect(x0, y0, x1, y1, CREAM)
    # Waveform on the monitor: the night's traffic, all nominal.
    pts = [(432, 800), (462, 800), (478, 776), (494, 812),
           (510, 792), (536, 792), (550, 780), (564, 800), (592, 800)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        line(x0, y0, x1, y1, 7, GOLD)
    for i, col in enumerate([ORANGE, GOLD, CREAM]):
        circle(306 + i * 42, 828, 12, col)         # console buttons
    for i, col in enumerate([CREAM, GOLD, ORANGE]):
        circle(634 + i * 42, 828, 12, col)

    # Ribbon banner overlapping the patch foot: NIGHT SHIFT.
    poly([(158, 856), (232, 856), (208, 902), (232, 948), (158, 948),
          (184, 902)], ORANGE_D)                   # left fold
    poly([(866, 856), (792, 856), (816, 902), (792, 948), (866, 948),
          (840, 902)], ORANGE_D)                   # right fold
    rect(206, 842, 818, 962, ORANGE)
    rect(206, 842, 818, 856, GOLD)
    rect(206, 948, 818, 962, ORANGE_D)
    draw_text("NIGHT SHIFT", 512, 868, 9, 8, CREAM)


def downsample():
    """Box-average the 2x buffer down to 1024x1024 RGB rows."""
    rows = []
    for y in range(1024):
        row = bytearray(1024 * 3)
        base0 = (2 * y) * W * 3
        base1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            j = 3 * x
            row[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) // 4
            row[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) // 4
            row[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) // 4
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    paint()
    data = png_bytes(downsample())
    if len(data) > 1_048_576:
        raise SystemExit("patch PNG is %d bytes, over the 1 MiB cap"
                         % len(data))
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(folder, exist_ok=True)   # create, never delete
    destination = os.path.join(folder, "entry.png")
    with open(destination, "wb") as handle:
        handle.write(data)
    print("wrote %s (1024x1024 PNG, %d bytes)" % (destination, len(data)))
    return 0


if __name__ == "__main__":
    main()
