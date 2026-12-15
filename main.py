#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Draws one editorial cartoon: a golden retriever sitting proudly in the
middle of an exploded sofa cushion, white fluff everywhere, one paw raised
in a calm "stop" gesture, insisting the cushion started it.

Output: /output/entry.png (1024x1024), falling back to ./entry.png locally
when /output cannot be created.
"""

import glob
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

S = 3  # supersampling factor; everything is authored in 1024-space
W = 1024

INK = (38, 44, 54)
WALL = (255, 241, 205)
WALL_SHADE = (250, 226, 178)
FLOOR = (196, 128, 84)
FLOOR_DARK = (168, 104, 64)
RUG = (214, 84, 74)
RUG_DARK = (188, 64, 58)
SOFA = (20, 107, 107)
SOFA_LIGHT = (31, 132, 128)
SOFA_DARK = (13, 79, 84)
SOFA_DEEP = (9, 58, 66)
FLUFF = (255, 255, 255)
FLUFF_SHADE = (214, 230, 240)
FLUFF_LINE = (150, 178, 198)
GOLD = (232, 163, 61)
GOLD_LIGHT = (246, 190, 96)
GOLD_DARK = (198, 122, 38)
CREAM = (255, 238, 205)
NOSE = (52, 40, 44)
COLLAR = (214, 64, 58)
TAG = (250, 199, 64)
BURST = (255, 214, 110)


def sc(v):
    return v * S


def pts(points):
    return [(sc(x), sc(y)) for x, y in points]


def smooth_closed(points, samples=14):
    """Catmull-Rom spline through points, closed, for organic shapes."""
    out = []
    n = len(points)
    for i in range(n):
        p0 = points[(i - 1) % n]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                2 * p1[0]
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                2 * p1[1]
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    return out


def smooth_open(points, samples=16):
    padded = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * (
                2 * p1[0]
                + (-p0[0] + p2[0]) * t
                + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3
            )
            y = 0.5 * (
                2 * p1[1]
                + (-p0[1] + p2[1]) * t
                + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3
            )
            out.append((x, y))
    out.append(points[-1])
    return out


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, W * S), WALL)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def poly(self, points, fill, outline=INK, width=6):
        self.d.polygon(pts(points), fill=fill)
        if outline and width:
            self.d.line(
                pts(points + [points[0]]),
                fill=outline,
                width=sc(width),
                joint="curve",
            )

    def blob(self, points, fill, outline=INK, width=6):
        self.poly(smooth_closed(points), fill, outline, width)

    def ellipse(self, box, fill, outline=INK, width=6):
        b = [sc(v) for v in box]
        self.d.ellipse(b, fill=fill)
        if outline and width:
            self.d.ellipse(b, outline=outline, width=sc(width))

    def circle(self, x, y, r, fill, outline=INK, width=5):
        self.ellipse([x - r, y - r, x + r, y + r], fill, outline, width)

    def rrect(self, box, radius, fill, outline=INK, width=6):
        b = [sc(v) for v in box]
        self.d.rounded_rectangle(b, radius=sc(radius), fill=fill)
        if outline and width:
            self.d.rounded_rectangle(
                b, radius=sc(radius), outline=outline, width=sc(width)
            )

    def line(self, points, fill=INK, width=6, smooth=True):
        p = smooth_open(points) if smooth and len(points) > 2 else points
        self.d.line(pts(p), fill=fill, width=sc(width), joint="curve")
        for x, y in (p[0], p[-1]):
            self.circle(x, y, width / 2, fill, outline=None, width=0)

    def arc(self, box, start, end, fill=INK, width=6):
        self.d.arc([sc(v) for v in box], start, end, fill=fill, width=sc(width))

    def puff(self, x, y, r, shade=True):
        """One cottony fluff ball: overlapping lobes, pale blue underside."""
        lobes = [(-0.55, 0.18, 0.62), (0.0, -0.28, 0.78), (0.58, 0.16, 0.64),
                 (-0.22, 0.34, 0.66), (0.3, 0.36, 0.6)]
        for dx, dy, rr in lobes:
            self.circle(x + dx * r, y + dy * r + 4, rr * r,
                        FLUFF_SHADE, outline=FLUFF_LINE, width=3)
        for dx, dy, rr in lobes:
            self.circle(x + dx * r, y + dy * r, rr * r,
                        FLUFF, outline=FLUFF_LINE, width=3)
        self.circle(x - 0.15 * r, y - 0.3 * r, 0.42 * r,
                    FLUFF, outline=None, width=0)
        if shade:
            self.arc([x - 0.5 * r, y - 0.05 * r, x + 0.35 * r, y + 0.75 * r],
                     20, 150, fill=FLUFF_SHADE, width=4)

    def font(self, size):
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        ]
        candidates += sorted(glob.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf",
                                       recursive=True))
        candidates += sorted(glob.glob("/usr/share/fonts/**/*Sans*Bold*.ttf",
                                       recursive=True))
        for path in candidates:
            if os.path.exists(path):
                return ImageFont.truetype(path, sc(size))
        return ImageFont.load_default()

    def text(self, xy, s, size, fill=INK, anchor="mm"):
        self.d.text((sc(xy[0]), sc(xy[1])), s, font=self.font(size),
                    fill=fill, anchor=anchor)


def draw_room(c):
    # wall with a soft vignette band and wainscot line
    c.d.rectangle([0, 0, sc(W), sc(858)], fill=WALL)
    c.d.rectangle([0, sc(800), sc(W), sc(858)], fill=WALL_SHADE)
    c.line([(0, 800), (W, 800)], fill=(224, 196, 150), width=5, smooth=False)
    # floor planks
    c.d.rectangle([0, sc(858), sc(W), sc(W)], fill=FLOOR)
    for y in (892, 928, 966, 1002):
        c.line([(0, y), (W, y)], fill=FLOOR_DARK, width=4, smooth=False)
    for x, y in ((180, 858), (520, 892), (840, 858), (330, 928),
                 (700, 966), (120, 966), (920, 928)):
        c.line([(x, y), (x, y + 34)], fill=FLOOR_DARK, width=4, smooth=False)
    # rug under the sofa, already losing the fight to the fluff
    c.ellipse([70, 848, 954, 1010], RUG, outline=RUG_DARK, width=6)
    c.ellipse([130, 872, 894, 990], None, outline=(238, 150, 130), width=5)
    # crooked picture: the dog as an angel, halo and all (Exhibit A for him)
    c.poly([(838, 66), (972, 92), (952, 226), (818, 200)],
           (255, 250, 235), width=7)
    c.poly([(856, 88), (952, 106), (938, 204), (842, 186)],
           (196, 226, 232), width=4)
    c.circle(897, 150, 30, GOLD, width=5)
    c.ellipse([862, 122, 884, 172], GOLD_DARK, width=4)
    c.ellipse([912, 122, 934, 172], GOLD_DARK, width=4)
    c.circle(885, 144, 4, INK, outline=None, width=0)
    c.circle(909, 144, 4, INK, outline=None, width=0)
    c.ellipse([884, 152, 910, 174], CREAM, outline=None, width=0)
    c.circle(897, 160, 6, NOSE, outline=None, width=0)
    c.arc([862, 96, 932, 122], 180, 360, fill=TAG, width=7)


def draw_burst(c):
    # pale sunburst behind the dog: the cushion's last moment, frozen
    cx, cy = 512, 590
    for i in range(18):
        a = math.radians(i * 20 + 6)
        if math.sin(a) > 0.45:
            continue  # rays belong behind the sofa, never across the rug
        r1, r2 = 250, 470 if i % 2 == 0 else 410
        spread = math.radians(6.5)
        p = [
            (cx + r1 * math.cos(a - spread), cy + r1 * math.sin(a - spread)),
            (cx + r2 * math.cos(a), cy + r2 * math.sin(a)),
            (cx + r1 * math.cos(a + spread), cy + r1 * math.sin(a + spread)),
        ]
        c.poly(p, BURST + (120,), outline=None, width=0)


def draw_sofa(c):
    # legs
    for x in (150, 830):
        c.poly([(x, 838), (x + 34, 838), (x + 26, 884), (x + 6, 884)],
               (92, 58, 40), width=5)
    # back
    c.rrect([104, 372, 920, 720], 64, SOFA, width=8)
    # intact left back cushion, smugly untouched
    c.rrect([150, 408, 452, 668], 46, SOFA_LIGHT, width=7)
    c.rrect([178, 434, 424, 642], 36, None, outline=SOFA_DARK, width=4)
    for x, y in ((300, 538),):
        c.circle(x, y, 10, SOFA_DARK, outline=None, width=0)
    # right back cushion: burst open, cover flaps peeled back. The hole
    # sits high and wide so it reads even behind the raised paw.
    c.rrect([572, 408, 874, 668], 46, SOFA_LIGHT, width=7)
    hole = [(652, 452), (722, 424), (768, 472), (834, 446), (852, 530),
            (800, 578), (836, 628), (744, 638), (706, 596), (650, 624),
            (634, 548), (612, 500)]
    c.poly(hole, SOFA_DEEP, width=6)
    flap = [(652, 452), (722, 424), (734, 492), (680, 532), (634, 500)]
    c.poly(flap, SOFA, width=5)
    flap2 = [(800, 578), (836, 628), (744, 638), (752, 578)]
    c.poly(flap2, SOFA_DARK, width=5)
    # pale inner lining showing along the torn edge
    c.line([(722, 424), (768, 472), (834, 446)], fill=CREAM, width=6)
    c.line([(852, 530), (800, 578)], fill=CREAM, width=6)
    # stuffing spilling from the hole, sparse enough that the dark
    # burst cavity itself stays readable
    for x, y, r in ((782, 548, 40), (720, 592, 34), (820, 492, 26)):
        c.puff(x, y, r)
    # seat base
    c.rrect([120, 664, 904, 852], 44, SOFA, width=8)
    c.line([(150, 716), (874, 716)], fill=SOFA_DARK, width=5)
    # torn seat cushion: two fabric halves ripped apart under the dog
    left_half = [(176, 700), (404, 688), (452, 726), (414, 748), (458, 776),
                 (402, 800), (190, 806), (162, 752)]
    c.poly(left_half, SOFA_LIGHT, width=6)
    right_half = [(848, 700), (620, 688), (572, 726), (612, 750),
                  (566, 778), (624, 802), (836, 806), (862, 752)]
    c.poly(right_half, SOFA_LIGHT, width=6)
    # ripped stitching along the tear
    rng = random.Random(7)
    for x in range(430, 610, 26):
        y = 742 + rng.randint(-16, 16)
        c.line([(x, y), (x + rng.randint(-14, 14), y + rng.randint(10, 26))],
               fill=CREAM, width=4)
    # arms
    c.rrect([66, 520, 226, 842], 58, SOFA, width=8)
    c.rrect([798, 520, 958, 842], 58, SOFA, width=8)
    c.ellipse([84, 512, 216, 592], SOFA_LIGHT, width=6)
    c.ellipse([808, 512, 940, 592], SOFA_LIGHT, width=6)
    # a torn cushion cover draped over the left arm, jagged seam and all:
    # Exhibit B, and he has never seen it before in his life
    cover = [(92, 528), (196, 500), (238, 560), (204, 600), (240, 646),
             (196, 700), (214, 762), (150, 788), (104, 724), (128, 656),
             (88, 606)]
    c.poly(cover, (46, 150, 142), width=6)
    c.line([(196, 500), (238, 560), (204, 600), (240, 646), (196, 700)],
           fill=CREAM, width=6)
    for x, y in ((150, 580), (168, 660), (140, 720)):
        c.line([(x, y), (x + 26, y + 8)], fill=SOFA_LIGHT, width=5)
    c.puff(168, 540, 34)
    c.puff(196, 742, 30)


def draw_fluff_field(c, rng):
    # eruption mound the dog is planted in
    mound = [(250, 806), (300, 726), (410, 776), (470, 712), (560, 768),
             (640, 710), (720, 776), (790, 742), (806, 820), (640, 856),
             (380, 856)]
    c.blob(mound, FLUFF, outline=FLUFF_LINE, width=5)
    for x, y, r in ((330, 780, 52), (452, 800, 60), (580, 796, 58),
                    (700, 782, 54), (512, 826, 62), (262, 818, 40),
                    (768, 818, 42)):
        c.puff(x, y, r)
    # drifts on the arms and seat corners
    for x, y, r in ((146, 540, 40), (876, 536, 44), (210, 668, 36),
                    (820, 664, 38), (300, 690, 30), (724, 690, 32)):
        c.puff(x, y, r)
    # airborne fluff, still settling
    for x, y, r in ((150, 330, 30), (238, 250, 24), (806, 300, 32),
                    (884, 402, 26), (700, 216, 22), (316, 168, 20),
                    (120, 470, 26), (922, 620, 24), (96, 640, 22)):
        c.puff(x, y, r)
    # floor drifts + a paw-print trail leading straight to the suspect
    for x, y, r in ((170, 920, 46), (860, 926, 50), (330, 962, 40),
                    (690, 966, 44), (512, 950, 36)):
        c.puff(x, y, r)
    for x, y, a in ((300, 936, -18), (392, 916, 14), (478, 940, -12),
                    (640, 918, 16), (728, 940, -14)):
        c.ellipse([x - 18, y - 13, x + 18, y + 13], (255, 246, 230),
                  outline=(170, 90, 70), width=3)
        for dx in (-17, 0, 17):
            c.circle(x + dx, y - 21, 7, (255, 246, 230),
                     outline=(170, 90, 70), width=3)
    # the squeaky bone, abandoned on the rug mid-crime
    c.line([(812, 952), (884, 924)], fill=(240, 120, 90), width=22)
    for x, y in ((806, 938), (814, 966), (884, 910), (892, 938)):
        c.circle(x, y, 16, (240, 120, 90), width=4)
    # scattered singles
    for _ in range(46):
        x = rng.randint(60, 964)
        y = rng.randint(190, 990)
        if 360 < x < 664 and 210 < y < 830:
            continue  # keep the dog clean-ish; he has a wig for that
        c.puff(x, y, rng.randint(9, 20), shade=False)


def draw_dog(c):
    # tail, wagging hard enough to need motion arcs (guilty? never)
    c.blob([(640, 760), (760, 800), (846, 756), (852, 706), (770, 726),
            (690, 700)], GOLD, width=7)
    c.blob([(790, 748), (846, 756), (852, 706), (806, 718)], CREAM, width=5)
    c.arc([760, 612, 916, 752], -58, 6, fill=INK, width=6)
    c.arc([736, 592, 940, 768], -54, 2, fill=INK, width=5)

    # haunches
    c.blob([(352, 640), (300, 730), (318, 822), (430, 842), (462, 760),
            (438, 660)], GOLD, width=7)
    c.blob([(672, 640), (724, 730), (706, 822), (594, 842), (562, 760),
            (586, 660)], GOLD, width=7)
    # hind paws planted wide, owning the whole cushion
    for cx in (368, 656):
        c.ellipse([cx - 62, 796, cx + 62, 852], GOLD_LIGHT, width=6)
        for dx in (-28, 0, 28):
            c.line([(cx + dx, 820), (cx + dx, 844)], width=4)

    # torso: chest out, utterly unbothered
    c.blob([(512, 428), (624, 470), (656, 620), (620, 790), (512, 828),
            (404, 790), (368, 620), (400, 470)], GOLD, width=8)
    # cream chest bib with a soft scalloped feathered edge
    bib = [(512, 452), (566, 514), (540, 556), (572, 606), (532, 648),
           (554, 702), (512, 764), (470, 702), (492, 648), (452, 606),
           (484, 556), (458, 514)]
    c.blob(bib, CREAM, outline=GOLD_DARK, width=4)
    # belly shading strokes
    for x, y in ((424, 560), (416, 640), (600, 560), (608, 640)):
        c.line([(x, y), (x + (14 if x < 512 else -14), y + 42)],
               fill=GOLD_DARK, width=5)

    # straight front leg (viewer left), paw pinning a torn fabric scrap
    c.blob([(438, 600), (492, 600), (490, 792), (440, 792)], GOLD, width=7)
    c.poly([(398, 806), (470, 782), (520, 818), (452, 848), (404, 838)],
           SOFA_DARK, width=5)
    c.ellipse([414, 776, 516, 830], GOLD_LIGHT, width=6)
    for dx in (-26, 2, 30):
        c.line([(465 + dx, 800), (465 + dx, 824)], width=4)

    # raised front leg (viewer right): the universal "talk to the paw"
    c.blob([(560, 596), (636, 640), (700, 612), (716, 552), (664, 520),
            (592, 548)], GOLD, width=7)
    # paw pad facing the viewer
    c.ellipse([664, 448, 764, 566], GOLD_LIGHT, width=7)
    c.ellipse([692, 502, 736, 544], (226, 140, 120), width=4)
    for x, y in ((688, 478), (714, 464), (740, 478)):
        c.ellipse([x - 13, y - 16, x + 13, y + 16], (226, 140, 120), width=4)
    # denial motion ticks by the paw
    for (x1, y1, x2, y2) in ((776, 452, 806, 430), (788, 506, 824, 506),
                             (776, 558, 806, 582)):
        c.line([(x1, y1), (x2, y2)], width=7)

    # ears: retriever-length, floppy and feathered, fluff stuck to one
    c.blob([(404, 262), (344, 302), (340, 424), (378, 492), (424, 462),
            (430, 360)], GOLD_DARK, width=7)
    c.blob([(620, 262), (680, 302), (684, 424), (646, 492), (600, 462),
            (594, 360)], GOLD_DARK, width=7)
    for x, y in ((372, 372), (652, 372)):
        c.line([(x, y - 56), (x + (10 if x < 512 else -10), y + 62)],
               fill=(166, 96, 28), width=5)
        c.line([(x + (22 if x < 512 else -22), y - 30),
                (x + (28 if x < 512 else -28), y + 44)],
               fill=(166, 96, 28), width=4)

    # head held high
    c.blob([(512, 196), (622, 232), (648, 344), (600, 452), (512, 482),
            (424, 452), (376, 344), (402, 232)], GOLD, width=8)
    c.ellipse([424, 226, 600, 330], GOLD_LIGHT, outline=None, width=0)
    # muzzle
    c.blob([(512, 336), (588, 366), (592, 436), (512, 472), (432, 436),
            (436, 366)], CREAM, width=5)
    # nose, chin up
    c.blob([(512, 352), (552, 366), (544, 400), (512, 412), (480, 400),
            (472, 366)], NOSE, width=5)
    c.ellipse([492, 362, 516, 378], (255, 255, 255), outline=None, width=0)
    c.line([(512, 410), (512, 424)], width=5)
    # smug asymmetric smirk, lifted on one side: he knows, and knows we know
    c.line([(512, 424), (480, 444), (450, 442)], width=7)
    c.line([(512, 424), (548, 438), (576, 420)], width=7)
    c.circle(574, 428, 6, INK, outline=None, width=0)
    # a tuft of fluff in the corner of his mouth. Never seen it before.
    c.puff(588, 446, 20)
    # fluff beard under the chin
    c.puff(466, 476, 24)
    c.puff(544, 480, 22)

    # eyes: calm half-lidded crescents, gaze drifting up and away from
    # the evidence, the picture of a dog with nothing to hide
    for cx in (452, 572):
        c.ellipse([cx - 31, 288, cx + 31, 342], (255, 255, 255), width=5)
        c.circle(cx - 13, 310, 13, INK, outline=None, width=0)
        c.circle(cx - 17, 304, 4, (255, 255, 255), outline=None, width=0)
        # soft curved lid, not an angry straight brow-line
        c.poly([(cx - 33, 302), (cx - 16, 288), (cx + 16, 288),
                (cx + 33, 302), (cx + 30, 278), (cx - 30, 278)],
               GOLD, outline=None, width=0)
        c.arc([cx - 33, 274, cx + 33, 330], 18, 162, width=7)
        # the smug lid line itself, resting across the top of the eye
        c.arc([cx - 34, 282, cx + 34, 338], 205, 335, width=6)
    # no brows: the fluff wig covers his forehead, which is exactly
    # how he likes it
    # cheek blush of pure innocence
    c.ellipse([398, 372, 448, 402], (244, 164, 120), outline=None, width=0)
    c.ellipse([576, 372, 626, 402], (244, 164, 120), outline=None, width=0)

    # collar + tag, freshly polished for the press conference: a curved
    # band hugging the neck, mostly hidden by chin fluff
    c.blob([(438, 458), (512, 486), (586, 458), (578, 498), (512, 522),
            (446, 498)], COLLAR, width=6)
    c.circle(512, 532, 23, TAG, width=5)
    c.text((512, 534), "?", 30)

    # the fluff wig: a modest white toupee he claims is natural
    for x, y, r in ((512, 208, 42), (448, 224, 32), (578, 224, 32),
                    (480, 192, 30), (546, 192, 30)):
        c.puff(x, y, r)
    c.puff(366, 462, 24)   # stuck to the ear
    c.puff(452, 812, 24)   # on the pinning paw
    c.puff(700, 560, 20)   # on the raised wrist


def draw_bubble(c):
    # speech bubble; the tail curves down to beside his cheek, clear of
    # the wig and nowhere near an eye
    c.rrect([52, 30, 686, 182], 50, FLUFF, width=8)
    tail = [(592, 170), (640, 288), (672, 182)]
    c.poly(tail, FLUFF, outline=None, width=0)
    c.line([(596, 174), (640, 286)], width=6)
    c.line([(640, 286), (668, 188)], width=6)
    c.text((369, 80), "THE CUSHION", 64)
    c.text((369, 142), "STARTED IT.", 64)


def main():
    rng = random.Random(20261215)
    c = Canvas()
    draw_room(c)
    draw_burst(c)
    draw_sofa(c)
    draw_fluff_field(c, rng)
    draw_dog(c)
    # a few foreground puffs overlapping paws so he sits IN the fluff
    for x, y, r in ((386, 838, 38), (640, 842, 40), (512, 856, 34)):
        c.puff(x, y, r)
    draw_bubble(c)

    img = c.img.resize((W, W), Image.LANCZOS)
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        img.save(out, optimize=True)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        img.save(out, optimize=True)
    print(out, img.size, os.path.getsize(out))


if __name__ == "__main__":
    main()
