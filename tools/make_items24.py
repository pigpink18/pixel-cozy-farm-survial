"""Icon 24x24 cho thanh đồ, túi đồ, cửa hàng: dụng cụ, vũ khí, hạt giống, cứu thương, đồ ăn, bẫy, đạn.
Vẽ hoàn toàn bằng code, sáng từ trên-trái, viền tối 1px. Hiện đúng 2 lần nên không méo pixel.
→ public/assets/icons/items24.png + .json. Chạy: python3 tools/make_items24.py (cần pillow)"""
import json, math, os, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_flora import C as Base, R, h, OL, LEAF, WOOD, ROCK  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'assets', 'icons')
HANDLE = R('4a2814', '75431f', 'a3652f', 'cd8d4a', 'eebb78')
STEEL = R('3d4a5a', '65778a', '98aabb', 'cad8e2', 'f6fcff')
DARK = R('1f2329', '343b44', '515b66', '76828e', 'a4b0ba')
GRIP = R('2a1a1a', '43292a', '64403c', '8a5c50', 'b08070')
BRASS = R('6e4410', 'a8721c', 'dca238', 'f8cf62', 'fff2b0')
BLUE = R('163a6a', '2560a0', '3d8ad0', '6cb8ee', 'c0e8ff')
RED = R('5e1218', '94201f', 'cc3a2c', 'ec6a4c', 'ffb090')
WHITE = R('8a8698', 'b8b4c0', 'dcd8dc', 'f4f0ec', 'ffffff')
CREAM = R('8a6a48', 'b8966a', 'dcc096', 'f2e0ba', 'fff6dc')
MEAT = R('4a1426', '782238', 'a83c50', 'd06a70', 'f0a8a0')
BONE = R('9a8468', 'c4b090', 'e8dcc0', 'fbf6e6', 'ffffff')
SACK = R('5a3e20', '80602f', 'ac8748', 'd0ae6c', 'ecd49c')
OLIVE = R('30361c', '4c552c', '6e7a42', '96a262', 'c2cc90')
AQUA = R('1f6a8a', '3a9cba', '6accdc', 'a8ecf2', 'eeffff')
FLAME = R('b8301a', 'e8601c', 'ff9c2a', 'ffd54a', 'fffbd0')
pick = lambda r, l: r[max(0, min(len(r) - 1, int(l * len(r))))]


