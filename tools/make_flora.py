"""Hoa, lá, nấm, hạt, gốc cây, đá, cành khô nằm trên mặt đất: vẽ hoàn toàn bằng code (dự án sở hữu).

  public/assets/flora/flora.png + .json   khung 24x24, chân ở giữa cạnh dưới
  public/assets/pc/bushes2.png            vẽ lại hoa / quả trên bụi hái lượm (giữ nền bụi ở khung "đã hái")
  public/assets/pc/grass.png              ô cỏ 4–7: hoa li ti mới
  public/assets/icons/icons.png           icon túi đồ của hoa lá (cùng nét với cây ngoài đất)
Chạy sau make_bushes_pc.py, make_terrain_pc.py, make_icons.py: python3 tools/make_flora.py (cần pillow)
"""
import json, math, os, random
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'public', 'assets')
S = 24
h = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
R = lambda *a: [h(x) for x in a]
OL = h('1c1a14')
LEAF = R('1f4a22', '2f6a2a', '4b8f35', '7cbc48', 'b4e06c')
TEA = R('1c5030', '2b7440', '48a052', '86cc62', 'd2f48c')
SAGE = R('2c5a48', '418060', '66a87c', '9ad0a0', 'd2f0cc')
DRY = R('4a2a16', '75431f', 'a8642c', 'd48e42', 'f0ba68')
BARK = R('2e1c14', '4c2f20', '6e4830', '94663f', 'bd8a58')
WOOD = R('7a4c2a', 'a87444', 'd09c62', 'ecc489', 'fbe2b0')
ROCK = R('35323a', '4f4c56', '716e78', '98959c', 'c6c4c6')


class C:
    def __init__(self, w=S, hh=S): self.im = Image.new('RGBA', (w, hh)); self.p = self.im.load(); self.w, self.h = w, hh
    def px(self, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h: self.p[x, y] = c
    def line(self, x0, y0, x1, y1, c, bend=0):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) or 1
        for i in range(n + 1):
            t = i / n; self.px(round(x0 + (x1 - x0) * t + bend * math.sin(t * math.pi)), round(y0 + (y1 - y0) * t), c)
    def leaf(self, x, y, ang, ln, wd, r, vein=True):
        """Chiếc lá: gốc (x, y), hướng ang (độ, 0 = phải, 90 = lên), nửa trên sáng, nửa dưới tối, gân giữa"""
        a = math.radians(ang); ca, sa = math.cos(a), -math.sin(a)
        for yy in range(self.h):
            for xx in range(self.w):
                dx, dy = xx - x, yy - y; u = (dx * ca + dy * sa) / ln; v = -dx * sa + dy * ca
                if not -.02 <= u <= 1.02: continue
                w = wd * math.sin(math.pi * min(1, max(0, u)) ** .8) ** .75 + .25
                if abs(v) > w: continue
                up = v < 0 if ca >= 0 else v > 0
                k = 3 if up else 2
                if vein and abs(v) < .5 and .1 < u < .85: k = 1 if wd > 1.6 else k
                elif up and abs(v) > w * .45 and .25 < u < .8: k = 4 if wd > 1.6 else 3
                elif not up and abs(v) > w * .6: k = 1
                self.px(xx, yy, r[k])
    def ball(self, cx, cy, rx, ry, r, clip=None):
        for y in range(self.h):
            for x in range(self.w):
                u, v = (x - cx) / rx, (y - cy) / ry; d = u * u + v * v
                if d > 1.02 or (clip and not clip(x, y)): continue
                l = .55 - u * .3 - v * .38 + (1 - d) * .18
                self.px(x, y, r[max(0, min(len(r) - 1, int(l * len(r))))])
    def stamp(self, x, y, rows, pal):
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c in pal: self.px(x + i, y + j, pal[c])
    def outline(self, c=OL, ground=True):
        o = self.im.copy(); q = o.load()
        for y in range(self.h):
            for x in range(self.w):
                if self.p[x, y][3]: continue
                if any(0 <= x + a < self.w and 0 <= y + b < self.h and self.p[x + a, y + b][3] and self.p[x + a, y + b] != OL for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): q[x, y] = c
        self.im = o; self.p = q; return self
    def shade(self, cx, w):
        """Bóng đổ mềm dưới chân (đặt sau viền)"""
        for x in range(int(cx - w), int(cx + w) + 1):
            for y in (self.h - 2, self.h - 1):
                if 0 <= x < self.w and not self.p[x, y][3] and (abs(x - cx) < w - 2 or y == self.h - 2): self.p[x, y] = (10, 22, 10, 80)
        return self


