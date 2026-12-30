"""주인 스킬의 편집 가능한 원화. 저장소 루트에서 실행한다.

python tools/draw-keeper-skills.py [스킬 id ...]
경로와 색면을 768px에서 그리고 게임 크기로 직접 줄인다.
"""

import argparse
import math as M
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path("art/battle")
TAU = M.tau
ids = [
    "wound",
    "drain",
    "glare",
    "opening",
    "brace",
    "thorns",
    "soup",
    "expose",
    "dispirit",
    "whirl",
    "flurry",
    "charge",
    "breathe",
    "will",
    "shadow",
    "cliff",
]
badges = {
    "drain": "drained",
    "brace": "braced",
    "thorns": "thorned",
    "wound": "bleeding",
    "glare": "glared",
    "expose": "exposed",
    "opening": "opened",
}
pal = {
    "red": ["361e2b", "70293e", "bb3644", "ef5559", "ff9c7a", "ffdfad"],
    "sea": ["172c40", "204667", "27759a", "42b1cf", "8ee9ea", "dbfff0"],
    "gold": ["3c2931", "79442d", "ba702d", "efa740", "ffdd75", "fff6c8"],
    "jade": ["1d332e", "265441", "428557", "79b858", "b8db79", "f5efac"],
    "ice": ["1c2c4a", "344d71", "568ab0", "75c3da", "abf1ed", "efffee"],
    "violet": ["29203b", "4c345d", "775295", "b179c2", "e7b6ed", "fff1fa"],
    "earth": ["30252a", "4e3736", "795140", "ad7853", "d8a673", "ffdd9f"],
    "iron": ["202634", "3d4456", "667184", "97a8b3", "c7d8cf", "f5f3cd"],
    "fire": ["411d35", "852b32", "c34b2a", "f67c31", "ffbf4e", "fff3a6"],
    "chalk": ["282d40", "47465b", "777d8b", "afb9be", "dee7d9", "fff8df"],
}
pal = {k: ["#350b0f"] + ["#" + v for v in row[1:]] for k, row in pal.items()}
theme = dict(
    zip(
        ids,
        [
            "red",
            "sea",
            "fire",
            "ice",
            "earth",
            "jade",
            "fire",
            "chalk",
            "violet",
            "ice",
            "red",
            "gold",
            "sea",
            "fire",
            "violet",
            "red",
        ],
    )
)


# Coordinates describe paths, not a low-resolution raster. Rasterize those paths at master size.
class MasterDraw:
    def __init__(self, im, unit):
        self.draw = ImageDraw.Draw(im)
        self.unit = unit

    def points(self, points):
        return [(round(x * self.unit), round(y * self.unit)) for x, y in points]

    def line(self, points, fill, width=1, joint="curve"):
        self.draw.line(
            self.points(points), fill=fill, width=max(1, round(width * self.unit)), joint=joint
        )

    def polygon(self, points, fill):
        self.draw.polygon(self.points(points), fill=fill)

    def ellipse(self, box, fill, outline=None, width=1):
        self.draw.ellipse(
            tuple(round(v * self.unit) for v in box),
            fill,
            outline,
            width=max(1, round(self.unit * width)),
        )


def arc(x, y, rx, ry, a, b, n=35):
    return [
        (x + rx * M.cos(a + (b - a) * i / n), y + ry * M.sin(a + (b - a) * i / n)) for i in range(n + 1)
    ]


def star(d, x, y, r, col):
    d.polygon(
        [
            (x, y - r),
            (x + r * 0.24, y - r * 0.23),
            (x + r, y),
            (x + r * 0.24, y + r * 0.23),
            (x, y + r),
            (x - r * 0.24, y + r * 0.23),
            (x - r, y),
            (x - r * 0.24, y - r * 0.23),
        ],
        fill=col,
    )


