"""Cutest Dog Picture Showdown entry.

Draws one endearing picture of a golden puppy sitting in the grass with
its tongue out and a tennis ball by its paw, using only the Python
standard library, and writes it to /output/entry.png (1024x1024, under
the 1 MiB gate).
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for anti-aliasing
W = H = 1024
RW, RH = W * SS, H * SS
PX = bytearray(RW * RH * 3)


def _blend(x, y, c, a):
    if 0 <= x < RW and 0 <= y < RH:
        i = (y * RW + x) * 3
        if a >= 1.0:
            PX[i] = c[0]
            PX[i + 1] = c[1]
            PX[i + 2] = c[2]
        else:
            ia = 1.0 - a
            PX[i] = int(PX[i] * ia + c[0] * a)
            PX[i + 1] = int(PX[i + 1] * ia + c[1] * a)
            PX[i + 2] = int(PX[i + 2] * ia + c[2] * a)


def _span(y, x0, x1, c, a):
    if y < 0 or y >= RH:
        return
    x0 = max(0, int(x0))
    x1 = min(RW - 1, int(x1))
    if x1 < x0:
        return
    if a >= 1.0:
        row = bytes(c) * (x1 - x0 + 1)
        i = (y * RW + x0) * 3
        PX[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            _blend(x, y, c, a)


def vgrad(top, bot):
    for y in range(RH):
        t = y / (RH - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _span(y, 0, RW - 1, c, 1.0)


def ellipse(cx, cy, rx, ry, c, a=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0 = max(0, int(cy - ry))
    y1 = min(RH - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        _span(y, cx - dx, cx + dx, c, a)


def ellipse_rot(cx, cy, rx, ry, deg, c, a=1.0):
    th = math.radians(deg)
    co, si = math.cos(th), math.sin(th)
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    r = max(rx, ry)
    x0 = max(0, int(cx - r))
    x1 = min(RW - 1, int(cx + r))
    y0 = max(0, int(cy - r))
    y1 = min(RH - 1, int(cy + r))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            dx, dy = x - cx, y - cy
            u = (dx * co + dy * si) / rx
            v = (-dx * si + dy * co) / ry
            if u * u + v * v <= 1.0:
                _blend(x, y, c, a)


def rrect(cx, cy, w, h, r, c, a=1.0):
    cx, cy, w, h, r = cx * SS, cy * SS, w * SS, h * SS, r * SS
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - h / 2, cy + h / 2
    yi0 = max(0, int(y0))
    yi1 = min(RH - 1, int(y1))
    for y in range(yi0, yi1 + 1):
        if y < y0 + r:
            t = (y - (y0 + r)) / r
            dx = r * math.sqrt(max(0.0, 1 - t * t))
            _span(y, x0 + r - dx, x1 - r + dx, c, a)
        elif y > y1 - r:
            t = (y - (y1 - r)) / r
            dx = r * math.sqrt(max(0.0, 1 - t * t))
            _span(y, x0 + r - dx, x1 - r + dx, c, a)
        else:
            _span(y, x0, x1, c, a)


def poly(pts, c, a=1.0):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(min(ys)))
    y1 = min(RH - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            xa, ya = p[i]
            xb, yb = p[(i + 1) % n]
            if (ya <= y < yb) or (yb <= y < ya):
                xs.append(xa + (y - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], c, a)


def disc(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def stroke(pts, wdt, c, a=1.0):
    r = wdt / 2.0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(d / (r * 0.6)))
        for s in range(steps + 1):
            t = s / steps
            disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, c, a)


def bez(p0, p1, p2, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((x, y))
    return pts


def heart(cx, cy, s, c, a=1.0):
    disc(cx - 0.42 * s, cy - 0.18 * s, 0.52 * s, c, a)
    disc(cx + 0.42 * s, cy - 0.18 * s, 0.52 * s, c, a)
    poly([(cx - 0.88 * s, cy + 0.05 * s), (cx + 0.88 * s, cy + 0.05 * s),
          (cx, cy + 1.05 * s)], c, a)


def save_png(path):
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * RW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += PX[i]
                    g += PX[i + 1]
                    b += PX[i + 2]
            n = SS * SS
            o = (y * W + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# Palette
SKY = (203, 238, 244)
SAND = (253, 231, 194)
GRASS = (168, 216, 150)
GRASS_DARK = (128, 186, 116)
GOLD = (243, 197, 96)
GOLD_DARK = (214, 150, 58)
CREAM = (255, 240, 205)
BROWN = (74, 46, 28)
NOSE = (66, 44, 32)
TONGUE = (244, 140, 160)
TONGUE_DARK = (214, 96, 124)
COLLAR = (224, 82, 82)
BALL = (198, 226, 88)


def cloud(cx, cy, s, a=0.85):
    ellipse(cx, cy, 62 * s, 30 * s, (255, 255, 255), a)
    ellipse(cx - 44 * s, cy + 8 * s, 40 * s, 22 * s, (255, 255, 255), a)
    ellipse(cx + 46 * s, cy + 8 * s, 42 * s, 23 * s, (255, 255, 255), a)
    ellipse(cx + 4 * s, cy - 16 * s, 38 * s, 24 * s, (255, 255, 255), a)


def draw_dog():
    vgrad(SKY, SAND)
    disc(872, 128, 58, (255, 224, 138), 0.9)
    disc(872, 128, 84, (255, 224, 138), 0.25)
    cloud(190, 130, 1.0)
    cloud(700, 84, 0.7)
    cloud(120, 300, 0.6, 0.6)
    heart(916, 320, 20, (247, 168, 184), 0.4)
    # a faint paw print in the sky corner
    ellipse(128, 452, 20, 16, (160, 110, 70), 0.22)
    for dx, dy in ((-24, -20), (0, -28), (24, -20)):
        disc(128 + dx, 452 + dy, 8, (160, 110, 70), 0.22)

    # grass
    ellipse(512, 1030, 720, 250, GRASS, 1.0)
    ellipse(512, 1052, 720, 250, (178, 224, 160), 1.0)
    for gx, gy, gh in ((120, 838, 34), (196, 872, 26), (852, 850, 32),
                       (910, 886, 24), (316, 900, 22), (700, 908, 24)):
        stroke(bez((gx, gy), (gx - 6, gy - gh * 0.6), (gx - 12, gy - gh)),
               6, GRASS_DARK, 0.9)
        stroke(bez((gx, gy), (gx + 4, gy - gh * 0.6), (gx + 12, gy - gh)),
               6, GRASS_DARK, 0.9)
    for fx, fy, fc in ((150, 800, (255, 183, 197)), (880, 806, (255, 255, 255)),
                       (250, 928, (255, 255, 255)), (790, 940, (255, 214, 150))):
        for k in range(5):
            ang = k * 72 * math.pi / 180
            disc(fx + 9 * math.cos(ang), fy + 9 * math.sin(ang), 6, fc, 0.95)
        disc(fx, fy, 5, (255, 205, 84), 1.0)

    # shadow
    for i in range(5, 0, -1):
        ellipse(512, 852, 255 + i * 10, 40 + i * 4, (70, 90, 50), 0.05)

    # wagging tail up behind the body on the right, cream tip
    stroke(bez((690, 660), (806, 620), (838, 486)), 56, GOLD, 1.0)
    stroke(bez((826, 522), (836, 502), (838, 486)), 54, CREAM, 1.0)

    # body and belly
    ellipse(512, 652, 228, 210, GOLD, 1.0)
    ellipse(512, 706, 148, 138, CREAM, 1.0)

    # front paws
    ellipse(414, 846, 62, 31, GOLD, 1.0)
    ellipse(610, 846, 62, 31, GOLD, 1.0)
    stroke([(398, 826), (398, 852)], 6, GOLD_DARK, 0.7)
    stroke([(430, 826), (430, 852)], 6, GOLD_DARK, 0.7)
    stroke([(594, 826), (594, 852)], 6, GOLD_DARK, 0.7)
    stroke([(626, 826), (626, 852)], 6, GOLD_DARK, 0.7)

    # collar and tag (drawn before the head so the chin overlaps it)
    stroke(bez((352, 540), (512, 622), (672, 540)), 34, COLLAR, 1.0)
    disc(512, 606, 17, (245, 197, 66), 1.0)
    disc(512, 606, 11, (250, 214, 110), 1.0)
    disc(507, 601, 4, (255, 255, 255), 0.8)

    # floppy ears
    ellipse_rot(312, 392, 60, 138, 16, GOLD_DARK, 1.0)
    ellipse_rot(712, 382, 60, 132, -20, GOLD_DARK, 1.0)
    ellipse_rot(318, 398, 36, 96, 16, (228, 172, 88), 1.0)
    ellipse_rot(706, 388, 36, 92, -20, (228, 172, 88), 1.0)

    # head
    ellipse(512, 398, 218, 200, GOLD, 1.0)
    # cream patch over the left eye
    ellipse_rot(424, 356, 82, 98, -10, CREAM, 1.0)

    # eyes: big, dark and shiny, with raised brow dots
    for ex in (428, 600):
        ellipse(ex, 386, 44, 52, (255, 255, 255), 1.0)
        ellipse(ex, 390, 33, 44, (146, 92, 40), 1.0)
        ellipse(ex, 394, 23, 35, (44, 28, 18), 1.0)
        disc(ex - 10, 370, 12, (255, 255, 255), 1.0)
        disc(ex + 9, 406, 6, (255, 255, 255), 0.95)
    ellipse(428, 306, 20, 10, GOLD_DARK, 0.8)
    ellipse(600, 300, 20, 10, GOLD_DARK, 0.8)

    # muzzle, nose and happy tongue
    ellipse(512, 492, 126, 84, CREAM, 1.0)
    ellipse(512, 452, 36, 27, NOSE, 1.0)
    ellipse(500, 443, 12, 7, (255, 255, 255), 0.55)
    stroke(bez((512, 479), (512, 496), (500, 506)), 7, BROWN, 1.0)
    stroke(bez((512, 479), (512, 496), (524, 506)), 7, BROWN, 1.0)
    rrect(512, 548, 58, 78, 27, TONGUE, 1.0)
    stroke([(512, 528), (512, 572)], 6, TONGUE_DARK, 0.85)
    # freckles and blush
    for fx, fy in ((420, 500), (440, 514), (604, 500), (584, 514)):
        disc(fx, fy, 4, (190, 130, 70), 0.8)
    ellipse(352, 478, 38, 21, (247, 168, 150), 0.5)
    ellipse(672, 478, 38, 21, (247, 168, 150), 0.5)

    # tennis ball resting by the paw
    disc(756, 806, 47, BALL, 1.0)
    stroke(bez((722, 770), (756, 806), (722, 842)), 7, (255, 255, 255), 0.95)
    stroke(bez((790, 770), (756, 806), (790, 842)), 7, (255, 255, 255), 0.95)
    disc(738, 784, 7, (255, 255, 255), 0.4)


def main():
    draw_dog()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = save_png(os.path.join(out_dir, "entry.png"))
    print("wrote entry.png:", size, "bytes")


if __name__ == "__main__":
    main()
