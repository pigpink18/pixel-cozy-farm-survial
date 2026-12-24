"""Chân dung 48x48 cho hộp thoại: nhân vật chính + 9 dân làng, vẽ hoàn toàn bằng code.
Màu tóc / áo khớp với hình ngoài bản đồ (make_hero.py, make_npcs_pc.py). Nhân vật chính nền trong suốt (khung thoại có nền sẵn).
Chạy: python3 tools/make_portraits.py (cần numpy + pillow), chạy SAU make_npcs_pc.py
→ public/assets/fp/portrait.png, npc_<id>_face.png
"""
import math, os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public/assets/fp')
N = 48
Y, X = np.mgrid[0:N, 0:N] + 0.5
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
R = lambda *a: [hx(c) for c in a]
LINE = hx('#1a100f')
GRAIN = np.random.RandomState(3).rand(N, N)

SKIN = {'tan': R('#7e4a2f', '#a8673f', '#cd8c58', '#e3a86f', '#f3c48c'), 'fair': R('#96583f', '#c17f5a', '#e2a67a', '#f3c398', '#fddcb8'),
        'ruddy': R('#7c3f2c', '#a95c3e', '#cf8457', '#e59f70', '#f4bd8e')}
HAIR = {'brown': R('#24140f', '#40261a', '#5e3b27', '#7e5438', '#a2734e'), 'black': R('#0f0d12', '#1d1a20', '#2e2a32', '#454049', '#686170'),
        'blond': R('#7a4f1e', '#a8752e', '#d0a048', '#e8c46c', '#fae29a'), 'orange': R('#6a2a12', '#9a441c', '#c8642c', '#e4874a', '#f8b074'),
        'white': R('#77727c', '#a09ba4', '#c6c2c6', '#e2dfde', '#fbf9f4'), 'red': R('#3e100f', '#661d18', '#8c3024', '#b14a35', '#d67050')}
CLOTH = {'olive': R('#2e3a22', '#45552f', '#5f7440', '#7b9356', '#9ab070'), 'purple': R('#38203f', '#543060', '#744882', '#9464a2', '#b689c2'),
         'red': R('#4c1614', '#76211c', '#a03228', '#c24a3a', '#dd7058'), 'green': R('#24401f', '#375f2c', '#4f803e', '#6c9f54', '#90be74'),
         'yellow': R('#7e5a16', '#ab8022', '#d6aa34', '#eeca55', '#fbe48c'), 'army': R('#262b1c', '#3a412a', '#52593a', '#6c734e', '#898f68'),
         'orange': R('#6a300e', '#984814', '#c8661f', '#e68838', '#f8ae62'), 'navy': R('#16223a', '#233454', '#344c74', '#4a6794', '#6d8ab4'),
         'white': R('#8a8494', '#b2adb6', '#d6d2d2', '#edeae4', '#fffdf6'), 'blue': R('#1c3a68', '#2a5490', '#3e74b8', '#5c94d4', '#8ab6ea')}
STEEL, BRASS = R('#3a4350', '#66727e', '#98a4ac', '#ccd4d6'), R('#6a4312', '#a8741e', '#e0a836', '#ffdf80')


