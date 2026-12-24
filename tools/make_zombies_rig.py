"""Zombie người vẽ bằng code (khung xương + khối tô bóng) — cùng cỡ điểm ảnh và tỉ lệ với dân làng (cao ~31 px).
Ghi public/assets/zombie/zom_<loại>.png + cập nhật zom_meta.json. Khung 64x64, 8 cột:
  hàng 0–3 đi (xuống, lên, trái, phải) · 4–7 đứng · 8–11 vồ · 12 ngã phải · 13 ngã trái
walker / walker2 / walker3 = dân thường ba kiểu áo; runner / runner2 = gầy, chạy; brute = to béo; soldier = lính.
Thú nhiễm bệnh (wolf, bear, rat, bat) vẫn do tools/make_beasts.py. Chạy: python3 tools/make_zombies_rig.py
"""
import json
import math
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'assets', 'zombie')
INK = (26, 18, 32)
BLOOD, BLOOD2, BONE, EYE = (150, 28, 36), (92, 16, 34), (232, 220, 188), (255, 92, 48)


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def ramp(c):
    return [mix(c, (30, 14, 52), .58), mix(c, (40, 20, 60), .3), c, mix(c, (255, 232, 160), .3)]


class Rig:
    def __init__(s, rot=0.0, drop=0.0, slide=0.0):
        s.slide = slide
        s.im = Image.new('RGBA', (64, 64)); s.p = s.im.load()
        s.c, s.s, s.drop = math.cos(rot), math.sin(rot), drop

    def T(s, x, y):  # xoay quanh bàn chân khi ngã
        x -= 32; y -= 60
        return 32 + s.slide + x * s.c - y * s.s, 60 + x * s.s + y * s.c + s.drop

    def put(s, px, ring=INK):
        for (x, y) in px:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + a, y + b) not in px and 0 <= x + a < 64 and 0 <= y + b < 64:
                    s.p[x + a, y + b] = ring + (255,)
        for (x, y), c in px.items():
            if 0 <= x < 64 and 0 <= y < 64:
                s.p[x, y] = c + (255,)

    def tone(s, R, u, v):
        t = -(u * .55 + v * .75)
        return R[0] if t < -.55 else R[1] if t < -.12 else R[2] if t < .5 else R[3]

    def limb(s, x0, y0, x1, y1, r0, r1, R, cut=None):
        """Khối tròn dài từ khớp này sang khớp kia; cut = (tỉ lệ, ramp) đổi màu từ đoạn đó (tay áo → da)."""
        x0, y0 = s.T(x0, y0); x1, y1 = s.T(x1, y1); px = {}
        L = max(.01, (x1 - x0) ** 2 + (y1 - y0) ** 2)
        for y in range(int(min(y0, y1) - 6), int(max(y0, y1) + 7)):
            for x in range(int(min(x0, x1) - 6), int(max(x0, x1) + 7)):
                t = max(0, min(1, ((x + .5 - x0) * (x1 - x0) + (y + .5 - y0) * (y1 - y0)) / L)); r = r0 + (r1 - r0) * t
                dx, dy = x + .5 - x0 - (x1 - x0) * t, y + .5 - y0 - (y1 - y0) * t
                if dx * dx + dy * dy <= r * r:
                    px[x, y] = s.tone(cut[1] if cut and t + ((x * 3 + y) % 3) * .05 > cut[0] else R, dx / r, dy / r)
        s.put(px)

    def blob(s, cx, cy, rx, ry, R, sq=2.0, deco=None):
        cx, cy = s.T(cx, cy); px = {}
        if abs(s.s) > .7:
            rx, ry = ry, rx
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for x in range(int(cx - rx - 1), int(cx + rx + 2)):
                u, v = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                if abs(u) ** sq + abs(v) ** sq <= 1:
                    px[x, y] = s.tone(R, u, v)
        s.put(px)
        return px

    def dot(s, x, y, c, w=1, h=1):
        for j in range(h):
            for i in range(w):
                a, b = s.T(x + i + .5, y + j + .5); a, b = int(a), int(b)
                if 0 <= a < 64 and 0 <= b < 64 and s.p[a, b][3]:
                    s.p[a, b] = c + (255,)