class I(Base):
    def __init__(s): super().__init__(24, 24)
    def poly(s, pts, r, f=None):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for y in range(24):
            for x in range(24):
                X, Y, j, ins = x + .5, y + .5, len(pts) - 1, False
                for i in range(len(pts)):
                    (xi, yi), (xj, yj) = pts[i], pts[j]
                    if (yi > Y) != (yj > Y) and X < (xj - xi) * (Y - yi) / (yj - yi) + xi: ins = not ins
                    j = i
                if ins:
                    u, v = (X - x0) / (x1 - x0 + .01), (Y - y0) / (y1 - y0 + .01); s.px(x, y, pick(r, f(u, v) if f else .9 - u * .35 - v * .4))
    def bar(s, x0, y0, x1, y1, w, r, w1=None, grain=0, band=None):
        """Thanh tròn nghiêng: sáng ở mép trên-trái, tối mép dưới-phải; w1 = bề rộng cuối"""
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy); w1 = w if w1 is None else w1
        nx, ny = -dy / L, dx / L
        if nx + ny > 0: nx, ny = -nx, -ny                 # pháp tuyến hướng về phía sáng
        for y in range(24):
            for x in range(24):
                px, py = x + .5 - x0, y + .5 - y0; t = (px * dx + py * dy) / L / L
                if not 0 <= t <= 1: continue
                hw = (w + (w1 - w) * t) / 2; d = (px * nx + py * ny) / hw
                if abs(d) > 1: continue
                l = .5 + d * .42
                if grain and int(t * L * 1.0) % grain == 0: l -= .16
                if band and int(t * L / band) % 2: l -= .22
                s.px(x, y, pick(r, l))
    def box(s, x0, y0, x1, y1, r, k=.5):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1): s.px(x, y, r[4] if y == y0 and x < x1 else r[3] if x == x0 or y == y0 else r[0] if y == y1 else r[1] if x == x1 else pick(r, k))
    def cyl(s, x0, y0, x1, y1, r, hi=.28):
        """Trụ đứng: sáng lệch trái, tối dần sang phải"""
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                u = (x - x0 + .5) / (x1 - x0 + 1); s.px(x, y, pick(r, .95 - abs(u - hi) * 1.15 if u > hi else .62 + u * 1.1))
    def row(s, y, x0, x1, c): [s.px(x, y, c) for x in range(x0, x1 + 1)]
    def col(s, x, y0, y1, c): [s.px(x, y, c) for y in range(y0, y1 + 1)]
    def dots(s, c, *p): [s.px(x, y, c) for x, y in p]
    def ring(s, pts):
        """Viền tối quanh phần sắp vẽ đè (tách lớp)"""
        [s.px(x + a, y + b, OL) for x, y in pts for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
    def over(s, fn):
        """Vẽ một lớp riêng có viền rồi đè lên"""
        n = I(); fn(n); n.outline(); s.im.alpha_composite(n.im); s.p = s.im.load()


def hoe(c):
    c.bar(3.5, 21.5, 17, 6.5, 3.2, HANDLE, grain=4)
    def head(n):
        n.poly([(3, 9), (4, 5), (8, 2), (17, 2), (21, 5), (20, 9), (16, 9), (14, 6.5), (9, 6.5), (7, 11)], STEEL, lambda u, v: .95 - v * .5 - u * .22)
        n.dots(STEEL[4], (4, 9), (4, 8), (5, 7), (5, 10), (6, 9)); n.box(15, 4, 18, 8, DARK, .5); n.px(16, 6, STEEL[4])
    c.over(head); c.bar(3.4, 21.6, 6.4, 18.2, 3.2, GRIP)


def axe(c):
    c.bar(4.5, 21.5, 15.5, 3, 3.2, HANDLE, grain=4)
    def head(n):
        n.poly([(9, 5), (13, 2.5), (19, 1), (22, 5), (22.6, 11), (20, 16), (17, 11), (12, 10)], STEEL, lambda u, v: .3 + u * .42 + (1 - v) * .22)
        for x, y in ((19, 1), (20, 2), (21, 4), (22, 6), (22, 8), (22, 10), (21, 12), (20, 14), (21, 3), (21, 13), (22, 7), (22, 9)):
            if n.p[x, y][3]: n.px(x, y, STEEL[4])
        n.line(15, 4, 17, 9, STEEL[1]); n.poly([(8, 5), (11, 3), (14, 8), (11, 11)], DARK); n.px(11, 6, STEEL[4])
    c.over(head); c.bar(4.4, 21.6, 7, 17.4, 3.2, RED)


def pickaxe(c):
    c.bar(3.5, 21.5, 16, 7.5, 3.2, HANDLE, grain=4)
    def head(n):
        P = [(2.5, 7.5), (15, -2.5), (24.5, 9), (17, 21.5)]
        for i in range(90):
            t = i / 89; a = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            x, y = sum(k * p[0] for k, p in zip(a, P)), sum(k * p[1] for k, p in zip(a, P)); w = .5 + 2.1 * math.sin(math.pi * t) ** .7
            for yy in range(24):
                for xx in range(24):
                    q, e = xx + .5 - x, yy + .5 - y
                    if q * q + e * e <= w * w: n.px(xx, yy, pick(STEEL, .56 - ((q - e) * (t - .0) + (e) * (1 - t)) / w * .36))
        n.dots(STEEL[4], (3, 7), (17, 20)); n.poly([(13, 5), (17, 4), (20, 8), (18, 11), (14, 10)], DARK); n.px(16, 6, STEEL[4])
    c.over(head); c.bar(3.4, 21.6, 6.4, 18.2, 3.2, GRIP)


def blade(c, x0, y0, x1, y1, w, r=STEEL):
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    for y in range(24):
        for x in range(24):
            a, b = x + .5 - x0, y + .5 - y0; t = (a * dx + b * dy) / L / L; d = (a * dy - b * dx) / L
            hw = w / 2 * (1 if t < .82 else max(0, (1.02 - t) / .2))
            if 0 <= t <= 1.02 and abs(d) <= hw: c.px(x, y, r[4] if d > hw * .25 else r[2] if abs(d) < .6 else r[1] if d < -hw * .5 else r[3])


def sword(c):
    blade(c, 8, 15.5, 22, 1.5, 4.4); c.line(10, 13, 17, 6, STEEL[1])
    c.over(lambda n: (n.bar(2.6, 21.4, 7.4, 16.6, 2.8, GRIP, band=1.2), n.bar(4, 11.6, 11.6, 19.4, 2.8, BRASS), n.ball(3, 20.6, 1.9, 1.9, BRASS), n.px(7, 15, RED[3])))


def machete(c):
    c.poly([(8, 13), (16, 4), (20, 1.5), (22.5, 2), (22, 7), (13, 18), (10, 17)], STEEL, lambda u, v: .72 - (u - (1 - v)) * .9)
    c.line(9, 13, 19, 2, DARK[2]); [c.px(12 + i, 17 - i, STEEL[4]) for i in range(10)]; c.dots(RED[1], (17, 11), (18, 10), (16, 13), (18, 9)); c.dots(RED[2], (17, 10))
    c.over(lambda n: (n.bar(2.6, 21.6, 10, 14.6, 3.8, HANDLE), n.dots(BRASS[3], (4, 19), (7, 16))))


def bat(c):
    c.bar(3, 21.5, 20, 4, 2.6, HANDLE, 7.2, grain=6); c.ball(19, 5, 3.4, 3.4, HANDLE)
    c.over(lambda n: n.bar(3, 21.4, 8, 16.2, 3.2, RED, band=1.4))
    for x, y, a, b in ((10, 9, -2, -1), (13, 6, -2, -2), (16, 3, -1, -2), (21, 9, 2, 1), (17, 13, 2, 2), (14, 15, 1, 2), (21, 3, 1, -1)):
        c.line(x, y, x + a, y + b, STEEL[3]); c.px(x + a, y + b, STEEL[4])
    c.dots(STEEL[4], (16, 7), (14, 10), (18, 8)); c.dots(DARK[1], (17, 8), (15, 11), (19, 9)); c.dots(RED[1], (19, 4), (20, 5), (18, 5))


def can(c):
    c.over(lambda n: [n.px(round(9 + 6.4 * math.cos(a / 20)), round(9 - 6.6 * math.sin(a / 20)), STEEL[3 if a > 30 else 2]) or n.px(round(9 + 5.4 * math.cos(a / 20)), round(9 - 5.6 * math.sin(a / 20)), STEEL[1]) for a in range(0, 63)])
    c.over(lambda n: (n.bar(12, 18, 21, 9.4, 3.4, BLUE, 2.4), n.poly([(18, 8), (21, 5), (23.6, 9), (21, 11.6)], STEEL)))
    def body(n):
        n.cyl(3, 10, 15, 20, BLUE); n.ball(9, 20, 6.4, 1.8, BLUE[:3]); n.ball(9, 9.6, 6.5, 2.2, STEEL); n.ball(9, 9.6, 5, 1.2, [BLUE[0], BLUE[1], BLUE[2]])
        n.row(13, 3, 15, BLUE[1]); n.row(18, 3, 15, BLUE[0]); n.dots(WHITE[4], (5, 14), (5, 15), (6, 14)); n.row(14, 7, 13, BLUE[3])
    c.over(body); c.dots(AQUA[3], (22, 14), (20, 14), (23, 17)); c.dots(AQUA[2], (22, 15), (20, 15), (23, 18))


def rod(c):
    c.bar(2.5, 21.5, 19, 2.5, 2.6, HANDLE, 1.4); c.over(lambda n: n.bar(2.6, 21.6, 8, 15.4, 3.4, GRIP, band=1.6))
    c.over(lambda n: (n.ball(10.5, 16.5, 2.8, 2.8, STEEL), n.px(10, 16, DARK[0]), n.px(13, 18, BRASS[3])))
    c.line(19, 3, 20, 14, h('e8f4ff')); c.over(lambda n: (n.ball(20, 16, 2.3, 2.3, RED), n.row(17, 18, 22, WHITE[3]), n.row(18, 19, 21, WHITE[2]))); c.line(20, 19, 20, 21, STEEL[2]); c.px(19, 21, STEEL[3])


def pistol(c):
    c.poly([(10, 10), (17, 10), (15, 21), (8.6, 21)], GRIP); [c.line(11, y, 14, y, GRIP[1]) for y in (13, 15, 17, 19)]
    c.over(lambda n: (n.box(2, 5, 20, 10, DARK, .5), n.row(6, 3, 18, DARK[4]), n.box(19, 5, 21, 8, DARK, .4), n.col(6, 6, 9, DARK[1]), n.col(8, 6, 9, DARK[1]), n.box(12, 6, 15, 8, STEEL, .4)))
    c.dots(DARK[3], (17, 11), (18, 12), (18, 13), (17, 14), (16, 14)); c.px(3, 4, DARK[3]); c.px(19, 4, DARK[3]); c.px(1, 7, OL)


def shotgun(c):
    c.poly([(15, 9), (23, 13), (23, 19), (20, 19), (13, 13)], HANDLE); c.line(16, 11, 21, 14, HANDLE[4])
    c.over(lambda n: (n.box(1, 7, 15, 9, DARK, .5), n.box(1, 10, 13, 11, DARK, .3), n.box(12, 7, 17, 12, STEEL, .35))); c.over(lambda n: n.box(5, 10, 10, 13, HANDLE, .5)); c.dots(DARK[3], (14, 13), (14, 14), (15, 15), (16, 14)); c.px(2, 6, BRASS[3])


def rifle(c):
    c.poly([(15, 10), (23, 11), (23, 17), (20, 17), (15, 13)], OLIVE); c.over(lambda n: n.poly([(10, 12), (14, 12), (12, 20), (8, 19)], DARK))
    c.over(lambda n: (n.box(0, 9, 8, 10, DARK, .6), n.box(6, 8, 17, 12, OLIVE, .5), n.row(9, 7, 16, OLIVE[4]))); c.over(lambda n: (n.box(8, 4, 15, 6, DARK, .5), n.px(8, 5, AQUA[3]))); c.dots(DARK[3], (11, 7), (13, 7)); c.dots(GRIP[2], (15, 14), (15, 15), (16, 15))


def molotov(c):
    c.over(lambda n: (n.cyl(7, 11, 16, 21, LEAF), n.poly([(7, 12), (10, 7), (14, 7), (17, 12)], LEAF), n.cyl(10, 5, 13, 8, LEAF)))
    for y in range(14, 21): c.row(y, 8, 15, pick(FLAME, .5 if y > 14 else .8)) ; c.px(8, y, FLAME[3]); c.px(15, y, FLAME[1])
    c.dots(WHITE[4], (9, 12), (8, 13), (9, 15), (9, 16)); c.over(lambda n: n.poly([(10, 4), (14, 4), (16, 8), (13, 7), (12, 10), (10, 7)], CREAM))
    c.over(lambda n: (n.poly([(9, 5), (9, 2), (11, 3), (12, 0), (15, 2), (16, 5), (13, 6.5)], FLAME[1:4], lambda u, v: v), n.dots(FLAME[4], (12, 4), (12, 5), (13, 4))))


def bandage(c):
    c.over(lambda n: (n.poly([(10, 15), (22, 16), (23, 21), (8, 21)], CREAM), [n.dots(CREAM[1], (x, 18), (x + 1, 19)) for x in range(12, 22, 3)], n.dots(CREAM[4], *[(x, 17) for x in range(13, 22, 2)])))
    def roll(n):
        n.cyl(3, 6, 17, 19, CREAM, .3); n.ball(10, 19, 7.6, 2.4, CREAM[1:4]); n.ball(10, 6, 7.4, 3.4, [CREAM[3]] * 3 + [CREAM[4]])
        for rx, ry in ((5.2, 2.2), (2.8, 1.1)): [n.px(round(10 + rx * math.cos(a / 12)), round(6 + ry * math.sin(a / 12)), CREAM[1]) for a in range(76)]
        n.px(10, 6, OL); [n.dots(CREAM[1], (x, y)) for y in (11, 17) for x in range(4 + y % 2, 17, 2)]
        n.box(8, 11, 11, 17, RED, .5); n.box(6, 13, 13, 15, RED, .5); n.box(8, 12, 11, 16, RED, .5); n.row(12, 8, 10, RED[3])
    c.over(roll)


def medkit(c):
    c.over(lambda n: (n.box(8, 2, 15, 5, DARK, .5), [n.px(x, y, (0, 0, 0, 0)) for x in range(10, 14) for y in (4, 5)]))
    c.over(lambda n: (n.box(1, 5, 22, 20, WHITE, .5), n.row(9, 1, 22, WHITE[1]), n.box(5, 8, 7, 10, BRASS, .6), n.box(16, 8, 18, 10, BRASS, .6), n.box(1, 19, 22, 20, WHITE, .2)))
    c.over(lambda n: (n.box(10, 9, 13, 18, RED, .5), n.box(7, 12, 16, 15, RED, .5), n.box(10, 10, 13, 17, RED, .5), n.dots(RED[4], (10, 9), (11, 9), (7, 12), (8, 12))))


def canned(c):
    def b(n):
        n.cyl(4, 4, 19, 20, STEEL); n.ball(11.5, 20, 7.9, 2.2, STEEL[:3]); n.cyl(4, 8, 19, 17, RED); n.row(8, 4, 19, CREAM[3]); n.row(17, 4, 19, CREAM[2])
        n.ball(11.5, 4, 7.9, 2.8, STEEL); n.ball(11.5, 4, 6, 1.7, STEEL[1:4]); n.dots(DARK[1], (12, 3), (13, 3), (14, 4), (13, 5), (12, 5), (11, 4)); n.row(4, 12, 13, STEEL[4])
        n.ball(11.5, 12.8, 4.6, 3.8, CREAM[2:]); n.ball(10, 13, 2.3, 1.9, FLAME[0:3]); n.ball(13.4, 12.4, 2, 1.8, FLAME[0:3]); n.dots(FLAME[3], (9, 12), (13, 11)); n.dots(LEAF[3], (12, 15), (11, 10), (12, 10)); n.dots(STEEL[4], (6, 6), (7, 6), (6, 18))
    c.over(b)


def water(c):
    def b(n):
        n.poly([(6, 9), (9, 5), (15, 5), (18, 9), (18, 21), (16, 23), (8, 23), (6, 21)], AQUA, lambda u, v: .92 - abs(u - .3) * 1.05); n.row(9, 7, 16, AQUA[4]); n.row(8, 8, 15, AQUA[3])
        n.box(6, 12, 17, 17, WHITE, .75); n.row(12, 6, 17, BLUE[3]); n.row(17, 6, 17, BLUE[1]); n.ball(11.5, 15.4, 1.9, 1.5, BLUE[1:4]); n.dots(BLUE[2], (11, 13), (12, 13)); n.px(11, 15, BLUE[4])
        n.col(8, 10, 11, WHITE[4]); n.col(8, 18, 20, WHITE[4]); n.dots(AQUA[4], (14, 20), (15, 10)); n.row(20, 9, 16, AQUA[1])
    c.over(b); c.over(lambda n: (n.cyl(9, 1, 14, 4, BLUE), n.col(11, 1, 3, BLUE[1]), n.col(13, 1, 3, BLUE[1]), n.row(4, 8, 15, WHITE[2])))


def flesh(c, poison=False):
    def m(n):
        rim = R('8a4a40', 'b87860', 'dca888', 'f4d4b4', 'ffeedc')
        n.poly([(1, 12), (3, 6.5), (8, 3), (15, 3), (20, 5.4), (23, 10), (21.6, 15), (16, 16.6), (12, 21), (6, 21.6), (2.4, 18)], rim, lambda u, v: .92 - u * .3 - v * .3)
        n.poly([(3, 12), (5, 7.6), (9, 5), (15, 5), (19, 7), (21, 10.4), (19.6, 13.6), (14.6, 14.8), (10.6, 19), (6.6, 19.6), (4.2, 17)], MEAT, lambda u, v: .84 - u * .35 - v * .3)
        n.over(lambda q: (q.bar(5, 8.6, 12.6, 6.4, 2.4, BONE), q.bar(8.6, 8, 11.4, 15.6, 2.4, BONE, 1.6)))   # xương chữ T
        n.line(13, 7, 18, 9, MEAT[4]); n.line(14, 11, 18, 11, MEAT[1]); n.line(6, 15, 9, 16, MEAT[4]); n.line(12, 13, 10, 16, MEAT[1])
        g = R('5a2a8a', '8a4ac8', 'c88cf4') if poison else R('3a5a1c', '648a2c', 'a4c850')
        for x, y in ((4, 14), (5, 14), (5, 13), (15, 13), (16, 13), (16, 12), (14, 6), (15, 6), (9, 18), (8, 18), (20, 10)): n.px(x, y, g[1])
        n.dots(g[2], (4, 13), (15, 12), (14, 5), (8, 17)); n.dots(g[0], (6, 14), (17, 13), (10, 18))
    c.over(m)
    if poison:
        P = R('3c1a64', '7038b0', 'a868e8', 'd8acff', 'f6e8ff'); c.over(lambda n: (n.ball(18.5, 17.6, 3.5, 3.4, WHITE), n.box(17, 20, 20, 21, WHITE, .5), n.dots(OL, (17, 17), (17, 18), (20, 17), (20, 18), (18, 20), (19, 21)))); c.over(lambda n: (n.col(5, 20, 22, P[2]), n.col(11, 19, 22, P[2]), n.dots(P[3], (5, 22), (11, 22))))
    else:
        c.dots(OL, (19, 1), (20, 1), (18, 19), (19, 19)); c.dots(h('dcecf4'), (18, 0), (21, 0), (17, 18), (20, 18))

def fert(c):
    def b(n):
        n.poly([(5, 8), (8, 6), (16, 6), (19, 8), (21, 14), (20, 21), (17, 22.6), (7, 22.6), (4, 21), (3, 14)], SACK, lambda u, v: .86 - abs(u - .28) * .8 - v * .15)
        n.poly([(6, 1.6), (9, 3), (12, 1), (15, 3), (18, 1.6), (16, 6), (8, 6)], SACK, lambda u, v: .95 - u * .4); n.row(6, 7, 16, RED[1]); n.row(5, 8, 15, RED[2]); n.dots(RED[3], (8, 5), (9, 5)); n.dots(SACK[1], (9, 8), (14, 8), (6, 11), (18, 12), (5, 19), (18, 20))
    c.over(b); c.over(lambda n: (n.leaf(12, 16, 150, 6, 2, LEAF), n.leaf(12, 16, 35, 6, 2, LEAF), n.line(12, 15, 12, 19, LEAF[2]))); c.row(20, 9, 15, h('4a2e18')); c.row(21, 10, 14, h('4a2e18'))


def trap(c):
    c.over(lambda n: (n.box(1, 17, 22, 21, HANDLE, .5), n.row(19, 3, 20, HANDLE[1]), n.dots(DARK[3], (3, 18), (20, 18))))
    for x, t in ((3, 8), (8, 4), (13, 5), (18, 8)): c.over(lambda n: (n.poly([(x - .6, 17.5), (x + 1.5, t), (x + 3.8, 17.5)], STEEL, lambda u, v: .98 - u * .85), n.px(x + 1, t + 1, STEEL[4])))
    c.dots(RED[2], (9, 7), (9, 8), (10, 9), (14, 8)); c.dots(RED[1], (10, 10), (15, 9))


def torch(c):
    c.bar(5, 22, 14, 9, 3.2, HANDLE, 4, grain=4); c.over(lambda n: n.bar(10.6, 14, 15, 7.6, 5, CREAM, 5.4, band=1.3))
    c.over(lambda n: (n.poly([(11, 8), (10, 4), (13, 5), (14, 0), (18, 3), (19, 1.6), (21, 7), (19, 11), (15, 11)], FLAME[0:3], lambda u, v: .3 + v * .6), n.poly([(13, 8), (14, 5), (16, 3), (18, 6), (18, 9), (15.6, 10)], FLAME[3:4]), n.dots(FLAME[4], (15, 8), (16, 8), (16, 7), (15, 7), (16, 6))))


def ammo(kind):
    def f(c):
        n_, r, top = {'p': (4, BRASS, 4), 's': (3, RED, 3), 'r': (4, BRASS, 1)}[kind]; w = 5 if kind == 's' else 3
        for i in range(n_):
            x = 3 + i * (w + (1 if kind == 's' else 2))
            def b(n, x=x):
                n.cyl(x, top + (0 if kind == 's' else 4), x + w - 1, 15, r)
                if kind == 's': n.row(top, x, x + w - 1, RED[4]); n.row(top + 1, x, x + w - 1, RED[1])
                else: n.poly([(x, top + 4.4), (x + w / 2, top - (1 if kind == 'r' else 0)), (x + w, top + 4.4)], R('6a3418', '9a5428', 'c87c48', 'eaa878', 'ffd8b0') if kind == 'p' else STEEL, lambda u, v: .9 - u * .6)
            c.over(b)
        B = {'p': OLIVE, 's': SACK, 'r': DARK}[kind]
        c.over(lambda n: (n.box(1, 11, 22, 21, B, .5), n.row(13, 2, 21, B[1]), n.box(7, 15, 16, 19, CREAM, .6), n.row(17, 9, 14, RED[2] if kind != 'r' else OLIVE[1])))
    return f


# ---------------- Gói hạt giống ----------------
VEG = {}
def veg(k):
    def d(f): VEG[k] = f; return f
    return d
O = R('8a3410', 'c85414', 'f07c22', 'ffa848', 'ffd890'); GR = R('1c4a24', '2f7a34', '4fa848', '8cd468', 'd0f4a0'); PU = R('2c1448', '4c2478', '7440a8', 'a070d4', 'd4b0f4'); YE = R('8a5c10', 'c8901c', 'f2c232', 'ffe26a', 'fff8c0')
@veg('carrot')
def _(n): n.poly([(8.4, 11), (15.4, 11), (12.6, 21), (11.4, 21)], O); n.dots(O[1], (10, 13), (13, 15), (11, 17)); [n.leaf(12, 11, a, 5, 1, LEAF, False) for a in (125, 90, 55)]
@veg('strawberry')
def _(n): n.poly([(7, 11), (10, 9.5), (14, 9.5), (17, 11), (16, 16), (12, 20.6), (8, 16)], RED, lambda u, v: .9 - u * .4 - v * .35); n.dots(YE[3], (9, 13), (12, 12), (14, 14), (11, 16), (13, 17)); [n.leaf(12, 10, a, 4, 1, LEAF, False) for a in (165, 90, 15)]
@veg('watermelon')
def _(n): n.ball(12, 14.6, 6.2, 5.6, GR); [n.line(x, 10, x + (x - 12) // 2, 19, GR[1]) for x in (9, 12, 15)]; n.dots(LEAF[2], (12, 8), (13, 7))
@veg('potato')
def _(n): P = R('5e3c1c', '8a5e2e', 'b98848', 'dcb272', 'f6dca8'); n.ball(11, 14, 5.4, 4.6, P); n.ball(14, 16, 4, 3.6, P); n.dots(P[1], (9, 13), (12, 15), (15, 16), (10, 17))
@veg('tomato')
def _(n): n.ball(12, 14.8, 6, 5.2, RED); n.dots(WHITE[4], (9, 12), (9, 13)); [n.leaf(12, 10, a, 4, .9, LEAF, False) for a in (170, 90, 10)]
@veg('beans')
def _(n): n.bar(7, 19, 14, 9, 2.8, GR); n.bar(11, 20.4, 17, 11, 2.8, GR); n.dots(GR[4], (9, 16), (11, 13), (13, 10), (13, 17), (15, 14)); n.dots(LEAF[1], (15, 8), (18, 10))
@veg('pumpkin')
def _(n): n.ball(8.8, 15, 3.6, 4.8, O); n.ball(15.2, 15, 3.6, 4.8, O[:4]); n.ball(12, 15, 3.4, 5.2, O); n.line(12, 8, 12, 9, LEAF[1]); n.px(13, 8, LEAF[3])
@veg('cabbage')
def _(n): n.ball(12, 15, 6.2, 5.4, GR); n.ball(12, 15.4, 4, 4, GR[1:]); n.line(12, 12, 12, 19, GR[4]); n.line(12, 16, 9, 13, GR[4]); n.line(12, 16, 15, 13, GR[4])
@veg('corn')
def _(n): n.ball(12, 14, 3.4, 6.2, YE); [n.px(x, y, YE[1]) for y in range(9, 20) for x in range(9, 16) if (x + y) % 3 == 0 and n.p[x, y][3]]; n.leaf(12, 21, 130, 8, 1.6, LEAF); n.leaf(12, 21, 50, 8, 1.6, LEAF)
@veg('eggplant')
def _(n): n.ball(11, 16, 4.4, 4.4, PU); n.ball(13, 13, 3.2, 3.8, PU); n.dots(WHITE[4], (9, 15), (11, 12)); n.leaf(14, 11, 160, 5, 1.2, LEAF, False); n.leaf(14, 11, 20, 4, 1.2, LEAF, False); n.line(14, 8, 15, 7, LEAF[1])
BAND = dict(carrot=O, strawberry=RED, watermelon=GR, potato=SACK, tomato=RED, beans=GR, pumpkin=O, cabbage=GR, corn=YE, eggplant=PU)


def seed(k):
    B = BAND[k]
    def f(c):
        def b(n):
            n.poly([(4, 2), (20, 2), (20, 23), (4, 23)], CREAM, lambda u, v: .86 - u * .22 - v * .12)
            for x in range(4, 20): n.px(x, 1, CREAM[3] if x % 2 else (0, 0, 0, 0)); n.px(x, 2, B[3]); n.px(x, 3, B[2]); n.px(x, 4, B[2 if x % 2 else 1]); n.px(x, 5, B[0]); n.px(x, 22, B[1])
            n.col(4, 6, 21, CREAM[4]); n.col(19, 6, 21, CREAM[1]); n.dots(CREAM[4], (6, 3))
        c.over(b); c.over(lambda n: VEG[k](n))
    return f


ITEMS = {'tool_hoe': hoe, 'tool_can': can, 'tool_axe': axe, 'tool_pickaxe': pickaxe, 'tool_sword': sword, 'tool_rod': rod, 'w_bat': bat, 'w_machete': machete, 'w_pistol': pistol, 'w_shotgun': shotgun, 'w_rifle': rifle, 'molotov': molotov,
         'bandage': bandage, 'medkit': medkit, 'canned': canned, 'water': water, 'rotflesh': flesh, 'bait_poison': lambda c: flesh(c, True), 'fert': fert, 'trap_spike': trap, 'torch_i': torch, 'ammo_pistol': ammo('p'), 'ammo_shell': ammo('s'), 'ammo_rifle': ammo('r'),
         **{f'seed_{k}': seed(k) for k in VEG}}


def main():
    cols = 8; sh = Image.new('RGBA', (cols * 26, -(-len(ITEMS) // cols) * 26)); fr = {}
    for i, (k, fn) in enumerate(ITEMS.items()):
        c = I(); fn(c); c.outline(); x, y = i % cols * 26 + 1, i // cols * 26 + 1; sh.paste(c.im, (x, y))
        fr[k] = dict(frame=dict(x=x, y=y, w=24, h=24), rotated=False, trimmed=False, spriteSourceSize=dict(x=0, y=0, w=24, h=24), sourceSize=dict(w=24, h=24))
    sh.save(os.path.join(OUT, 'items24.png'), optimize=True)
    json.dump(dict(frames=fr, meta=dict(image='items24.png', size=dict(w=sh.width, h=sh.height), scale='1')), open(os.path.join(OUT, 'items24.json'), 'w'), separators=(',', ':')); print('ok', len(ITEMS))


if __name__ == '__main__': main()