DAISY = ['.lwl.', 'lwwwm', 'wwyow', 'mwoom', '.mwm.']
STAR = ['..l..', '.lml.', 'lmymd', '.mod.', 'd...d']
BLOOM = ['.ll.ml.', 'llmlmmd', 'lmmymmd', '.mlyomd', 'lmmommd', 'lmd.mdd', '.dd.dd.']   # hoa 5 cánh to
POPPY = ['.lmmm.', 'llmmmd', 'lmkkmd', 'mmkymd', '.mddd.']
ROSE_ = ['.lmmm.', 'lmddmd', 'lmlmdd', 'mdmmdd', 'mmdddd', '.dddd.']
FL = {'white': dict(l=h('ffffff'), w=h('f6f2ea'), m=h('c9c6d6'), y=h('ffd84a'), o=h('e09a26')), 'yellow': dict(l=h('fff3a0'), m=h('ffcf3a'), d=h('d08a1c'), y=h('b8621a'), o=h('8a4414')),
      'purple': dict(l=h('e2b8ff'), m=h('b07ae8'), d=h('7444b4'), y=h('ffe07a'), o=h('e0a030')), 'blue': dict(l=h('c4e6ff'), m=h('74b4f4'), d=h('3c70c4'), y=h('fff0a0'), o=h('e8b83a')),
      'pink': dict(l=h('ffd6e4'), m=h('f78fb4'), d=h('c4507e'), y=h('ffe682'), o=h('e8a030')), 'red': dict(l=h('ff9a80'), m=h('e4483c'), d=h('a02430'), k=h('3a141c'), y=h('f0c050'))}
BUD = ['lm', 'md']


def tuft(c, cx, n=5, r=LEAF, hh=5, spread=6, seed=1):
    q = random.Random(seed)
    for i in range(n):
        t = (i / (n - 1) - .5) * 2 if n > 1 else 0
        c.line(cx + t * spread * .45, 22, cx + t * spread, 22 - hh * (1 - abs(t) * .45) - q.randint(0, 1), r[[1, 2, 3, 2, 1][i % 5]])


def flowers(col, head, spots, stem=LEAF, leaves=True, seed=1):
    c = C(); tuft(c, 12, 5, seed=seed, hh=5, spread=6)
    w = len(head[0]) // 2
    for x, y in spots: c.line(12 + (x - 12) * .35, 22, x, y + 2, stem[2], bend=(x - 12) * .08)
    if leaves:
        c.leaf(11, 21, 155, 7, 1.7, stem); c.leaf(13, 21, 28, 7, 1.7, stem)
    for x, y in spots:                                   # viền tối quanh từng bông để tách khỏi nhau
        for j, row in enumerate(head):
            for i, ch in enumerate(row):
                if ch != '.':
                    for a, b in ((1, 0), (-1, 0), (0, 1)): c.px(x - w + i + a, y - 2 + j + b, OL)
        c.stamp(x - w, y - 2, head, FL[col])
    return c.outline().shade(12, 9)