def draw(K, view, ph=0.0, mode='walk', k=0.0, rot=0.0, drop=0.0, slide=0.0):
    """view: down / up / side (nhìn sang phải). ph = pha bước (0..1), k = tiến độ vồ (0..1)."""
    g = Rig(rot, drop, slide); a = ph * 2 * math.pi; sk, sh, pt = ramp(K['skin']), ramp(K['shirt']), ramp(K['pants'])
    H, fat = K['h'], K.get('fat', 0)
    big = H > 38
    hr = 7.6 if big else 5.7 if K.get('thin') else 6.2
    hip, chest, top = 60 - H * .27, 60 - H * .5, 60 - H + hr
    step = K.get('step', 3.4)
    walk = mode == 'walk'
    bob = abs(math.sin(a)) * 1.2 if walk else math.sin(a) * .5
    if walk:
        lf, rf = (math.cos(a) * step, max(0, -math.sin(a)) * 2.4), (-math.cos(a) * step * .75, max(0, math.sin(a)) * 1.0)  # chân sau lê đất
    else:
        lf, rf = (1.6, 0), (-1.8, 0)
    lunge = 0
    if mode == 'attack':
        lunge = -2.5 * math.sin(k / .45 * math.pi / 2) if k < .45 else -2.5 + 8 * min(1, (k - .45) / .25) if k < .8 else 5.5 - (k - .8) * 12
        lf, rf = (3.5 if k > .45 else 1, 0), (-3, 0)
    lw, aw = (3.4, 3.2) if big else (1.9, 1.6) if K.get('thin') else (2.3, 1.9)
    bw, bh = (10.5, 10) if big else (4.4, 6.2) if K.get('thin') else (5.3, 6.6)
    hang = K.get('hang', 0)
    jaw = 3 if mode == 'attack' and .3 < k < .85 else 1 + (math.sin(a) > .6)
    y = lambda v: v + bob
    if view == 'side':
        lean = K.get('lean', 1.6) + lunge
        hx, cx = 32 + lean * 1.25 + hang + 1, 32 + lean * .6
        if mode == 'attack':
            up = k < .45
            hd = [(4 + k * 4, -9 - k * 6), (6 + k * 4, -7 - k * 6)] if up else [(11, 1 + (k - .45) * 5), (12, 4 + (k - .45) * 5)]
        else:
            hd = [(8.5, 1.2 + math.sin(a) * 1.3), (9.5, 3 + math.sin(a + 1.4) * 1.5)] if K.get('reach', 1) else [(3 - math.cos(a) * 4, 9), (2 + math.cos(a) * 4, 9)]
        if big:
            hd = [(u * 1.25, v * 1.3 + 2) for u, v in hd]
        sx, sy = cx + 1, y(chest) - bh * .45
        g.limb(sx + 1, sy, sx + hd[0][0], sy + hd[0][1], aw, aw * .85, [sh[0], sh[0], sh[1], sh[1]], (.5, [sk[0], sk[0], sk[1], sk[2]]))
        g.limb(32 + 1, hip, 32 + rf[0], 60 - rf[1], lw, lw * .9, [pt[0], pt[0], pt[1], pt[1]], (.82, ramp(K['shoe'])))
        g.limb(32, hip, 32 + lf[0], 60 - lf[1], lw, lw * .9, pt, (.82, ramp(K['shoe'])))
        g.blob(cx, y(chest), bw * (.95 if big else .82), bh, sh, 2.6)
        clothes(g, K, cx, y(chest), bw * .8, bh, view)
        head(g, K, hx, y(top) + (1 if mode == 'attack' and k > .45 else 0), hr, sk, view, jaw)
        g.limb(sx - 1, sy + .6, sx - 1 + hd[1][0], sy + .6 + hd[1][1], aw, aw * .85, sh, (.45, sk))
        ex, ey = sx - 1 + hd[1][0], sy + .6 + hd[1][1]
        g.dot(ex - .5, ey, BLOOD, 2, 1)
    else:
        sway = math.sin(a) * (1 if walk else .6)
        f = 1 if view == 'down' else -1
        hy = 0
        if mode == 'attack':
            hy = (-2 if k < .45 else 3) * f
        for sd, ft in ((-1, lf), (1, rf)):
            g.limb(32 + sd * bw * .5, hip, 32 + sd * (bw * .5 + .3), 60 - ft[1] - (1 if walk and ft[0] < 0 else 0), lw, lw * .95, pt, (.82, ramp(K['shoe'])))

        def arms():
            for sd in (-1, 1):
                sx, sy = 32 + sd * (bw + .2) + sway * .5, y(chest) - bh * .45
                if mode == 'attack':
                    tx, ty = (sd * 3.5, -8 - k * 5) if k < .45 else (-sd * 2.5, 6 + (k - .45) * 6)
                elif K.get('reach', 1) and (sd < 0 or big):
                    tx, ty = -sd * 1.2, (5.5 if big else 4) + math.sin(a + sd) * 1.2  # tay vươn ra trước
                else:
                    tx, ty = sd * 1.6, 9 + math.sin(a) * .8  # tay buông thõng
                if big:
                    tx, ty = tx * 1.2, ty * 1.45
                if view == 'up' and mode != 'attack' and ty < 7:
                    ty -= 3
                g.limb(sx, sy, sx + tx, sy + ty, aw, aw * .9, sh, (.48, sk))
                if view == 'down':
                    g.dot(sx + tx - .5, sy + ty + .5, BLOOD, 2, 1)
        if view == 'up':
            arms()
        g.blob(32 + sway * .4, y(chest) + hy * .3, bw, bh, sh, 2.8)
        clothes(g, K, 32 + sway * .4, y(chest) + hy * .3, bw, bh, view)
        if view == 'down':
            arms()
        head(g, K, 32 + sway * .9 + (0 if big else .4), y(top) + hy, hr, sk, view, jaw)
    return g.im