class Pic:
    def __init__(self, bg=None):
        self.a = np.zeros((N, N, 4), np.uint8)
        self.bg = bg

    def shade(self, m, l, rp):
        k = np.clip((l * len(rp)).astype(int), 0, len(rp) - 1)
        for i, c in enumerate(rp): self.a[m & (k == i)] = (*c, 255)

    def ell(self, cx, cy, rx, ry, rp, clip=None, lift=0.0, grain=0.05, line=False):
        u, v = (X - cx) / rx, (Y - cy) / ry
        d = u * u + v * v
        m = d <= 1
        if line:
            o = (((X - cx) / (rx + 1)) ** 2 + ((Y - cy) / (ry + 1)) ** 2 <= 1) & ~m
            self.a[o if clip is None else o & clip] = (*LINE, 255)
        if clip is not None: m &= clip
        nz = np.sqrt(np.clip(1 - d, 0, 1))
        self.shade(m, 0.42 - u * 0.28 - v * 0.26 + nz * 0.24 + lift + (GRAIN - 0.5) * grain, rp)

    def mask(self, pts):
        m, j = np.zeros((N, N), bool), len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj: m ^= ((yi > Y) != (yj > Y)) & (X < (xj - xi) * (Y - yi) / (yj - yi) + xi)
            j = i
        return m

    def poly(self, pts, rp, lift=0.0, strands=0.0, line=False, vert=True):
        """Mảng có khối: sáng ở trên-trái, thêm vân sợi tóc"""
        m = self.mask(pts)
        if line:
            p = np.pad(m, 1); o = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~m; self.a[o] = (*LINE, 255)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        u, v = (X - min(xs)) / (max(xs) - min(xs) + 1e-6), (Y - min(ys)) / (max(ys) - min(ys) + 1e-6)
        l = 0.82 - v * 0.42 - u * 0.26 + lift
        if strands: l = l + np.sin((X * 1.9 if vert else Y * 1.9) + (Y if vert else X) * 0.35) * strands
        self.shade(m, l, rp)

    def px(self, c, *pts):
        for x, y in pts:
            if 0 <= x < N and 0 <= y < N: self.a[int(y), int(x)] = (*c, 255)

    def row(self, c, y, x0, x1): self.px(c, *[(x, y) for x in range(x0, x1 + 1)])

    def out(self):
        al = self.a[..., 3] > 0
        p = np.pad(al, 1); p[-1] = True
        ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~al
        ring[-1] = False
        a = self.a.copy(); a[ring] = (*LINE, 255)
        im = Image.fromarray(a)
        if self.bg:
            b0, b1 = self.bg
            g = np.zeros((N, N, 4), np.uint8); g[..., 3] = 255
            d = np.hypot(X - 20, Y - 14) / 44 + ((X.astype(int) + Y.astype(int)) % 2) * 0.05
            for i in range(3): g[..., i] = np.where(d < 0.42, min(255, b0[i] + 14), np.where(d < 0.72, b0[i], b1[i]))
            o = Image.fromarray(g); o.alpha_composite(im); return o
        return im


def eyes(p, y, iris, brow, dx=4, big=0, lash=False, old=False, tilt=0, smile=False):
    """Mắt: mí trên tối, lòng trắng, tròng 2 điểm có ánh sáng. dx: nửa khoảng cách 2 mắt"""
    for s in (-1, 1):
        x = 23 + s * dx + (1 if s > 0 else 0)          # cột trong của tròng mắt
        o = lambda k: x + s * k                       # k tăng = ra phía thái dương
        if smile:                                      # mắt cười híp
            p.px(LINE, (o(-1), y + 1), (o(0), y), (o(1), y), (o(2), y + 1)); p.px(SH, (o(0), y + 1), (o(1), y + 1))
        else:
            h = 2 + big
            p.px(LINE, *[(o(k), y - 1) for k in (-1, 0, 1, 2)])
            for r in range(h): p.px(hx('#fff8ea'), (o(-1), y + r), (o(2), y + r)); p.px(iris[1], (o(0), y + r), (o(1), y + r))
            p.px(iris[0], (x, y), (x + s, y)); p.px(LINE, (x + (0 if s < 0 else s) - 0, y + (h - 2)))
            p.px(hx('#ffffff'), (min(x, x + s), y)); p.px(SH, *[(o(k), y + h) for k in (0, 1)])
            if lash: p.px(LINE, (o(3), y - 2), (o(3), y - 1))
        if old: p.px(SD, (o(3), y + 1), (o(4), y), (o(4), y + 2), (o(0), y + 4), (o(1), y + 4))
        by = y - 4 - big // 2
        p.px(brow[1], *[(o(k), by + (tilt if k < 0 else 0) + (1 if k == 3 else 0)) for k in (-1, 0, 1, 2, 3)])
        if not lash: p.px(brow[2], *[(o(k), by + 1) for k in (0, 1, 2)])