def cap(c, cx, cy, rx, ry, r, sw, sh, dots=None, gill='c9b08a', st=R('8a7458', 'b8a07a', 'dcc8a0', 'f4e8c8')):
    """Một cây nấm: chân + mũ tròn dẹt có mép dưới; (cx, cy) = tâm mép mũ"""
    for y in range(int(cy), int(cy + sh) + 1):
        for x in range(-sw, sw + 1): c.px(cx + x, y, st[3 if x == -sw + 1 else 2 if x < sw else 1] if y > cy + 1 else st[0])
    for x in range(-sw - 1, sw + 2): c.px(cx + x, cy + sh, st[1])
    for y in range(c.h):
        for x in range(c.w):
            if y == int(cy) + 1 and abs(x - cx) <= rx + 1: c.px(x, y, OL if abs(x - cx) > sw else c.p[x, y])
    c.ball(cx, cy, rx, ry, r, lambda x, y: y <= cy)
    for x in range(int(cx - rx) + 1, int(cx + rx)): c.px(x, cy + 1, h(gill) if abs(x - cx) < rx - 1 else OL)
    for x, y, k in dots or []: [c.px(cx + x + i, cy + y, k) for i in (0, 1)]


def sep(c, cx, cy, rx, ry):
    """Viền tối quanh mũ nấm đứng trước"""
    for y in range(c.h):
        for x in range(c.w):
            d = ((x - cx) / (rx + 1)) ** 2 + ((y - cy) / (ry + 1)) ** 2
            if d <= 1.02 and y <= cy + 1: c.px(x, y, OL)


def mush(r, kind='cap', dots=False, st=None, gill='c9b08a'):
    """Cụm nấm nhỏ, cao chừng 10 điểm ảnh (ngang gối nhân vật)"""
    c = C(); st = st or R('8a7458', 'b8a07a', 'dcc8a0', 'f4e8c8'); W = h('fff8e8')
    if kind == 'shelf':                                  # nấm sò: bám trên khúc gỗ mục
        c.ball(12, 20.4, 6.4, 2.3, BARK); c.ball(17.4, 20.2, 1.5, 1.9, WOOD); c.px(7, 19, LEAF[3]); c.px(8, 18, LEAF[2])
        for x, y, rx, ry in ((9, 17, 2.8, 2.2), (14, 16, 3.2, 2.6), (11, 19, 2.8, 2)):
            sep(c, x, y, rx, ry); c.ball(x, y, rx, ry, r, lambda a, b: b <= y); [c.px(a, y + 1, h('e8dcc4') if (a + y) % 2 else h('b8a68c')) for a in range(int(x - rx) + 1, int(x + rx))]
        return c.outline().shade(12, 8)
    cap(c, 15, 18, 2.4, 2.4, r, 0, 4, [(-1, -1, W)] if dots else None, gill, st)
    ry = 3.7 if kind == 'cap' else 2.9; sep(c, 10, 16, 4.3, ry)
    cap(c, 10, 16, 4.3, ry, r, 1, 6, None, gill, st)
    if dots: c.px(8, 14, W); c.px(10, 13, W); c.px(12, 15, W)
    tuft(c, 13, 3, hh=2, spread=3, seed=5)
    return c.outline().shade(12, 7)


def termite():
    c = C(); r = R('6a4a30', '94704a', 'bf9a6a', 'e2c494', 'f8e6c0'); st = R('9a8a70', 'c4b494', 'e6dabc', 'fbf4de')
    for x, y, rx, ry in ((15, 17, 2.4, 2.6), (9, 15, 3, 3.6), (12, 19, 2, 2)):
        sep(c, x, y, rx, ry); cap(c, x, y, rx, ry, r, 0, 22 - y, [], 'd8c8a8', st)
    c.ball(12, 22.6, 6, 1, DRY[:3]); return c.outline().shade(12, 7)


def herb():
    c = C()
    for a, l in ((168, 9), (12, 9), (142, 10), (38, 10), (112, 11), (68, 11)): c.leaf(12, 21, a, l, 2.1, SAGE)
    for x, y in ((7, 7), (12, 4), (17, 7)):               # chùm hoa trắng li ti kiểu cỏ thi
        c.line(12, 18, x, y + 2, SAGE[2])
        for a in range(-3, 4):
            for b in (0, 1): c.px(x + a, y + b, h('ffffff') if (a + b) % 2 else h('d6d0e8'))
        for a in (-1, 0, 1): c.px(x + a, y - 1, h('ffffff'))
        for a in (-2, 1): c.px(x + a, y, h('ffe07a'))
        for a in (-1, 1): c.px(x + a, y + 2, SAGE[2])
    return c.outline().shade(12, 9)