def clothes(g, K, cx, cy, bw, bh, view):
    x0, y1 = cx - bw, cy + bh
    pt = ramp(K['pants'])
    if K.get('vest'):  # áo giáp lính, túi đạn
        V = ramp((74, 82, 58))
        for j in range(int(bh * 1.35)):
            g.dot(cx - bw + 1.4, cy - bh * .7 + j, V[2], int(bw * 2 - 3), 1)
        g.dot(cx - bw + 1.4, cy - bh * .7, V[3], int(bw * 2 - 3), 1); g.dot(cx + bw - 3, cy - bh * .7, V[1], 1, int(bh * 1.35))
        for i in range(3):
            g.dot(cx - bw + 2 + i * 3, cy + 1, V[0], 2, 3); g.dot(cx - bw + 2 + i * 3, cy + 1, V[3], 2, 1)
    if K.get('overall'):  # quần yếm
        for sd in (-1, 1):
            g.dot(cx + sd * bw * .45 - 1, cy - bh * .8, pt[2], 2, int(bh * .9))
        for j in range(int(bh * .9)):
            g.dot(cx - bw * .62, cy + j, pt[3] if j == 0 else pt[2] if j < bh * .55 else pt[1], int(bw * 1.24), 1)
        if view != 'up':
            g.dot(cx - 2, cy + 2, pt[0], 5, 3)
    if K.get('stripe'):
        for j in range(-4, 6, 3):
            g.dot(cx - bw + 1, cy + j, K['stripe'], int(bw * 2 - 2), 1)
    # vạt áo rách, để lộ da và sườn
    for i in range(int(bw * 2)):
        if (i * 7 + int(K['h'])) % 5 < 2:
            g.dot(x0 + i, y1 - 1.6, ramp(K['skin'])[1], 1, 1)
    if view != 'up':
        g.dot(cx + bw * .15, cy - 1, BLOOD2, 3, 4); g.dot(cx + bw * .15, cy - 1, BLOOD, 2, 1); g.dot(cx + bw * .15, cy + 1, BONE, 3, 1)
        g.dot(cx - bw * .6, cy + bh * .45, BLOOD, 1, 2)
    else:
        g.dot(cx - 2, cy - 2, BLOOD2, 2, 3); g.dot(cx + 1, cy + 1, ramp(K['skin'])[1], 2, 2)


