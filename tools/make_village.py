"""Nhà dân, cửa hàng trong làng và nhà hoang ở thị trấn — vẽ bằng code, cùng kiểu nhà nông trại
(viền đậm, mái ngói từng viên, vách ván / vữa / gỗ tròn, bồn hoa cửa sổ, dây leo, ống khói).
Xuất public/assets/village/village.png + village.json và src/villageData.js (vị trí cửa sổ, ống khói).
Chạy: python3 tools/make_village.py
"""
import json
import os
import random
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'village')
INK = (32, 16, 20)
GLASS, GLASS2, GLOW = (104, 128, 122), (158, 176, 158), (255, 214, 130)
LEAF = [(38, 84, 28), (58, 116, 34), (92, 152, 50), (134, 188, 74)]
WOOD = [(70, 36, 28), (106, 58, 38), (142, 84, 50), (178, 116, 70)]


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ramp(c):
    """4 sắc độ: tối → sáng, tối ngả tím, sáng ngả vàng."""
    return [mix(c, (40, 14, 34), 0.55), mix(c, (50, 20, 36), 0.28), c, mix(c, (255, 226, 160), 0.3)]


class Art:
    def __init__(s, w, h, seed):
        s.w, s.h = w, h
        s.im = Image.new('RGBA', (w, h))
        s.p = s.im.load()
        s.r = random.Random(seed)
        s.win, s.smoke = [], None

    def px(s, x, y, c, a=255):
        if 0 <= x < s.w and 0 <= y < s.h:
            if a < 255 and s.p[x, y][3]:
                s.p[x, y] = mix(s.p[x, y][:3], c, a / 255) + (255,)
            elif a == 255:
                s.p[x, y] = tuple(c) + (255,)

    def rect(s, x, y, w, h, c, a=255):
        for j in range(y, y + h):
            for i in range(x, x + w):
                s.px(i, j, c, a)

    def box(s, x, y, w, h, c, o=INK):
        s.rect(x, y, w, h, o)
        s.rect(x + 1, y + 1, w - 2, h - 2, c)

    # ---- vách ----
    def wall(s, x, y, w, h, kind, c):
        R = ramp(c)
        hi = mix(c, (255, 250, 230), 0.4)
        for j in range(h):
            for i in range(w):
                col = c
                if kind == 'board':  # ván ngang
                    k = j % 6
                    col = R[1] if k == 5 else hi if k == 0 else c
                    if k not in (0, 5) and (i * 7 + (j // 6) * 23) % 31 == 0:
                        col = mix(c, R[1], 0.4)
                elif kind == 'plank':  # ván dọc
                    k = i % 6
                    col = R[1] if k == 5 else hi if k == 0 else c
                elif kind == 'log':  # gỗ tròn
                    k = j % 6
                    col = (R[3], c, c, mix(c, R[1], 0.5), R[1], R[0])[k]
                    if k in (1, 2) and (i + (j // 6) * 9) % 17 < 3:
                        col = mix(c, R[1], 0.5)
                elif kind == 'stone':
                    row = j // 6
                    k, m = j % 6, (i + (row % 2) * 5) % 10
                    t = (row * 37 + ((i + (row % 2) * 5) // 10) * 53) % 5
                    base = mix(c, R[1] if t % 2 else hi, t * 0.09)
                    col = R[0] if k == 5 or m == 9 else mix(base, hi, 0.5) if k == 0 or m == 0 else base
                else:  # vữa
                    v = (i * 31 + j * 57 + (i * j) % 13) % 47
                    col = mix(c, R[1], 0.25) if v < 2 else hi if v == 9 else c
                s.px(x + i, y + j, col)

    def base(s, x, y, w):  # chân tường đá
        for i in range(w):
            for j in range(6):
                k = (i + (j // 3) * 4) % 8
                s.px(x + i, y + j, (72, 64, 66) if k == 7 or j % 3 == 2 else (150, 140, 132) if j % 3 == 0 else (120, 110, 106))

    def beam(s, x, y, w, h, c=None):
        W = c or WOOD
        s.rect(x, y, w, h, W[1])
        if h > w:
            s.rect(x, y, 1, h, W[3]); s.rect(x + w - 1, y, 1, h, W[0])
        else:
            s.rect(x, y, w, 1, W[3]); s.rect(x, y + h - 1, w, 1, W[0])

    # ---- mái ----
    def shade_tile(s, R, u, v, dark, seedk):
        t = (seedk * 2654435761 >> 7) % 10
        c = R[2] if t < 6 else mix(R[2], R[3], 0.5) if t < 8 else mix(R[2], R[1], 0.6)
        if u == 0:
            c = mix(c, R[3], 0.75)
        return mix(c, R[0], dark)

    def roof_gable(s, x0, y0, w, drop, T, c, thatch=False):
        """Mái chữ A nhìn từ trước: hai cánh ngói chảy xuống hai bên. Trả về hàm y mép dưới mái theo x."""
        R = ramp(c)
        cx = x0 + w // 2
        half = w // 2
        top = lambda d: y0 + int(d * drop / half)
        for d in range(half):
            for side in (-1, 1):
                x = cx - 1 - d if side < 0 else cx + d
                yt = top(d)
                for v in range(T):
                    if thatch:
                        n = (d * 13 + v * 7 + d * v) % 11
                        col = R[1] if (v + d // 3) % 9 == 8 else R[3] if n < 3 else R[2]
                        col = mix(col, R[0], 0.24 if side > 0 else 0)
                    else:
                        row = d // 6
                        u, m = d % 6, (v + (row % 2) * 5) % 10
                        k = row * 97 + (v + (row % 2) * 5) // 10 * 31 + (7 if side > 0 else 0)
                        col = s.shade_tile(R, 5 - u if side > 0 else u, m, 0.3 if side > 0 else 0, k)
                        if m == 9 or u == (5 if side < 0 else 5):
                            col = R[0]
                    s.px(x, yt + v, col)
                s.px(x, yt, INK); s.px(x, yt - 1, INK)
                # diềm gỗ dưới mái
                for v, cc in ((T, INK), (T + 1, WOOD[2] if side < 0 else WOOD[1]), (T + 2, WOOD[1] if side < 0 else WOOD[0]), (T + 3, INK)):
                    s.px(x, yt + v, cc)
        for x in (cx - half, cx + half - 1):
            yt = top(half - 1)
            s.rect(x, yt - 1, 1, T + 5, INK)
        # nóc + đầu xà
        s.box(cx - 4, y0 - 2, 8, T + 2, WOOD[2]); s.rect(cx - 3, y0 - 1, 2, T, WOOD[3]); s.rect(cx + 2, y0 - 1, 1, T, WOOD[1])
        s.box(cx - 4, y0 + T - 2, 8, 7, WOOD[3]); s.rect(cx - 2, y0 + T, 4, 3, WOOD[1]); s.rect(cx - 1, y0 + T + 1, 2, 1, WOOD[3])
        return lambda x: top(cx - 1 - x if x < cx else x - cx) + T + 4

    def roof_side(s, x0, y0, w, h, inset, c, thatch=False, gambrel=False, tin=False):
        """Mái ngang (nhìn mặt dài): từng hàng ngói so le."""
        R = ramp(c)
        for j in range(h):
            if gambrel:
                ins = int(inset * (1 - (j / (h * 0.45)) * 0.72)) if j < h * 0.45 else int(inset * 0.28 * (1 - (j - h * 0.45) / (h * 0.55)))
            else:
                ins = int(inset * (1 - j / (h - 1)))
            xa, xb = x0 + ins, x0 + w - ins
            row = j // 6
            for x in range(xa, xb):
                u, m = j % 6, (x - x0 + (row % 2) * 4) % 8
                k = row * 131 + ((x - x0 + (row % 2) * 4) // 8) * 17
                dark = 0.26 * max(0, ((x - x0) / w - 0.5) * 1.6) + 0.1 * (1 - j / h)
                if thatch:
                    n = (x * 13 + j * 5 + (x * j) % 7) % 11
                    col = R[1] if (j + (x // 5) % 3) % 10 == 9 else R[3] if n < 3 else R[2]
                    col = mix(col, R[0], dark)
                elif tin:
                    col = mix(R[3] if x % 5 == 0 else R[1] if x % 5 == 4 else R[2], R[0], dark + (0.35 if j % 14 == 13 else 0))
                else:
                    col = s.shade_tile(R, u, m, dark, k)
                    if m == 7 or u == 5:
                        col = R[0]
                    if u == 4 and m in (0, 6):
                        col = R[0]  # góc viên ngói bo tròn
                s.px(x, y0 + j, col)
            s.px(xa, y0 + j, INK); s.px(xb - 1, y0 + j, INK)
            s.px(xa + 1, y0 + j, mix(R[2], R[0], 0.4)); s.px(xb - 2, y0 + j, R[0])
        # nóc
        s.box(x0 + inset - 2, y0 - 3, w - 2 * inset + 4, 5, R[3]); s.rect(x0 + inset - 1, y0, w - 2 * inset + 2, 1, R[1])
        for x in range(x0 + inset + 4, x0 + w - inset - 2, 7):
            s.rect(x, y0 - 2, 1, 3, R[1])
        # diềm
        s.box(x0 - 1, y0 + h - 1, w + 2, 4, WOOD[2]); s.rect(x0, y0 + h, w, 1, WOOD[3])

    def eave(s, x, y, w):
        for j, a in ((0, 120), (1, 90), (2, 55), (3, 28)):
            s.rect(x, y + j, w, 1, (40, 20, 40), a)

    def moss(s, n=5):
        pts = [(x, y) for x in range(3, s.w - 3) for y in range(4, s.h // 2) if s.p[x, y][3] and s.p[x, y][:3] != INK]
        for _ in range(n):
            x, y = s.r.choice(pts)
            for _ in range(7):
                a, b = x + s.r.randint(-3, 3), y + s.r.randint(-1, 1)
                if 0 <= a < s.w and s.p[a, b][3] and s.p[a, b][:3] != INK:
                    s.px(a, b, s.r.choice(LEAF[1:3]))

    def chimney(s, x, y, h, c=(150, 128, 112)):
        s.wall(x, y, 11, h, 'stone', c)
        s.rect(x, y, 1, h, INK); s.rect(x + 10, y, 1, h, INK)
        s.box(x - 1, y - 4, 13, 5, mix(c, (255, 240, 210), 0.35)); s.rect(x + 2, y - 3, 7, 2, (34, 24, 28))
        s.smoke = [x + 5, y - 5]

    # ---- cửa, cửa sổ ----
    def window(s, x, y, w, h, shutter=None, flowers=None, curtain=None, board=False, awn=None, frame=(236, 214, 176)):
        s.box(x, y, w, h, frame)
        s.rect(x + 1, y + h - 2, w - 2, 1, mix(frame, WOOD[0], 0.4))
        s.rect(x + 2, y + 2, w - 4, h - 4, INK)
        gx, gy, gw, gh = x + 2, y + 2, w - 4, h - 4
        if board:
            s.rect(gx, gy, gw, gh, (22, 18, 20))
            for k, jj in enumerate((y + 2, y + h // 2 + 1)):
                for i in range(-1, w + 1):
                    yy = jj + (i // 6 if k else -(i // 6) + 1)
                    s.px(x + i, yy, WOOD[3]); s.px(x + i, yy + 1, WOOD[2]); s.px(x + i, yy + 2, WOOD[0])
        else:
            for j in range(gh):
                for i in range(gw):
                    s.px(gx + i, gy + j, GLASS2 if (i + j) % 9 in (2, 3) else GLASS)
            if curtain:
                R = ramp(curtain)
                for j in range(gh):
                    k = max(1, 3 - j // 3)
                    for i in range(k):
                        s.px(gx + i, gy + j, R[3] if i % 2 == 0 else R[2]); s.px(gx + gw - 1 - i, gy + j, R[2] if i % 2 else R[1])
            s.rect(gx + gw // 2, gy, 1, gh, frame); s.rect(gx, gy + gh // 2, gw, 1, frame)
            s.win.append([x + w // 2, y + h // 2])
        if shutter:
            R = ramp(shutter)
            for sx in (x - 5, x + w):
                s.box(sx, y, 5, h, R[2])
                for j in range(y + 2, y + h - 2, 2):
                    s.rect(sx + 1, j, 3, 1, R[1])
                s.rect(sx + 1, y + 1, 1, h - 2, R[3])
        if awn:
            s.awning(x - 2, y - 3, w + 4, 6, awn)
        if flowers:
            bx, bw = x - 2, w + 4
            s.box(bx, y + h - 1, bw, 5, WOOD[2]); s.rect(bx + 1, y + h, bw - 2, 1, WOOD[3])
            for i in range(bw):
                top = s.r.randint(1, 3)
                for j in range(top + 1):
                    s.px(bx + i, y + h - 1 - j, s.r.choice(LEAF[1:]))
                if s.r.random() < 0.35:
                    s.px(bx + i, y + h + 1, LEAF[2]); s.px(bx + i, y + h + 2, LEAF[1])
            for i in range(1, bw - 1, 3):
                f = s.r.choice(flowers); yy = y + h - 3 - s.r.randint(0, 1)
                s.px(bx + i, yy, f); s.px(bx + i + 1, yy, mix(f, (255, 255, 255), 0.45)); s.px(bx + i, yy + 1, mix(f, INK, 0.25))

    def door(s, x, yb, w, h, c, arch=True, step=True, glass=True, wreath=None, frame=None):
        R = ramp(c)
        F = frame or WOOD[2]
        y = yb - h
        s.box(x - 2, y - 2, w + 4, h + 2, F); s.rect(x - 1, y - 1, w + 2, 1, mix(F, (255, 230, 170), 0.35))
        s.rect(x, y, w, h, INK)
        for j in range(h - 1):
            for i in range(1, w - 1):
                if arch and j < 2 and (i < 3 - j or i > w - 4 + j):
                    continue
                k = i % 4
                s.px(x + i, y + 1 + j, R[1] if k == 0 else R[3] if k == 1 else R[2])
        if glass:
            s.box(x + w // 2 - 3, y + 4, 6, 6, GLASS2); s.px(x + w // 2 - 2, y + 7, GLASS); s.rect(x + w // 2, y + 5, 1, 4, INK)
        if wreath:
            for a, b in ((0, -2), (1, -2), (-1, -1), (2, -1), (-2, 0), (3, 0), (-2, 1), (3, 1), (-1, 2), (2, 2), (0, 3), (1, 3)):
                s.px(x + w // 2 - 1 + a, y + 7 + b, s.r.choice(LEAF[1:]))
            s.px(x + w // 2 - 1, y + 10, wreath); s.px(x + w // 2, y + 10, wreath); s.px(x + w // 2 + 1, y + 6, wreath)
        s.rect(x + w - 4, y + h // 2 + 2, 2, 2, (240, 196, 90))
        if step:
            s.box(x - 3, yb - 1, w + 6, 5, (152, 142, 132)); s.rect(x - 2, yb, w + 4, 1, (190, 180, 166)); s.rect(x - 2, yb + 2, w + 4, 1, (112, 102, 98))

    def lantern(s, x, y):
        s.rect(x, y, 3, 1, INK); s.rect(x + 1, y - 2, 1, 2, INK)
        s.box(x - 1, y, 5, 6, GLOW); s.rect(x + 1, y + 2, 1, 2, (255, 246, 214)); s.rect(x - 1, y, 5, 1, INK)

    def awning(s, x, y, w, h, cs):
        for i in range(w):
            c = cs[(i // 5) % 2]
            for j in range(h):
                s.px(x + i, y + j, mix(c, (255, 255, 255), 0.25) if j == 1 else mix(c, INK, 0.12 * (j > h - 4)))
            k = i % 5
            s.px(x + i, y, INK)
            s.px(x + i, y + h, INK if k in (0, 4) else c)
            if k not in (0, 4):
                s.px(x + i, y + h + 1, INK)
        s.rect(x, y, 1, h, INK); s.rect(x + w - 1, y, 1, h, INK)
        s.rect(x, y + h + 2, w, 2, (40, 20, 40), 70)

    def ivy(s, x, y, w, h, bloom=None):
        for j in range(h):
            for i in range(w):
                e = abs(i - w / 2) / (w / 2)
                if s.r.random() < 0.95 - e * 0.55 - (0.35 if j > h * 0.7 else 0):
                    s.px(x + i, y + j, s.r.choice(LEAF if s.r.random() < 0.75 else LEAF[2:]))
        if bloom:
            for _ in range(w * h // 16):
                a, b = x + s.r.randrange(w), y + s.r.randrange(h)
                s.px(a, b, bloom); s.px(a + 1, b, mix(bloom, (255, 255, 255), 0.4))

    def bush(s, x, yb, w, h, blooms=None):
        for j in range(h):
            for i in range(w):
                if ((i + .5 - w / 2) / (w / 2)) ** 2 + ((j + .5 - h) / h) ** 2 <= 1.0:
                    t = (h - j) / h + s.r.uniform(-.25, .25) - i / w * .25
                    s.px(x + i, yb - h + j, LEAF[3] if t > .85 else LEAF[2] if t > .5 else LEAF[1] if t > .2 else LEAF[0])
        if blooms:
            for _ in range(max(2, w // 3)):
                a, b, f = x + s.r.randint(2, w - 4), yb - s.r.randint(2, h - 1), s.r.choice(blooms)
                s.rect(a, b, 2, 2, f); s.px(a, b, mix(f, (255, 255, 255), .5))

    def sign(s, x, y, w, h, icon):
        s.box(x, y, w, h, (226, 186, 120)); s.rect(x + 1, y + 1, w - 2, 1, (248, 218, 158)); s.rect(x + 1, y + h - 2, w - 2, 1, (180, 132, 80))
        ox, oy = x + w // 2 - len(icon[0]) // 2, y + (h - len(icon)) // 2
        for j, row in enumerate(icon):
            for i, ch in enumerate(row):
                if ch in PAL:
                    s.px(ox + i, oy + j, PAL[ch])

    def outline(s):
        src = s.im.copy(); q = src.load()
        for y in range(s.h):
            for x in range(s.w):
                if not q[x, y][3] and any(0 <= x + a < s.w and 0 <= y + b < s.h and q[x + a, y + b][3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    s.p[x, y] = INK + (255,)
        return s


PAL = {'k': INK, 'r': (206, 62, 50), 'R': (240, 118, 88), 'o': (236, 138, 44), 'O': (250, 184, 88), 'g': (70, 134, 44), 'G': (126, 184, 68), 'w': (250, 244, 226),
       'b': (120, 72, 42), 'B': (166, 108, 62), 's': (128, 138, 150), 'S': (198, 208, 216), 'y': (246, 208, 86), 'p': (226, 128, 150), 'c': (88, 58, 40)}
CARROT = ['.......gG.', '......gGg.', '.....oOg.G', '....oOOogg', '...oOOoo..', '..oOoo....', '.oOo......', 'oo........']
HAMMER = ['..kkkkkk..', '.kSSSSssk.', '.ksssssk..', '..kkBbk...', '...kBbk...', '...kBbk...', '...kBbk...', '...kkkk...']
EGG = ['....ww....', '...wwww...', '..wwwwwp..', '..wwwwwp..', '..wwwwpp..', 'BBbBbBbBBb', '.BbBbBbBb.', '..bbbbbb..']
FISH = ['...sss...s', '.sSSSSs.ss', 'sSkSSSSss.', 'sSSSSSSss.', '.sSSSSs.ss', '...sss...s']
BOWL = ['..w..w....', '...w..w...', '..w..w....', 'rrrrrrrrrr', 'rRRRRRRRRr', '.rRRRRRRr.', '..rrrrrr..']


def tin(a, x, y, w, h, c=(142, 122, 110)):
    """Miếng tôn gỉ đóng vá lên mái / vách."""
    a.box(x, y, w, h, c)
    for i in range(x + 1, x + w - 1):
        for j in range(y + 1, y + h - 1):
            k = (i - x) % 3
            col = mix(c, (236, 226, 210), .32) if k == 1 else mix(c, INK, .28) if k == 0 else c
            if (i * 5 + j * 3 + x) % 11 < 3 and j > y + h // 2 - 1:
                col = mix(col, (170, 84, 40), .6)
            a.px(i, j, col)
    for i, j in ((x + 1, y + 1), (x + w - 2, y + 1), (x + 1, y + h - 2), (x + w - 2, y + h - 2)):
        a.px(i, j, (226, 220, 208))


def nail_board(a, x, y, w, slope=0, c=None):
    """Ván nhặt được đóng chéo."""
    c = c or (156, 116, 76)
    for i in range(w):
        yy = y + int(i * slope)
        a.px(x + i, yy - 1, INK); a.px(x + i, yy, mix(c, (255, 236, 190), .35)); a.px(x + i, yy + 1, c); a.px(x + i, yy + 2, mix(c, INK, .35)); a.px(x + i, yy + 3, INK)
    for e in (0, w - 1):
        a.rect(x + e, y + int(e * slope), 1, 3, INK)
    a.px(x + 2, y + int(2 * slope) + 1, (230, 226, 216)); a.px(x + w - 3, y + int((w - 3) * slope) + 1, (230, 226, 216))


def tarp(a, x, y, w, h, c):
    """Tấm bạt phủ chỗ dột, chằng dây."""
    R = ramp(c)
    for j in range(h):
        for i in range(w):
            wav = (i + j // 3) % 7
            a.px(x + i, y + j + (1 if i % 9 in (3, 4) and j == h - 1 else 0), R[3] if wav == 1 else R[1] if wav == 5 else R[2])
    for i in range(w):
        a.px(x + i, y - 1, INK); a.px(x + i, y + h, INK)
    for j in range(h):
        a.px(x - 1, y + j, INK); a.px(x + w, y + j, INK)
    for i, j in ((x, y), (x + w - 1, y), (x, y + h - 1), (x + w - 1, y + h - 1)):
        a.px(i, j, (232, 214, 170))
    a.rect(x + w // 2, y, 1, h, (206, 180, 128))


def stakes(a, x, yb, n):
    """Cọc nhọn chống zombie."""
    for k in range(n):
        h = 13 + (k * 5) % 4
        for j in range(h):
            xx = x + k * 4 - (h - j) // 6
            a.px(xx, yb - h + j, WOOD[3] if j > 2 else (232, 206, 156)); a.px(xx + 1, yb - h + j, WOOD[1] if j > 0 else INK)
            a.px(xx - 1, yb - h + j, INK) if a.p[max(0, min(a.w - 1, xx - 1)), yb - h + j][:3] != WOOD[3] else None
            a.px(xx + 2, yb - h + j, INK)
    a.rect(x - 2, yb - 6, n * 4 + 2, 1, (206, 180, 128)); a.rect(x - 2, yb - 5, n * 4 + 2, 1, (150, 118, 76))


def weather(a, k=.13):
    """Nắng mưa bạc màu: bớt rực, vệt nước chảy."""
    for y in range(a.h):
        for x in range(a.w):
            c = a.p[x, y]
            if c[3] and c[:3] != INK:
                g = sum(c[:3]) / 3
                streak = .1 if (x * 7 + (x // 3) * 5) % 17 < 3 and (y // 7 + x) % 3 else 0
                a.p[x, y] = mix(mix(c[:3], (g, g, g), k), (92, 74, 58), k * .55 + streak) + (255,)


def crate(a, x, yb, w, h, goods):
    a.box(x, yb - h, w, h, WOOD[2]); a.rect(x + 1, yb - h + 1, w - 2, 1, WOOD[3]); a.rect(x + 1, yb - h // 2, w - 2, 1, WOOD[0])
    for i in range(x + 1, x + w - 2, 3):
        c = goods[((i - x) // 3) % len(goods)]
        a.rect(i, yb - h - 2, 3, 3, c); a.px(i, yb - h - 2, mix(c, (255, 255, 255), .5)); a.px(i + 1, yb - h - 3, LEAF[2])


def barrel(a, x, yb):
    a.box(x, yb - 12, 9, 12, WOOD[2]); a.rect(x + 1, yb - 11, 2, 10, WOOD[3]); a.rect(x + 7, yb - 11, 1, 10, WOOD[1])
    for y in (yb - 9, yb - 4):
        a.rect(x, y, 9, 1, (92, 96, 104))


PINK, ROSE, YEL, WHT, BLU, VIO = (240, 140, 170), (220, 66, 82), (250, 208, 80), (252, 246, 232), (110, 160, 226), (170, 120, 210)


def build():
    B = {}
    B.update(village_homes())
    # ---- Nhà hoang ở thị trấn: đúng cỡ nhà làng nhưng bạc màu, cửa sổ đóng ván, mái thủng, cửa toang hoác ----
    B['ruin_a'] = home_gable(21, (120, 78, 72), (166, 156, 142), 'board', None, (70, 56, 50), None, None)
    B['ruin_b'] = home_long(22, (92, 100, 104), (172, 160, 140), 'plaster', None, (70, 56, 50), None, None, hien=False)
    B['ruin_small'] = small_ruin(23, (112, 90, 74), (158, 150, 140), 'board')
    B['ruin_store'] = big_shop(24, (98, 84, 92), (162, 148, 128), 'stone', [(122, 66, 60), (176, 166, 150)], ['..........'] * 6, (70, 56, 50))
    B['ruin_market'] = big_shop(25, (86, 100, 84), (150, 138, 124), 'plank', [(74, 96, 80), (176, 166, 150)], ['..........'] * 6, (70, 56, 50))
    for k, (x, w, h) in {'ruin_a': (55, 18, 30), 'ruin_b': (56, 18, 29), 'ruin_small': (47, 18, 29), 'ruin_store': (47, 18, 31), 'ruin_market': (47, 18, 31)}.items():
        B[k].hole = (x, w, h)
    for k in B:
        if k.startswith('ruin'):
            ruinize(B[k]); B[k].outline()
    return B


# ============================================================
#  Nhà làng đúng tỉ lệ người (người cao 26 px → cửa 18x30, cửa sổ 20 px, nhà rộng 6 ô, cửa hàng 7 ô)
# ============================================================
def epx(icon):
    """Phóng đôi biểu tượng mà vẫn mượt cạnh (Scale2x)."""
    h, w = len(icon), max(map(len, icon))
    g = lambda x, y: icon[y][x] if 0 <= y < h and 0 <= x < len(icon[y]) else '.'
    out = []
    for y in range(h):
        r0, r1 = '', ''
        for x in range(w):
            p, a, b, c, d = g(x, y), g(x, y - 1), g(x + 1, y), g(x - 1, y), g(x, y + 1)
            r0 += (a if c == a and c != d and a != b else p) + (b if a == b and a != c and b != d else p)
            r1 += (c if d == c and d != b and c != a else p) + (d if b == d and b != a and d != c else p)
        out += [r0, r1]
    return out


def porch(a, x, yb, w, h, roof, thatch=False):
    """Mái hien nhỏ trên cửa, hai cột gỗ chống."""
    for px in (x + 2, x + w - 5):
        a.beam(px, yb - h + 8, 3, h - 6); a.rect(px - 1, yb - h + 8, 1, h - 6, INK); a.rect(px + 3, yb - h + 8, 1, h - 6, INK)
        a.box(px - 2, yb - 1, 7, 4, (132, 122, 114))
    a.rect(x + 6, yb - h + 13, w - 12, 3, (40, 20, 40), 90)
    a.roof_side(x, yb - h, w, 10, 4, roof, thatch)


def home_gable(seed, roof, wall, kind, shutter, door, flowers, curtain, extra=None):
    """Nhà mái chữ A 96x120: cửa ở cột ô 3–4, cửa sổ lớn bên trái, gác xép có cửa sổ."""
    W, H = 96, 120
    a = Art(W, H, seed)
    yb, T, drop, y0 = H - 4, 32, 44, 8
    a.chimney(12, 26, 34)
    under = Art(W, H, seed)
    edge = under.roof_gable(0, y0, W, drop, T, roof)
    tmp = Art(W, H, seed); tmp.wall(8, 0, 80, yb, kind, wall)
    for x in range(8, 88):
        for y in range(edge(x) - 2, yb):
            a.p[x, y] = tmp.p[x, y]
    by = yb - 40
    a.beam(8, by, 80, 5); a.eave(10, by + 5, 76)
    a.beam(8, by + 5, 5, 35); a.beam(83, by + 5, 5, 35); a.beam(46, by + 5, 4, 35)
    if kind == 'plaster':  # khung gỗ chéo ở đầu hồi
        for d in range(14):
            for x in (26 + d, 69 - d):
                a.rect(x, by - d, 2, 2, WOOD[2]); a.px(x, by - d, WOOD[3])
    a.base(8, yb - 6, 80)
    a.rect(7, edge(8) - 2, 1, yb - edge(8) + 2, INK); a.rect(88, edge(87) - 2, 1, yb - edge(87) + 2, INK); a.rect(7, yb, 82, 1, INK)
    for x in range(8, 88):
        for j, al in enumerate((110, 85, 55, 30)):
            a.px(x, edge(x) + j, (40, 20, 40), al)
    a.im.alpha_composite(under.im); a.p = a.im.load()
    a.window(40, y0 + T + 13, 16, 17, curtain=curtain)
    a.window(19, yb - 32, 20, 19, shutter=shutter, flowers=flowers, curtain=curtain)
    a.door(55, yb, 18, 30, door, wreath=flowers[0] if flowers and seed % 2 else None, glass=not seed % 2)
    a.lantern(77, yb - 25)
    if extra:
        extra(a, yb)
    a.moss(5)
    return a


def home_long(seed, roof, wall, kind, shutter, door, flowers, curtain, thatch=False, dormer=True, hien=True, extra=None):
    """Nhà mái ngang 96x112: mái dốc lớn, cửa sổ mái, hien cửa."""
    W, H = 96, 112
    a = Art(W, H, seed)
    yb = H - 4
    a.chimney(70, 10, 24)
    a.wall(8, 56, 80, yb - 56, kind, wall)
    for x, w in ((8, 5), (46, 4), (83, 5)):
        a.beam(x, 60, w, yb - 60)
    a.base(8, yb - 6, 80)
    a.rect(7, 60, 1, yb - 60, INK); a.rect(88, 60, 1, yb - 60, INK); a.rect(7, yb, 82, 1, INK)
    a.roof_side(3, 15, 90, 48, 12, roof, thatch)
    a.eave(8, 67, 80)
    if dormer:
        R = ramp(roof)
        cx = 31
        a.wall(cx - 12, 32, 24, 23, kind, wall); a.rect(cx - 13, 34, 1, 21, INK); a.rect(cx + 12, 34, 1, 21, INK); a.rect(cx - 13, 55, 26, 1, INK)
        for d in range(17):
            for x in (cx - 1 - d, cx + d):
                yy = 20 + int(d * 0.85)
                a.px(x, yy, INK)
                for v in range(1, 6):
                    a.px(x, yy + v, R[3] if v == 1 else R[2] if x < cx else R[1])
                a.px(x, yy + 6, INK)
        a.window(cx - 8, 37, 16, 15, curtain=curtain)
    a.window(19, yb - 32, 20, 19, shutter=shutter, flowers=flowers, curtain=curtain)
    a.door(56, yb, 18, 29, door, wreath=flowers[0] if flowers and seed % 2 else None, glass=not seed % 2)
    if hien:
        porch(a, 47, yb, 36, 42, mix(roof, INK, .12), thatch)
    a.lantern(76 if not hien else 77, yb - 22)
    if extra:
        extra(a, yb)
    a.moss(5)
    return a


def big_shop(seed, roof, wall, kind, awn, icon, door, extra=None, curtain=None):
    """Cửa hàng 112x124: mái ngang, bảng hiệu lớn, mái hien sọc, hai tủ kính."""
    W, H = 112, 124
    a = Art(W, H, seed)
    yb = H - 4
    a.chimney(86, 9, 24)
    a.wall(8, 56, 96, yb - 56, kind, wall)
    a.base(8, yb - 6, 96)
    for x in (8, 40, 68, 99):
        a.beam(x, 60, 5 if x in (8, 99) else 4, yb - 60)
    a.rect(7, 60, 1, yb - 60, INK); a.rect(104, 60, 1, yb - 60, INK); a.rect(7, yb, 98, 1, INK)
    a.roof_side(3, 14, 106, 48, 14, roof)
    a.eave(8, 66, 96)
    a.window(15, yb - 33, 23, 23, curtain=curtain); a.window(74, yb - 33, 23, 23, curtain=curtain)
    a.door(47, yb, 18, 31, door)
    a.awning(9, yb - 47, 94, 10, awn)
    a.rect(38, 24, 1, 6, INK); a.rect(73, 24, 1, 6, INK)
    a.sign(32, 29, 48, 22, epx(icon))
    a.lantern(42, yb - 27)
    if extra:
        extra(a, yb)
    a.moss(6)
    return a


def big_ranch():
    a = Art(112, 128, 31)
    yb = 124
    red, W_ = (178, 58, 48), (250, 240, 220)
    a.wall(9, 56, 94, yb - 56, 'plank', red)
    a.roof_side(2, 12, 108, 54, 32, (126, 116, 116), gambrel=True)
    for d in range(29):  # đầu hồi giữa nhô ra
        yt = 22 + int(d * 1.12)
        for x in (55 - d, 56 + d):
            for y in range(yt, yb):
                k = x % 7
                a.px(x, y, mix(red, INK, .3) if k == 6 else mix(red, (255, 200, 150), .22) if k == 0 else red)
            for v, c in ((-5, INK), (-4, W_), (-3, W_), (-2, (214, 196, 168)), (-1, INK)):
                a.px(x, yt + v, c)
    for x in (26, 85):
        a.rect(x, 53, 1, yb - 53, INK)
    a.rect(8, 66, 1, yb - 66, INK); a.rect(103, 66, 1, yb - 66, INK)
    a.eave(9, 69, 17); a.eave(86, 69, 17)
    a.box(46, 36, 20, 17, W_); a.rect(48, 38, 16, 13, (44, 28, 24))
    for x in range(48, 64):
        for y in range(45 + (x * 5) % 3, 51):
            a.px(x, y, (232, 196, 96) if (x + y) % 3 else (190, 148, 62))
    a.sign(34, 58, 44, 21, epx(EGG))
    a.box(40, yb - 38, 32, 38, W_)
    a.rect(42, yb - 36, 28, 36, ramp(red)[1]); a.rect(55, yb - 36, 2, 36, INK)
    for i in range(34):
        for bx in (42, 57):
            for t in (0, 1):
                a.px(bx + min(12, i * 12 // 34 + t), yb - 35 + i, W_); a.px(bx + 12 - min(12, i * 12 // 34 + t), yb - 35 + i, W_)
    for x in (10, 88):
        a.window(x, yb - 33, 14, 17, frame=W_, flowers=[YEL, WHT])
    a.rect(8, yb, 96, 1, INK)
    a.lantern(33, yb - 28); a.lantern(76, yb - 28)
    for x, w in ((1, 15), (96, 15)):
        a.box(x, yb - 11, w, 14, (222, 182, 84))
        for i in range(x + 1, x + w - 1):
            for j in range(yb - 10, yb + 2):
                if (i * 3 + j * 5) % 7 < 2:
                    a.px(i, j, (246, 216, 126) if (i + j) % 2 else (176, 134, 56))
        a.rect(x + 4, yb - 11, 1, 14, (150, 60, 44)); a.rect(x + w - 5, yb - 11, 1, 14, (150, 60, 44))
    return a


def logs(a, x, yb, n):
    for j in range(n):
        for i in range(n - j):
            X, Y = x + 8 * i + 4 * j, yb - 8 - 7 * j
            a.rect(X + 1, Y, 7, 9, INK); a.rect(X, Y + 1, 9, 7, INK); a.rect(X + 2, Y + 1, 5, 7, WOOD[3]); a.rect(X + 1, Y + 2, 7, 5, WOOD[3]); a.rect(X + 2, Y + 2, 5, 5, WOOD[2]); a.rect(X + 3, Y + 3, 3, 3, WOOD[3]); a.px(X + 4, Y + 4, WOOD[1])


def flowerbed():
    """Khóm hoa thấp 16x13 trồng trong sân — bông nhỏ, đúng cỡ với người."""
    out = {}
    for n, cs in (('rose', [ROSE, PINK]), ('daisy', [WHT, YEL]), ('sun', [YEL, (244, 156, 60)]), ('violet', [VIO, BLU]), ('mix', [ROSE, YEL, WHT, VIO])):
        a = Art(16, 13, 300 + len(out))
        for k in range(3):
            a.bush(k * 5 - 1, 12, 8, 6 + k % 2)
        for i, (x, y) in enumerate(((1, 5), (5, 2), (9, 4), (13, 5), (3, 8), (8, 8), (12, 9))):
            c = cs[i % len(cs)]
            for p, q in ((0, 0), (1, 0), (0, 1), (1, 1)):
                a.px(x + p, y + q, mix(c, (255, 255, 255), .45) if p + q == 0 else mix(c, INK, .2) if p + q == 2 else c)
            a.px(x, y + 2, LEAF[1])
        a.outline(); out[f'bed_{n}'] = a
    return out


def village_homes():
    ORG = (244, 156, 60)
    TAN, OLIVE, BLUE, GREY = (170, 146, 102), (104, 112, 74), (86, 116, 138), (124, 128, 130)
    B = {}
    B['martha'] = home_gable(1, (196, 74, 78), (246, 226, 200), 'plaster', (214, 120, 140), (150, 76, 60), [PINK, ROSE, WHT], PINK,
                             lambda a, yb: (tin(a, 62, 34, 12, 12), nail_board(a, 50, yb - 45, 26, -.08), a.ivy(5, yb - 38, 9, 34, PINK), a.bush(0, yb + 3, 20, 12, [PINK, ROSE]), a.bush(77, yb + 3, 18, 11, [PINK, WHT])))
    B['house2'] = home_gable(3, (112, 84, 142), (206, 214, 226), 'board', (112, 84, 142), (96, 70, 110), [VIO, WHT, BLU], VIO,
                             lambda a, yb: (tin(a, 22, 42, 12, 13), tin(a, 66, 40, 11, 11, GREY), nail_board(a, 17, yb - 28, 24, -.12), nail_board(a, 17, yb - 20, 24, .1), a.bush(0, yb + 3, 17, 10, [VIO, BLU]), stakes(a, 78, yb + 2, 4)))
    B['frank'] = home_gable(4, (92, 124, 72), (178, 120, 74), 'log', (78, 104, 60), (112, 66, 42), [ROSE, WHT], (206, 92, 62),
                            lambda a, yb: (tin(a, 64, 36, 12, 11), logs(a, 0, yb + 3, 2), stakes(a, 78, yb + 2, 4)))
    B['rosa'] = home_gable(8, (218, 116, 58), (250, 232, 196), 'plaster', (196, 74, 58), (176, 70, 52), [ROSE, YEL, PINK], (240, 120, 90),
                           lambda a, yb: (tin(a, 20, 44, 11, 11), a.awning(49, yb - 38, 30, 6, [(206, 62, 50), WHT]), a.rect(80, yb - 52, 1, 4, INK), a.sign(68, yb - 58, 26, 17, epx(BOWL)[1:-1]),
                                          crate(a, 78, yb + 3, 17, 10, [(222, 70, 52), ORG, (120, 178, 60)]), a.bush(0, yb + 3, 17, 11, [ROSE, YEL])))
    B['jack'] = home_long(2, (62, 128, 142), (250, 226, 160), 'board', (62, 118, 160), (190, 74, 56), [ROSE, YEL, BLU], BLU,
                          extra=lambda a, yb: (tarp(a, 60, 30, 19, 17, OLIVE), a.bush(0, yb + 3, 17, 10, [YEL, ROSE]), barrel(a, 85, yb + 3)))
    B['emily'] = home_long(5, (104, 146, 74), (250, 244, 226), 'plaster', (88, 138, 78), (214, 158, 74), [YEL, WHT, ORG], (170, 206, 130),
                           extra=lambda a, yb: (tin(a, 60, 40, 14, 11), a.ivy(83, yb - 38, 9, 34, YEL), a.bush(0, yb + 3, 19, 12, [YEL, ORG]), a.bush(80, yb + 3, 16, 10, [YEL])))
    B['george'] = home_long(6, (120, 104, 108), (178, 164, 150), 'stone', (150, 82, 56), (126, 74, 46), [ROSE, YEL], (226, 164, 90),
                            extra=lambda a, yb: (tin(a, 60, 28, 13, 12), tin(a, 12, 48, 11, 9, GREY), nail_board(a, 17, yb - 27, 24, .1), barrel(a, 1, yb + 3), barrel(a, 85, yb + 3)))
    B['walter'] = home_long(7, (216, 172, 88), (150, 184, 200), 'board', (240, 236, 220), (64, 104, 138), [BLU, WHT], WHT, thatch=True, dormer=False,
                            extra=lambda a, yb: (tarp(a, 66, 24, 15, 22, BLUE), a.sign(24, 32, 32, 18, epx(FISH)), a.bush(0, yb + 3, 17, 10, [BLU]), barrel(a, 85, yb + 3)))
    B['hall'] = home_long(13, (150, 92, 70), (214, 196, 170), 'stone', (92, 124, 72), (104, 66, 46), [WHT, PINK], WHT,
                          extra=lambda a, yb: (tin(a, 60, 32, 14, 12), nail_board(a, 17, yb - 28, 24, .1), nail_board(a, 17, yb - 20, 24, -.1), crate(a, 1, yb + 3, 16, 11, [(222, 176, 92)]), barrel(a, 85, yb + 3)))
    B['store'] = big_shop(11, (184, 66, 56), (248, 226, 182), 'board', [(206, 62, 50), WHT], CARROT, (86, 130, 92), curtain=WHT,
                          extra=lambda a, yb: (tin(a, 14, 46, 13, 11), tin(a, 86, 34, 11, 11, GREY), crate(a, 14, yb + 3, 25, 10, [(222, 70, 52), (120, 178, 60), ORG, (150, 90, 170)]), crate(a, 73, yb + 3, 25, 10, [ORG, (246, 210, 90), (222, 70, 52)]), a.ivy(101, 62, 9, 38, PINK)))
    B['carpenter'] = big_shop(12, (86, 112, 124), (190, 132, 82), 'log', [(74, 120, 76), (244, 226, 180)], HAMMER, (134, 78, 46),
                              extra=lambda a, yb: (tin(a, 86, 42, 13, 12), tin(a, 20, 24, 11, 9), nail_board(a, 72, yb - 27, 27, .08),
                                                   [a.box(9 + i * 5, yb - 22 - (i * 7) % 6, 5, 25 + (i * 7) % 6, (WOOD[3], (206, 146, 90), WOOD[2])[i % 3]) for i in range(4)], logs(a, 74, yb + 3, 3)))
    B['ranch'] = big_ranch()
    B['home'] = home_gable(15, (190, 84, 54), (222, 192, 160), 'board', (96, 126, 96), (140, 74, 54), [WHT, YEL, ROSE], (226, 190, 130),
                           lambda a, yb: (tin(a, 60, 34, 13, 12), tin(a, 20, 44, 12, 12, GREY), nail_board(a, 14, yb - 38, 30, .06), a.bush(0, yb + 3, 17, 10, [WHT, YEL]), barrel(a, 85, yb + 3)))
    tin(B['ranch'], 11, 46, 12, 12); tin(B['ranch'], 90, 38, 11, 11, GREY)
    for a in B.values():
        weather(a, .1); a.outline()
    return B


def small_ruin(seed, roof, wall, kind):
    """Nhà nhỏ 80x104 mái ngang, cửa ở cột ô thứ 4."""
    a = Art(80, 104, seed)
    yb = 100
    a.chimney(14, 9, 22)
    a.wall(7, 50, 66, yb - 50, kind, wall)
    for x, w in ((7, 4), (40, 3), (69, 4)):
        a.beam(x, 54, w, yb - 54)
    a.base(7, yb - 6, 66)
    a.rect(6, 54, 1, yb - 54, INK); a.rect(73, 54, 1, yb - 54, INK); a.rect(6, yb, 68, 1, INK)
    a.roof_side(3, 13, 74, 44, 10, roof)
    a.eave(7, 61, 66)
    a.window(15, yb - 32, 19, 18)
    a.door(47, yb, 18, 29, (70, 56, 50), glass=False)
    return a


def ruinize(a):
    r = a.r
    wins, a.win, a.smoke = a.win, [], None
    for x, y in wins:  # kính vỡ, đóng ván chéo
        a.rect(x - 7, y - 6, 14, 12, (22, 18, 24))
        for i, j in ((-6, -5), (-5, -5), (-6, -4), (5, 4), (4, 4), (5, 3)):
            a.px(x + i, y + j, GLASS2)
        nail_board(a, x - 11, y - 5, 22, .12, (138, 110, 84)); nail_board(a, x - 10, y + 2, 21, -.14, (124, 98, 76))
    top = 14
    for n in range(4):  # mái sập từng mảng, lộ rui kèo
        x, y = r.randint(18, a.w - 20), r.randint(top + 8, top + 34)
        rx, ry = r.uniform(5, 10), r.uniform(4, 6.5)
        for i in range(-12, 13):
            for j in range(-8, 9):
                d = (i / rx) ** 2 + (j / ry) ** 2 + .22 * ((i * 5 + j * 3 + n) % 4 - 1.5) * .5
                if d < 1 and 0 <= x + i < a.w and 0 <= y + j < a.h and a.p[x + i, y + j][3]:
                    a.px(x + i, y + j, INK if d > .74 else (108, 76, 56) if (i + 12) % 6 == 0 else (80, 54, 44) if (i + 12) % 6 == 1 else (24, 18, 26))
    x, w, h = a.hole; yb = a.h - 4  # cửa bật tung, bên trong tối om
    a.rect(x + 1, yb - h + 1, w - 2, h - 1, (16, 12, 20))
    for j in range(h - 3):
        a.rect(x + 1, yb - h + 2 + j, 5 - j // 14, 1, WOOD[1] if j % 7 else WOOD[0])
    a.rect(x + 8, yb - 3, 7, 2, (52, 40, 40)); a.rect(x + 12, yb - 6, 3, 3, (64, 50, 46))
    for y in range(a.h):  # bạc màu + vệt bẩn chảy dọc
        for x in range(a.w):
            c = a.p[x, y]
            if c[3] and c[:3] != INK:
                g = sum(c[:3]) / 3
                a.p[x, y] = mix(mix(c[:3], (g, g, g), .3), (58, 54, 66), .1 + (.13 if (x * 7 + y // 5) % 13 < 2 else 0)) + (255,)
    for y in range(a.h - 40, a.h - 18):  # đèn trước cửa đã tắt từ lâu
        for x in range(a.w):
            if a.p[x, y][0] > 190 and a.p[x, y][2] < 170 and a.p[x, y][3]:
                a.px(x, y, (74, 70, 76))
    a.ivy(2, a.h - 52, 10, 48); a.ivy(a.w - 13, a.h - 34, 11, 31); a.ivy(a.w // 2 - 20, 16, 16, 9)
    a.bush(4, a.h - 1, 15, 8)


def barn_farm():
    """Chuồng bò 112x100 của nông trại — cùng kiểu trại chăn nuôi trong làng."""
    a = big_ranch(); a.sign = None
    red = (178, 58, 48)
    for x in range(33, 79):  # bỏ bảng hiệu, thay bằng vách ván
        for y in range(57, 80):
            k = x % 7
            a.px(x, y, mix(red, INK, .3) if k == 6 else mix(red, (255, 200, 150), .22) if k == 0 else red)
    tin(a, 11, 46, 12, 12); tin(a, 90, 38, 11, 11, (124, 128, 130)); nail_board(a, 42, 64, 28, .08)
    weather(a, .1); return a.outline()


def coop_farm():
    """Chuồng gà 80x84: nhà sàn gỗ, ổ đẻ bên hông, cầu thang cho gà."""
    a = Art(80, 84, 41); yb = 80
    for x in (9, 38, 64):
        a.beam(x, 58, 5, yb - 58); a.rect(x - 1, 58, 1, yb - 58, INK); a.rect(x + 5, 58, 1, yb - 58, INK)
    a.rect(14, 62, 24, 12, (40, 26, 38), 120); a.rect(43, 62, 21, 12, (40, 26, 38), 120)
    a.wall(6, 30, 62, 28, 'plank', (182, 126, 78)); a.beam(5, 56, 64, 4); a.rect(5, 60, 64, 1, INK)
    a.rect(5, 34, 1, 24, INK); a.rect(68, 34, 1, 24, INK)
    a.wall(66, 42, 12, 15, 'plank', (156, 104, 66)); a.box(64, 38, 16, 5, WOOD[3]); a.rect(78, 42, 1, 15, INK); a.rect(66, 57, 13, 1, INK)
    for x in range(68, 77):
        a.px(x, 50, (246, 216, 126)); a.px(x, 51, (206, 162, 74))
    a.rect(70, 48, 3, 2, (250, 244, 230))
    a.roof_side(2, 6, 70, 28, 8, (184, 84, 62)); a.eave(6, 37, 62)
    a.box(11, 40, 14, 18, WOOD[2]); a.rect(13, 42, 10, 16, (28, 18, 26)); a.rect(13, 55, 10, 3, (222, 182, 84))
    a.box(34, 42, 22, 12, WOOD[3])
    for i in range(18):
        for j in range(8):
            a.px(36 + i, 44 + j, (196, 204, 204) if i % 3 == 0 or j % 3 == 0 else (38, 28, 36))
    for k in range(20):  # cầu thang
        a.rect(13 - k // 3, 58 + k, 11, 1, WOOD[3] if k % 4 == 0 else WOOD[1]); a.px(12 - k // 3, 58 + k, INK); a.px(24 - k // 3, 58 + k, INK)
    tin(a, 46, 14, 11, 10); a.moss(4); a.bush(54, yb + 2, 15, 8, [YEL, WHT]); a.lantern(29, 44)
    weather(a, .1); return a.outline()


def torch(k):
    """Đuốc cây 16x40: cọc gỗ chẻ, dây thừng, giẻ tẩm dầu; k = None là đuốc tắt."""
    a = Art(16, 40, 70 + (k or 0))
    a.rect(7, 17, 3, 21, WOOD[1]); a.rect(7, 17, 1, 21, WOOD[3]); a.rect(9, 17, 1, 21, WOOD[0])
    for y in (22, 29, 34):
        a.px(8, y, WOOD[0]); a.px(7, y + 1, WOOD[2])
    a.rect(6, 23, 5, 1, (196, 168, 116)); a.rect(6, 25, 5, 1, (168, 138, 90)); a.px(11, 26, (196, 168, 116)); a.px(11, 27, (168, 138, 90))
    a.rect(6, 13, 5, 5, (94, 72, 56) if k is not None else (74, 62, 56)); a.rect(6, 13, 1, 5, (132, 104, 76)); a.rect(6, 15, 5, 1, (54, 40, 36))
    a.rect(5, 17, 7, 1, (96, 98, 106)); a.rect(5, 12, 7, 1, (40, 30, 30))
    for x, y, w, h in ((4, 36, 4, 3), (9, 37, 4, 2), (6, 37, 5, 2)):  # đá chèn chân
        a.rect(x, y, w, h, (128, 120, 114)); a.rect(x, y, w, 1, (168, 160, 150))
    if k is None:
        a.outline(); a.px(8, 9, (120, 116, 116), 255); a.px(9, 7, (100, 96, 98), 255)
        return a
    a.outline()
    lean, tall = ((0, 11), (1, 12), (0, 10), (-1, 12))[k]
    for part, c in ((1.0, (206, 70, 34)), (0.74, (244, 140, 44)), (0.48, (255, 206, 92)), (0.24, (255, 246, 206))):
        h = tall * (0.45 + part * 0.55)
        for j in range(int(h)):
            t = j / h
            w = 3.9 * part * (1 - t) ** 0.7 * (1 + 0.35 * (t < 0.35))
            cx = 8.5 + lean * t * 2 + (0.8 if (j + k) % 4 == 0 else 0)
            for x in range(16):
                if abs(x + 0.5 - cx) <= w:
                    a.px(x, 12 - j, c)
    a.px(6 + k, max(0, 12 - tall - 1 - k % 2), (255, 176, 70))
    return a


def camp():
    """Đồ dùng chung của làng sống sót."""
    C = {}
    a = Art(16, 34, 81)  # hàng rào cọc nhọn: 3 thân gỗ vót đầu, buộc dây
    for k, (x, h) in enumerate(((0, 30), (5, 33), (10, 29))):
        for j in range(h):
            y = 33 - j
            w = 6 if h - j > 5 else max(1, (h - j))
            ox = x + (6 - w) // 2
            for i in range(w):
                col = (214, 178, 122) if h - j <= 5 else WOOD[3] if i == 1 else WOOD[0] if i >= w - 1 else WOOD[2] if (i * 3 + y) % 9 else WOOD[1]
                a.px(ox + i, y, col)
            a.px(ox - 1, y, INK) if a.p[max(0, ox - 1), y][3] == 0 else None
            a.px(ox + w, y, INK)
    for y in (12, 25):
        a.rect(0, y, 16, 2, (190, 160, 108)); a.rect(0, y + 2, 16, 1, (110, 80, 52))
        for i in range(0, 16, 3):
            a.px(i, y + 1, (140, 108, 70))
    C['palisade'] = a
    a = Art(48, 32, 82)  # giàn phơi quần áo vá
    for x in (2, 43):
        a.rect(x, 3, 3, 28, WOOD[2]); a.rect(x, 3, 1, 28, WOOD[3]); a.rect(x - 1, 5, 5, 2, WOOD[1])
    for i in range(4, 44):
        a.px(i, 6 + int(2.4 * (1 - ((i - 24) / 20) ** 2)), (214, 192, 146))
    for x, w, h, c in ((7, 9, 13, (176, 92, 78)), (18, 7, 10, (206, 190, 158)), (27, 9, 14, (98, 122, 112)), (37, 5, 8, (190, 156, 90))):
        R = ramp(c)
        for i in range(w):
            for j in range(h + (i % 4 == 1)):
                a.px(x + i, 8 + j, R[3] if i % 5 == 1 else R[1] if i % 5 == 4 else c)
        a.rect(x + 2, 13, 3, 3, mix(c, (240, 220, 170), .5)); a.px(x + 1, 7, WOOD[3]); a.px(x + w - 2, 7, WOOD[3])
    C['clothesline'] = a
    a = Art(34, 36, 83)  # bạt hứng nước mưa + thùng
    for x in (1, 30):
        a.rect(x, 6, 2, 29, WOOD[2]); a.rect(x, 6, 1, 29, WOOD[3])
    for i in range(30):
        d = int(7 * (1 - ((i - 14.5) / 15) ** 2))
        for j in range(4):
            a.px(2 + i, 6 + d + j, mix((96, 124, 140), (220, 230, 230), .3) if j == 0 else (96, 124, 140) if j < 3 else (62, 84, 100))
    a.rect(16, 17, 2, 4, (150, 206, 226))
    barrel(a, 12, 34); a.rect(13, 22, 7, 2, (120, 184, 210)); a.rect(14, 22, 3, 1, (200, 236, 244))
    C['raincatch'] = a
    a = Art(32, 20, 84)  # luống rau chung đóng bằng ván nhặt
    a.box(0, 8, 32, 12, WOOD[2]); a.rect(1, 9, 30, 5, (74, 48, 36)); a.rect(1, 15, 30, 1, WOOD[3]); a.rect(15, 14, 2, 6, WOOD[0])
    for k in range(5):
        x = 2 + k * 6
        for i in range(5):
            for j in range(5):
                if (i - 2) ** 2 + (j - 2) ** 2 <= 5:
                    a.px(x + i, 6 + j, LEAF[3] if i + j < 3 else LEAF[2] if i + j < 5 else LEAF[1])
        a.px(x + 2, 7, (214, 232, 150))
    C['vegbed'] = a
    a = Art(26, 26, 85)  # nồi canh chung treo trên kiềng
    for d in range(16):
        a.rect(12 - d * 11 // 16, 3 + d * 21 // 16, 2, 2, WOOD[2]); a.rect(12 + d * 11 // 16, 3 + d * 21 // 16, 2, 2, WOOD[1])
    a.rect(12, 5, 1, 6, (150, 150, 156))
    a.box(7, 11, 12, 9, (66, 66, 74)); a.rect(8, 12, 2, 6, (112, 112, 122)); a.rect(7, 11, 12, 2, (92, 92, 102)); a.rect(9, 11, 8, 1, (206, 138, 70))
    a.rect(7, 23, 12, 2, WOOD[1]); a.rect(9, 21, 8, 2, (228, 110, 44)); a.rect(11, 20, 3, 2, (255, 200, 90))
    C['cookpot'] = a
    a = Art(34, 26, 86)  # giàn phơi cá & thịt khô
    for x in (2, 29):
        a.rect(x, 3, 2, 22, WOOD[2]); a.rect(x, 3, 1, 22, WOOD[3])
    for y in (4, 13):
        a.rect(1, y, 32, 2, WOOD[3]); a.rect(1, y + 1, 32, 1, WOOD[1])
        for k in range(5):
            x = 5 + k * 5
            c = (170, 78, 60) if (k + y) % 2 else (168, 176, 178)
            a.rect(x, y + 2, 3, 6, c); a.rect(x, y + 2, 1, 6, mix(c, (255, 240, 220), .4)); a.px(x + 1, y + 8, mix(c, INK, .3))
    C['dryrack'] = a
    for a in C.values():
        a.outline()
    return C


def worn_house():
    """Nhà của người chơi: thêm miếng vá cho hợp thời loạn (đọc house.png gốc, ghi house_worn.png)."""
    src = Image.open(os.path.join(ROOT, 'public', 'assets', 'pc', 'house.png')).convert('RGBA')
    a = Art(src.width, src.height, 90)
    a.im = src; a.p = src.load()
    tin(a, 47, 27, 10, 10); tin(a, 21, 27, 8, 9, (124, 128, 130))
    nail_board(a, 10, 57, 22, .06); nail_board(a, 14, 75, 17, .14)
    weather(a, .1)
    src.save(os.path.join(ROOT, 'public', 'assets', 'pc', 'house_worn.png'))


def main():
    B = build()
    worn_house()
    barn_farm().im.save(os.path.join(ROOT, 'public', 'assets', 'pc', 'barn.png')); coop_farm().im.save(os.path.join(ROOT, 'public', 'assets', 'pc', 'coop.png'))
    B.update(camp())
    B.update(flowerbed())
    B['torch_off'] = torch(None)
    for k in range(4):
        B[f'torch{k}'] = torch(k)
    os.makedirs(OUT, exist_ok=True)
    W = 512
    x = y = rowh = 0
    pos = {}
    for k, a in B.items():
        if x + a.w + 2 > W:
            x, y, rowh = 0, y + rowh + 2, 0
        pos[k] = (x, y); x += a.w + 2; rowh = max(rowh, a.h)
    sheet = Image.new('RGBA', (W, y + rowh))
    frames = {}
    for k, a in B.items():
        sheet.paste(a.im, pos[k])
        frames[k] = {'frame': {'x': pos[k][0], 'y': pos[k][1], 'w': a.w, 'h': a.h}, 'rotated': False, 'trimmed': False,
                     'spriteSourceSize': {'x': 0, 'y': 0, 'w': a.w, 'h': a.h}, 'sourceSize': {'w': a.w, 'h': a.h}}
    sheet.save(os.path.join(OUT, 'village.png'))
    json.dump({'frames': frames, 'meta': {'image': 'village.png', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}}, open(os.path.join(OUT, 'village.json'), 'w'))
    FXK = [k for k in B if B[k].win or B[k].smoke or k == 'ranch']
    with open(os.path.join(ROOT, 'src', 'villageData.js'), 'w') as f:
        f.write('// Tạo tự động bởi tools/make_village.py — cửa sổ (đèn đêm) và ống khói, toạ độ px từ góc trên trái\nexport const HOUSE_FX = {\n')
        for k, a in B.items():
            if k not in FXK:
                continue
            f.write(f'  {k}: {{ win: {json.dumps(a.win)}, smoke: {json.dumps(a.smoke)} }},\n')
        f.write('};\n')
    print('ok', len(B), sheet.size)


if __name__ == '__main__':
    main()
