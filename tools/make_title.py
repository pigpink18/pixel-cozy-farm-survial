"""Màn tựa: làng sống sót giữa vùng tro tàn (vẽ ở cỡ pixel thật, game phóng 3 lần).
  title/sky.png     420x140  trời hoàng hôn khói, trăng, thành phố chết hai lớp
  title/ground.png  420x64   bãi cỏ cháy ngoài rào, đất trong trại, luống rau, lối đi
  title/logo.png    chữ ASHEN (than cháy) ACRE (gỗ mọc mầm)
  title/btn_green.png, btn_brown.png, ribbon.png   ván gỗ đóng đinh
Chạy: python3 tools/make_title.py   (cần groundmat.png từ make_ground.py)
"""
import math
import os
import random
from PIL import Image
from make_village import Art, INK, WOOD, LEAF, mix, ROOT, tin, nail_board

OUT = os.path.join(ROOT, 'public', 'assets', 'title')
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
W = 420


def sky():
    H = 140
    a = Art(W, H, 1)
    stops = [(0, (18, 18, 34)), (.25, (38, 28, 52)), (.48, (78, 40, 62)), (.68, (138, 60, 58)), (.85, (198, 96, 60)), (1, (232, 146, 82))]
    N = 26
    def col(t):
        for (a0, c0), (a1, c1) in zip(stops, stops[1:]):
            if t <= a1:
                return mix(c0, c1, (t - a0) / (a1 - a0))
        return stops[-1][1]
    mx, my = 346, 66
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - mx, (y - my) * 1.1)
            t = y / H + (.16 * max(0, 1 - d / 90))
            # khói loang
            t += .045 * math.sin(x * .021 + y * .06 + 2 * math.sin(x * .009)) + .03 * math.sin(x * .05 - y * .11)
            q = max(0, min(1, t)) * N
            b = (BAYER[y % 4][x % 4] + .5) / 16
            a.px(x, y, col(min(1, (int(q) + (1 if q % 1 > b else 0)) / N)))
    r = random.Random(4)
    for _ in range(70):
        x, y = r.randrange(W), r.randrange(60)
        if math.hypot(x - mx, y - my) > 34:
            a.px(x, y, mix(a.p[x, y][:3], (255, 232, 200), r.uniform(.3, .8)))
    # trăng máu phủ khói
    for y in range(-22, 23):
        for x in range(-22, 23):
            d = math.hypot(x + .5, y + .5)
            if d <= 21:
                c = (250, 214, 160)
                for cx, cy, cr in ((-7, -5, 5), (6, 3, 6), (-3, 10, 3), (9, -9, 3), (-12, 5, 3)):
                    if math.hypot(x - cx, y - cy) < cr:
                        c = (228, 176, 124)
                if d > 19.2:
                    c = (238, 180, 118)
                a.px(mx + x, my + y, c)
    for y0, x0, w, h in ((62, 314, 60, 3), (74, 326, 70, 4), (55, 346, 44, 2)):
        for i in range(w):
            for j in range(h):
                if abs(i - w / 2) / (w / 2) + j / h < 1.1:
                    a.px(x0 + i, y0 + j, (96, 48, 62), 190)
    # thành phố chết: hai lớp, nhà gãy, cần cẩu, khói
    for layer, (c, base, lo, hi, sw) in enumerate((((110, 52, 62), 140, 26, 62, 17), ((62, 34, 52), 140, 14, 40, 23))):
        x = -6
        while x < W:
            w = sw - r.randint(2, 7); h = r.randint(lo, hi)
            top = base - h
            slope = r.choice((0, 0, .5, -.5, .8))
            for i in range(w):
                yt = top + int(abs(slope) * (i if slope > 0 else w - i)) + (r.randint(0, 2) if slope else 0)
                for y in range(yt, base):
                    a.px(x + i, y, mix(c, (222, 128, 84), max(0, (y - 104) / 36) * (.45 if layer == 0 else .2)))
                if slope == 0 and i in (2, 3) and h > 34:
                    a.rect(x + i, yt - 5, 1, 5, c)
            for wy in range(top + 6, base - 6, 5):
                for wx in range(x + 2, x + w - 2, 4):
                    k = r.random()
                    if k < .16:
                        a.rect(wx, wy + int(abs(slope) * w), 2, 2, mix(c, INK, .45))
                    elif k < .175 and layer:
                        a.rect(wx, wy + int(abs(slope) * w), 2, 2, (255, 176, 84))
            x += w + r.randint(0, 5)
    for sx, sy in ((60, 92), (206, 86), (372, 98)):  # cột khói xa
        for k in range(46):
            rad = 2 + k * .16
            cx = sx + k * .55 + 3 * math.sin(k * .22)
            for i in range(-8, 9):
                for j in range(-3, 4):
                    if math.hypot(i, j * 1.6) < rad and (int(cx) + i + sy - k + j) % 2:
                        a.px(int(cx) + i, sy - k + j, (52, 34, 48), 60)
    a.im.save(os.path.join(OUT, 'sky.png'))