def head(g, K, cx, cy, r, sk, view, jaw):
    hr = ramp(K['hair'])
    g.blob(cx, cy, r, r * 1.05, sk, 2.5)
    e = cy + .6
    if K.get('helmet'):
        G = ramp((86, 96, 62))
        for j in range(int(r * 1.05)):
            w = r * (1 - ((r * .95 - j) / (r * 1.2)) ** 3) if j < r else r
            g.dot(cx - w, cy - r * 1.02 + j, G[3] if j < 2 else G[2] if j < r * .7 else G[1], int(w * 2 + .5), 1)
        g.dot(cx - r, cy - .4, G[0], int(r * 2 + .5), 1); g.dot(cx - 2, cy - r * .7, G[1], 3, 2)
    else:  # tóc rụng từng mảng
        n = int(r * 2)
        for i in range(n):
            x = cx - r + i
            deep = (4.5 if view == 'up' else 2.6) + ((i * 5 + 3) % 4) * (1.0 if view == 'up' else .7)
            if (i * 3 + int(K['h'])) % 7 == 0 or (K.get('bald') and i % 3):
                continue
            for j in range(int(deep)):
                g.dot(x, cy - r + j, hr[3] if j == 1 and i < n * .45 else hr[2] if i < n * .7 else hr[1], 1, 1)
    if view == 'up':
        g.dot(cx + 1, cy + 1, BLOOD2, 2, 2)
        return
    if view == 'down':
        for sd in (-1, 1):  # hốc mắt thâm, con ngươi đỏ
            g.dot(cx + sd * r * .45 - 1.3, e, (44, 24, 48), 3, 3); g.dot(cx + sd * r * .45 - .3, e + 1, EYE if sd < 0 or not K.get('oneeye') else BONE, 1, 1)
        g.dot(cx - 2, cy + r * .58, (48, 12, 26), 5, 1 + (jaw > 1)); g.dot(cx - 2, cy + r * .58, BONE, 1, 1); g.dot(cx + 1, cy + r * .58, BONE, 1, 1)
        if jaw > 2:
            g.dot(cx - 2, cy + r * .58 + 2, BLOOD, 5, 1)
        g.dot(cx + r * .5, cy + 2.6, BLOOD, 2, 1); g.dot(cx - r * .9, cy - r * .3, sk[1], 2, 1)
    else:
        g.dot(cx + r * .28, e, (44, 24, 48), 3, 3); g.dot(cx + r * .28 + 1, e + 1, EYE, 1, 1)
        g.dot(cx + r * .3, cy + r * .58, (48, 12, 26), 4, min(3, jaw)); g.dot(cx + r * .7, cy + r * .58, BONE, 1, 1)
        g.dot(cx + r * .1, cy + 2.4, BLOOD, 2, 1); g.dot(cx - r * .5, cy + .4, sk[1], 2, 2)


