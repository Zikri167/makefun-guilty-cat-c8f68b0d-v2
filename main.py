#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

A deterministic, offline, pure-stdlib picture-book illustration.
The scene is rasterised at twice the output size and box-downsampled,
which gives the thick outlines clean anti-aliased edges without any
third-party imaging library.  Output is a 1024x1024 PNG.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
SW = W * SS
SH = H * SS

# ---------------------------------------------------------------- palette
INK      = (59, 35, 20)     # warm dark-brown outline
WALL     = (247, 231, 199)
WALL_ALT = (240, 219, 180)
FLOOR    = (176, 118, 72)
FLOOR_D  = (150, 96, 56)
BASEBD   = (255, 248, 232)
CAT      = (245, 154, 60)
CAT_D    = (217, 111, 30)
CAT_L    = (255, 184, 96)
CREAM    = (255, 241, 214)
PINK     = (244, 130, 140)
BLUSH    = (250, 170, 150)
WHITE    = (255, 255, 255)
TEAL     = (24, 138, 138)
TEAL_D   = (16, 105, 108)
TEAL_L   = (64, 178, 172)
COFFEE   = (74, 36, 16)
COFFEE_L = (122, 66, 30)
RED      = (205, 52, 42)
SWEAT    = (110, 190, 235)
SWEAT_D  = (64, 140, 200)

buf = bytearray(SW * SH * 3)


