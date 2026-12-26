"""Draw a Wisp Open golf card: 1024x1024 PNG, pure standard library."""

import math
import os
import struct
import zlib

W = H = 1024

# 5x7 bitmap glyphs, rows top to bottom, '#' = ink.
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["....."] * 7,
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
}


class Canvas:
    def __init__(self, w, h, colour):
        self.w, self.h = w, h
        self.px = bytearray(bytes(colour) * (w * h))

    def put(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def blend(self, x, y, colour, alpha):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - alpha) + colour[k] * alpha)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(max(0, y0), min(self.h, y1)):
            row = (y * self.w) * 3
            for x in range(max(0, x0), min(self.w, x1)):
                i = row + x * 3
                self.px[i:i + 3] = bytes(colour)

    def rounded(self, x0, y0, x1, y1, r, colour):
        self.rect(x0 + r, y0, x1 - r, y1, colour)
        self.rect(x0, y0 + r, x1, y1 - r, colour)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.ellipse(cx, cy, r, r, colour)

    def ellipse(self, cx, cy, rx, ry, colour, alpha=1.0):
        for y in range(cy - ry, cy + ry + 1):
            t = (y - cy) / ry if ry else 0
            if abs(t) > 1:
                continue
            dx = int(rx * math.sqrt(1 - t * t))
            for x in range(cx - dx, cx + dx + 1):
                if alpha >= 1:
                    self.put(x, y, colour)
                else:
                    self.blend(x, y, colour, alpha)

    def line(self, x0, y0, x1, y1, colour, thick=4):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            x = round(x0 + (x1 - x0) * s / steps)
            y = round(y0 + (y1 - y0) * s / steps)
            self.ellipse(x, y, thick // 2, thick // 2, colour)

    def poly(self, pts, colour):
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    nodes.append(ax + (y - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for a, b in zip(nodes[::2], nodes[1::2]):
                self.rect(int(a), y, int(b) + 1, y + 1, colour)

    def text(self, s, x, y, scale, colour, align="left", spacing=2):
        width = len(s) * (5 + spacing) * scale - spacing * scale
        if align == "center":
            x -= width // 2
        elif align == "right":
            x -= width
        for ch in s.upper():
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for gy, row in enumerate(glyph):
                for gx, cell in enumerate(row):
                    if cell == "#":
                        self.rect(x + gx * scale, y + gy * scale,
                                  x + (gx + 1) * scale, y + (gy + 1) * scale,
                                  colour)
            x += (5 + spacing) * scale
        return width

    def png_bytes(self):
        raw = b"".join(
            b"\x00" + bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
            for y in range(self.h)
        )

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data
                    + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


GREEN = (18, 74, 52)
DEEP = (10, 48, 36)
CREAM = (250, 243, 220)
PAPER = (255, 251, 238)
INK = (28, 52, 44)
GOLD = (232, 176, 62)
RED = (206, 62, 52)
MINT = (150, 226, 190)
PALE = (214, 238, 214)

HOLES = [(1, 42), (2, 37), (3, 51), (4, 29), (5, 44), (6, 33)]


def draw():
    c = Canvas(W, H, DEEP)
    # mowing stripes on the links behind the card
    for i in range(8):
        if i % 2 == 0:
            c.rect(i * 128, 0, (i + 1) * 128, H, GREEN)
    # soft vignette glow top-left
    for r in range(420, 60, -36):
        c.ellipse(150, 90, r, r * 2 // 3, MINT, alpha=0.05)

    # the card itself, with a shadow
    c.rounded(96, 78, 944, 962, 42, (6, 32, 24))
    c.rounded(80, 60, 928, 946, 42, CREAM)
    c.rounded(104, 84, 904, 922, 30, PAPER)

    # header band
    c.rounded(104, 84, 904, 252, 30, GREEN)
    c.rect(104, 220, 904, 252, GREEN)
    c.text("THE WISP OPEN", 504, 116, 7, CREAM, align="center", spacing=1)
    c.text("OFFICIAL GOLF CARD", 504, 188, 3, GOLD, align="center", spacing=3)

    # flagstick + flag, top right of the header
    c.line(852, 104, 852, 228, CREAM, thick=6)
    c.poly([(852, 106), (806, 122), (852, 140)], RED)
    c.ellipse(852, 234, 26, 7, DEEP)

    # the wisp: a glowing ghost with a trailing tail, top left
    for r in range(74, 30, -10):
        c.ellipse(172, 160, r, r, MINT, alpha=0.10)
    c.ellipse(172, 148, 40, 44, (240, 255, 246))
    c.poly([(134, 168), (210, 168), (196, 214), (182, 190),
            (168, 218), (154, 190), (142, 212)], (240, 255, 246))
    c.ellipse(156, 142, 6, 9, INK)
    c.ellipse(188, 142, 6, 9, INK)
    c.ellipse(172, 164, 7, 5, RED)
    c.ellipse(140, 160, 8, 5, (250, 180, 170))
    c.ellipse(204, 160, 8, 5, (250, 180, 170))

    # golfer line
    c.text("GOLFER", 150, 278, 3, (120, 140, 120), spacing=3)
    c.text("MUSE", 150, 308, 8, INK, spacing=1)
    c.text("BYTES ARE STROKES", 858, 278, 3, (120, 140, 120), align="right", spacing=2)
    c.text("6 HOLES SOLVED", 858, 318, 4, GREEN, align="right", spacing=1)
    c.line(150, 388, 858, 388, GOLD, thick=5)

    # score table header
    c.text("HOLE", 170, 406, 4, (120, 140, 120), spacing=2)
    c.text("BYTES", 858, 406, 4, (120, 140, 120), align="right", spacing=2)

    # one row per solved hole, byte counts as strokes
    y = 452
    for idx, (hole, size) in enumerate(HOLES):
        if idx % 2 == 0:
            c.rounded(140, y - 12, 868, y + 52, 14, (238, 246, 226))
        c.ellipse(196, y + 20, 24, 24, GREEN)
        c.text(str(hole), 196, y + 3, 5, CREAM, align="center")
        c.text(f"HOLE {hole}", 258, y + 2, 6, INK)
        # little stroke pips: one dot per ten bytes, remainder as a dash
        for k in range(size // 10):
            c.ellipse(520 + k * 34, y + 20, 9, 9, GOLD)
        c.text(str(size), 858, y - 2, 7, INK, align="right")
        y += 60

    # total badge
    total = sum(size for _, size in HOLES)
    c.rounded(140, y + 2, 868, y + 72, 18, GREEN)
    c.text("TOTAL", 180, y + 22, 5, GOLD, spacing=2)
    c.text(f"{total} BYTES", 828, y + 16, 7, CREAM, align="right", spacing=1)

    # fairway flourish along the foot of the card
    for x in range(140, 880, 8):
        yy = 902 + int(6 * math.sin((x - 140) / 90.0))
        c.ellipse(x, yy, 5, 5, MINT)
    return c


def main():
    data = draw().png_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) <= 1024 * 1024, len(data)
    out_dir = "/output" if os.path.isdir("/output") else os.path.dirname(
        os.path.abspath(__file__)
    )
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"wrote {path}: {W}x{H}, {len(data)} bytes")


if __name__ == "__main__":
    main()
