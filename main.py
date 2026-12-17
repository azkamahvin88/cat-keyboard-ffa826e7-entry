#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One picture-book frame, drawn from scratch with the Python standard library
only. Writes a single 1024x1024 PNG to $OUTPUT_PATH (default
/output/entry.png).

The joke, readable at thumbnail size: an orange tabby sits ON a huge
keyboard, one paw still pressing a giant red ENTER key, the screen behind it
full of keyboard-mash gibberish stamped SENT -- while the other paw is raised
palm-out in denial, halo tilted, one sweat drop flying.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor for smooth edges
W = SIZE * SS

# --- palette ---------------------------------------------------------------
INK = (38, 34, 48)          # outlines
WALL_TOP = (23, 74, 92)
WALL_BOT = (13, 44, 58)
DESK = (122, 74, 45)
DESK_TOP = (150, 95, 58)
FRAME = (30, 32, 46)        # monitor frame / keyboard body
SCREEN = (219, 243, 252)
SCREEN_BAR = (168, 216, 236)
NAVY = (30, 48, 92)         # gibberish
RED = (219, 48, 54)
RED_DARK = (160, 28, 36)
KEY = (250, 240, 214)
KEY_ALT = (178, 222, 226)
KEY_YEL = (250, 205, 92)
CAT = (244, 141, 52)
CAT_DARK = (196, 96, 30)
CREAM = (255, 238, 205)
PINK = (244, 130, 148)
GOLD = (252, 196, 52)
GOLD_DARK = (176, 118, 20)
BLUE_DROP = (96, 196, 240)
GREEN = (64, 184, 110)
WHITE = (255, 255, 255)


class Canvas:
    """Tiny RGB raster canvas. All coordinates are in final-image pixels;
    primitives scale them by SS internally."""

    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def rrect(self, x, y, w, h, r, color):
        x0, y0 = x * SS, y * SS
        x1, y1 = (x + w) * SS, (y + h) * SS
        r *= SS
        for yy in range(int(y0), int(y1)):
            inset = 0.0
            if yy < y0 + r:
                dy = (y0 + r) - yy
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            elif yy > y1 - r:
                dy = yy - (y1 - r)
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self._span(yy, int(x0 + inset), int(x1 - inset), color)

    def line(self, p1, p2, width, color):
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def polyline(self, points, width, color, closed=False):
        pts = list(points) + ([points[0]] if closed else [])
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, color)

    def ellipse_ring(self, cx, cy, rx, ry, width, color, rot_deg=0.0,
                     a0=0.0, a1=360.0):
        rot = math.radians(rot_deg)
        pts = []
        steps = max(24, int(abs(a1 - a0) / 4))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        self.polyline(pts, width, color)

    # outlined variants: draw a fat ink shape first, colour on top
    def ellipse_o(self, cx, cy, rx, ry, color, outline=INK, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        self.ellipse(cx, cy, rx, ry, color)

    def rrect_o(self, x, y, w, h, r, color, outline=INK, ow=7):
        self.rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, outline)
        self.rrect(x, y, w, h, r, color)

    def polygon_o(self, points, color, outline=INK, ow=12):
        self.polygon(points, color)
        self.polyline(points, ow, outline, closed=True)

    def text(self, x, y, s, scale, color, spacing=None):
        if spacing is None:
            spacing = 6 * scale
        for ch in s:
            glyph = FONT.get(ch)
            if glyph:
                for row_i, row in enumerate(glyph):
                    for col_i, bit in enumerate(row):
                        if bit == "1":
                            self.rect(x + col_i * scale, y + row_i * scale,
                                      scale, scale, color)
            x += spacing
        return x


# 5x7 bitmap glyphs, written for this picture (letters + mash punctuation).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    ";": ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "00100"),
}


def star(c, cx, cy, r, color):
    pts = []
    for i in range(8):
        ang = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.36
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    c.polygon(pts, color)


