"""Deny Everything: The Cat on the Keyboard (make.fun entry).

Draws one 1024x1024 cartoon frame with a tiny pure-stdlib rasterizer
(no PIL in the grader image) and writes entry.png to the output
directory ($MAKEFUN_OUTPUT_DIR, default /output).
"""

import math
import os
import struct
import zlib

W = H = 1024


class Canvas:
    def __init__(self, bg):
        self.px = bytearray(bytes(bg) * (W * H))

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)

    def save_png(self, path):
        raw = b"".join(
            b"\x00" + bytes(self.px[y * W * 3:(y + 1) * W * 3]) for y in range(H)
        )

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 6))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


# Tiny 5x7 bitmap font (uppercase) for the gibberish glowing on screen.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15), "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14), "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17), "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17), "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13), "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14), "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17), "X": (17, 10, 4, 4, 4, 10, 17),
    "Y": (17, 10, 4, 4, 4, 4, 4), "Z": (31, 1, 2, 4, 8, 16, 31),
    ";": (0, 12, 12, 0, 12, 4, 8), ",": (0, 0, 0, 0, 12, 4, 8),
    ".": (0, 0, 0, 0, 0, 12, 12), "/": (1, 1, 2, 4, 8, 16, 16),
    "[": (14, 8, 8, 8, 8, 8, 14), "]": (14, 2, 2, 2, 2, 2, 14),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


def draw_text(cv, x, y, text, scale, color):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row, bits in enumerate(glyph):
            for col in range(5):
                if bits & (16 >> col):
                    cv.rect(cx + col * scale, y + row * scale,
                            cx + (col + 1) * scale - 1,
                            y + (row + 1) * scale - 1, color)
        cx += 6 * scale


# Palette
NAVY = (24, 22, 52)
PURPLE = (52, 36, 84)
FRAME = (18, 18, 28)
SCREEN = (16, 74, 78)
GLOW = (140, 255, 205)
ORANGE = (244, 150, 52)
ORANGE_D = (204, 104, 28)
CREAM = (255, 226, 178)
PINK = (248, 150, 168)
WHITE = (255, 255, 255)
INK = (30, 24, 24)
KEY = (196, 200, 214)
KEY_D = (52, 54, 72)
BLUE = (120, 200, 255)


def draw_scene(cv):
    # Night room: vertical gradient bands.
    for y in range(H):
        t = y / H
        cv.span(y, 0, W - 1, tuple(int(NAVY[i] + (PURPLE[i] - NAVY[i]) * t)
                                   for i in range(3)))
    # Monitor with glowing gibberish the cat "definitely" did not type.
    cv.rect(110, 60, 914, 478, FRAME)
    cv.rect(142, 92, 882, 446, SCREEN)
    lines = ["ASDFJKL; ASDFJKL;", "QWERTYUIOP[] QWER",
             "ZXCVBNM,./ ZXCVBN", ";;;; AAAA SSSS DD",
             "LKJHGFDSA POIUYTRE", "ASDF ASDF ASDFJKL;"]
    for i, text in enumerate(lines):
        draw_text(cv, 172, 122 + i * 54, text, 5, GLOW)
    cv.rect(472, 478, 552, 520, FRAME)          # monitor neck
    # Tail curling out on the right, stripes and all.
    cv.line(770, 880, 905, 800, 62, ORANGE)
    cv.line(905, 800, 920, 660, 58, ORANGE)
    cv.line(892, 742, 928, 716, 20, ORANGE_D)
    cv.line(902, 686, 934, 664, 20, ORANGE_D)
    # Body and belly.
    cv.ellipse(512, 800, 305, 225, ORANGE)
    cv.ellipse(512, 850, 185, 150, CREAM)
    for sx in (300, 360, 664, 724):            # body stripes
        cv.line(sx, 680, sx - 14, 760, 22, ORANGE_D)
    # Ears, then head.
    cv.poly([(356, 430), (330, 252), (486, 356)], ORANGE)
    cv.poly([(668, 430), (694, 252), (538, 356)], ORANGE)
    cv.poly([(372, 402), (358, 300), (452, 362)], PINK)
    cv.poly([(652, 402), (666, 300), (572, 362)], PINK)
    cv.circle(512, 528, 198, ORANGE)
    for sx in (452, 512, 572):                 # forehead stripes
        cv.line(sx, 348, sx, 404, 20, ORANGE_D)
    # Muzzle, blush, nose, tiny innocent mouth.
    cv.ellipse(512, 616, 118, 76, CREAM)
    cv.ellipse(372, 596, 44, 26, PINK)
    cv.ellipse(652, 596, 44, 26, PINK)
    cv.poly([(488, 584), (536, 584), (512, 610)], (232, 92, 120))
    cv.line(512, 610, 512, 628, 7, INK)
    cv.line(512, 628, 486, 640, 7, INK)
    cv.line(512, 628, 538, 640, 7, INK)
    # Huge innocent eyes, pupils slid sideways: "who, me?"
    for ex in (436, 588):
        cv.ellipse(ex, 508, 52, 62, WHITE)
        cv.circle(ex - 26, 488, 20, INK)
        cv.circle(ex - 32, 480, 7, WHITE)
    cv.line(392, 420, 478, 404, 13, ORANGE_D)  # raised brows
    cv.line(546, 404, 632, 420, 13, ORANGE_D)
    # Whiskers.
    for wy, tilt in ((590, -16), (618, 0), (646, 16)):
        cv.line(392, wy, 252, wy + tilt, 6, WHITE)
        cv.line(632, wy, 772, wy + tilt, 6, WHITE)
    # Sweat drops of pure innocence.
    for dx, dy in ((268, 420), (756, 420)):
        cv.poly([(dx, dy - 44), (dx - 22, dy + 16), (dx + 22, dy + 16)], BLUE)
        cv.circle(dx, dy + 16, 22, BLUE)
    # Keyboard in the foreground.
    cv.poly([(70, 1024), (954, 1024), (872, 848), (152, 848)], KEY_D)
    for row, (ky, kh, inset) in enumerate(
            ((866, 34, 196), (912, 38, 172), (962, 42, 146))):
        for col in range(11):
            kx = inset + col * 62
            cv.rect(kx, ky, kx + 50, ky + kh, KEY)
    cv.rect(362, 962, 662, 1004, (160, 166, 186))   # space bar
    # Paws planted squarely on the keys. Caught.
    for px in (356, 668):
        cv.ellipse(px, 912, 98, 56, ORANGE)
        for toe in (-44, 0, 44):
            cv.line(px + toe, 884, px + toe, 922, 8, ORANGE_D)


def main() -> None:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(NAVY)
    draw_scene(cv)
    cv.save_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
