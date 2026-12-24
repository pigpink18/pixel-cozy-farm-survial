"""Cây cảnh vẽ bằng code: sồi lớn, sồi tán rộng, bạch dương, liễu, thông cao, thông non, bụi rậm — đủ 4 mùa.
Tán lá = nhiều cụm chồng nhau, mỗi cụm sáng ở trên-trái (viền nắng vàng), tối ở dưới-phải.
Xuất public/assets/pc/trees2.png + trees2.json (khung: <loài>_<mùa 0-3>). Chạy: python3 tools/make_trees2.py
"""
import json
import math
import os
import random
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'assets', 'pc')
INK = (24, 20, 34)
# tối → sáng, màu cuối là viền nắng
PAL = {
    'oak': [[(18, 52, 44), (30, 84, 50), (52, 120, 50), (98, 156, 56), (196, 192, 76)],
            [(16, 56, 44), (28, 90, 48), (48, 126, 48), (90, 160, 52), (206, 196, 72)],
            [(84, 28, 40), (140, 50, 38), (190, 82, 36), (226, 126, 44), (250, 194, 88)], None],
    'birch': [[(34, 78, 46), (62, 116, 50), (104, 152, 56), (152, 186, 70), (226, 216, 106)],
              [(30, 80, 46), (56, 120, 50), (96, 154, 54), (144, 186, 66), (226, 216, 98)],
              [(120, 66, 34), (176, 108, 36), (218, 154, 44), (242, 194, 66), (255, 232, 134)], None],
    'willow': [[(24, 66, 48), (46, 102, 48), (88, 138, 50), (138, 172, 58), (222, 206, 90)],
               [(22, 66, 48), (42, 104, 48), (80, 138, 48), (130, 170, 56), (218, 204, 84)],
               [(100, 60, 34), (150, 100, 38), (192, 144, 46), (222, 184, 68), (248, 224, 126)], None],
    'pine': [[(14, 42, 46), (22, 66, 54), (34, 92, 58), (62, 122, 62), (158, 168, 80)]] * 3 + [[(16, 44, 54), (26, 66, 66), (40, 90, 78), (150, 178, 196), (240, 246, 252)]],
}
BARK = [(52, 30, 38), (88, 52, 44), (126, 80, 56), (166, 112, 74)]