def ground():
    H = 64
    M = Image.open(os.path.join(ROOT, 'public', 'assets', 'pc', 'groundmat.png')).convert('RGB').load()
    a = Art(W, H, 2)
    r = random.Random(9)
    ns = lambda x, y, s: math.sin(x * .045 + s) + math.sin(x * .021 - y * .12 + s * 2) + .6 * math.sin(y * .3 + x * .09 + s)
    dusk = lambda c, k: mix(mix(c, (70, 34, 52), .34 + .1 * k), (255, 150, 80), .05)
    for y in range(H):
        for x in range(W):
            j = r.uniform(-.35, .35)
            if y < 14:  # ngoài rào: cháy xém
                m = 5 if ns(x, y, 1) + j > .5 else 4 if ns(x, y, 1) + j > -.7 else 3
            else:
                m = 3 if ns(x, y, 3) + j > 1.35 else 0 if ns(x, y, 5) + j > .2 else 1
            c = M[m * 128 + x % 128, (y + 40) % 128]
            a.px(x, y, dusk(c, 1 - y / H))
    # lối đất chạy ngang trong trại
    for x in range(W):
        y0 = 40 + int(2.2 * math.sin(x * .05)); y1 = 52 + int(2 * math.sin(x * .037 + 1))
        for y in range(y0, y1):
            e = y in (y0, y1 - 1)
            v = math.sin(x * .07 + 1.5 * math.sin(y * .5)) + math.sin(x * .031 + y * .35)
            c = (70, 46, 38) if e else (104, 71, 53) if y - y0 < 3 else (131, 92, 66) if v < -.7 else (174, 132, 94) if v > .8 else (153, 111, 78)
            a.px(x, y, dusk(c, .3))
    C = {'h': (204, 167, 124), 'l': (174, 132, 94), 'm': (153, 111, 78), 'd': (131, 92, 66), 's': (104, 71, 53), '1': (96, 86, 84), '2': (140, 130, 124), '3': (176, 166, 156), '4': (212, 204, 192)}
    SH = [['..hhhhhh...', '.hllllllmm.', 'hllllmmmmds', '.mmmmmddds.', '..sssssss..'], ['.hhh...', 'hlllmm.', 'lmmmdds', '.sssss.'], ['.hh.', 'hlms', '.ss.'],
          ['.ssss.', 'sddddh', '.hhhh.'], ['.444..', '44333.', '433332', '332221', '.1111.'], ['.44.', '4332', '3221', '.11.'], ['43', '21'], ['443', '221']]
    x = 6
    while x < W - 14:
        q = r.choice(SH); yy = r.randint(44, 49 - len(q) // 2)
        for j, row in enumerate(q):
            for i, ch in enumerate(row):
                if ch != '.':
                    a.px(x + i, yy + j, dusk(C[ch], .3))
        x += len(q[0]) + r.randint(1, 9)
    a.im.save(os.path.join(OUT, 'ground.png'))
    # luống rau (sprite riêng để đặt giữa màn hình)
    p = Art(118, 26, 3)
    for row in range(2):
        y = 9 + row * 11
        p.rect(0, y, 118, 6, (74, 46, 38)); p.rect(1, y, 116, 1, (112, 72, 50)); p.rect(1, y + 5, 116, 1, (48, 30, 30))
        for k in range(10):
            x = 3 + k * 12
            if (k + row) % 3 == 0:  # bí ngô
                p.box(x, y - 4, 9, 7, (226, 124, 44)); p.rect(x + 2, y - 3, 1, 5, (250, 172, 84)); p.rect(x + 5, y - 3, 1, 5, (182, 88, 34)); p.rect(x + 4, y - 6, 1, 2, LEAF[1])
            elif (k + row) % 3 == 1:  # bắp cải
                for i in range(9):
                    for j in range(7):
                        if ((i - 4) / 4.6) ** 2 + ((j - 3.5) / 3.8) ** 2 <= 1:
                            p.px(x + i, y - 5 + j, LEAF[3] if i + j < 5 else LEAF[2] if i + j < 9 else LEAF[1])
                p.rect(x + 3, y - 3, 3, 2, (196, 220, 134))
            else:  # cà rốt: lá xoè
                for dx, dy in ((0, -1), (0, -2), (0, -3), (0, -4), (0, -5), (-1, -3), (-2, -4), (-3, -4), (-4, -3), (1, -3), (2, -4), (3, -4), (4, -3), (-2, -2), (2, -2), (-1, -5), (1, -6), (-3, -2), (3, -2)):
                    p.px(x + 4 + dx, y + dy, LEAF[3] if dy < -3 else LEAF[2])
                p.rect(x + 2, y, 5, 2, (238, 134, 50)); p.rect(x + 3, y + 2, 3, 1, (198, 98, 36)); p.px(x + 3, y, (255, 190, 110))
    p.outline(); p.im.save(os.path.join(OUT, 'crops.png'))


G = {
    'A': ['.#####.', '#######', '##...##', '##...##', '#######', '#######', '##...##', '##...##', '##...##'],
    'S': ['.######', '#######', '##.....', '######.', '.######', '.....##', '.....##', '#######', '######.'],
    'H': ['##...##', '##...##', '##...##', '#######', '#######', '##...##', '##...##', '##...##', '##...##'],
    'E': ['#######', '#######', '##.....', '#####..', '#####..', '##.....', '##.....', '#######', '#######'],
    'N': ['##...##', '###..##', '###..##', '####.##', '##.####', '##..###', '##..###', '##...##', '##...##'],
    'C': ['.######', '#######', '##.....', '##.....', '##.....', '##.....', '##.....', '#######', '.######'],
    'R': ['######.', '#######', '##...##', '##...##', '######.', '######.', '##.##..', '##..##.', '##...##'],
}


def logo():
    S = 3
    word = 'ASHEN ACRE'
    adv = 7 * S + 4
    w = len('ASHENACRE') * adv + 14 + 12
    a = Art(w, 9 * S + 26, 5)
    r = a.r
    x, y0 = 6, 14
    for idx, ch in enumerate(word):
        if ch == ' ':
            x += 14
            continue
        burnt = idx < 5
        g = G[ch]
        cells = lambda i, j: 0 <= i < 7 * S and 0 <= j < 9 * S and g[j // S][i // S] == '#'
        dy = (0, 1, 0, -1, 1, 0, 0, 1, -1, 0)[idx]
        solid = set((i, j) for i in range(7 * S) for j in range(9 * S) if cells(i, j))
        # bo góc
        for i, j in list(solid):
            if sum((i + p, j + q) in solid for p, q in ((1, 0), (-1, 0), (0, 1), (0, -1))) <= 2 and r.random() < .8:
                solid.discard((i, j))
        for i, j in solid:  # bóng khối
            for k in range(1, 5):
                a.px(x + i, y0 + j + dy + k, (58, 24, 26) if burnt else (64, 34, 24))
        for i, j in solid:
            t = j / (9 * S)
            if burnt:  # than: đỉnh phủ tro xám, chân còn hồng
                c = mix((206, 196, 184), (74, 62, 64), min(1, t * 1.9)) if t < .55 else mix((74, 62, 64), (226, 92, 40), (t - .55) / .45)
                if (i * 5 + j * 3) % 13 == 0:
                    c = mix(c, INK, .35)
            else:  # gỗ ấm
                c = mix((255, 226, 150), (206, 134, 66), t)
                if (j + (i // 5) * 2) % 6 == 5:
                    c = mix(c, (120, 66, 36), .4)
            if (i, j - 1) not in solid:
                c = (240, 234, 222) if burnt else (255, 246, 206)
            elif (i, j + 1) not in solid or (i + 1, j) not in solid:
                c = mix(c, INK, .3)
            a.px(x + i, y0 + j + dy, c)
        if burnt:  # nứt đỏ rực
            for _ in range(2):
                i, j = r.choice(sorted(solid))
                for _ in range(8):
                    if (i, j) in solid:
                        a.px(x + i, y0 + j + dy, r.choice(((255, 206, 110), (246, 130, 48), (214, 74, 34))))
                    i += r.choice((-1, 0, 1)); j += 1
        else:  # rêu & mầm mọc trên đầu chữ
            tops = sorted((i, j) for i, j in solid if (i, j - 1) not in solid and j < 3)
            for i, j in tops:
                for k in range(r.choice((0, 1, 1, 2, 3))):
                    a.px(x + i, y0 + j + dy + k, LEAF[3] if k == 0 else LEAF[2])
            for i in ((3, 14) if ch in 'AE' else (9,)):
                h = r.randint(5, 8)
                b = min(j for (q, j) in tops if abs(q - i) < 3)
                for k in range(h):
                    a.px(x + i, y0 + b + dy - k - 1, LEAF[2])
                ty = y0 + b + dy - h
                for p, q in ((-1, 0), (-2, -1), (-3, -1), (-2, 0), (1, 0), (2, -1), (3, -1), (2, 0)):
                    a.px(x + i + p, ty + q, LEAF[3] if q else LEAF[2])
        x += adv
    a.outline(); a.outline()
    a.im.save(os.path.join(OUT, 'logo.png'))


def plank(name, w, h, c, hot=False):
    a = Art(w, h, 7)
    R = [mix(c, INK, .55), mix(c, INK, .28), c, mix(c, (255, 226, 160), .3)]
    a.rect(1, 1, w - 2, h - 2, c)
    half = h // 2
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            row = 0 if y < half else 1
            v = (y - (0 if row == 0 else half)) % 9
            n = math.sin(x * .11 + row * 3 + v * .9) + math.sin(x * .037 + v * 1.7)
            col = R[1] if n > 1.25 else mix(c, R[3], .5) if n < -1.3 else c
            if y in (1, half):
                col = R[3]
            if y in (half - 1, h - 2):
                col = R[0]
            a.px(x, y, col)
    for x in range(w):  # mép sứt
        a.px(x, 0, INK); a.px(x, h - 1, INK)
    for y in range(h):
        e = (y * 7) % 5 // 3
        for k in range(e + 1):
            a.p[k, y] = (0, 0, 0, 0); a.p[w - 1 - k, y] = (0, 0, 0, 0)
        a.px(e + 1, y, INK); a.px(w - 2 - e, y, INK)
    for x in (5, w - 7):
        for y in (4, h - 6):
            a.rect(x, y, 2, 2, (206, 200, 188)); a.px(x + 1, y + 1, (110, 102, 98))
    a.im.save(os.path.join(OUT, name + '.png'))


os.makedirs(OUT, exist_ok=True)
sky(); ground(); logo()
plank('btn_green', 84, 19, (92, 124, 62)); plank('btn_brown', 84, 19, (128, 82, 54)); plank('btn_red', 84, 19, (146, 62, 52)); plank('ribbon', 104, 13, (112, 74, 50))
print('ok')
