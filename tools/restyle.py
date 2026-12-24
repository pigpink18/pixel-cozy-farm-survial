"""Thống nhất ánh sáng cho đồ vật vẽ từ trước: viền mực tím, tối ngả tím, sáng ngả vàng, mép trên-trái bắt nắng,
mép dưới-phải chìm bóng. Đọc bản gốc trong tools/src_art/ nên chạy lại bao nhiêu lần cũng ra như cũ.
Hoa dại trong flora.png vẽ lại nhỏ cho đúng cỡ với người. Chạy: python3 tools/restyle.py
"""
import json
import os
import random
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, OUT = os.path.join(ROOT, 'tools', 'src_art'), os.path.join(ROOT, 'public', 'assets')
INK = (26, 20, 34)
mix = lambda a, b, t: tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))
lum = lambda c: c[0] * .3 + c[1] * .59 + c[2] * .11


def light(im, k=1.0):
    im = im.convert('RGBA'); w, h = im.size; q = im.load(); o = im.copy(); p = o.load()
    A = lambda x, y: 0 <= x < w and 0 <= y < h and q[x, y][3] > 127
    dark = lambda x, y: not A(x, y) or lum(q[x, y]) < 58
    for y in range(h):
        for x in range(w):
            if q[x, y][3] < 128:
                continue
            c = q[x, y][:3]; L = lum(c)
            edge = not all(A(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if L < 70 and edge:
                p[x, y] = INK + (q[x, y][3],); continue
            g = (L,) * 3
            c = tuple(max(0, min(255, int(g[i] + (c[i] - g[i]) * 1.14))) for i in range(3))
            c = mix(c, (44, 22, 78), .26 * k * max(0, 1 - L / 120)) if L < 120 else mix(c, (255, 226, 150), .2 * k * (L - 120) / 135)
            if L > 62:
                if dark(x, y - 1) or (dark(x - 1, y) and not dark(x + 1, y)):
                    c = mix(c, (255, 234, 172), .26 * k)
                elif dark(x, y + 1) or dark(x + 1, y):
                    c = mix(c, (46, 22, 74), .27 * k)
                c = mix(c, (46, 22, 74), .1 * k * max(0, x / w + y / h - 1))
            p[x, y] = c + (q[x, y][3],)
    return o


def atlas(name, js, k=1.0):
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGBA'); out = im.copy()
    for f in json.load(open(os.path.join(OUT, js)))['frames'].values():
        r = f['frame']; b = (r['x'], r['y'], r['x'] + r['w'], r['y'] + r['h'])
        out.paste(light(im.crop(b), k), b[:2])
    return out


LEAF = [(30, 74, 46), (52, 112, 50), (92, 152, 58), (146, 188, 78)]


def flowers(im, js):
    fr = json.load(open(os.path.join(OUT, js)))['frames']
    K = {'wild_yellow': (250, 204, 72), 'wild_purple': (172, 116, 214), 'wild_blue': (104, 156, 232), 'wild_pink': (240, 138, 172), 'flowerWhite': (250, 246, 234), 'flowerRed': (222, 66, 74), 'g_flower': (244, 128, 168), 'clover': None, 'g_tealeaf': None}
    for n, col in K.items():
        a = Image.new('RGBA', (24, 24)); p = a.load(); r = random.Random(n)

        def px(x, y, c):
            if 0 <= x < 24 and 0 <= y < 24:
                p[x, y] = c + (255,)
        tall = 9 if col else 7
        for i in range(7):  # khóm lá mảnh
            x = 7 + i * 1.6 + r.random(); h = r.randint(3, 5) if col else r.randint(4, 7); d = (i - 3) * .32
            for j in range(h):
                px(int(x + d * j), 22 - j, LEAF[1] if j < 2 else LEAF[2] if j < h - 1 else LEAF[3])
        if col is None:
            for x, y in ((7, 17), (11, 13), (16, 16), (9, 20), (14, 19), (18, 20), (13, 16)):
                for b, c, t in ((0, -1, 3), (0, 0, 3), (1, 0, 2), (-1, 0, 2), (2, 0, 1), (0, 1, 1), (1, 1, 1), (-1, 1, 1)):
                    px(x + b, y + c, LEAF[t])
        else:
            for x, y in ((7, 16), (11, 13), (15, 15), (18, 17)):
                for j in range(y + 2, 21):
                    px(x if j < 19 else x + (11 - x) // 6, j, LEAF[1])
                hi, lo = mix(col, (255, 255, 255), .45), mix(col, (60, 20, 80), .35)
                for b, c, t in ((0, -1, hi), (-1, 0, hi), (1, 0, col), (0, 1, lo), (0, 0, (255, 226, 120) if col != (250, 204, 72) else (206, 118, 40))):
                    px(x + b, y + c, t)
        q = a.copy().load()
        for y in range(23):
            for x in range(24):
                if not q[x, y][3] and any(0 <= x + b < 24 and q[x + b, y + c][3] for b, c in ((0, 1), (1, 0), (-1, 0))) and y > 18:
                    p[x, y] = (24, 48, 36, 255)
        f = fr[n]['frame']; im.paste(a, (f['x'], f['y']))
    return im


def main():
    atlas('surv', 'surv/surv.json').save(os.path.join(OUT, 'surv', 'surv.png'))
    atlas('props', 'props/props.json').save(os.path.join(OUT, 'props', 'props.png'))
    atlas('pa', 'pa/pa.json', .55).save(os.path.join(OUT, 'pa', 'pa.png'))
    flowers(atlas('flora', 'flora/flora.json', .45), 'flora/flora.json').save(os.path.join(OUT, 'flora', 'flora.png'))
    for n, d in (('workbench', 'pc'), ('chest', 'pc'), ('barn_site', 'pc'), ('coop_site', 'pc'), ('nest_pa0', 'surv'), ('nest_pa1', 'surv')):
        light(Image.open(os.path.join(SRC, n + '.png')), .7).save(os.path.join(OUT, d, n + '.png'))
    print('ok')


if __name__ == '__main__':
    main()
