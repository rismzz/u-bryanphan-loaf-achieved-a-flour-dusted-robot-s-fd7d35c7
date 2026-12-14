#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted robot hoists its first lopsided sourdough.

Stdlib-only rasterizer (no Pillow in the program/v1 sandbox): analytic
shapes blended into an RGB framebuffer, hand-encoded as a 1024x1024 PNG.
No text in the picture -- the joke is the proud face and the sagging loaf.
"""
import math
import os
import struct
import zlib

W = H = 1024
FB = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H and alpha > 0:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            FB[i], FB[i + 1], FB[i + 2] = color
        else:
            inv = 1.0 - alpha
            FB[i] = int(FB[i] * inv + color[0] * alpha)
            FB[i + 1] = int(FB[i + 1] * inv + color[1] * alpha)
            FB[i + 2] = int(FB[i + 2] * inv + color[2] * alpha)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0, clip=None):
    """Filled (optionally rotated) ellipse; clip=(cx,cy,rx,ry) masks it."""
    r = max(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            dx, dy = x - cx, y - cy
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            if u * u + v * v > 1.0:
                continue
            if clip is not None:
                cu = (x - clip[0]) / clip[2]
                cv = (y - clip[1]) / clip[3]
                if cu * cu + cv * cv > 1.0:
                    continue
            blend(x, y, color, alpha)


def rrect(x0, y0, x1, y1, rad, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(W, int(x1) + 1)):
            qx = max(x0 + rad - x, 0, x - (x1 - rad))
            qy = max(y0 + rad - y, 0, y - (y1 - rad))
            if qx * qx + qy * qy <= rad * rad:
                blend(x, y, color, alpha)


def poly(points, color, alpha=1.0):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        for x in range(max(0, int(min(xs))), min(W, int(max(xs)) + 1)):
            inside = False
            j = n - 1
            for i in range(n):
                xi, yi = points[i]
                xj, yj = points[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                blend(x, y, color, alpha)


def capsule(x0, y0, x1, y1, width, color, alpha=1.0):
    """Thick round-capped line segment."""
    r = width / 2
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(max(0, int(min(y0, y1) - r - 1)), min(H, int(max(y0, y1) + r + 2))):
        for x in range(max(0, int(min(x0, x1) - r - 1)), min(W, int(max(x0, x1) + r + 2))):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                blend(x, y, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = max(24, int(abs(a1 - a0) * max(rx, ry)))
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                width / 2, width / 2, color, alpha)


class Rng:
    """Tiny deterministic LCG so flour splatter is identical every run."""

    def __init__(self, seed):
        self.state = seed

    def next(self):
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return self.state / 0x7FFFFFFF


def splatter(cx, cy, spread_x, spread_y, count, seed, max_r=7, alpha=0.9):
    rng = Rng(seed)
    for _ in range(count):
        ang = rng.next() * math.tau
        dist = math.sqrt(rng.next())
        x = cx + math.cos(ang) * dist * spread_x
        y = cy + math.sin(ang) * dist * spread_y
        r = 1.5 + rng.next() * max_r * (1.1 - dist * 0.6)
        ellipse(x, y, r, r * 0.8, (255, 252, 244), alpha)


def puff(cx, cy, scale, alpha=0.95):
    """A soft flour cloud: overlapping white circles with a warm shade."""
    for dx, dy, r in ((-46, 8, 34), (0, -16, 46), (48, 6, 36), (-18, 18, 38), (26, 20, 34)):
        ellipse(cx + dx * scale, cy + dy * scale, r * scale, r * 0.82 * scale,
                (255, 251, 240), alpha)
    ellipse(cx, cy + 26 * scale, 62 * scale, 20 * scale, (238, 222, 198), alpha * 0.55)


def sparkle(cx, cy, r, color=(255, 205, 92)):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], color, 0.95)


# Warm kitchen palette
WALL_TOP = (250, 226, 188)
WALL_BOT = (243, 196, 152)
ARCH = (255, 240, 205)
WOOD = (166, 106, 62)
WOOD_DARK = (128, 76, 42)
TEAL = (38, 122, 124)
TEAL_DARK = (24, 84, 90)
CREAM = (248, 232, 204)
CREAM_SHADE = (222, 196, 158)
FACE = (33, 52, 58)
AMBER = (255, 178, 56)
CRUST = (196, 118, 48)
CRUST_DARK = (154, 82, 34)
CRUST_LIGHT = (232, 168, 92)
FLOUR = (255, 252, 244)
OUTLINE = (96, 58, 40)


def kitchen():
    for y in range(H):
        c = lerp(WALL_TOP, WALL_BOT, y / H)
        row = bytes(c) * W
        FB[y * W * 3:(y + 1) * W * 3] = row
    # Sunlit arch window behind the hero, like a halo of morning light.
    # True arch: semicircular top, straight sides down to the counter.
    ellipse(512, 382, 316, 316, ARCH, 0.85)
    rrect(196, 382, 828, 900, 4, ARCH, 0.85)
    ellipse(512, 382, 284, 284, (255, 246, 218), 0.8)
    rrect(228, 382, 796, 900, 4, (255, 246, 218), 0.8)
    # Faint shelf silhouettes at the edges: jars left, hanging pan right.
    rrect(36, 330, 196, 348, 8, WOOD, 0.55)
    for x, hgt, col in ((58, 74, (214, 150, 96)), (108, 96, (188, 128, 84)), (152, 62, (226, 170, 112))):
        rrect(x, 330 - hgt, x + 36, 330, 10, col, 0.5)
    rrect(828, 330, 988, 348, 8, WOOD, 0.55)
    for x, hgt, col in ((850, 88, (198, 138, 88)), (902, 64, (220, 160, 104)), (944, 80, (182, 122, 78))):
        rrect(x, 330 - hgt, x + 36, 330, 10, col, 0.5)
    capsule(884, 430, 884, 486, 12, (150, 104, 70), 0.5)
    ellipse(884, 548, 58, 58, (168, 118, 80), 0.45)
    ellipse(884, 548, 42, 42, (140, 96, 64), 0.45)
    # Counter the robot stands behind.
    rrect(-20, 896, 1044, 1044, 24, WOOD)
    rrect(-20, 896, 1044, 928, 16, (196, 134, 80))
    for x in range(60, 1024, 150):
        capsule(x, 952, x + 90, 952, 7, WOOD_DARK, 0.35)
    ellipse(512, 928, 330, 42, (110, 64, 36), 0.35)


def arms():
    """Long noodle arms straining up to the board -- the effort is the gag."""
    for sx, hx, hy, bend in ((352, 292, 344, -46), (672, 738, 300, 46)):
        mx, my = (sx + hx) / 2 + bend, (742 + hy) / 2
        capsule(sx, 742, mx, my, 54, OUTLINE)
        capsule(mx, my, hx, hy, 54, OUTLINE)
        capsule(sx, 742, mx, my, 42, TEAL)
        capsule(mx, my, hx, hy, 42, TEAL)
        capsule(sx - 8, 736, mx - 8, my - 6, 14, (86, 168, 166), 0.8)
        # Segment rings so the arms read as robot, not sleeves.
        for t in (0.3, 0.55, 0.8):
            x = sx + (mx - sx) * t if t < 0.5 else mx + (hx - mx) * (t - 0.5) * 2
            y = 742 + (my - 742) * t if t < 0.5 else my + (hy - my) * (t - 0.5) * 2
            ellipse(x, y, 24, 10, TEAL_DARK, 0.55, rot=0.5 if sx < 512 else -0.5)


def body():
    # Torso: a chubby teal barrel, mostly apron.
    poly([(368, 712), (656, 712), (700, 940), (324, 940)], OUTLINE)
    poly([(380, 718), (644, 718), (684, 934), (340, 934)], TEAL)
    ellipse(512, 812, 164, 112, TEAL, clip=(512, 812, 900, 122))
    # Apron, dusted white, with straps and a pocket.
    poly([(420, 726), (604, 726), (648, 936), (376, 936)], FLOUR)
    poly([(420, 726), (604, 726), (648, 936), (376, 936)], (238, 226, 204), 0.0)
    capsule(448, 726, 486, 668, 26, FLOUR)
    capsule(576, 726, 538, 668, 26, FLOUR)
    rrect(452, 828, 572, 916, 18, (244, 234, 214))
    rrect(452, 828, 572, 916, 18, OUTLINE, 0.0)
    capsule(452, 852, 572, 852, 8, (206, 188, 158))
    # A flour handprint on the apron: palm + fingers, shaded so it reads
    # against the white apron, plus a waist-tie bow at the side.
    ellipse(446, 798, 30, 34, (232, 214, 186), 0.95, rot=-0.25)
    ellipse(446, 794, 26, 30, (255, 255, 255), 0.95, rot=-0.25)
    for dx in (-30, -11, 9, 28):
        ellipse(446 + dx, 756 - abs(dx) // 3, 10, 17, (232, 214, 186), 0.95)
        ellipse(446 + dx, 754 - abs(dx) // 3, 8, 15, (255, 255, 255), 0.95)
    poly([(648, 800), (706, 772), (700, 824)], TEAL_DARK)
    poly([(648, 800), (700, 838), (668, 852)], TEAL_DARK)
    ellipse(648, 802, 15, 15, TEAL_DARK)
    splatter(512, 830, 130, 95, 130, seed=41, max_r=6, alpha=0.75)
    # Collar ring where head meets body.
    ellipse(512, 714, 96, 30, TEAL_DARK)
    ellipse(512, 706, 96, 28, (70, 150, 150))


def head():
    cx, cy = 512, 528
    # Ear caps and a bent antenna with a flour puff on top.
    for ex in (cx - 228, cx + 228):
        ellipse(ex, cy + 6, 44, 62, OUTLINE)
        ellipse(ex, cy + 6, 36, 54, TEAL)
        ellipse(ex, cy + 6, 18, 34, TEAL_DARK)
    # A little side dial on the left ear cap, flour in its grooves.
    ellipse(cx - 228, cy + 6, 12, 12, AMBER)
    capsule(cx - 228, cy + 6, cx - 220, cy - 4, 5, OUTLINE)
    # Big round cream head, tilted a touch toward the loaf's lean.
    ellipse(cx, cy, 238, 212, OUTLINE)
    ellipse(cx, cy, 228, 202, CREAM)
    ellipse(cx - 70, cy - 86, 150, 104, (255, 244, 218), 0.75, clip=(cx, cy, 228, 202))
    ellipse(cx + 128, cy + 96, 150, 130, CREAM_SHADE, 0.5, clip=(cx, cy, 228, 202))
    # Face screen.
    ellipse(cx, cy + 14, 178, 150, (20, 38, 44))
    ellipse(cx, cy + 8, 170, 143, FACE)
    ellipse(cx - 58, cy - 62, 104, 62, (64, 96, 102), 0.55, clip=(cx, cy + 8, 170, 143))
    # THE eye: one huge glowing amber eye, squinting with pride, looking up
    # at the loaf. Squint = heavy upper lid + a happy lower crescent.
    ex, ey = cx - 6, cy - 6
    ellipse(ex, ey, 86, 78, (255, 214, 120))            # glow halo
    ellipse(ex, ey, 72, 66, AMBER)
    ellipse(ex, ey + 16, 72, 52, (255, 196, 84), clip=(ex, ey, 72, 66))
    ellipse(ex + 18, ey - 20, 36, 40, (52, 32, 22))     # pupil, up at the loaf
    ellipse(ex + 30, ey - 38, 13, 13, (255, 255, 255))  # sparkle
    ellipse(ex + 4, ey - 10, 6, 6, (255, 255, 255), 0.9)
    # Upper lid sweeping down: the squint.
    ellipse(ex, ey - 74, 84, 52, FACE)
    arc(ex, ey - 18, 74, 58, math.pi * 1.08, math.pi * 1.92, 13, (20, 38, 44))
    # Proud little open smile, off-centre under the eye.
    ellipse(cx + 66, cy + 88, 34, 26, (20, 38, 44))
    ellipse(cx + 66, cy + 96, 24, 16, (214, 110, 96), clip=(cx + 66, cy + 88, 34, 26))
    arc(cx + 66, cy + 82, 36, 28, math.pi * 0.08, math.pi * 0.92, 9, (255, 236, 200))
    # Rosy cheeks: exertion + embarrassment.
    ellipse(cx - 122, cy + 74, 34, 22, (244, 150, 128), 0.75)
    ellipse(cx + 128, cy + 66, 30, 20, (244, 150, 128), 0.65)
    # Flour lost the fight here: dusting over crown, cheek and chin.
    splatter(cx - 96, cy - 150, 130, 52, 150, seed=7, max_r=8, alpha=0.95)
    splatter(cx + 150, cy - 96, 62, 80, 80, seed=13, max_r=7, alpha=0.9)
    splatter(cx - 158, cy + 118, 56, 62, 70, seed=19, max_r=6, alpha=0.85)
    ellipse(cx - 120, cy - 168, 66, 30, FLOUR, 0.9, rot=-0.35, clip=(cx, cy, 228, 202))
    ellipse(cx + 168, cy + 30, 34, 58, FLOUR, 0.75, rot=0.3, clip=(cx, cy, 228, 202))


def loaf_and_board():
    tilt = 0.13  # everything leans right, toward disaster

    def rp(cx, cy, dx, dy):
        return (cx + dx * math.cos(tilt) - dy * math.sin(tilt),
                cy + dx * math.sin(tilt) + dy * math.cos(tilt))

    # Soft shadow of the loaf on the arch.
    ellipse(540, 330, 320, 60, (214, 172, 128), 0.45, rot=tilt)
    # The loaf: ONE lopsided boule -- a proud dome on the left sagging into
    # a droop on the right that flops over the board's edge, escaping.
    # No internal outlines: shading alone separates dome from droop.
    ellipse(806, 356, 78, 104, OUTLINE, rot=0.32)       # droop outline first
    ellipse(500, 208, 312, 148, OUTLINE, rot=tilt)
    ellipse(500, 208, 302, 139, CRUST, rot=tilt)
    ellipse(668, 252, 172, 108, CRUST, rot=tilt + 0.25)  # sagging belly
    ellipse(802, 350, 70, 97, CRUST_DARK, rot=0.32)      # escaping droop
    ellipse(782, 316, 52, 74, CRUST, rot=0.32)
    ellipse(820, 420, 46, 38, CRUST_DARK, rot=0.3)
    ellipse(392, 164, 198, 114, CRUST_LIGHT, rot=tilt - 0.06)
    ellipse(392, 156, 170, 96, (240, 184, 108), rot=tilt - 0.06)
    ellipse(640, 232, 128, 76, CRUST_LIGHT, 0.65, rot=tilt + 0.2)
    # Baked shading along the bottom crust.
    ellipse(512, 302, 272, 62, CRUST_DARK, 0.5, rot=tilt, clip=(500, 208, 302, 139))
    ellipse(430, 124, 150, 52, (250, 208, 140), 0.8, rot=tilt - 0.1,
            clip=(392, 156, 170, 96))
    # Scoring slashes: tapered pale cuts opened along the dome, each one
    # fat in the middle and pointed at both ends, ear shadow above.
    for dx, dy, ln in ((-158, -40, 108), (-48, -66, 124), (66, -52, 108), (168, -12, 82)):
        x, y = rp(500, 208, dx, dy)
        for s in range(13):
            t = s / 12
            px = x - ln / 2 + ln * t
            py = y + ln * 0.20 - ln * 0.40 * t - 12 * math.sin(t * math.pi)
            fat = math.sin(t * math.pi) ** 0.7
            ellipse(px, py - 7, 13, 5 + 11 * fat, CRUST_DARK, 0.5, rot=-0.38)
            ellipse(px, py, 13, 4 + 12 * fat, (255, 242, 210), rot=-0.38)
    # Flour dusting still sitting on the crust.
    splatter(430, 118, 190, 42, 110, seed=29, max_r=7, alpha=0.85)
    splatter(700, 216, 110, 52, 60, seed=31, max_r=6, alpha=0.7)
    # Wooden board under it all, tilted with the lean, handle hole at left.
    corners = [rp(512, 332, -372, -19), rp(512, 332, 372, -19),
               rp(512, 332, 372, 19), rp(512, 332, -372, 19)]
    poly([rp(512, 340, -372, -19), rp(512, 340, 372, -19),
          rp(512, 340, 372, 19), rp(512, 340, -372, 19)], OUTLINE)
    poly(corners, (196, 138, 82))
    poly([rp(512, 326, -372, -8), rp(512, 326, 372, -8),
          rp(512, 326, 372, 6), rp(512, 326, -372, 6)], (222, 168, 106))
    for dx in (-260, -90, 90, 260):
        x0, y0 = rp(512, 332, dx - 62, 4)
        x1, y1 = rp(512, 332, dx + 62, 4)
        capsule(x0, y0, x1, y1, 6, WOOD_DARK, 0.4)
    hx, hy = rp(512, 332, -330, 0)
    ellipse(hx, hy, 17, 12, WOOD_DARK, rot=tilt)
    # Mitten hands gripping the board from below, fingers curled over.
    for hx, hy in ((292, 372), (738, 328)):
        ellipse(hx, hy, 46, 40, OUTLINE)
        ellipse(hx, hy, 39, 34, CREAM)
        for fdx in (-24, 0, 24):
            ellipse(hx + fdx, hy - 30, 14, 17, OUTLINE)
            ellipse(hx + fdx, hy - 31, 11, 14, CREAM)
        splatter(hx, hy - 8, 34, 26, 36, seed=hx, max_r=5, alpha=0.9)


def foreground():
    # The defeated flour bag, tipped on the counter at lower left, still
    # spilling -- evidence of the fight the robot lost.
    # A slumped sack: bulging body, folded-down cuff, mouth gaping right.
    ellipse(182, 848, 102, 84, OUTLINE, rot=0.18)
    ellipse(182, 848, 94, 77, (232, 214, 182), rot=0.18)
    ellipse(150, 822, 62, 52, (242, 228, 200), rot=0.18)
    ellipse(184, 796, 96, 34, OUTLINE, rot=0.16)
    ellipse(184, 793, 90, 29, (214, 192, 152), rot=0.16)
    ellipse(252, 792, 36, 27, (196, 172, 132), rot=0.5)
    ellipse(257, 795, 26, 18, FLOUR, rot=0.5)
    capsule(266, 808, 304, 882, 17, FLOUR, 0.85)   # flour pouring out
    capsule(266, 808, 304, 882, 8, (255, 255, 250), 0.95)
    splatter(292, 852, 26, 44, 34, seed=67, max_r=5, alpha=0.9)
    # Wheat stalk printed on the sack (no text, just the emblem).
    capsule(172, 896, 186, 836, 7, (196, 150, 84))
    for t in range(5):
        y = 888 - t * 13
        ellipse(176, y, 15, 7, (214, 168, 96), rot=-0.7)
        ellipse(194, y - 6, 15, 7, (214, 168, 96), rot=0.7)
    # Spilled flour pile + trail toward the robot.
    ellipse(318, 916, 104, 26, FLOUR)
    ellipse(318, 904, 72, 23, (255, 255, 250))
    splatter(430, 918, 190, 18, 90, seed=53, max_r=6, alpha=0.9)
    splatter(180, 700, 90, 60, 50, seed=59, max_r=5, alpha=0.55)
    # Rolling pin abandoned at lower right.
    ellipse(856, 928, 128, 16, (110, 64, 36), 0.3)
    capsule(782, 916, 932, 892, 42, OUTLINE)
    capsule(782, 916, 932, 892, 34, (222, 176, 118))
    capsule(748, 922, 786, 915, 19, WOOD_DARK)
    capsule(928, 892, 964, 886, 19, WOOD_DARK)
    splatter(857, 900, 68, 13, 40, seed=61, max_r=5, alpha=0.85)
    # Steam wisps of fresh-baked triumph: soft sine ribbons, not letters.
    for sx, sy, ph in ((322, 96, 0.0), (516, 72, 1.7), (702, 104, 3.1)):
        pts = [(sx + 20 * math.sin(ph + t * 0.55), sy - t * 11) for t in range(7)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            capsule(x0, y0, x1, y1, 15, (255, 252, 244), 0.55)
    for sx, sy, r in ((168, 196, 30), (876, 168, 36), (922, 330, 24),
                      (118, 420, 22), (848, 520, 20)):
        sparkle(sx, sy, r)
    # Flour puffs drifting in the warm air.
    puff(150, 566, 0.55, 0.75)
    puff(892, 640, 0.48, 0.7)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += FB[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    kitchen()
    arms()
    body()
    head()
    loaf_and_board()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path)
    except OSError:
        path = "entry.png"
        size = write_png(path)
    print(f"wrote {path} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()