def tea():
    c = C(); c.line(12, 22, 12, 8, BARK[3]); c.line(12, 18, 6, 13, BARK[3]); c.line(12, 17, 18, 12, BARK[3])
    for x, y, a, l in ((12, 19, 175, 9), (12, 19, 5, 9), (7, 14, 160, 6), (17, 13, 20, 6), (12, 14, 150, 8), (12, 14, 30, 8), (6, 13, 105, 6), (18, 12, 75, 6)): c.leaf(x, y, a, l, 2, TEA)
    for a in (120, 60, 90): c.leaf(12, 9, a, 7, 1.5, [TEA[2], TEA[3], TEA[3], TEA[4], h('f4ffc4')], False)
    return c.outline().shade(12, 9)


def nut():
    c = C(); c.leaf(12, 21, 172, 11, 2.6, DRY); c.leaf(12, 21, 10, 11, 2.6, R('5a2414', '8c3a1c', 'c05a28', 'e8843c', 'ffb464'))
    G = R('4a5a1c', '6c8026', '96a838', 'c4cc58', 'e8ea90')                  # quả gai hé miệng
    for i in range(20): a = i * math.pi / 10; c.line(9, 13, 9 + math.cos(a) * 7, 13 + math.sin(a) * 6.4, G[1 + i % 3])
    c.ball(9, 13, 5.2, 4.8, G); N = R('3a1a0e', '5e2c16', '8a4522', 'b8683a', 'eab080')
    c.ball(9, 13.4, 3.9, 3.2, [h('f0dcae')] * 5); c.ball(9, 13.6, 3.1, 2.8, N); c.px(8, 12, N[4])
    for x, y in ((17, 18), (13, 20)):
        sep(c, x, y + 1, 3, 3); c.ball(x, y, 3.2, 2.9, N); c.px(x, y - 3, h('f0dcae')); c.px(x - 1, y - 1, N[4])
    return c.outline().shade(12, 11)