GREEN, PALE, GREY = (132, 154, 104), (158, 166, 128), (118, 138, 122)
KINDS = {
    'walker': dict(h=33, skin=GREEN, shirt=(170, 108, 58), pants=(76, 74, 104), shoe=(70, 46, 42), hair=(74, 52, 46)),
    'walker2': dict(h=32, skin=GREY, shirt=(92, 122, 130), pants=(112, 84, 62), shoe=(58, 44, 48), hair=(128, 106, 84), stripe=(156, 170, 164), oneeye=1),
    'walker3': dict(h=33, skin=PALE, shirt=(142, 74, 84), pants=(84, 92, 76), shoe=(66, 48, 44), hair=(52, 42, 54), bald=1),
    'runner': dict(h=29, skin=PALE, shirt=(182, 72, 58), pants=(66, 78, 96), shoe=(150, 156, 122), hair=(60, 44, 48), thin=1, lean=4.5, hang=2, step=5.5),
    'runner2': dict(h=28, skin=GREEN, shirt=(192, 156, 76), pants=(92, 66, 72), shoe=(120, 138, 96), hair=(110, 58, 44), thin=1, lean=4.5, hang=2, step=5.5),
    'brute': dict(h=45, skin=(140, 152, 112), shirt=(178, 162, 134), pants=(72, 88, 116), shoe=(56, 42, 46), hair=(70, 52, 48), bald=1, overall=1, lean=2.5, hang=2, step=4),
    'soldier': dict(h=34, skin=GREY, shirt=(98, 106, 72), pants=(80, 86, 62), shoe=(44, 38, 44), hair=(60, 50, 44), helmet=1, vest=1, lean=2),
}
FR = {'runner': (6, 6, 5, 6), 'runner2': (6, 6, 5, 6), 'brute': (8, 6, 8, 7)}


def main():
    mp = os.path.join(OUT, 'zom_meta.json'); meta = json.load(open(mp))
    for name, K in KINDS.items():
        nw, ni, na, nd = FR.get(name, (8, 6, 7, 6))
        S = Image.new('RGBA', (512, 896))

        def put(r, c, im):
            S.paste(im, (c * 64, r * 64))
        for base, n, mode in ((0, nw, 'walk'), (4, ni, 'idle'), (8, na, 'attack')):
            for i in range(n):
                q = dict(ph=i / n, mode=mode, k=i / max(1, n - 1))
                if mode == 'attack':
                    q['ph'] = 0
                side = draw(K, 'side', **q)
                put(base, i, draw(K, 'down', **q)); put(base + 1, i, draw(K, 'up', **q)); put(base + 3, i, side); put(base + 2, i, side.transpose(Image.FLIP_LEFT_RIGHT))
        for i in range(nd):
            t = i / (nd - 1)
            im = draw(K, 'side', ph=.1, mode='idle', rot=-(math.pi / 2) * min(1, t * 1.15) ** 1.6, drop=-min(1, t * 1.2) * (4 if K['h'] > 40 else 1), slide=min(1, t * 1.15) ** 1.6 * (K['h'] / 2 - 2))
            if t > .75:  # vũng máu
                b = Image.new('RGBA', (64, 64)); q = b.load(); w = 9 + 12 * (t - .7)
                for y in range(57, 64):
                    for x in range(4, 60):
                        if ((x - 32) / w) ** 2 + ((y - 61) / 2.4) ** 2 < 1:
                            q[x, y] = (BLOOD if y < 61 else BLOOD2) + (255,)
                b.alpha_composite(im); im = b
            put(13, i, im); put(12, i, im.transpose(Image.FLIP_LEFT_RIGHT))
        S.save(os.path.join(OUT, f'zom_{name}.png'))
        H = K['h']; r = 7.6 if H > 38 else 5.7 if K.get('thin') else 6.2
        meta[name] = {'walk': nw, 'idle': ni, 'attack': na, 'death': nd, 'eye': int(H + 4 - r - 2), 'height': H + 4, 'eyeX': int(4 + K.get('lean', 1.6) * 1.25 + K.get('hang', 0))}
    json.dump(meta, open(mp, 'w'), indent=1)
    print('ok', list(KINDS))


if __name__ == '__main__':
    main()