def _set(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def fill_all(c):
    row = bytes(c) * SW
    for y in range(SH):
        buf[y * SW * 3:(y + 1) * SW * 3] = row


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(SW, x1); y1 = min(SH, y1)
    if x1 <= x0 or y1 <= y0:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * SW + x0) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    """Filled ellipse, optionally rotated (radians)."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    R = max(rx, ry) + 2
    x0 = max(0, int(cx - R)); x1 = min(SW - 1, int(cx + R))
    y0 = max(0, int(cy - R)); y1 = min(SH - 1, int(cy + R))
    ca, sa = math.cos(-rot), math.sin(-rot)
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            lx = dx * ca - dy * sa
            ly = dx * sa + dy * ca
            if (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0:
                _set(x, y, c)


def ellipse_ring(cx, cy, rx, ry, width, c, rot=0.0,
                 a0=None, a1=None):
    """Ellipse outline of given width; optionally only an arc a0..a1."""
    cx, cy = cx * SS, cy * SS
    rx, ry, width = rx * SS, ry * SS, width * SS
    R = max(rx, ry) + width + 2
    x0 = max(0, int(cx - R)); x1 = min(SW - 1, int(cx + R))
    y0 = max(0, int(cy - R)); y1 = min(SH - 1, int(cy + R))
    ca, sa = math.cos(-rot), math.sin(-rot)
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            lx = dx * ca - dy * sa
            ly = dx * sa + dy * ca
            d = math.sqrt((lx / rx) ** 2 + (ly / ry) ** 2)
            # approximate distance to the ellipse curve
            if abs(d - 1.0) * min(rx, ry) <= width / 2:
                if a0 is not None:
                    ang = math.atan2(ly / ry, lx / rx)
                    if not (a0 <= ang <= a1):
                        continue
                _set(x, y, c)


def polygon(pts, c):
    """Scanline polygon fill. pts in logical coordinates."""
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys))); y1 = min(SH - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                t = (yc - y_a) / (y_b - y_a)
                xs.append(x_a + t * (x_b - x_a))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[i])); xb = min(SW - 1, int(xs[i + 1]))
            if xb >= xa:
                row = bytes(c) * (xb - xa + 1)
                j = (y * SW + xa) * 3
                buf[j:j + len(row)] = row


def capsule(x0, y0, x1, y1, width, c):
    """Thick round-capped line segment."""
    x0, y0, x1, y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
    r = width * SS / 2
    bx0 = max(0, int(min(x0, x1) - r - 1)); bx1 = min(SW - 1, int(max(x0, x1) + r + 1))
    by0 = max(0, int(min(y0, y1) - r - 1)); by1 = min(SH - 1, int(max(y0, y1) + r + 1))
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1.0
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            t = ((x - x0) * dx + (y - y0) * dy) / L2
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                _set(x, y, c)


def polyline(pts, width, c):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, c)


def outlined_ellipse(cx, cy, rx, ry, fill, ow=9, rot=0.0):
    ellipse(cx, cy, rx + ow / 2, ry + ow / 2, INK, rot)
    ellipse(cx, cy, rx - ow / 2, ry - ow / 2, fill, rot)


def rounded_rect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


def rot_pt(cx, cy, x, y, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return (cx + x * ca - y * sa, cy + x * sa + y * ca)


# ------------------------------------------------------------------- font
# Compact 5x7 bitmap font (rows top to bottom, '#' = ink).
FONT = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    '.': [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    ' ': ["....."] * 7,
}


# Rounded stroke letterforms on a 4x6 grid, for the words in the art.
# Anything else falls back to the bitmap font above.
STROKES = {
    'A': [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    'C': [[(4, 1.2), (2.6, 0.2), (1.1, 0.6), (0.1, 2), (0.1, 4),
           (1.1, 5.4), (2.6, 5.8), (4, 4.8)]],
    'D': [[(0.2, 0), (0.2, 6)], [(0.2, 0.2), (2.2, 0.4), (3.8, 2),
           (3.8, 4), (2.2, 5.6), (0.2, 5.8)]],
    'E': [[(3.9, 0.2), (0.2, 0.2), (0.2, 5.8), (3.9, 5.8)],
          [(0.2, 3), (3.2, 3)]],
    'F': [[(3.9, 0.2), (0.2, 0.2), (0.2, 5.8)], [(0.2, 3), (3.2, 3)]],
    'I': [[(2, 0.2), (2, 5.8)], [(0.4, 0.2), (3.6, 0.2)],
          [(0.4, 5.8), (3.6, 5.8)]],
    'K': [[(0.2, 0), (0.2, 6)], [(3.9, 0), (0.5, 3)], [(1.3, 2.2), (3.9, 6)]],
    'M': [[(0.1, 6), (0.1, 0), (2, 3.1), (3.9, 0), (3.9, 6)]],
    'O': [[(2, 0.1), (3.4, 0.7), (3.9, 2.2), (3.9, 3.8), (3.4, 5.3),
           (2, 5.9), (0.6, 5.3), (0.1, 3.8), (0.1, 2.2), (0.6, 0.7),
           (2, 0.1)]],
    'T': [[(0, 0.2), (4, 0.2)], [(2, 0.2), (2, 6)]],
    '!': [[(2, 0), (2, 4.1)]],
}


def text_width(s, scale):
    return len(s) * 5 * scale - scale


def draw_text(x, y, s, scale, c, rot=0.0):
    """Draw text with its top-left at (x, y); optional rotation about
    the text centre.  Letters are fat round-capped strokes."""
    tw = text_width(s, scale)
    th = 6 * scale
    cx, cy = x + tw / 2, y + th / 2
    ca, sa = math.cos(rot), math.sin(rot)

    def place(px, py):
        dx, dy = px - cx, py - cy
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)

    for ci, ch in enumerate(s.upper()):
        ox = x + ci * 5 * scale
        if ch in STROKES:
            for stroke in STROKES[ch]:
                pts = [place(ox + gx * scale, y + gy * scale)
                       for gx, gy in stroke]
                polyline(pts, 1.55 * scale, c)
            if ch == '!':
                dx, dy = place(ox + 2 * scale, y + 5.6 * scale)
                ellipse(dx, dy, 0.85 * scale, 0.85 * scale, c)
        elif ch != ' ':
            glyph = FONT.get(ch, FONT[' '])
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == '#':
                        bx = ox + gx * scale * 0.8
                        by = y + gy * scale * 0.85
                        corners = [place(bx, by),
                                   place(bx + scale * 0.8, by),
                                   place(bx + scale * 0.8, by + scale * 0.85),
                                   place(bx, by + scale * 0.85)]
                        polygon(corners, c)


# ------------------------------------------------------------------ scene
def background():
    fill_all(WALL)
    # soft vertical wall stripes
    for i in range(0, W, 128):
        rect(i, 0, i + 64, 768, WALL_ALT)
    # floor + planks
    rect(0, 768, W, H, FLOOR)
    for y in (824, 888, 952):
        rect(0, y, W, y + 5, FLOOR_D)
    for x in (140, 420, 700, 920):
        rect(x, 768, x + 5, 824, FLOOR_D)
    for x in (280, 560, 840):
        rect(x, 888, x + 5, 952, FLOOR_D)
    # skirting board
    rect(0, 744, W, 772, BASEBD)
    rect(0, 768, W, 774, INK)


def puddle_and_trail():
    # big glossy coffee puddle under the mug
    ellipse(700, 918, 330, 86, INK)
    ellipse(700, 914, 322, 79, COFFEE)
    ellipse(640, 896, 210, 46, COFFEE_L)
    ellipse(560, 888, 96, 20, (160, 96, 52))
    ellipse(830, 902, 70, 14, (160, 96, 52))
    # satellite splashes
    for cx, cy, r in ((392, 946, 26), (452, 972, 18), (958, 962, 22),
                      (1010, 916, 14), (350, 900, 13)):
        ellipse(cx, cy, r, r * 0.42, COFFEE)
    # little coffee paw-print trail sneaking away to the left
    for cx, cy, s in ((330, 986, 1.0), (120, 986, 0.9), (52, 946, 0.8)):
        ellipse(cx, cy, 17 * s, 13 * s, COFFEE)
        for dx, dy in ((-16, -14), (0, -19), (16, -14)):
            ellipse(cx + dx * s, cy + dy * s, 6.5 * s, 8 * s, COFFEE)


def coffee_beans():
    beans = [(520, 856, 0.6), (596, 972, -0.4), (906, 850, 1.1),
             (966, 900, 0.2), (470, 900, 1.4), (856, 978, -0.9)]
    for cx, cy, a in beans:
        ellipse(cx, cy, 17, 12, INK, a)
        ellipse(cx, cy, 14, 9.5, COFFEE_L, a)
        p0 = rot_pt(cx, cy, -11, 0, a)
        p1 = rot_pt(cx, cy, 11, 0, a)
        capsule(p0[0], p0[1], p1[0], p1[1], 3.5, COFFEE)


def tail_and_body():
    # tail curling around the left side, tip flicking up
    polyline([(210, 900), (110, 880), (62, 800), (78, 716)], 64, INK)
    polyline([(210, 900), (110, 880), (62, 800), (78, 716)], 48, CAT)
    capsule(70, 760, 76, 724, 50, CAT_D)          # dark tail tip band
    capsule(70, 760, 76, 724, 34, CAT)
    # seated body
    outlined_ellipse(388, 782, 252, 222, CAT, ow=10)
    ellipse(388, 812, 152, 158, CREAM)            # belly
    # chest stripes
    for x0, y0, x1, y1 in ((250, 660, 300, 692), (526, 660, 476, 692),
                           (236, 726, 292, 748), (540, 726, 484, 748)):
        capsule(x0, y0, x1, y1, 17, CAT_D)
    # feet
    outlined_ellipse(252, 968, 96, 44, CAT, ow=9)
    outlined_ellipse(524, 968, 96, 44, CAT, ow=9)
    for fx in (252, 524):
        for dx in (-34, 0, 34):
            capsule(fx + dx, 940, fx + dx, 968, 6, INK)


def raised_paw():
    """Left paw thrown up: 'not me!'"""
    capsule(238, 724, 116, 536, 88, INK)
    capsule(238, 724, 116, 536, 70, CAT)
    outlined_ellipse(98, 496, 64, 72, CAT, ow=9)
    # toe beans
    ellipse(98, 518, 28, 22, PINK)
    for dx, dy in ((-37, -35), (-12, -48), (13, -48), (38, -34)):
        ellipse(98 + dx, 496 + dy, 11, 14, PINK)
    # alarmed motion ticks
    for x0, y0, x1, y1 in ((18, 420, 40, 456), (56, 392, 68, 430),
                           (146, 394, 140, 434)):
        capsule(x0, y0, x1, y1, 9, INK)


def ears():
    """Airplane ears: flattened sideways, the universal guilty sign."""
    # left ear, tip drooping out sideways
    polygon([(210, 292), (26, 348), (64, 478), (182, 452)], INK)
    polygon([(204, 308), (56, 362), (84, 456), (182, 432)], CAT)
    polygon([(184, 336), (102, 376), (116, 436), (178, 414)], PINK)
    # right ear, mirrored droop
    polygon([(570, 292), (754, 348), (716, 478), (598, 452)], INK)
    polygon([(576, 308), (724, 362), (696, 456), (598, 432)], CAT)
    polygon([(596, 336), (678, 376), (664, 436), (602, 414)], PINK)


def head():
    outlined_ellipse(390, 452, 288, 252, CAT, ow=11)
    # forehead tabby stripes
    for x0, x1 in ((318, 312), (390, 390), (462, 468)):
        capsule(x0, 228, x1, 292, 19, CAT_D)
    # cheek stripes
    capsule(128, 500, 196, 518, 16, CAT_D)
    capsule(138, 556, 202, 562, 16, CAT_D)
    capsule(652, 500, 584, 518, 16, CAT_D)
    capsule(642, 556, 578, 562, 16, CAT_D)
    # cream muzzle
    ellipse(390, 588, 162, 104, CREAM)
    # blush
    ellipse(196, 566, 52, 30, BLUSH)
    ellipse(584, 566, 52, 30, BLUSH)


def face():
    # worried brows, inner ends raised high
    capsule(228, 356, 352, 306, 17, INK)
    capsule(552, 356, 428, 306, 17, INK)
    # big white eyes; pupils slammed to the left, away from the mug
    for ex in (296, 484):
        outlined_ellipse(ex, 442, 66, 82, WHITE, ow=9)
        ellipse(ex - 36, 452, 27, 40, INK)                 # pupil, hard side-eye
        ellipse(ex - 46, 434, 9, 13, WHITE)                # highlight
        # heavy upper lid pressing down on the shifty look
        ellipse_ring(ex, 442, 66, 82, 15, CAT_D,
                     a0=math.radians(195), a1=math.radians(345))
    # nose
    polygon([(362, 548), (418, 548), (390, 582)], INK)
    polygon([(368, 552), (412, 552), (390, 576)], PINK)
    # nervous grimace: wide, lopsided, teeth clenched
    polygon([(292, 612), (508, 596), (492, 652), (316, 664)], INK)
    polygon([(300, 616), (500, 602), (488, 644), (322, 654)], WHITE)
    # tooth separations, deliberately uneven
    for x, y0, y1 in ((348, 612, 652), (398, 608, 650), (448, 605, 646)):
        capsule(x, y0, x - 4, y1, 6, INK)
    capsule(302, 634, 496, 622, 6, INK)
    # whiskers, drooping
    for x0, y0, x1, y1 in ((238, 572, 96, 548), (240, 606, 104, 618),
                           (542, 572, 684, 548), (540, 606, 676, 618)):
        capsule(x0, y0, x1, y1, 6, INK)
    # coffee splatter evidence on the right cheek
    for cx, cy, r in ((606, 612, 13), (636, 640, 9), (588, 652, 8),
                      (628, 584, 7)):
        ellipse(cx, cy, r, r * 0.85, COFFEE)


def sweat():
    drops = [(96, 262, 1.1, -0.5), (690, 252, 1.0, 0.5),
             (58, 560, 0.85, -0.8), (742, 470, 0.8, 0.8),
             (196, 206, 0.8, -0.3), (592, 200, 0.75, 0.3)]
    for cx, cy, s, tilt in drops:
        tip = rot_pt(cx, cy, 0, -34 * s, tilt)
        left = rot_pt(cx, cy, -17 * s, 12 * s, tilt)
        right = rot_pt(cx, cy, 17 * s, 12 * s, tilt)
        polygon([tip, left, right], SWEAT_D)
        ellipse(cx, cy + 8 * s, 19 * s, 17 * s, SWEAT_D)
        ellipse(cx, cy + 8 * s, 15 * s, 13 * s, SWEAT)
        ellipse(cx - 5 * s, cy + 2 * s, 5 * s, 7 * s, WHITE)


MUG_C = (772, 792)
MUG_A = math.radians(-19)     # tipped over, mouth low on the left


def mug():
    cx, cy, a = MUG_C[0], MUG_C[1], MUG_A
    # handle first (behind the paw that is still gripping it):
    # a fat loop standing clear above the body, fully visible
    hx, hy = rot_pt(cx, cy, 62, -162, a)
    ellipse_ring(hx, hy, 100, 72, 48, INK, rot=a)
    ellipse_ring(hx, hy, 100, 72, 32, TEAL, rot=a)
    ellipse_ring(hx, hy, 100, 72, 13, TEAL_L, rot=a,
                 a0=math.radians(190), a1=math.radians(310))
    # body: rotated slab with a cream band
    body = [rot_pt(cx, cy, x, y, a)
            for x, y in ((-148, -98), (132, -98), (132, 98), (-148, 98))]
    big = [rot_pt(cx, cy, x, y, a)
           for x, y in ((-156, -106), (140, -106), (140, 106), (-156, 106))]
    polygon(big, INK)
    polygon(body, TEAL)
    band = [rot_pt(cx, cy, x, y, a)
            for x, y in ((-148, -34), (132, -34), (132, 40), (-148, 40))]
    polygon(band, CREAM)
    shade = [rot_pt(cx, cy, x, y, a)
             for x, y in ((-148, 62), (132, 62), (132, 98), (-148, 98))]
    polygon(shade, TEAL_D)
    # open mouth facing the viewer-left, coffee still inside
    mx, my = rot_pt(cx, cy, -148, 0, a)
    ellipse(mx, my, 44, 104, INK, a)
    ellipse(mx, my, 36, 95, CREAM, a)
    ellipse(mx, my, 27, 82, COFFEE, a)
    hx2, hy2 = rot_pt(mx, my, -8, -34, a)
    ellipse(hx2, hy2, 9, 26, COFFEE_L, a)
    # base rim on the raised right end
    bx, by = rot_pt(cx, cy, 132, 0, a)
    ellipse(bx, by, 20, 98, TEAL_D, a)
    ellipse(bx, by, 11, 84, TEAL, a)
    # COFFEE label along the band
    lx, ly = rot_pt(cx, cy, 14, 3, a)
    scale = 7
    draw_text(lx - text_width("COFFEE", scale) / 2,
              ly - 3 * scale, "COFFEE", scale, COFFEE, rot=a)
    # coffee streaming out of the mouth into the puddle
    sx, sy = rot_pt(cx, cy, -170, 52, a)
    polyline([(sx, sy), (sx - 30, sy + 40), (sx - 40, 916)], 38, COFFEE)
    polyline([(sx, sy), (sx - 30, sy + 40), (sx - 40, 916)], 19, COFFEE_L)
    # splash crown where the stream lands
    for dx, dy, r in ((-52, 906, 13), (-38, 888, 10), (-22, 904, 12)):
        ellipse(sx + dx, dy, r, r * 1.35, COFFEE)
    # drips
    for cx2, cy2, r in ((sx - 58, sy + 70, 9), (sx + 6, sy + 96, 7)):
        ellipse(cx2, cy2, r, r * 1.5, COFFEE)


def guilty_arm_and_paw():
    """Right arm stretched out, paw STILL clamped on the mug handle."""
    hx, hy = rot_pt(MUG_C[0], MUG_C[1], 62, -162, MUG_A)
    # grip the top-left of the loop so its opening stays fully visible
    gx, gy = rot_pt(hx, hy, -58, -58, MUG_A)
    capsule(548, 668, gx, gy, 92, INK)
    capsule(548, 668, gx, gy, 72, CAT)
    capsule(606, 646, 642, 616, 16, CAT_D)       # arm stripe
    # paw wrapped over the handle
    outlined_ellipse(gx, gy, 54, 47, CAT, ow=9, rot=MUG_A)
    for dx in (-32, 0, 32):                       # toe separations
        p0 = rot_pt(gx, gy, dx, -40, MUG_A)
        p1 = rot_pt(gx, gy, dx, -8, MUG_A)
        capsule(p0[0], p0[1], p1[0], p1[1], 6, INK)
    # coffee dripping off the guilty paw, clear of the handle opening
    for dx, dy, r in ((-46, 62, 9), (-18, 86, 11)):
        px, py = rot_pt(gx, gy, dx, dy, MUG_A)
        ellipse(px, py, r, r * 1.6, COFFEE)
    ellipse(gx - 38, gy + 24, 15, 11, COFFEE)     # wet paw stain


def caption():
    # speech bubble banner across the top
    rounded_rect(28, 26, 996, 172, 44, INK)
    rounded_rect(38, 36, 986, 162, 36, WHITE)
    # tail pointing down at the cat
    polygon([(318, 160), (402, 160), (352, 238)], INK)
    polygon([(330, 158), (390, 158), (352, 220)], WHITE)
    # the denial, in letters big enough for a thumbnail
    scale = 12
    parts = [("IT", INK), ("ATTACKED", RED), ("ME!", INK)]
    gap = 4 * scale
    total = sum(text_width(s, scale) for s, _ in parts) + gap * (len(parts) - 1)
    x = (W - total) / 2
    y = 54
    for s, c in parts:
        draw_text(x, y, s, scale, c)
        x += text_width(s, scale) + gap


def render():
    background()
    puddle_and_trail()
    coffee_beans()
    tail_and_body()
    ears()
    head()
    face()
    raised_paw()
    sweat()
    mug()
    guilty_arm_and_paw()
    # a fresh splatter on the chest, over everything feline
    for cx, cy, r in ((486, 736, 12), (516, 770, 8), (458, 776, 7)):
        ellipse(cx, cy, r, r * 0.85, COFFEE)
    caption()


# ------------------------------------------------------------------- PNG
def downsample():
    """Box-downsample the supersampled buffer to 1024x1024 RGB rows."""
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        base0 = (2 * y) * SW * 3
        base1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = base0 + 6 * x
            i1 = base1 + 6 * x
            j = 3 * x
            row[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3] + 2) >> 2
            row[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4] + 2) >> 2
            row[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    render()
    rows = downsample()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, rows)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, rows)
    print(f"wrote {out} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