def draw():
    c = Canvas()

    # wall: soft vertical gradient
    for y in range(SIZE):
        t = y / SIZE
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, SIZE, 1, col)
    # desk
    c.rect(0, 782, SIZE, SIZE - 782, DESK)
    c.rect(0, 782, SIZE, 14, DESK_TOP)

    # ---- monitor -----------------------------------------------------------
    c.rrect(452, 540, 120, 190, 16, FRAME)            # stand (mostly hidden)
    c.rrect_o(84, 52, 856, 500, 34, FRAME, ow=6)
    c.rrect(118, 86, 788, 432, 22, SCREEN)
    c.rrect(118, 86, 788, 46, 22, SCREEN_BAR)          # title bar
    c.rect(118, 112, 788, 20, SCREEN_BAR)
    for i, col in enumerate((RED, KEY_YEL, GREEN)):
        c.circle(152 + i * 40, 109, 12, col)

    # gibberish: big keyboard-mash, readable even where the head covers it
    c.text(302, 150, "QWERTY", 8, NAVY, spacing=56)
    c.text(146, 232, "ASDFGHJKL;", 8, NAVY, spacing=56)
    c.text(792, 232, "!!", 8, RED, spacing=40)
    c.text(146, 318, "ZXCVBNM", 8, NAVY, spacing=56)
    c.text(792, 318, "???", 8, RED, spacing=40)
    c.text(146, 404, "ASDF", 8, NAVY, spacing=56)
    c.text(146, 462, "QWE", 7, NAVY, spacing=50)

    # flying envelope, top-left of the screen
    for i in range(3):
        c.line((130, 168 + i * 26), (166, 168 + i * 26), 8, NAVY)
    c.rrect_o(178, 146, 118, 78, 10, WHITE, ow=6)
    c.polyline([(182, 152), (237, 196), (292, 152)], 7, NAVY)

    # SENT stamp, top-right
    c.rrect(676, 142, 206, 76, 12, RED)
    c.rrect(686, 152, 186, 56, 8, SCREEN)
    c.text(712, 162, "SENT", 6, RED, spacing=40)

    # ---- halo (behind the head, tilted -- innocence, slightly crooked) -----
    c.ellipse_ring(512, 208, 158, 40, 30, GOLD_DARK, rot_deg=-13)
    c.ellipse_ring(512, 208, 158, 40, 18, GOLD, rot_deg=-13)

    # ---- keyboard ----------------------------------------------------------
    kb = [(150, 700), (874, 700), (984, 992), (40, 992)]
    c.polygon_o(kb, FRAME, ow=10)

    def kb_x(y, frac):
        t = (y - 700) / 292
        left = 150 + (40 - 150) * t
        right = 874 + (984 - 874) * t
        return left + (right - left) * frac

    rows = [(722, 58), (796, 64), (876, 78)]
    for ri, (ry, rh) in enumerate(rows):
        n = 7
        for ki in range(n):
            x0 = kb_x(ry + rh / 2, ki / n) + 9
            x1 = kb_x(ry + rh / 2, (ki + 1) / n) - 9
            col = KEY
            if (ri, ki) in ((0, 0), (0, 6), (1, 6)):
                col = KEY_ALT
            if (ri, ki) == (0, 3):
                col = KEY_YEL
            c.rrect_o(x0, ry, x1 - x0, rh, 14, col, ow=5)

    # the giant red ENTER key, bottom-left, being pressed; label kept clear
    # of the paw so it reads at thumbnail size
    c.rrect_o(62, 838, 348, 112, 20, RED, outline=RED_DARK, ow=8)
    c.text(86, 876, "ENTER", 5, WHITE, spacing=38)

    # ---- tail curling along the desk on the right --------------------------
    tail = [(692, 902), (806, 940), (892, 928), (924, 868)]
    c.polyline(tail, 66, INK)
    c.polyline(tail, 50, CAT)
    c.line((852, 916), (866, 956), 15, CAT_DARK)
    c.circle(924, 868, 26, CREAM)                     # cream tail tip

    # ---- body --------------------------------------------------------------
    c.ellipse_o(512, 752, 238, 208, CAT, ow=8)
    c.ellipse(512, 792, 142, 148, CREAM)              # belly
    for sx, sy in ((322, 700), (318, 772), (702, 700), (706, 772)):
        c.line((sx - 26, sy), (sx + 26, sy + 10), 17, CAT_DARK)

    # feet planted on the keys
    for fx in (368, 664):
        c.ellipse_o(fx, 946, 92, 46, CAT, ow=7)
        for tx in (-38, 0, 38):
            c.line((fx + tx, 920), (fx + tx, 946), 8, INK)

    # ---- raised paw: "wasn't me" -------------------------------------------
    c.line((656, 668), (788, 562), 96, INK)
    c.line((656, 668), (788, 562), 80, CAT)
    for bx, by in ((768, 452), (822, 436), (872, 458)):
        c.circle(bx, by, 34, INK)
        c.circle(bx, by, 27, CAT)
    c.ellipse_o(820, 522, 76, 84, CAT, ow=8)
    c.ellipse(820, 540, 40, 46, PINK)                 # main pad
    for bx, by in ((776, 472), (820, 458), (864, 472)):
        c.ellipse(bx, by, 15, 19, PINK)               # toe beans

    # ---- pressing paw on ENTER ---------------------------------------------
    c.line((400, 688), (348, 826), 96, INK)
    c.line((400, 688), (348, 826), 80, CAT)
    c.ellipse_o(340, 880, 82, 58, CAT, ow=8)
    for tx in (-42, 0, 42):
        c.line((340 + tx, 848), (340 + tx, 874), 8, INK)
    # impact sparks radiating from the pressed key
    star(c, 140, 796, 30, KEY_YEL)
    c.line((96, 812), (70, 782), 9, GOLD)

    # ---- head --------------------------------------------------------------
    c.polygon_o([(348, 392), (376, 238), (492, 326)], CAT, ow=12)   # ears
    c.polygon_o([(676, 392), (648, 238), (532, 326)], CAT, ow=12)
    c.polygon([(382, 356), (396, 282), (452, 330)], PINK)
    c.polygon([(642, 356), (628, 282), (572, 330)], PINK)
    c.ellipse_o(512, 462, 204, 180, CAT, ow=8)

    # forehead stripes
    for sx in (452, 512, 572):
        c.line((sx, 300), (sx, 348), 18, CAT_DARK)

    # muzzle
    c.ellipse(512, 556, 122, 78, CREAM)

    # huge innocent eyes, pupils glancing up at the viewer
    for ex in (428, 596):
        c.ellipse_o(ex, 452, 56, 70, WHITE, ow=6)
        c.ellipse(ex + 10, 436, 27, 36, INK)
        c.circle(ex + 20, 420, 10, WHITE)
        c.circle(ex - 2, 452, 5, WHITE)
    # raised worried brows
    c.ellipse_ring(428, 372, 52, 30, 11, INK, a0=200, a1=340)
    c.ellipse_ring(596, 372, 52, 30, 11, INK, a0=200, a1=340)

    # blush, nose, tiny denying "o" mouth
    c.ellipse(366, 532, 34, 20, PINK)
    c.ellipse(658, 532, 34, 20, PINK)
    c.polygon_o([(488, 528), (536, 528), (512, 556)], PINK, ow=7)
    c.ellipse_o(512, 592, 17, 22, RED_DARK, ow=6)

    # whiskers
    for sgn in (-1, 1):
        for wy, tilt in ((528, -26), (556, 0), (584, 26)):
            c.line((512 + sgn * 108, wy), (512 + sgn * 238, wy + tilt),
                   8, INK)

    # sweat drop flying off -- caught!
    c.polygon_o([(748, 300), (716, 368), (780, 368)], BLUE_DROP, ow=8)
    c.circle(748, 368, 34, BLUE_DROP)
    c.polyline([(716, 368), (748, 300), (780, 368)], 8, INK)
    c.circle(734, 360, 9, WHITE)

    star(c, 300, 120, 20, KEY_YEL)
    star(c, 940, 640, 24, KEY_YEL)
    star(c, 84, 640, 20, KEY_YEL)

    # picture-book plate border
    c.polyline([(14, 14), (1010, 14), (1010, 1010), (14, 1010)],
               10, INK, closed=True)
    return c


def to_png_bytes(canvas):
    """Downsample the supersampled canvas and encode a PNG (zlib+struct)."""
    src = canvas.px
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)  # filter: none
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        for x in range(SIZE):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for ch in range(3):
                total = (src[i0 + ch] + src[i0 + 3 + ch] +
                         src[i1 + ch] + src[i1 + 3 + ch])
                raw.append(total // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    data = to_png_bytes(draw())
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out}: {len(data)} bytes, {SIZE}x{SIZE}")


if __name__ == "__main__":
    main()