def honey():
    c = C(); c.ball(12, 19, 10.4, 3.8, BARK); [c.line(3 + i * 4, 18 + i % 2, 6 + i * 4, 18 + i % 2, BARK[1]) for i in range(4)]
    c.ball(21, 19, 1.8, 3.2, WOOD); H = R('9a5210', 'cf7e16', 'f4aa26', 'ffcf52', 'fff0a4')
    sep(c, 11, 16, 8, 11); c.ball(11, 11, 7.4, 7.6, H)
    for y in range(4, 19):
        for x in range(3, 20):
            if c.p[x, y] in H and (y % 4 == 0 and (x + (y // 4 % 2) * 2) % 4 < 3 or y % 4 != 0 and (x + ((y // 4) % 2) * 2) % 4 == 3): c.px(x, y, H[1])
    for x, y in ((7, 9), (11, 9), (9, 13), (13, 13), (14, 9)): c.px(x, y, H[4]); c.px(x + 1, y, H[3])
    for x, n in ((7, 4), (12, 6), (15, 3)):
        for k in range(n): c.px(x, 17 + k, H[3 if k < n - 1 else 4])
    c.leaf(4, 17, 130, 5, 1.6, LEAF); return c.outline().shade(12, 11)


def stump(): 
    c = C(); c.ball(12, 17, 9, 5.4, BARK)
    for x in range(4, 21):
        for y in range(9, 20):
            k = 3 if x < 8 else 2 if x < 14 else 1; k -= (x * 7 + y // 5) % 4 == 0; c.px(x, y, BARK[max(0, k)])
    for x, d in ((3, -1), (20, 1), (8, 0), (15, 0)): c.line(x, 18, x + d * 2, 22, BARK[2]); c.line(x + 1, 18, x + 1 + d * 2, 22, BARK[1])
    c.ball(12, 9, 9, 4.6, [BARK[3]] * 5); c.ball(12, 8.8, 7.8, 3.7, [WOOD[2], WOOD[2], WOOD[3], WOOD[3], WOOD[4]])
    for rx, ry in ((5.6, 2.5), (3, 1.3)):
        for i in range(60): a = i * math.pi / 30; c.px(round(12 + math.cos(a) * rx), round(8.8 + math.sin(a) * ry), WOOD[1])
    c.px(12, 9, WOOD[0]); c.line(14, 9, 19, 11, WOOD[0])
    for x, y in ((4, 14), (5, 13), (5, 15), (6, 14), (4, 16), (17, 6), (18, 7), (16, 6)): c.px(x, y, LEAF[3 if (x + y) % 2 else 2])
    tuft(c, 4, 3, hh=5, spread=3); tuft(c, 20, 3, hh=4, spread=3, seed=4); return c.outline().shade(12, 11)


def rock(v):
    c = C(); g = [((11, 15), 8.6, 7.4), ((18, 19), 4, 3.4)] if not v else [((8, 18), 5.6, 4.4), ((16, 17), 5.4, 5.2)]
    for (x, y), rx, ry in g:
        sep(c, x, y + 1, rx, ry)
        for yy in range(S):
            for xx in range(S):
                u, w = (xx - x) / rx, (yy - y) / ry
                if abs(u) ** 2.6 + abs(w) ** 2.3 > 1: continue
                k = 4 if w < -.45 - u * .3 and u < .45 else 3 if u + w * .7 < -.1 else 2 if u < .42 else 1       # mặt phẳng đẽo, không tròn như bóng
                if w > .62: k = max(0, k - 1)
                c.px(xx, yy, ROCK[k])
        c.line(x + rx * .1, y - ry * .3, x + rx * .35, y + ry * .35, ROCK[1])
    x, y = g[0][0]; 
    for a, b in ((-5, -3), (-4, -4), (-3, -5), (-5, -4), (-6, -2), (-2, -5), (-4, -3)): c.px(x + a, y + b - (0 if not v else -2), LEAF[3 if (a + b) % 2 else 2])
    tuft(c, 3, 3, hh=4, spread=2); tuft(c, 21, 3, hh=3, spread=2, seed=2); return c.outline().shade(12, 11)


def branch(v):
    c = C()
    def limb(x0, y0, x1, y1, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0)))
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            c.px(round(x), round(y) - 1, BARK[4]); c.px(round(x), round(y), BARK[3])
            if w: c.px(round(x), round(y) + 1, BARK[2])
    pts = [(2, 20, 21, 13), (9, 17, 6, 11), (15, 15, 19, 20)] if not v else [(2, 14, 21, 20), (8, 16, 13, 10), (15, 18, 10, 21)]
    for i, p in enumerate(pts): limb(*p, w=i == 0)
    x, y = pts[0][2:]; c.ball(x, y, 1.6, 2, WOOD)
    lf = [(6, 11, 120, 6, DRY), (6, 12, 40, 6, LEAF), (19, 19, 20, 5, DRY)] if not v else [(13, 10, 60, 6, LEAF), (13, 10, 150, 6, DRY), (10, 20, 190, 6, DRY)]
    for a, b, g, l, r in lf: c.leaf(a, b, g, l, 1.8, r)
    return c.outline().shade(12, 10)


def sign():
    """Biển gỗ cắm đất: khung tối, ván sáng, hình cái búa"""
    c = C()
    for x in (6, 17):
        for y in range(8, 23): c.px(x, y, BARK[3]); c.px(x + 1, y, BARK[1])
    for y in range(3, 16):
        for x in range(2, 22): c.px(x, y, BARK[1] if y in (3, 15) or x in (2, 21) else WOOD[0] if y in (7, 11) else WOOD[2] if (x * 5 + y * 3) % 11 else WOOD[1])
    for x in range(3, 21): c.px(x, 4, WOOD[3])
    for x, y in ((4, 5), (19, 5), (4, 13), (19, 13)): c.px(x, y, ROCK[1])
    c.line(9, 13, 13, 8, BARK[0]); c.line(10, 13, 14, 8, BARK[2])
    for i in range(6): c.px(10 + i, 5 + i // 2, ROCK[3]); c.px(10 + i, 6 + i // 2, ROCK[1]); c.px(10 + i, 7 + i // 2, ROCK[0])
    tuft(c, 6, 3, hh=4, spread=3); tuft(c, 18, 3, hh=3, spread=3, seed=4); return c.outline().shade(12, 9)


def clover():
    c = C()
    for x, y in ((6, 17), (17, 17), (12, 13)):
        c.line(12, 22, x, y + 1, LEAF[2])
        for a, b in ((-2, 0), (2, 0), (0, -2)): sep(c, x + a, y + b, 1.6, 1.6)
        for a, b in ((-2, 0), (2, 0), (0, -2)): c.ball(x + a, y + b, 1.9, 1.9, LEAF[1:]); c.px(x + a, y + b, LEAF[4])
    c.stamp(16, 8, ['.lm.', 'lmmd', 'mmdd', '.dd.'], FL['pink']); c.line(17, 12, 14, 20, LEAF[2]); return c.outline().shade(12, 8)


def pebbles():
    c = C()
    for x, y, a, b in ((7, 20, 4, 2.6), (15, 19, 4.6, 3.4), (12, 22, 2, 1.3)): sep(c, x, y, a, b); c.ball(x, y, a, b, ROCK)
    tuft(c, 20, 3, hh=5, spread=2); return c.outline().shade(12, 9)


def pinkflower():
    c = flowers('pink', BLOOM, [(12, 6)], seed=2); return c


M = dict(red=R('5e1418', '92201e', 'c8342a', 'ec5c40', 'ff9a72'), brown=R('3a2016', '5c3420', '855030', 'b07848', 'dcae78'), white=R('8c8a96', 'b4b2ba', 'd8d6d8', 'f0eeea', 'ffffff'),
         oyster=R('5c5660', '7e7680', 'a89ea2', 'd0c6c2', 'f2eae0'), glow=R('10583c', '188a50', '34c868', '84f490', 'e0ffc8'))
SPR = {
    'wild_yellow': lambda: flowers('yellow', STAR, [(6, 11), (17, 9), (12, 5)]), 'wild_purple': lambda: flowers('purple', BLOOM, [(6, 11), (16, 7)], seed=2),
    'wild_blue': lambda: flowers('blue', STAR, [(5, 9), (12, 5), (18, 11), (11, 13)], seed=3), 'wild_pink': lambda: flowers('pink', BLOOM, [(8, 7), (17, 12)], seed=4),
    'flowerWhite': lambda: flowers('white', DAISY, [(6, 12), (17, 11), (12, 6)]), 'flowerRed': lambda: flowers('red', POPPY, [(6, 10), (17, 7)], seed=2), 'clover': clover,
    'mush_red': lambda: mush(M['red'], dots=True), 'mush_brown': lambda: mush(M['brown'], 'fat'), 'mush_termite': termite, 'mush_oyster': lambda: mush(M['oyster'], 'shelf'),
    'mush_deathcap': lambda: mush(M['white'], gill='b8c49a', st=R('7e8468', 'a8ae8c', 'd2d6b4', 'f0f2dc')), 'mush_glow': lambda: mush(M['glow'], gill='a0ffb0', st=R('2a6a58', '4a9c80', '86d4ac', 'c8ffdc')),
    'g_tealeaf': tea, 'g_herb': herb, 'g_nut': nut, 'g_honey': honey, 'g_flower': pinkflower, 'stump': stump, 'rock0': lambda: rock(0), 'rock1': lambda: rock(1), 'branch0': lambda: branch(0), 'branch1': lambda: branch(1), 'stones': pebbles, 'sign': sign,
}


# ---------------- Bụi hái lượm ----------------
BERRY = ['.lm..', 'lmmd.', 'mmlmd', '.dmmd', '..dd.']
BB = {'mulberry': dict(l=h('e08ac0'), m=h('9a2e74'), d=h('54143e')), 'blueberry': dict(l=h('d0e8ff'), m=h('5a80e0'), d=h('2c3e94'))}


def bushes():
    p = os.path.join(A, 'pc', 'bushes2.png'); src = Image.open(p).convert('RGBA'); out = src.copy()
    XY = [(8, 9), (17, 6), (24, 11), (12, 15), (20, 17), (6, 19), (26, 20), (14, 23)]
    for i, k in enumerate(('mulberry', 'blueberry', 'herb', 'tea', 'rose', 'daisy', 'lavender')):
        pick = src.crop((i * 64 + 32, 0, i * 64 + 64, 32)); c = C(32, 32); q = pick.load()
        for y in range(32):
            for x in range(32):
                if q[x, y][3]: c.p[x, y] = tuple(min(255, int(v * 1.24)) for v in q[x, y][:3]) + (255,) if sum(q[x, y][:3]) > 100 else q[x, y]
        def head(x, y, rows, pal):
            w, hh = len(rows[0]) // 2, len(rows) // 2
            for j, row in enumerate(rows):
                for n, ch in enumerate(row):
                    if ch != '.':
                        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)): c.px(x - w + n + a, y - hh + j + b, h('16240f'))
            c.stamp(x - w, y - hh, rows, pal)
        if k in BB:
            for x, y in XY: head(x, y, BERRY, BB[k])
        elif k == 'rose':
            for x, y in XY[:7]: head(x, y, ROSE_, FL['red'])
        elif k == 'daisy':
            for x, y in XY[:7]: head(x, y, DAISY, FL['white'])
        elif k in ('herb', 'tea'):
            r = SAGE if k == 'herb' else TEA
            rr = [SAGE[1], SAGE[2], SAGE[3], SAGE[4], h('f4fff0')] if k == 'herb' else [TEA[1], TEA[2], TEA[3], TEA[4], h('f4ffc4')]
            for n, (x, y) in enumerate(((8, 12), (16, 9), (24, 13), (12, 19), (21, 20), (6, 20), (27, 21), (16, 26))):
                b = C(32, 32)
                for a in ((145, 35), (120, 20), (160, 60))[n % 3]: b.leaf(x, y, a, 5.5, 1.5, rr, False)
                b.outline(h('16240f')); c.im.alpha_composite(b.im); c.p = c.im.load()
                if k == 'herb' and n % 2: c.stamp(x - 1, y - 3, ['.w.', 'wyw', '.w.'], dict(w=h('ffffff'), y=h('ffd84a')))
        else:
            for x, y in ((6, 12), (11, 8), (16, 5), (21, 8), (26, 12), (13, 16), (20, 16)):
                for n in range(8):
                    w = 1 if 0 < n < 7 else 0
                    for a in range(-w, w + 1): c.px(x + a, y - 4 + n, FL['purple']['l' if a < 0 or n == 0 else 'm' if (n + a) % 3 else 'd'])
                c.px(x, y + 4, LEAF[3])
        out.paste(c.im, (i * 64, 0))
    out.save(p)


def grass():
    p = os.path.join(A, 'pc', 'grass.png'); g = Image.open(p).convert('RGBA')
    tiny = ['.l.', 'lyl', '.m.']; cl = [('white', 'w'), ('yellow', 'm'), ('blue', 'm'), ('pink', 'm')]
    for i, (col, _) in enumerate(cl):
        t = g.crop((i * 16, 0, i * 16 + 16, 16)); c = C(16, 16); c.im = t; c.p = t.load()
        for x, y in ((3, 4), (10, 9))[: 2 if i % 2 else 1]:
            for a, b in ((-1, 4), (1, 4), (3, 3), (0, 3), (2, 4)): c.px(x + a, y + b, h('2f5e1e'))
            c.px(x + 1, y + 3, LEAF[3]); c.px(x - 1, y + 3, LEAF[3]); c.stamp(x, y, tiny, FL[col]); c.px(x + 2, y + 2, FL[col]['m'])
        g.paste(t, ((4 + i) * 16, 0))
    g.save(p)


# ---------------- Icon túi đồ 16x16 ----------------
def icon(fn):
    c = C(16, 16); fn(c); return c.outline().im


def ic_leaf(r, n):
    def f(c):
        if n == 1: c.leaf(3, 13, 48, 14, 3.4, r); c.line(1, 15, 3, 13, r[1])
        else:
            c.line(3, 14, 8, 8, r[1]); c.leaf(7, 10, 8, 8, 2, r); c.leaf(6, 9, 100, 7, 2, r); c.leaf(8, 8, 52, 8, 2, r)
    return f


def ic_flower(col, head, two=False):
    def f(c):
        w = len(head[0]) // 2; c.line(7, 14, 8, 6, LEAF[2]); c.leaf(7, 13, 25, 6, 1.5, LEAF); c.leaf(7, 12, 155, 6, 1.5, LEAF); c.stamp(8 - w, 1, head, FL[col])
    return f


def ic_lav(c):
    for x, t in ((4, 4), (8, 1), (12, 4)):
        c.line(8, 14, x, t + 7, LEAF[2])
        for n in range(7):
            for a in range(-1 if 0 < n < 6 else 0, 2 if 0 < n < 6 else 1): c.px(x + a, t + n, FL['purple']['l' if a < 0 or n == 0 else 'm' if (n + a) % 3 else 'd'])
    c.line(6, 12, 10, 12, h('e8c050'))


def ic_herb(c):
    c.line(8, 15, 8, 5, SAGE[1])
    for a, l in ((165, 7), (15, 7), (130, 8), (50, 8)): c.leaf(8, 13, a, l, 1.9, SAGE)
    for x, y in ((8, 1), (4, 4), (12, 4)): c.stamp(x - 1, y, ['.w.', 'wyw', '.w.'], dict(w=h('ffffff'), y=h('ffd84a')))


def ic_nut(c):
    N = R('3a1a0e', '5e2c16', '8a4522', 'b8683a', 'eab080')
    c.leaf(8, 9, 60, 7, 1.8, DRY); c.ball(10.5, 10, 4, 3.8, N); c.px(9, 8, N[4]); sep(c, 5, 11, 3.8, 3.6); c.ball(5, 10.6, 4, 3.8, N); c.px(5, 6, h('f0dcae')); c.px(3, 9, N[4]); c.px(4, 8, N[4]); [c.px(x, 14, h('d8b888')) for x in range(3, 8)]


ICONS = {'tealeaf': ic_leaf(TEA, 3), 'herb': ic_herb, 'flower': ic_flower('pink', BLOOM), 'daisy': ic_flower('white', ['..lwl..', '.lwwwl.', 'lwwywwm', 'wwyyoww', 'mwwowwm', '.mwwwm.', '..mwm..']), 'rose': ic_flower('red', ROSE_), 'lavender': ic_lav, 'nut': ic_nut}


def icons():
    p = os.path.join(A, 'icons', 'icons'); im = Image.open(p + '.png').convert('RGBA'); d = json.load(open(p + '.json'))['frames']
    if isinstance(d, list): d = {f['filename']: f for f in d}
    for k, fn in ICONS.items(): f = d[k]['frame']; im.paste(icon(fn), (f['x'], f['y']))
    im.save(p + '.png')


def main():
    n = len(SPR); cols = 8; sheet = Image.new('RGBA', (cols * 26, -(-n // cols) * 26)); fr = {}
    for i, (k, fn) in enumerate(SPR.items()):
        x, y = i % cols * 26 + 1, i // cols * 26 + 1; sheet.paste(fn().im, (x, y))
        fr[k] = dict(frame=dict(x=x, y=y, w=S, h=S), rotated=False, trimmed=False, spriteSourceSize=dict(x=0, y=0, w=S, h=S), sourceSize=dict(w=S, h=S))
    os.makedirs(os.path.join(A, 'flora'), exist_ok=True); sheet.save(os.path.join(A, 'flora', 'flora.png'), optimize=True)
    json.dump(dict(frames=fr, meta=dict(image='flora.png', size=dict(w=sheet.width, h=sheet.height), scale='1')), open(os.path.join(A, 'flora', 'flora.json'), 'w'), separators=(',', ':'))
    bushes(); grass(); icons(); print('ok', n)


if __name__ == '__main__': main()