class Pen:
    def __init__(self, im, colors, unit=1):
        self.d = MasterDraw(im, unit)
        self.p = colors

    def line(self, points, col, w=1):
        self.d.line(points, fill=col, width=max(0.6, w), joint="curve")

    def poly(self, points, col, edge=None):
        a = points
        self.d.polygon(a, fill=col)
        if edge:
            self.d.line(a + [a[0]], fill=edge, width=1, joint="curve")

    def ell(self, x, y, rx, ry, col, edge=None, w=1):
        self.d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=col, outline=edge, width=w)

    def stroke(self, points, w=3, colors=None):
        p = colors or self.p
        self.line(points, p[0], w + 2)
        self.line(points, p[3], w)
        self.line(points, p[5], max(1, w // 3))

    def shard(self, x, y, rx, ry, angle=0, colors=None):
        p = colors or self.p
        dx = M.cos(angle) * rx
        dy = M.sin(angle) * rx
        nx = -M.sin(angle) * ry
        ny = M.cos(angle) * ry
        self.poly([(x - dx, y - dy), (x + nx, y + ny), (x + dx, y + dy), (x - nx, y - ny)], p[2], p[0])
        self.poly(
            [
                (x - dx * 0.82, y - dy * 0.82),
                (x - nx * 0.7, y - ny * 0.7),
                (x + dx * 0.82, y + dy * 0.82),
            ],
            p[4],
        )

    def slash(self, x, y, dx, dy, bend, width, colors=None):
        p = colors or self.p
        n = M.hypot(dx, dy)
        nx, ny = -dy / n, dx / n

        def curve(u):
            return (x + dx * u + nx * bend * M.sin(M.pi * u), y + dy * u + ny * bend * M.sin(M.pi * u))

        a = [curve(i / 18) for i in range(19)]
        b = [
            (a[i][0] - nx * width * M.sin(i * M.pi / 18), a[i][1] - ny * width * M.sin(i * M.pi / 18))
            for i in range(19)
        ]
        self.poly(a + b[::-1], p[3], p[0])
        self.line(a[2:-2], p[5])

    def flame(self, x, y, r, colors=None):
        p = colors or self.p

        def shape(scale, c):
            self.poly(
                [
                    (x + a * r * scale, y + b * r * scale)
                    for a, b in [
                        (-0.7, 0.42),
                        (-0.88, -0.03),
                        (-0.68, -0.53),
                        (-0.57, -0.24),
                        (-0.15, -0.78),
                        (-0.09, -1.29),
                        (0.28, -1.02),
                        (0.4, -0.53),
                        (0.66, -0.88),
                        (0.82, -0.28),
                        (0.68, 0.24),
                        (0.4, 0.57),
                        (-0.24, 0.63),
                    ]
                ],
                c,
            )

        shape(1, p[0])
        shape(0.90, p[2])
        shape(0.66, p[3])
        shape(0.37, p[5])


def glyph(id, lv):
    im = Image.new("RGBA", (768, 768))
    p = pal[theme[id]]
    g = Pen(im, p, 12)
    d = g.d
    L = lv
    if id == "wound":
        g.poly(
            [
                (8, 43),
                (25, 24),
                (24, 30),
                (41, 14),
                (36, 25),
                (55, 13),
                (38, 35),
                (40, 30),
                (17, 50),
                (23, 40),
            ],
            p[1],
            p[0],
        )
        g.slash(10, 47, 45, -34, 3, 4)
        for k in range(1, L):
            g.slash(12 + k * 5, 49 - k % 2 * 5, 19 - k, -15 - k * 2, 1.3, 2.2)
        if L >= 3:
            g.line([(29, 32), (31, 23), (36, 20)], p[4], 2)
    elif id == "drain":
        skin = pal["earth"]
        g.poly(
            [
                (6, 40),
                (11, 36),
                (19, 37),
                (25, 32),
                (29, 33),
                (26, 38),
                (37, 32),
                (39, 34),
                (30, 42),
                (21, 46),
                (14, 50),
                (6, 46),
            ],
            skin[3],
            skin[0],
        )
        g.line([(11, 38), (20, 40), (26, 36)], skin[5], 2)
        for k in range(1 + L):
            points = [
                (18 + 36 * t, 36 - 17 * t + (3 + k * 0.5) * M.sin(TAU * t + k * 1.32))
                for t in [i / 24 for i in range(25)]
            ]
            g.stroke(points, 2 if k == 0 else 1)
        g.ell(49, 19, 5 + L * 0.55, 5 + L * 0.55, p[2], p[0])
        g.ell(47, 17, 2, 2, p[5])
        for k in range(L - 1):
            g.shard(23 + 6 * k, 32 - 3 * k, 3, 2, -0.45)
    elif id == "glare":
        if L >= 2:
            for k in range(L):
                g.flame(14 + k * (35 / max(1, L - 1)), 24 - (k % 2) * 2, 3 + L + k % 3)
        g.poly(
            [(5, 30), (14, 22), (29, 19), (45, 22), (58, 30), (48, 39), (32, 44), (17, 40)], p[1], p[0]
        )
        g.poly(
            [(9, 31), (20, 26), (32, 25), (49, 29), (54, 31), (45, 35), (31, 40), (18, 36)],
            "#f6ddb3",
            p[0],
        )
        g.ell(32, 32, 8 + L * 0.42, 8, p[3], p[0])
        g.poly([(32, 24), (35, 31), (32, 40), (30, 32)], p[0])
        g.ell(29, 28, 2, 2, p[5])
        g.stroke([(7, 24), (21, 22), (32, 27), (49, 22), (56, 24)], 2)
    elif id == "opening":
        rock = pal["iron"]
        g.poly(
            [
                (28, 13),
                (39, 9),
                (50, 14),
                (46, 22),
                (40, 26),
                (40, 34),
                (33, 39),
                (35, 29),
                (31, 25),
                (35, 19),
            ],
            rock[2],
            rock[0],
        )
        g.poly([(43, 31), (53, 21), (56, 28), (51, 41), (43, 47), (35, 46), (39, 39)], rock[3], rock[0])
        g.line([(39, 12), (36, 19), (40, 23), (36, 28)], rock[5])
        g.poly([(12, 45), (17, 38), (51, 12), (29, 36), (19, 43)], p[3], p[0])
        g.line([(18, 39), (48, 15)], p[5], 2)
        g.stroke([(8, 48), (17, 40)], 4, pal["gold"])
        g.stroke([(12, 35), (23, 46)], 3, pal["gold"])
        for k in range(L - 1):
            g.shard(43 + (k % 2) * 7, 14 + 8 * k, 3, 1.5, -0.9)
    elif id == "brace":
        g.poly(
            [(4, 47), (12, 42), (43, 42), (57, 45), (59, 49), (54, 53), (9, 53)], pal["iron"][2], p[0]
        )
        for cx, yy in [(20, 1), (40, -3)]:
            g.poly(
                [
                    (cx - 6, 19 + yy),
                    (cx + 6, 19 + yy),
                    (cx + 4, 37 + yy),
                    (cx + 10, 40 + yy),
                    (cx + 10, 45 + yy),
                    (cx + 5, 47 + yy),
                    (cx - 8, 46 + yy),
                    (cx - 8, 39 + yy),
                    (cx - 5, 35 + yy),
                ],
                p[2],
                p[0],
            )
            g.poly(
                [(cx - 6, 20 + yy), (cx + 5, 20 + yy), (cx + 5, 25 + yy), (cx - 5, 26 + yy)], p[4], p[0]
            )
            for k in range(min(L, 3)):
                g.line([(cx - 4, 29 + yy + k * 3), (cx + 3, 27 + yy + k * 3)], p[4])
        g.line([(9, 49), (22, 48), (29, 52), (33, 49), (50, 48)], p[0], 2)
        for k in range(L - 1):
            g.shard(8 + 15 * k, 41 - (k % 2) * 4, 4 + k * 0.4, 2, -1.3, pal["iron"])
    elif id == "thorns":
        g.stroke(arc(32, 33, 18, 15, -2.85, 2.98), 5)
        g.line(arc(32, 32, 17, 14, -2.85, 2.94), p[4], 2)
        for k in range(4 + L * 2):
            a = k * TAU / (4 + L * 2)
            x = 32 + 18 * M.cos(a)
            y = 33 + 15 * M.sin(a)
            h = 3 + L * 1.2
            q = pal["gold"] if L >= 3 and (k + L) % 3 != 0 else p
            g.poly(
                [
                    (x - 3 * M.sin(a), y + 3 * M.cos(a)),
                    (x + h * M.cos(a + 0.26), y + h * M.sin(a + 0.26)),
                    (x + 3 * M.sin(a), y - 3 * M.cos(a)),
                ],
                q[4],
                q[0],
            )
        if L >= 3:
            g.poly(
                [(21, 31), (26, 26), (32, 30), (39, 25), (44, 31), (40, 43), (32, 47), (24, 41)],
                pal["gold"][3],
                p[0],
            )
            g.line([(26, 31), (32, 36), (38, 30)], pal["gold"][5], 2)
    elif id == "soup":
        ceramic = pal["earth"]
        g.ell(32, 48, 12, 3, ceramic[1], ceramic[0])
        g.poly(
            [(11, 29), (53, 29), (51, 39), (45, 46), (36, 49), (26, 49), (18, 45), (13, 39)],
            ceramic[2],
            ceramic[0],
        )
        g.line([(14, 33), (20, 40), (27, 42)], ceramic[4], 3)
        g.ell(32, 30, 21, 7, ceramic[3], ceramic[0], 2)
        g.ell(32, 29, 17, 4, p[3], p[1])
        g.line([(20, 28), (30, 26), (39, 27)], p[5], 2)
        for k in range(L):
            g.line(
                [
                    (18 + 6 * k, 25),
                    (19 + 6 * k, 21),
                    (16 + 6 * k, 18),
                    (16 + 6 * k, 15),
                    (19 + 6 * k, 12 - k % 2 * 3),
                ],
                "#f7e8bb",
                1 + k % 2,
            )
        for k in range(max(0, L - 1)):
            g.ell(22 + 6 * k, 29 + (k % 2), 2, 1, pal["jade"][3] if k % 2 else p[1])
        if L >= 3:
            for x in [9, 54]:
                g.ell(x, 32, 5, 3, None, ceramic[1], 2)
    elif id == "expose":
        g.stroke(arc(31, 32, 16 + L * 0.6, 15 + L * 0.6, -1.3, 4.63), 3)
        if L >= 2:
            g.stroke(arc(31, 32, 10, 10, 0.35, 6.2), 2)
        g.ell(31, 32, 2 + L / 2, 2 + L / 2, pal["fire"][4], p[0])
        for k in range(min(4, L)):
            a = k * M.pi / 2
            g.stroke(
                [
                    (31 + 14 * M.cos(a), 32 + 14 * M.sin(a)),
                    (31 + (21 + L) * M.cos(a), 32 + (21 + L) * M.sin(a)),
                ],
                2,
                pal["gold"],
            )
        if L < 4:
            g.shard(49, 46, 6, 2, -0.8)
    elif id == "dispirit":
        g.stroke([(17, 51), (24, 13)], 3, pal["earth"])
        g.ell(25, 11, 2, 2, pal["gold"][4])
        g.poly(
            [
                (24, 15),
                (33, 13),
                (44, 19),
                (53, 16),
                (46, 26),
                (49, 30),
                (40, 29),
                (36, 34),
                (30, 28),
                (21, 28),
            ],
            p[2],
            p[0],
        )
        g.line([(25, 16), (33, 15), (43, 21)], p[4], 2)
        g.line([(35, 16), (33, 21), (38, 24), (34, 31)], p[5], 2)
        if L >= 2:
            q = pal["gold"]
            g.poly(
                [(29, 21), (29, 14), (34, 17), (37, 10), (40, 17), (46, 12), (43, 22), (36, 24)],
                q[3],
                q[0],
            )
            g.line([(35, 12), (38, 17), (35, 21)], p[0], 2)
        for k in range(L - 1):
            g.shard(43 + k % 2 * 7, 34 + k * 3, 3, 1.7, 0.4 + k * 0.5)
    elif id == "whirl":
        for k in range(2 + L):
            a = k * TAU / (2 + L)
            r = 20 + k % 2 * 3
            ring = arc(32, 31, r, r * 0.73, a, a + 2.4)
            g.poly(ring + arc(32, 31, r - 6, r * 0.73 - 5, a + 2.15, a + 0.22), p[2 + k % 2], p[0])
            g.line(ring[4:22], p[5])
        g.shard(32, 31, 8, 2, -0.7, pal["iron"])
    elif id == "flurry":
        for k in range(5):
            x = 9 + k * 5
            y = 40 + k * 2
            g.slash(x, y, 22 + k % 2 * 5, -24 - k % 3 * 3, (k - 2) * 1.5, 1.6 + 0.35 * L)
        for k in range(L - 1):
            g.shard(13 + 8 * k, 39 - 4 * k, 3, 1.2, -0.85, pal["gold"])
    elif id == "charge":
        hand = pal["earth"]
        g.poly(
            [
                (18, 29),
                (16, 22),
                (18, 18),
                (23, 18),
                (24, 15),
                (29, 15),
                (32, 13),
                (37, 14),
                (39, 17),
                (43, 17),
                (46, 21),
                (44, 31),
                (40, 36),
                (39, 46),
                (24, 49),
                (21, 40),
                (15, 36),
                (13, 31),
                (14, 27),
            ],
            hand[3],
            hand[0],
        )
        for k in range(4):
            x = 18 + 7 * k
            y = 18 - abs(1.5 - abs(k - 1.5)) * 2
            g.poly(
                [(x, y), (x + 4, y - 1), (x + 6, y + 2), (x + 4, y + 11), (x, y + 12), (x - 2, y + 6)],
                hand[4],
                hand[0],
            )
            g.line([(x, y + 1), (x + 3, y)], hand[5])
        g.poly([(14, 27), (19, 25), (28, 32), (26, 36), (21, 34), (19, 39), (15, 36)], hand[4], hand[0])
        g.stroke([(22, 42), (40, 39)], 4)
        for k in range(1 + L):
            a = k * 2.18
            g.stroke(arc(31, 29, 22 + k % 2 * 3, 15, a, a + 0.74), 1 + k % 2)
    elif id == "breathe":
        for k in range(1 + L):
            rx = 10 + k * (13 / L)
            ry = rx * 0.47
            y = 37 - k * (12 / L)
            g.stroke(arc(32, y, rx, ry, -2.3, 3.37 + k * 0.1), 2)
        g.slash(12, 46, 34, -29, -10, 3)
        if L >= 3:
            star(d, 44, 16, 3, p[5])
    elif id == "will":
        g.poly(
            [(11, 23), (21, 17), (32, 22), (43, 17), (54, 23), (49, 41), (32, 51), (16, 40)],
            pal["iron"][2],
            p[0],
        )
        g.line([(13, 24), (21, 20), (31, 25)], pal["iron"][4], 2)
        g.line([(19, 37), (31, 46), (46, 36)], pal["iron"][1], 3)
        g.flame(32, 31, 11 + L * 0.9)
        for k in range(L - 1):
            g.flame(17 + k * 9, 25 - (k % 2) * 9, 2.4)
    elif id == "shadow":
        for k in range(min(3, 1 + (L + 1) // 2)):
            x = 39 + 4 * k
            y = 24 - 4 * k
            g.ell(x, y, 5, 6, p[1 + k % 2], p[0])
            g.poly(
                [
                    (x - 6, y + 5),
                    (x + 6, y + 5),
                    (x + 9, y + 15),
                    (x + 5, y + 24),
                    (x, y + 21),
                    (x - 6, y + 25),
                    (x - 11, y + 15),
                ],
                p[2],
                p[0],
            )
        g.ell(24, 23, 7, 8, p[3], p[0])
        g.poly(
            [(17, 30), (27, 30), (33, 35), (35, 48), (27, 45), (22, 50), (13, 47), (16, 37), (11, 39)],
            p[3],
            p[0],
        )
        g.line([(18, 21), (23, 17), (27, 18)], p[5], 2)
        g.line([(18, 32), (23, 34), (20, 41)], p[4], 2)
        for k in range(L - 1):
            g.line([(43 + k * 2, 35 + k * 2), (41 + k, 42 + k)], p[4])
    elif id == "cliff":
        q = pal["iron"]
        g.poly(
            [
                (5, 35),
                (18, 29),
                (26, 30),
                (33, 36),
                (37, 34),
                (44, 35),
                (34, 45),
                (29, 44),
                (25, 52),
                (21, 45),
                (13, 44),
            ],
            q[2],
            q[0],
        )
        g.poly([(6, 35), (18, 30), (26, 31), (31, 36), (18, 38)], q[4], q[0])
        g.line([(24, 31), (21, 36), (26, 39), (23, 47)], p[4], 2)
        g.slash(22, 43, 31, -32, 4, 4 + L * 0.65)
        for k in range(1 + L):
            g.shard(32 + k * 2.7, 42 + (k % 3) * 3, 2.4 + k % 2, 1.3, 0.6 * k, q)
    return im


def icon(id, lv):
    source = glyph(id, lv)
    box = source.getbbox()
    source = source.crop(box)
    size = 76 + (lv - 1) * 10
    ratio = size / max(source.size)
    im = Image.new("RGBA", (768, 768))
    source = source.resize(tuple(round(n * ratio * 6) for n in source.size), Image.Resampling.NEAREST)
    im.alpha_composite(source, ((768 - source.width) // 2, (768 - source.height) // 2))
    d = MasterDraw(im, 6)
    p = pal[theme[id]]
    for k in range(max(0, lv - 2)):
        ang = -1.9 + k * 1.88
        star(d, 64 + 49 * M.cos(ang), 64 + 48 * M.sin(ang), 2 + lv // 2, p[5])
    return im.resize((128, 128), Image.Resampling.NEAREST)


def fx(id, tier, t):
    # Handle impact, rise and decay on the game's existing timeline. Particle tracks are deterministic.
    base = {"wound_tick": "wound", "thorns_hit": "thorns"}.get(id, id)
    p = pal[theme[base]]
    im = Image.new("RGBA", (768, 768))
    g = Pen(im, p, 8)
    d = g.d
    I = tier
    amp = M.sin(M.pi * t) ** 0.55
    spin = TAU * t

    def sweep(a, b, r, ratio=1, width=3, x=48, y=48):
        line = arc(x, y, r, ratio * r, a, b)
        inward = arc(x, y, r - width, ratio * (r - width), b, a)
        g.poly(line + inward, p[2])
        g.line(line[1:-2], p[4], 1)

    def ray(x, y, a, length, w):
        g.shard(x + M.cos(a) * length * 0.5, y + M.sin(a) * length * 0.5, length * 0.5, w, a)

    def emblem(scale, x, y):
        src = glyph(base, min(5, 2 * tier + 1))
        src = src.crop(src.getbbox())
        ratio = 8 * scale / max(src.size)
        src = src.resize(
            (max(1, round(src.width * ratio)), max(1, round(src.height * ratio))),
            Image.Resampling.NEAREST,
        )
        im.alpha_composite(src, (round(8 * x - src.width / 2), round(8 * y - src.height / 2)))

    def motes(n, rad, angle=0):
        for k in range(n):
            a = k * 2.39996 + angle
            r = rad * (0.65 + 0.30 * ((k * 7) % 9) / 8)
            x = 48 + r * M.cos(a)
            y = 48 + r * M.sin(a)
            if (k + I) % 3 == 0:
                star(d, x, y, 1 + I * 0.5 + amp, p[5])
            else:
                g.shard(x, y, 1 + I * 0.35, 1, a, p)

    if id in ("wound", "wound_tick"):
        n = (1 + I) if id == "wound" else 2
        for k in range(n):
            f = min(1, max(0.04, (t - k * 0.065) * 3.5))
            x = 18 + k * 9
            y = 63 + k * 3
            g.slash(x, y, (51 - k * 4) * f, (-40 + k) * f, 3, 2.6 + amp * (3 + I))
            if id == "wound" and t > 0.3:
                g.line([(x + 17, y - 12), (x + 17, y - 20), (x + 25, y - 25)], p[4], 2)
        if id == "wound_tick":
            sweep(spin, spin + 3.5, 10 + 18 * t, 0.77, 2)
        motes(4 + 2 * I, 16 + 19 * t, 1)
    elif id == "drain":
        for k in range(3 + I):
            q = [
                (
                    12 + 71 * u,
                    48 + (11 - 6 * u) * M.sin(7 * u - spin * 1.7 + k * 1.17) + 4 * M.sin(spin + u),
                )
                for u in [i / 30 for i in range(31)]
            ]
            g.stroke(q, 2 + k % 2)
        for k in range(3 + I):
            u = (1 - t + k * 0.27) % 1
            g.ell(12 + 71 * u, 48 + 8 * M.sin(7 * u - spin * 1.7 + k), 2 + I, 2, p[4])
            star(d, 13 + 71 * u, 47 + 8 * M.sin(7 * u - spin * 1.7 + k), 2, p[5])
    elif id == "glare":
        openY = 4 + amp * (8 + I * 2)
        rx = 17 + amp * (8 + I * 3)
        edge = arc(48, 46, rx, openY, M.pi, TAU) + arc(48, 46, rx, openY, 0, M.pi)
        g.poly(edge, "#ffe8bd", p[0])
        g.stroke(arc(48, 46, rx + 1, openY + 1, M.pi, TAU), 3)
        g.ell(48, 46, 8, openY * 0.83, p[3], p[0])
        g.shard(48, 46, openY * 0.75, 2, -M.pi / 2, pal["earth"])
        g.ell(45, 42, 2, 2, p[5])
        for k in range(3 + I):
            g.flame(26 + 44 * k / (2 + I), 37 - 4 * M.sin(k + t * 5), 3 + I + 2 * amp)
        sweep(spin, spin + 2.4, 22 + t * 16, 0.85, 2)
    elif id == "opening":
        x = 36 + 25 * min(1, t * 2.3)
        y = 58 - 27 * min(1, t * 2.3)
        g.line([(57, 14), (49, 33), (54, 42), (41, 60), (42, 80)], p[2], 4)
        g.line([(57, 14), (50, 33), (55, 42), (42, 60)], p[5])
        for k in range(2 + I):
            g.slash(x - 20 - k * 4, y + 23 + k * 2, 25, -30, 1, 3 if k == 0 else 1)
        if t > 0.28:
            for k in range(4 + I):
                ray(49, 44, -2.8 + k * 0.95, 6 + amp * (10 + I), 1.3)
    elif id == "brace":
        dy = -13 * (1 - min(1, t * 3))
        emblem(36 + I * 4, 48, 49 + dy)
        for k in range(2 + I):
            u = (t * 1.35 - k * 0.14) % 1
            sweep(0.12, 3.02, 12 + u * 27, 0.27, 2 + amp, 48, 65)
        for side in (-1, 1):
            for k in range(2 + I):
                g.shard(
                    48 + side * (14 + k * 5), 64 - amp * (6 + (k * 9) % 12), 3 + I, 2, -1.2, pal["iron"]
                )
    elif id in ("thorns", "thorns_hit"):
        r = 12 + amp * (15 + I * 2)
        a0 = spin * 0.45
        if id == "thorns":
            sweep(a0, a0 + TAU - 0.2, r, 0.74, 3 + I)
            for k in range(8 + I * 3):
                a = TAU * k / (8 + I * 3) + a0
                x = 48 + r * M.cos(a)
                y = 48 + 0.74 * r * M.sin(a)
                q = pal["gold"] if I >= 2 and k % 2 == 0 else p
                g.poly(
                    [
                        (x - 3 * M.sin(a), y + 3 * M.cos(a)),
                        (x + (6 + I * 1.6) * M.cos(a + 0.25), y + (6 + I * 1.6) * M.sin(a + 0.25)),
                        (x + 3 * M.sin(a), y - 3 * M.cos(a)),
                    ],
                    q[4],
                    q[0],
                )
        else:
            for k in range(7):
                a = k * TAU / 7
                start = 23 - 15 * amp
                ray(48 + start * M.cos(a), 48 + start * M.sin(a), a, 7 + 14 * amp, 2.1)
            star(d, 48, 48, 2 + 6 * amp, pal["gold"][4])
    elif id == "soup":
        emblem(28 + 12 * amp + I * 3, 48, 62)
        for k in range(3 + I):
            g.stroke(
                [
                    (31 + k * 6 + 4 * M.sin(u * 6 + spin + k), 48 - 28 * u - 4 * t)
                    for u in [i / 16 for i in range(17)]
                ],
                2,
                pal["ice"],
            )
        for k in range(2 + I):
            x = 22 + ((13 * k) % 54)
            y = 53 - (t * 31 + k * 8) % 34
            g.line([(x - 2, y), (x + 2, y)], p[5], 2)
            g.line([(x, y - 2), (x, y + 2)], p[5], 2)
    elif id == "expose":
        for k in range(2 + I):
            r = 10 + k * 7 + (1 - t) * 4
            sweep(
                -1.6 + spin * 0.16,
                -1.6 + spin * 0.16 + max(0.24, min(TAU, TAU * (t * 2.7 - k * 0.13))),
                r,
                0.92,
                2,
            )
        for k in range(4):
            a = k * TAU / 4
            ray(48 + M.cos(a) * (20 + 7 * (1 - amp)), 48 + M.sin(a) * (20 + 7 * (1 - amp)), a, 8, 2)
        star(d, 48, 48, 3 + 3 * amp, pal["fire"][4])
    elif id == "dispirit":
        emblem(29 + 14 * amp, 47, 44 + 12 * t)
        for k in range(5 + I * 2):
            a = k * 2.4 - 2
            dist = 9 + 25 * t
            g.shard(
                48 + dist * M.cos(a),
                47 + dist * M.sin(a) + 7 * t * t,
                3 + I,
                2,
                a + spin * 0.6,
                pal["gold"],
            )
        g.slash(25, 64, 45 * min(1, t * 3), -42 * min(1, t * 3), -3, 4)
    elif id == "whirl":
        for k in range(2 + I):
            a = k * TAU / (2 + I) + spin * 1.4
            r = 12 + amp * (11 + I * 2) + k
            sweep(a, a + 2.6, r, 0.71, 4 + k % 2, 48, 49)
        motes(5 + I, 26 + 9 * t, spin)
    elif id == "flurry":
        for k, beat in enumerate([0.10, 0.27, 0.44, 0.61, 0.78]):
            u = (t - beat + 0.1) / 0.26
            if 0 <= u <= 1:
                dx = 44 if k % 2 == 0 else -44
                x = 21 if dx > 0 else 75
                y = 66 + (k % 3) * 3
                g.slash(
                    x,
                    y,
                    dx * min(1, 0.15 + u * 2.8),
                    -42 * min(1, 0.15 + u * 2.8),
                    (-1) ** k * 5,
                    4 + 2 * I,
                )
                star(d, 48 + (k - 2) * 3, 47 + 3 * M.sin(k), max(1, 5 * (1 - u)), p[5])
        motes(3 + 2 * I, 13 + t * 21)
    elif id == "charge":
        emblem(22 + 15 * t + I * 3, 48, 48)
        for k in range(5 + 2 * I):
            a = TAU * k / (5 + 2 * I) + spin * 0.36
            r = 36 - 15 * t
            ray(48 + r * M.cos(a), 48 + r * M.sin(a), a + M.pi, 6 + 7 * t, 1.7)
        sweep(-spin, -spin + 4.9, 14 + (1 - t) * 19, 0.83, 2)
    elif id == "breathe":
        for k in range(3 + I):
            f = (t + k / (3 + I)) % 1
            r = 13 + 18 * f
            y = 69 - 41 * f
            sweep(-spin + k, -spin + k + 5.6, r, 0.38, 2, 48, y)
        motes(4 + 2 * I, 27, spin * 0.25)
    elif id == "will":
        g.flame(48, 53, 12 + amp * (6 + 2 * I))
        for k in range(3 + I):
            u = (t * 1.1 + k * 0.21) % 1
            x = 27 + k * 8 + 2 * M.sin(u * 8 + k)
            g.flame(x, 67 - 44 * u, 2 + 4 * (1 - u))
        sweep(spin, spin + 4.7, 20 + 10 * amp, 0.34, 2, 48, 66)
    elif id == "shadow":
        for k in range(1 + I):
            x = 38 + 5 * k + t * 10
            y = 36 - k * 3
            g.ell(x, y, 6, 8, p[1 + k % 2], p[3])
            g.poly(
                [
                    (x - 7, y + 6),
                    (x + 6, y + 6),
                    (x + 11, y + 17),
                    (x + 13, y + 29),
                    (x + 4, y + 25),
                    (x, y + 29),
                    (x - 8, y + 28),
                    (x - 9, y + 15),
                ],
                p[1 + k % 2],
                p[3],
            )
            g.line([(x - 4, y - 1), (x - 1, y)], p[4], 2)
        for k in range(2 + I):
            g.slash(17 + k * 6, 68, 27, -20, -8, 2)
    elif id == "cliff":
        for k in range(4 + I):
            a = M.pi + k * M.pi / (3 + I)
            r = 9 + 25 * t
            g.shard(
                48 + r * M.cos(a),
                59 + r * M.sin(a) + 10 * t * t,
                4 + I,
                2 + k % 3,
                a + spin * 0.4,
                pal["iron"],
            )
        g.poly(
            [
                (15, 64),
                (25, 56),
                (38, 57),
                (45, 62),
                (53, 57),
                (72, 61),
                (61, 67),
                (55, 64),
                (43, 72),
                (34, 65),
                (26, 69),
            ],
            pal["iron"][2],
            pal["iron"][0],
        )
        g.slash(34, 65, 35 * min(1, t * 2.4), -44 * min(1, t * 2.4), 2, 4 + I * 2)
        star(d, 42, 55, 2 + amp * 6, p[4])
    # Grow on entry and contract on exit without translucent edge pixels.
    side = round(192 * (0.40 + 0.60 * min(1, t * 9, (1 - t) * 7)))
    sprite = im.resize((side, side), Image.Resampling.NEAREST)
    frame = Image.new("RGBA", (192, 192))
    frame.paste(sprite, ((192 - side) // 2, (192 - side) // 2))
    return frame


def badge(id):
    sheet = Image.new("RGBA", (192, 288))
    p = pal[theme[id]]
    src = glyph(id, 3)
    src = src.crop(src.getbbox())
    src.thumbnail((29 * 16, 29 * 16), Image.Resampling.NEAREST)
    for i in range(24):
        t = TAU * i / 24
        im = Image.new("RGBA", (768, 768))
        g = Pen(im, p, 16)
        g.ell(23.5, 23.5, 20, 20, p[0], "#350b0f", 2)
        g.ell(23.5, 23, 18, 18, p[1], p[3], 2)
        g.ell(23, 23, 15, 15, "#252435")
        g.line(arc(23.5, 23, 18, 18, -2.7, -0.87), p[4], 2)
        im.alpha_composite(
            src, ((768 - src.width) // 2, (768 - src.height) // 2 + round(M.sin(t) * 16))
        )
        star(g.d, 23 + 17 * M.cos(t - 1.8), 23 + 17 * M.sin(t - 1.8), 2, p[5])
        sheet.paste(im.resize((48, 48), Image.Resampling.NEAREST), (i % 4 * 48, i // 4 * 48))
    return sheet


def sheet(id, tier):
    # Two empty endpoints, no gaps between them. Keep the longest dimension below 4,096 px.
    count = [16, 20, 24][tier - 1]
    out = Image.new("RGBA", (768, ((count + 3) // 4) * 192))
    for i in range(1, count - 1):
        im = fx(id, tier, i / (count - 1))
        assert im.getbbox(), (id, i)
        out.paste(im, ((i % 4) * 192, (i // 4) * 192))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skills", nargs="*", help="생략하면 16종을 모두 그립니다.")
    requested = parser.parse_args().skills or ids
    for id in requested:
        if id not in ids:
            parser.error("알 수 없는 스킬 " + id)
        for lv in range(1, 6):
            icon(id, lv).save(ROOT / f"{id}-{lv}.png", optimize=True)
        for i, tier in enumerate(["base", "enhanced", "ultimate"], 1):
            sheet(id, i).save(ROOT / "vfx" / f"{id}_{tier}.png", optimize=True)
        if id in badges:
            badge(id).save(ROOT / "staff-fx" / f"badge-{badges[id]}_star1.png", optimize=True)
        if id in ("wound", "thorns"):
            name = "wound_tick" if id == "wound" else "thorns_hit"
            sheet(name, 1).save(ROOT / "vfx" / f"{name}_base.png", optimize=True)
        print(id, flush=True)