class T:
    def __init__(s, w, h, seed):
        s.w, s.h, s.im = w, h, Image.new('RGBA', (w, h))
        s.p, s.r = s.im.load(), random.Random(seed)

    def px(s, x, y, c):
        x, y = int(x), int(y)
        if 0 <= x < s.w and 0 <= y < s.h:
            s.p[x, y] = tuple(c) + (255,)

    def clump(s, cx, cy, rx, ry, P, dim=0.0):
        """Một cụm lá: mép răng cưa tròn, bốn mảng màu, viền nắng trên-trái."""
        n, ph = s.r.randint(6, 8), s.r.random() * 6.28
        inside = lambda x, y: (lambda a, d: d <= 1 + 0.13 * math.sin(a * n + ph))(math.atan2(y - cy, x - cx), math.hypot((x - cx) / rx, (y - cy) / ry))
        for y in range(int(cy - ry * 1.2), int(cy + ry * 1.2) + 1):
            for x in range(int(cx - rx * 1.2), int(cx + rx * 1.2) + 1):
                if not inside(x, y):
                    continue
                u, v = (x - cx) / rx, (y - cy) / ry
                bump = 0.22 * math.sin(x * 1.25 + math.sin(y * 0.9 + ph) * 1.6) * math.sin(y * 1.35 + ph)
                t = -(u * 0.5 + v * 0.82) + bump - dim
                i = 0 if t < -0.55 else 1 if t < -0.08 else 2 if t < 0.42 else 3
                if i == 3 and dim < 0.2 and not (inside(x - 1, y - 2) and inside(x, y - 2)) and bump > -0.06:
                    i = 4
                if not inside(x + 1, y + 1) or not inside(x, y + 1):
                    i = 0
                s.px(x, y, P[i])

    def trunk(s, x, yb, w, h, B=BARK, lean=0.0, roots=True):
        for j in range(h):
            k = j / h
            ww = w * (1 - 0.3 * k) + (max(0, 4 - j) * 1.3 if roots else 0)
            cx = x + lean * j
            for i in range(int(round(cx - ww / 2)), int(round(cx + ww / 2))):
                f = (i - (cx - ww / 2)) / ww
                c = B[3] if f < 0.22 else B[2] if f < 0.55 else B[1] if f < 0.82 else B[0]
                if (i * 5 + (j + i % 3 * 3) // 4 * 7) % 11 == 0:
                    c = B[1] if c != B[1] else B[0]
                s.px(i, yb - j, c)

    def branch(s, x, y, a, ln, w, depth, B=BARK, snow=False):
        for k in range(int(ln)):
            x += math.cos(a); y += math.sin(a)
            for i in range(max(1, int(round(w)))):
                s.px(x + i, y, B[2] if i == 0 else B[1])
            if snow and k % 5 < 3 and abs(math.cos(a)) > 0.3:
                s.px(x, y - 1, (240, 246, 252))
        if depth:
            for d in (-0.55, 0.5):
                s.branch(x, y, a + d + s.r.uniform(-.15, .15), ln * 0.68, w * 0.6, depth - 1, B, snow)

    def snowfoot(s, x, yb, w):
        for i in range(w):
            for j in range(3 - abs(i - w // 2) * 3 // w):
                s.px(x - w // 2 + i, yb - j, (240, 246, 252) if j else (196, 212, 230))

    def done(s):
        q = s.im.copy().load()
        for y in range(s.h):
            for x in range(s.w):
                if not q[x, y][3] and any(0 <= x + a < s.w and 0 <= y + b < s.h and q[x + a, y + b][3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    s.p[x, y] = INK + (255,)
        return s.im


def oak(seed, m, wide=False):
    w, h = (78, 70) if wide else (62, 78)
    a = T(w, h, seed); P = PAL['oak'][m]; c = w / 2; yb = h - 2
    a.trunk(c, yb, 10 if wide else 9, 30)
    if P is None:
        for ang in (-2.35, -1.6, -0.8):
            a.branch(c - 1, yb - 26, ang, 14, 3.4, 3, snow=True)
        a.snowfoot(c, yb, 18)
        return a.done()
    for d in (-1, 1):
        a.branch(c, yb - 20, -1.57 + d * 0.8, 14, 3, 0)
    if wide:
        L = [(39, 14, 15, 11), (22, 20, 14, 11), (56, 20, 14, 11), (39, 24, 16, 11), (13, 32, 12, 9), (65, 32, 12, 9), (28, 36, 14, 10), (50, 37, 14, 10)]
    else:
        L = [(31, 13, 14, 11), (19, 21, 13, 11), (43, 21, 13, 11), (31, 26, 15, 11), (12, 34, 11, 9), (50, 35, 11, 9), (22, 41, 13, 10), (41, 42, 13, 10)]
    for i, (x, y, rx, ry) in enumerate(L):
        a.clump(x, y, rx, ry, P, 0.12 * (y > h * 0.42) + (0.12 if x > c + 6 else 0))
    return a.done()


def birch(seed, m):
    a = T(40, 74, seed); P = PAL['birch'][m]; yb = 72
    W = [(120, 116, 128), (176, 170, 172), (222, 216, 206), (246, 242, 230)]
    a.trunk(20, yb, 6, 50, W, 0.02)
    for j, i, w in ((6, 0, 3), (13, 2, 3), (19, -1, 2), (26, 1, 3), (33, 0, 2)):
        for k in range(w):
            a.px(18 + i + k, yb - j, (52, 44, 54))
    if P is None:
        for ang in (-2.3, -1.5, -0.8):
            a.branch(20, yb - 42, ang, 10, 2, 2, W, snow=True)
        a.snowfoot(20, yb, 14)
        return a.done()
    for x, y, rx, ry in ((20, 9, 9, 8), (13, 18, 9, 8), (27, 19, 9, 8), (20, 25, 10, 8), (10, 30, 8, 7), (30, 32, 8, 7), (19, 37, 9, 7)):
        a.clump(x, y, rx, ry, P, 0.1 * (y > 28))
    return a.done()


def willow(seed, m):
    a = T(66, 66, seed); P = PAL['willow'][m]; yb = 64
    a.trunk(33, yb, 10, 34)
    bare = P is None
    if bare:
        P = [(74, 64, 70), (104, 90, 86), (138, 120, 106), (190, 190, 200), (240, 246, 252)]
    if not bare:
        for x, y, rx, ry in ((33, 14, 17, 11), (19, 21, 14, 10), (47, 21, 14, 10), (33, 25, 16, 10)):
            a.clump(x, y, rx, ry, P)
    else:
        for ang in (-2.5, -1.9, -1.2, -0.6):
            a.branch(32, yb - 30, ang, 14, 3, 1, snow=True)
    for x in range(5, 62, 4 if bare else 3):  # rèm lá rủ
        u = (x - 33) / 29
        y0 = 13 + 15 * u * u; ln = a.r.randint(18, 30) - 5 * abs(u)
        for j in range(int(ln)):
            sway = math.sin(j * 0.22 + x) * 1.2
            t = j / ln
            for i in range(1 if bare or t > 0.8 else 3):
                c = P[4] if i == 0 and t < 0.16 else P[3] if i == 0 else P[2] if i == 1 else P[1]
                if (j + x) % 5 == 4:
                    c = P[max(0, P.index(c) - 1)]
                if x > 42 or t > 0.72:
                    c = P[max(0, P.index(c) - 1)]
                a.px(x + i + sway, y0 + j, c)
    if bare:
        a.snowfoot(33, yb, 18)
    return a.done()


def pine(seed, m, small=False):
    w, h, tiers = (30, 48, 4) if small else (46, 88, 6)
    a = T(w, h, seed); P = PAL['pine'][m]; c = w / 2; yb = h - 2
    a.trunk(c, yb, 4 if small else 7, 12)
    span = (yb - (7 if small else 9)) / tiers
    for t in range(tiers - 1, -1, -1):
        top = 2 + t * span * 0.94
        rad = (w / 2 - 2) * (0.34 + 0.66 * (t + 1) / tiers)
        hh = span * 1.75
        for j in range(int(hh)):
            k = j / hh
            half = rad * k ** 0.85
            for x in range(int(c - half - 2), int(c + half + 3)):
                u = (x - c) / max(1, rad)
                droop = 2.4 * abs(math.sin(x * 0.75 + t * 1.7 + seed))  # chùm kim rủ
                if abs(x - c) > half or j > hh - 1 - droop + 1.5 * abs(u):
                    continue
                edge = j > hh - 3.2 - droop
                v = -u * 0.7 - k * 0.55 + 0.42 + 0.16 * math.sin(x * 1.5 + j * 1.1)
                i = 0 if edge or v < -0.45 else 1 if v < 0.02 else 2 if v < 0.4 else 3
                if i == 3 and (x + j) % 4 == 0 and u < -0.15 and t < tiers - 1:
                    i = 4
                if m == 3 and k > 0.35 and u < 0.45 and not edge and (j + int(3 * math.sin(x * .8))) % 9 > 4:
                    i = 4 if u < 0.1 else 3
                a.px(x, top + j, P[i])
    if m == 3:
        a.snowfoot(int(c), yb, 12)
    return a.done()


def bush(seed, m, berry=None):
    a = T(30, 22, seed); P = PAL['oak'][m]
    if P is None:
        P = PAL['pine'][3]
    for x, y, rx, ry in ((9, 10, 7, 6), (20, 9, 8, 7), (7, 15, 6, 5), (23, 15, 6, 5), (15, 14, 9, 6)):
        a.clump(x, y, rx, ry, P, 0.1)
    if berry and m < 3:
        for x, y in ((8, 9), (14, 12), (20, 7), (24, 13), (11, 16), (18, 17)):
            a.px(x, y, berry); a.px(x + 1, y, berry); a.px(x, y + 1, tuple(v * 3 // 5 for v in berry)); a.px(x, y, tuple(min(255, v + 60) for v in berry))
    return a.done()


def young(seed, m):
    """Sồi non chặt được trong nông trại (44x58)."""
    a = T(44, 58, seed); P = PAL['oak'][m]; yb = 56
    a.trunk(22, yb, 7, 24)
    if P is None:
        for ang in (-2.35, -1.6, -0.8):
            a.branch(21, yb - 20, ang, 11, 2.6, 2, snow=True)
        a.snowfoot(22, yb, 14)
        return a.done()
    for x, y, rx, ry in ((22, 10, 11, 9), (13, 17, 10, 8), (31, 17, 10, 8), (22, 22, 11, 8), (11, 27, 8, 6), (33, 28, 8, 6), (22, 31, 11, 7)):
        a.clump(x, y, rx, ry, P, 0.12 * (y > 24))
    return a.done()


def stump(m, birchy=False):
    """Gốc cây còn lại sau khi chặt: mặt cắt có vòng năm, rễ xoè."""
    a = T(24, 20, 5); yb = 18
    B = [(120, 116, 128), (176, 170, 172), (222, 216, 206), (246, 242, 230)] if birchy else BARK
    a.trunk(12, yb, 11, 10, B)
    for y in range(4, 11):
        for x in range(5, 19):
            d = ((x + .5 - 12) / 6.4) ** 2 + ((y + .5 - 7.5) / 3.2) ** 2
            if d <= 1:
                a.px(x, y, (148, 98, 60) if d > .78 else (226, 184, 124) if int(d * 7) % 2 else (198, 150, 94))
    a.px(12, 7, (148, 98, 60))
    if m == 3:
        for x in range(6, 17):
            for y in range(4, 8 - abs(x - 11) // 4):
                a.px(x, y, (240, 246, 252))
    elif m < 2:
        for x, y in ((6, 14), (7, 14), (7, 15), (15, 16), (16, 15)):
            a.px(x, y, (92, 140, 54))
    return a.done()


def main():
    F = {}
    for m in range(4):
        F[f'young_{m}'] = young(4, m); F[f'stump_{m}'] = stump(m); F[f'stumpbirch_{m}'] = stump(m, True)
        F[f'oak_{m}'] = oak(3, m); F[f'oakwide_{m}'] = oak(8, m, True); F[f'birch_{m}'] = birch(5, m); F[f'willow_{m}'] = willow(9, m)
        F[f'pine_{m}'] = pine(2, m); F[f'pinelet_{m}'] = pine(6, m, True)
        F[f'bush_{m}'] = bush(4, m); F[f'bushred_{m}'] = bush(7, m, (206, 54, 66)); F[f'bushblue_{m}'] = bush(12, m, (120, 110, 210))
    W, x, y, rh, pos = 512, 0, 0, 0, {}
    for k, i in F.items():
        if x + i.width + 2 > W:
            x, y, rh = 0, y + rh + 2, 0
        pos[k] = (x, y); x += i.width + 2; rh = max(rh, i.height)
    S = Image.new('RGBA', (W, y + rh)); fr = {}
    for k, i in F.items():
        S.paste(i, pos[k])
        r = {'x': 0, 'y': 0, 'w': i.width, 'h': i.height}
        fr[k] = {'frame': {**r, 'x': pos[k][0], 'y': pos[k][1]}, 'rotated': False, 'trimmed': False, 'spriteSourceSize': r, 'sourceSize': {'w': i.width, 'h': i.height}}
    S.save(os.path.join(OUT, 'trees2.png'))
    json.dump({'frames': fr, 'meta': {'image': 'trees2.png', 'size': {'w': W, 'h': y + rh}, 'scale': '1'}}, open(os.path.join(OUT, 'trees2.json'), 'w'))
    print('ok', len(F), S.size)


if __name__ == '__main__':
    main()