def face(p, sk, jaw=7.6, chin=33, ear=True, wide=9.4, top=20, cheek=None, kid=False):
    global SH, SD
    SH, SD = sk[2], sk[1]
    if ear:
        for s in (-1, 1): p.ell(24 + s * (wide + .3), 23.5, 2.2, 3, sk, lift=-.12, line=True); p.px(sk[1], (int(23.5 + s * (wide + .4)), 23))
    # viền mặt rồi khối mặt
    cap = ((X - 24) / wide) ** 2 + ((Y - top) / 11) ** 2 <= 1
    jw = ((X - 24) / jaw) ** 2 + ((Y - (chin - 10)) / 10) ** 2 <= 1
    m = cap | jw
    q = np.pad(m, 1); o = (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & ~m; p.a[o] = (*LINE, 255)
    p.shade(m, 0.78 - (X - 24) / wide * .16 - np.clip((Y - 24) / 14, 0, 1) * .16 - np.clip((X - 28) / 6, 0, 1) * .16, sk)
    for s in (-1, 1):
        if cheek: p.px(cheek, *[(23 + s * 6 + (s > 0) + k, 27) for k in (-1, 0, 1)], *[(23 + s * 6 + (s > 0) + k, 28) for k in (0,)])
    p.px(sk[2], (24, 25), (25, 26)); p.px(sk[1], (23, 27), (24, 27)); p.px(sk[4], (23, 25), (23, 26))


def mouth(p, y=30, kind='smile', lip=None):
    c = lip or hx('#7a3328')
    if kind == 'smile': p.row(c, y, 21, 26); p.px(c, (20, y - 1), (27, y - 1)); p.row(SH, y + 1, 22, 25)
    elif kind == 'grin': p.row(LINE, y - 1, 20, 27); p.row(hx('#fff6e6'), y, 21, 26); p.row(hx('#9a3a34'), y + 1, 22, 25)
    elif kind == 'gap': p.row(LINE, y - 1, 20, 27); p.row(hx('#fff6e6'), y, 21, 26); p.px(hx('#5a1c1c'), (24, y)); p.row(hx('#9a3a34'), y + 1, 22, 25)
    elif kind == 'smirk': p.row(c, y, 21, 26); p.px(c, (27, y - 1)); p.row(SH, y + 1, 22, 25)
    elif kind == 'lips': p.row(hx('#a03a38'), y - 1, 22, 25); p.row(hx('#c25a50'), y, 21, 26); p.px(hx('#7a2a28'), (20, y - 1), (27, y - 1)); p.row(hx('#e08a78'), y + 1, 22, 25)


def body(p, cl, sk, w=18, top=39, neck=4.6, collar='crew'):
    p.ell(24, top + 13, w, 14.5, cl, lift=.06, line=True)
    p.poly([(24 - neck, 30), (24 + neck, 30), (24 + neck + .6, top + 2), (24 - neck - .6, top + 2)], sk, lift=-.28, line=True)
    p.ell(24, top + .8, neck + 1.6, 3.2, sk, lift=-.18)
    if collar == 'crew':
        m = (((X - 24) / (neck + 3)) ** 2 + ((Y - top) / 4.8) ** 2 <= 1) & ~(((X - 24) / (neck + 1.2)) ** 2 + ((Y - top + .4) / 3.4) ** 2 <= 1) & (Y > top - .5)
        p.a[m] = (*cl[1], 255)
    elif collar == 'shirt':
        for s in (-1, 1): p.poly([(24 + s * 1, top + 5), (24 + s * (neck + 1), top - 2), (24 + s * (neck + 5), top + 2), (24 + s * 5, top + 8)], cl, lift=.12, line=True)
    # nếp vải
    for s, y in ((-1, 44), (1, 43), (-1, 47)): p.px(cl[1], (int(24 + s * 12), y), (int(24 + s * 11), y + 1))


def fringe(p, hr, pts, strands=.12, lift=0): p.poly(pts, hr, lift=lift, strands=strands, line=True)


GRN = (hx('#2e6b2c'), hx('#5aa83e')); BLU = (hx('#24507e'), hx('#4a90c8')); BRN = (hx('#4a2a16'), hx('#8a5a30')); HAZ = (hx('#5a4a1a'), hx('#a08838'))


def hero(p):
    sk, hr = SKIN['tan'], HAIR['brown']
    body(p, CLOTH['olive'], sk)
    p.poly([(10, 40), (14, 37), (32, 48), (26, 48)], R('#2a1a12', '#4a2f1f', '#6b4630', '#8a6044'), line=True)  # dây ba lô
    p.poly([(38, 40), (34, 37), (32, 48), (36, 48)], R('#2a1a12', '#4a2f1f', '#6b4630', '#8a6044'), lift=-.1, line=True)
    p.ell(24, 17, 11.2, 11.5, hr, line=True)
    face(p, sk)
    for x, y in ((18, 31), (19, 32), (20, 33), (22, 33), (24, 34), (26, 33), (28, 32), (29, 31), (21, 32), (27, 32), (23, 33), (25, 33)): p.px(sk[2], (x, y))  # râu lún phún
    eyes(p, 22, GRN, hr); mouth(p, 30, 'smirk')
    p.px(hx('#e8a890'), (30, 26), (31, 27), (31, 26)); p.px(sk[1], (30, 25), (32, 28))  # sẹo má
    fringe(p, hr, [(12.5, 23), (12, 13), (16, 6), (23, 4), (31, 5), (36, 12), (35.6, 23), (33.6, 21), (33.5, 16), (30, 13.5), (28, 16.5), (25.5, 13), (22, 17), (20, 13.5), (17, 18), (15, 16.5), (14.4, 21)])
    for a in ([(18, 8), (15, 2.5), (23, 5)], [(25, 6), (25, 1.5), (31, 6)]): fringe(p, hr, a, lift=.1)


def martha(p):
    sk, hr = SKIN['fair'], HAIR['white']
    p.ell(24, 6.5, 6.5, 5.6, hr, line=True, grain=.3)                        # búi tóc
    p.row(hx('#8a4aa0'), 11, 19, 28)
    body(p, CLOTH['purple'], sk, w=17)
    for s in (-1, 1): p.poly([(24 + s * 2, 46), (24 + s * 6, 37), (24 + s * 14, 41), (24 + s * 8, 48)], CLOTH['white'], line=True)  # khăn ren
    p.ell(24, 43.5, 2, 2, BRASS, line=True); p.px(hx('#c04a6a'), (23, 43), (24, 43))
    p.ell(24, 18, 11, 10.5, hr, line=True)
    face(p, sk, jaw=8, chin=33, cheek=hx('#eaa088'))
    eyes(p, 22, BLU, hr, old=True, smile=True); mouth(p, 30, 'smile', hx('#a84c48'))
    p.px(sk[1], (18, 29), (18, 30), (29, 29), (29, 30), (22, 14), (23, 14), (24, 14), (25, 14))
    fringe(p, hr, [(12.6, 24), (12, 14), (18, 8.5), (24, 8), (31, 9), (36, 15), (35.4, 24), (33.6, 21), (32.6, 16), (24, 11.8), (15.6, 16), (14.4, 21)])
    for s in (-1, 1):                                                        # kính lão gọng vàng
        x = 23 + s * 4 + (s > 0)
        ring = np.abs(np.hypot((X - x - .5 - s * .5) / 1.05, Y - 23) - 3.4) < .55; p.a[ring] = (*BRASS[1], 255); p.px(BRASS[3], (x - 1, 20))
    p.px(BRASS[2], (23, 22), (24, 22)); p.px(BRASS[2], (13, 27), (34, 27))


def frank(p):
    sk, hr = SKIN['ruddy'], HAIR['brown']
    cl = CLOTH['red']; body(p, cl, sk, w=20, neck=5.6, collar='shirt')
    pl = (p.a[..., 3] > 0) & (Y > 39) & (np.abs(X - 24) > 6)
    p.a[pl & ((X.astype(int) % 6) == 0)] = (*cl[0], 255); p.a[pl & ((Y.astype(int) % 5) == 0)] = (*cl[0], 255)  # caro
    for s in (-1, 1): p.poly([(24 + s * 9, 38.5), (24 + s * 13, 40), (24 + s * 13, 48), (24 + s * 9, 48)], CLOTH['navy'], line=True)
    p.ell(24, 17, 11.4, 11, hr, line=True)
    face(p, sk, jaw=9, chin=34, wide=9.8, cheek=hx('#dc8a66'))
    beard = [(14, 22), (15.6, 23), (17, 27.5), (20.5, 28), (27.5, 28), (31, 27.5), (32.4, 23), (34, 22), (33.6, 31), (29, 37), (24, 38.5), (19, 37), (14.4, 31)]
    p.poly(beard, hr, strands=.16, line=True); p.row(hx('#d89078'), 31, 21, 26); p.row(hx('#7a3328'), 30, 21, 26)
    p.poly([(17.5, 29.5), (20, 27.2), (24, 28), (28, 27.2), (30.5, 29.5), (24, 30)], hr, lift=.1)
    eyes(p, 22, BRN, hr)
    fringe(p, hr, [(12.4, 23), (12, 13), (16, 7), (24, 5), (32, 7), (36, 13), (35.6, 23), (34, 20), (33, 15), (28, 13), (20, 14), (15, 15), (14, 20)])
    p.poly([(33.5, 14), (38, 9), (39.3, 10.2), (35, 16)], BRASS, line=True); p.px(LINE, (38, 9))                                       # bút chì gài tai


def emily(p):
    sk, hr = SKIN['fair'], HAIR['blond']
    body(p, CLOTH['green'], sk, w=16, neck=3.8, collar='shirt')
    for s in (-1, 1): p.poly([(24 + s * 8, 39), (24 + s * 11, 40), (24 + s * 10, 48), (24 + s * 6.5, 48)], R('#3a2a1c', '#5a432c', '#7a5d3e', '#9a7a54'), line=True)
    p.ell(24, 17, 11.6, 11.5, hr, line=True)
    face(p, sk, jaw=7, chin=32.6, wide=9.2, cheek=hx('#f0a890'))
    p.px(hx('#d08a62'), (18, 26), (20, 26), (28, 26), (30, 26), (19, 25), (29, 25))                                                  # tàn nhang
    eyes(p, 22, GRN, hr, lash=True, big=1); mouth(p, 30, 'grin')
    fringe(p, hr, [(12.2, 25), (12, 13), (17, 6), (25, 4.4), (33, 7), (36.4, 14), (35.8, 25), (33.8, 22), (33, 16), (27, 10.5), (21, 15), (15.5, 17.5), (14.2, 22)])
    for i in range(5):                                                       # bím tóc vắt vai
        p.ell(35.5 + (i % 2) * 1.2 - i * .3, 26 + i * 4.1, 3.1, 2.8, hr, line=True, grain=.25)
    p.ell(35, 45.5, 2.8, 1.6, CLOTH['red'], line=True)
    p.poly([(13, 12), (24, 5.6), (35, 12), (35.6, 14.4), (24, 8.6), (12.4, 14.6)], CLOTH['red'], line=True)                             # khăn cài tóc


def timmy(p):
    sk, hr = SKIN['fair'], HAIR['orange']
    body(p, CLOTH['yellow'], sk, w=14, top=40, neck=3.4)
    p.ell(24, 18, 11.8, 11.6, hr, line=True)
    face(p, sk, jaw=8.4, chin=33, wide=9.8, top=21, cheek=hx('#f4a68a'))
    p.px(hx('#cc7a4c'), (17, 26), (19, 26), (18, 27), (29, 26), (31, 26), (30, 27), (22, 25), (26, 25))
    eyes(p, 22, BLU, hr, big=1); mouth(p, 30, 'gap')
    p.poly([(28, 18), (32, 16.6), (33, 18.4), (29, 20)], R('#b88a5a', '#dcb684', '#f0d4a4'), line=False)                                # miếng dán cá nhân
    fringe(p, hr, [(12, 23), (10.4, 15), (13, 13), (12, 8), (17, 8), (18, 3), (23, 6), (28, 2.4), (30, 7), (35.6, 6), (34.6, 11.6), (37.8, 15), (35.8, 23), (33.8, 19), (31, 14.6), (28, 18), (25, 13.6), (22, 18), (19, 14), (15.6, 18.6), (14, 20)])


def jack(p):
    sk, hr = SKIN['tan'], HAIR['black']
    cl = CLOTH['army']; body(p, cl, sk, w=19, neck=5.4)
    r = np.random.RandomState(4)
    for _ in range(9): x, y = r.randint(8, 40), r.randint(41, 48); m = (((X - x) / 3) ** 2 + ((Y - y) / 1.6) ** 2 <= 1) & (p.a[..., 3] > 0) & (Y > 41) & (np.abs(X - 24) > 5); p.a[m] = (*cl[r.choice([0, 1, 3])], 255)
    p.px(STEEL[2], (20, 42), (21, 43), (22, 44), (26, 44), (27, 43), (28, 42)); p.poly([(22.5, 44.5), (26, 44.5), (26, 48), (22.5, 48)], STEEL, line=True)  # thẻ bài
    p.ell(24, 17, 10.6, 11, hr, line=True)
    face(p, sk, jaw=8.4, chin=34, wide=9.4)
    for x in range(17, 32):
        for y in range(29, 35):
            if (x + y) % 2 and not (20 <= x <= 27 and y in (29, 30)) and ((x - 23.5) / 8) ** 2 + ((y - 24) / 10) ** 2 < 1: p.px(sk[1], (x, y))
    eyes(p, 22, BRN, hr, tilt=1); mouth(p, 30, 'smirk')
    p.px(sk[1], (18, 16)); p.px(hx('#f0b898'), (28, 17), (29, 18), (29, 19))
    fringe(p, hr, [(13.4, 20), (13, 12), (17, 6.6), (24, 5), (31, 6.6), (35, 12), (34.6, 20), (33.4, 17), (32, 13.6), (24, 12), (16, 13.6), (14.6, 17)], strands=.05)
    p.poly([(13, 14.5), (24, 11.6), (35, 14.5), (35, 17), (24, 14.2), (13, 17)], CLOTH['army'], lift=.1, line=True)                       # khăn buộc trán


def george(p):
    sk = SKIN['ruddy']; hr = HAIR['white']
    body(p, CLOTH['orange'], sk, w=20, neck=5.6)
    for s in (-1, 1): p.poly([(24 + s * 9, 39), (24 + s * 12, 40.4), (24 + s * 12, 48), (24 + s * 9, 48)], R('#9a9a5a', '#d2d27a', '#f4f4a4'), line=True)  # sọc phản quang
    face(p, sk, jaw=8.8, chin=34, wide=10, cheek=hx('#dc7e5c'))
    eyes(p, 23, BRN, hr, old=True)
    p.poly([(15.6, 30), (18.6, 27.4), (24, 28.4), (29.4, 27.4), (32.4, 30), (32, 33.6), (28.6, 32), (24, 31), (19.4, 32), (16, 33.6)], hr, strands=.16, line=True)  # ria quai
    p.row(hx('#8a3c30'), 32, 22, 25)
    hat = R('#6a4a10', '#a87a1a', '#dca82c', '#f4cc50', '#ffe890')
    m = Y < 17
    p.ell(24, 16, 12.4, 12, hat, clip=m, line=True)                         # mũ thợ mỏ + đèn
    p.poly([(9.6, 15.4), (38.4, 15.4), (39, 18), (9, 18)], hat, lift=-.12, line=True); p.poly([(22.6, 4.6), (25.4, 4.6), (25.8, 15), (22.2, 15)], hat, lift=.14)
    p.ell(24, 11.5, 4.2, 4, STEEL, line=True); p.ell(24, 11.5, 2.6, 2.5, R('#ffd060', '#fff0a8', '#ffffff'))
    p.px(hx('#4a3a34'), (30, 26), (31, 27), (17, 25), (30, 27))              # vết than


def walter(p):
    sk, hr = SKIN['tan'], HAIR['white']
    body(p, CLOTH['navy'], sk, w=18, neck=5, collar='shirt')
    p.ell(24, 19, 11, 10, hr, line=True)
    face(p, sk, jaw=8.4, chin=33)
    p.px(sk[1], (21, 17), (22, 17), (24, 17), (25, 17), (26, 17))
    beard = [(13.6, 22), (15.4, 23), (17, 28), (20.5, 28.4), (27.5, 28.4), (31, 28), (32.6, 23), (34.4, 22), (34.4, 32), (30.6, 39), (24, 42.6), (17.4, 39), (13.6, 32)]
    p.poly(beard, hr, strands=.18, line=True); p.row(hx('#a85a4a'), 31, 22, 25)
    p.poly([(16.8, 30.4), (20, 27.4), (24, 28.4), (28, 27.4), (31.2, 30.4), (24, 30.6)], hr, lift=.14)
    eyes(p, 22, BLU, hr, old=True)
    nv = CLOTH['navy']; p.ell(24, 13, 12.2, 9.4, nv, clip=Y < 15, line=True)  # mũ len ngư dân
    p.a[(p.a[..., 3] > 0) & (Y < 13) & ((X.astype(int) % 3) == 0) & (((X - 24) / 12) ** 2 + ((Y - 13) / 9.2) ** 2 < 1)] = (*nv[1], 255)
    p.poly([(11.4, 12.6), (36.6, 12.6), (37, 17), (11, 17)], nv, lift=.14, line=True)
    for x in range(13, 37, 3): p.px(nv[1], (x, 14), (x, 15))


def rosa(p):
    sk, hr = SKIN['fair'], HAIR['red']
    for s in (-1, 1): p.poly([(24 + s * 8, 12), (24 + s * 13.4, 20), (24 + s * 14.6, 33), (24 + s * 11.4, 41), (24 + s * 7, 38)], hr, strands=.16, lift=-.1, line=True)
    body(p, CLOTH['white'], sk, w=16, neck=3.8, collar='shirt')
    p.poly([(17, 42), (31, 42), (33, 48), (15, 48)], CLOTH['red'], line=True)
    p.ell(24, 17, 11.4, 11.4, hr, line=True)
    face(p, sk, jaw=7, chin=32.8, wide=9.2, cheek=hx('#ee9c86'), ear=False)
    eyes(p, 22, HAZ, hr, lash=True, big=1); mouth(p, 30, 'lips'); p.px(hx('#5a2a1c'), (29, 29))
    fringe(p, hr, [(12, 30), (11.4, 14), (16, 6.4), (24, 4.4), (32, 6.4), (36.6, 14), (36, 30), (33.6, 27), (33.4, 18), (30, 12.6), (21, 9.6), (17.6, 14), (14.8, 20), (14.2, 27)])
    wh = CLOTH['white']; p.poly([(13.6, 10), (18, 4.6), (24, 3), (30, 4.6), (34.4, 10), (30, 8.2), (24, 7), (18, 8.2)], wh, line=True)   # khăn bếp
    p.ell(13.4, 28.4, 1.2, 1.5, BRASS, line=True); p.ell(34.8, 28.4, 1.2, 1.5, BRASS, line=True)


def ben(p):
    sk, hr = SKIN['tan'], HAIR['brown']
    body(p, CLOTH['blue'], sk, w=13.6, top=40, neck=3.3)
    for y in (43, 46): m = (p.a[..., 3] > 0) & (Y.astype(int) == y) & (np.abs(X - 24) > 4.4 - (y - 43)); p.a[m] = (*CLOTH['white'][3], 255)
    p.ell(24, 18, 11.8, 11.4, hr, line=True)
    face(p, sk, jaw=8.6, chin=33, wide=9.8, top=21, cheek=hx('#e8936c'))
    eyes(p, 22, BRN, hr, big=1); mouth(p, 30, 'grin')
    fringe(p, hr, [(12, 24), (11.4, 14), (16, 8), (32, 8), (36.6, 14), (36, 24), (34, 21), (33.4, 17.8), (29, 16.4), (24, 17.4), (19, 16.4), (14.8, 17.8), (14, 21)])
    cap = CLOTH['red']; p.ell(24, 13, 12, 10, cap, clip=Y < 13, line=True); p.poly([(8, 12), (30, 11), (32, 14.6), (20, 15), (7.4, 15.4)], cap, lift=-.1, line=True)  # mũ lưỡi trai lệch
    p.ell(26, 8, 2.6, 2.4, CLOTH['white'], line=False); p.px(cap[2], (25, 7), (26, 8), (25, 8)); p.px(cap[0], (24, 3))


PEOPLE = {'lan': (martha, '#d9b0d0', '#b98ab4'), 'tu': (frank, '#e2b184', '#c08a5c'), 'mai': (emily, '#b9d69a', '#8fb270'), 'ti': (timmy, '#f4dd96', '#d8b862'),
          'ba': (jack, '#aab48c', '#828d66'), 'sau': (george, '#a99a8c', '#7d7066'), 'nam': (walter, '#9cc0dc', '#6f97b8'), 'hoa': (rosa, '#f0c0a4', '#d2957a'), 'bin': (ben, '#aecdf0', '#80a6d0')}
if __name__ == '__main__':
    p = Pic(); hero(p); p.out().save(os.path.join(OUT, 'portrait.png'), optimize=True)
    for k, (fn, a, b) in PEOPLE.items():
        p = Pic((hx(a), hx(b))); fn(p); p.out().save(os.path.join(OUT, f'npc_{k}_face.png'), optimize=True)
    print('ok', 1 + len(PEOPLE))
