"""Vẽ thú nhiễm bệnh: sói, gấu, chuột, dơi (vẽ hoàn toàn bằng code, không dùng hình ngoài).
Cùng bố cục với zombie (make_zombies_pa.py): khung 64x64, 8 cột, chân ở đáy khung
  hàng 0-3 đi (xuống/lên/trái/phải) · 4-7 đứng · 8-11 vồ (0-2 thu mình, 3-5 lao, 6-7 về) · 12-13 ngã (phải/trái)
Thú chỉ có góc nhìn ngang nên hàng xuống/lên = phải.
Chạy: python3 tools/make_beasts.py (cần numpy + pillow) → public/assets/zombie/zom_{wolf,bear,rat,bat}.png + zom_meta.json
"""
import json, math, os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public/assets/zombie')
N = 64
hexc = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
ramp = lambda *hs: [hexc(h) for h in hs]
Y, X = np.mgrid[0:N, 0:N] + 0.5
LINE = hexc('#0e0a10')
# vân lông: nhiễu cố định theo khung để không nhấp nháy
FUR = np.random.RandomState(5).rand(N, N)


class Fig:
    def __init__(self):
        self.a = np.zeros((N, N, 4), np.uint8)

    def put(self, mask, col):
        self.a[mask] = (*col, 255)

    def shade(self, mask, nx, ny, rp, fur=0.0, dark=0.0):
        nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
        l = -nx * 0.32 - ny * 0.72 + nz * 0.42 + (FUR - 0.5) * fur - dark
        k = np.clip(((l + 0.62) / 1.36 * len(rp)).astype(int), 0, len(rp) - 1)
        for i, c in enumerate(rp):
            self.put(mask & (k == i), c)

    def ell(self, cx, cy, rx, ry, rp, ang=0, fur=0.35, dark=0.0):
        c, s = math.cos(ang), math.sin(ang)
        u = ((X - cx) * c + (Y - cy) * s) / rx
        v = (-(X - cx) * s + (Y - cy) * c) / ry
        self.shade(u * u + v * v <= 1, u * c - v * s, u * s + v * c, rp, fur, dark)

    def cap(self, x0, y0, x1, y1, r0, r1, rp, fur=0.2, dark=0.0):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1)
        r = r0 + (r1 - r0) * t
        ux, uy = (X - x0 - dx * t) / r, (Y - y0 - dy * t) / r
        self.shade(ux * ux + uy * uy <= 1, ux, uy, rp, fur, dark)

    def poly(self, pts, col):
        m = np.zeros((N, N), bool)
        j = len(pts) - 1
        for i in range(len(pts)):
            (xi, yi), (xj, yj) = pts[i], pts[j]
            if yi != yj:
                m ^= ((yi > Y) != (yj > Y)) & (X < (xj - xi) * (Y - yi) / (yj - yi) + xi)
            j = i
        self.put(m, col)

    def px(self, x, y, col):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < N and 0 <= y < N:
            self.a[y, x] = (*col, 255)

    def image(self):
        al = self.a[..., 3] > 0
        p = np.pad(al, 1)
        ring = (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]) & ~al
        out = self.a.copy()
        out[ring] = (*LINE, 255)
        return Image.fromarray(out)


FLESH = ramp('#3d0c14', '#6e1720', '#a02a2c', '#c9504a')
BONE, TOOTH, GUM = hexc('#d8ccb0'), hexc('#f4ecd2'), hexc('#8c1f28')

BEASTS = {
    'wolf': dict(k=1.0, fur=ramp('#1b181f', '#2f2a33', '#494249', '#675c5c', '#8a7c72'), belly=ramp('#2c262c', '#4c4346', '#73665f', '#95867a'),
                 eye=hexc('#ffd23c'), glow=hexc('#ff7a1e'), leg=15, body=(9.5, 7.2), hip=(7.2, 6), head=5.6, snout=7.5, ear=5, tail='bush', hump=0, thick=2.4),
    'bear': dict(cx=26, k=1.2, fur=ramp('#1a100d', '#32201a', '#4d3226', '#6b4835', '#8a6347'), belly=ramp('#251712', '#40291f', '#5c3e2f', '#755340'),
                 eye=hexc('#ff4030'), glow=hexc('#b01010'), leg=12, body=(10.6, 9), hip=(9.4, 8.4), head=6.6, snout=5.2, ear=3.8, tail='stub', hump=3, thick=3.7),
    'rat': dict(k=0.56, fur=ramp('#1e1a1c', '#383034', '#554a4a', '#74665f', '#968472'), belly=ramp('#3a2e30', '#5e4c4a', '#84706a'),
                eye=hexc('#ff5a3c'), glow=hexc('#a01c10'), leg=8, body=(9.5, 7), hip=(11, 8.6), head=6.4, snout=7, ear=5, tail='rat', hump=0, thick=2.2),
}


def quad(cfg, legs, bob=0.0, lean=0.0, jaw=0.0, stretch=0.0, crouch=0.0, headdy=0.0, tail=0.0):
    """Thú bốn chân nhìn ngang, mặt quay phải. legs: 4 góc vung [trước gần, trước xa, sau gần, sau xa]."""
    f, k = Fig(), cfg['k']
    if k > 1: stretch *= .4
    P = lambda x, y: (cfg.get('cx', 30) + x * k, 62.4 + y * k)
    F, B = cfg['fur'], cfg['belly']
    base = -cfg['leg'] - 4 + bob + crouch
    hx, sx = -8 - stretch, 8 + stretch                 # hông / vai
    hy, sy = base - 0.5 + lean, base - 1.5 - lean
    # đuôi
    if cfg['tail'] == 'bush':
        x0, y0 = P(hx - 5, hy - 2); x1, y1 = P(hx - 12, hy + 2 - tail * 4); x2, y2 = P(hx - 17, hy + 6 - tail * 9)
        f.cap(x0, y0, x1, y1, 2.2, 3, F, 0.6); f.cap(x1, y1, x2, y2, 3, 1.1, F, 0.6)
    elif cfg['tail'] == 'rat':
        pts = [P(hx - 9 - i * 4.5, hy + 5 + math.sin(i * 1.0 + tail * 3) * 2.6) for i in range(5)]
        for (a, b), (c, d) in zip(pts, pts[1:]): f.cap(a, b, c, d, 1.1, 0.8, ramp('#7a4a4a', '#a86a62', '#c98a7c'))
    else:
        f.ell(*P(hx - 9, hy - 2), 2.2, 2, F)

    def leg(x, y, ang, back, far):
        th, L = cfg['thick'] * (k if k < 1 else 1.0) * (1.0 if k <= 1 else 1.1), max(3.0, -y - 1.2)
        bend = (0.38 if back else -0.12)
        kx, ky = x + math.sin(ang) * L * 0.5 + (-1.6 if back else 0.8), y + math.cos(ang) * L * 0.5
        fx, fy = x + math.sin(ang) * L * (0.95 + bend * 0.1) + (0.4 if back else 0), min(-1.2, y + math.cos(ang) * L)
        d = 0.42 if far else 0
        a, b, c = P(x, y), P(kx, ky), P(fx, fy)
        f.cap(*a, *b, th * (1.5 if back else 1.2), th * 0.85, F, 0.25, d)
        f.cap(*b, *c, th * 0.85, th * 0.66, F, 0.15, d)
        f.cap(c[0], c[1] + 0.2, c[0] + th * 0.9, c[1] + 0.4, th * 0.7, th * 0.55, F, 0, d)
        if k >= 1 and not far:
            for i in range(2): f.px(c[0] + th * 1.5 - i * 2, c[1] + 0.9, BONE)

    leg(sx - 1, sy + 3, legs[1], False, True); leg(hx + 1, hy + 2, legs[3], True, True)
    # thân: hông → bụng → ngực, bờm gù
    f.ell(*P(hx, hy), cfg['hip'][0] * k, cfg['hip'][1] * k, F)
    f.ell(*P(0, (hy + sy) / 2 + 1.4), (10 + stretch) * k, cfg['body'][1] * 0.8 * k, B)
    f.ell(*P(0, (hy + sy) / 2 - 0.8), (11 + stretch) * k, cfg['body'][1] * 0.78 * k, F, math.atan2(sy - hy, sx - hx))
    f.ell(*P(sx - 1, sy), cfg['body'][0] * k, cfg['body'][1] * k, F)
    if cfg['hump']: f.ell(*P(sx - 4, sy - 5), 7 * k, 4.6 * k, F)
    leg(hx - 0.5, hy + 2, legs[2], True, False); leg(sx + 1, sy + 3, legs[0], False, False)
    # vết thương hở: thịt đỏ, xương sườn
    wx, wy = P(-1.5, (hy + sy) / 2 - 0.5)
    f.ell(wx, wy, 4.6 * k, 3.1 * k, FLESH, 0.1, 0.5)
    if k >= 1:
        for i in range(3):
            for j in range(4 if k == 1 else 5): f.px(wx - 3 * k + i * 2.6 * k + j * 0.35, wy - 2 * k + j, BONE)
    f.ell(*P(hx - 1, hy - 3), 2 * k, 1.3 * k, FLESH, 0.3, 0.4)
    # cổ + đầu
    hdx, hdy = sx + 9 + stretch * 0.6, sy - (5.5 if k == 1 else 2) + headdy
    f.cap(*P(sx + 2, sy - 2), *P(hdx - 1, hdy), 5.6 * k, 4.6 * k, F, 0.55)
    if cfg['tail'] == 'bush':  # bờm dựng
        for i in range(5):
            a, b = P(sx - 3 + i * 2.3, sy - 6.2 - i * 0.7 + headdy * i / 6); f.poly([(a - 1.6, b + 2), (a - 1.2, b - 2.6), (a + 1.6, b + 2)], F[1 + i % 2])
    e, hr = cfg['ear'] * k, cfg['head'] * k
    cx, cy = P(hdx, hdy)
    f.poly([(cx - hr * .15, cy - hr * .6), (cx + hr * .1, cy - hr * .75 - e), (cx + hr * .6, cy - hr * .5)], F[1])
    f.ell(cx, cy, hr, hr * 0.9, F, 0, 0.3)
    if cfg['tail'] == 'bush': f.poly([(cx - hr * .75, cy - hr * .4), (cx - hr * .7, cy - hr * .7 - e), (cx + hr * .1, cy - hr * .6)], F[2]); f.poly([(cx - hr * .55, cy - hr * .5), (cx - hr * .55, cy - hr * .6 - e * .55), (cx - hr * .1, cy - hr * .6)], FLESH[1])
    else: f.ell(cx - hr * .45, cy - hr * .75, e * .62, e * .62, F); f.ell(cx - hr * .4, cy - hr * .7, e * .34, e * .34, FLESH)
    sn = cfg['snout'] * k
    sr = hr * 0.44
    if jaw > 0:
        jy = cy + hr * .45 + jaw * 3.4 * k
        f.poly([(cx + hr * .2, cy + hr * .1), (cx + hr * .6 + sn * .8, cy + hr * .3), (cx + hr * .5 + sn * .7, jy), (cx + hr * .1, cy + hr * .7)], GUM)
        f.cap(cx + hr * .1, cy + hr * .6, cx + hr * .5 + sn * .68, jy + 0.6, sr * .7, sr * .45, B, 0.1)
    f.cap(cx + hr * .45, cy + hr * .12, cx + hr * .45 + sn * .85, cy + hr * .3, sr * 1.15, sr * .85, F, 0.1)
    tipx, tipy = cx + hr * .5 + sn * .95 + sr * .5, cy + hr * .3
    f.px(tipx, tipy - sr * .6, LINE); f.px(tipx - 1, tipy - sr * .6, LINE)
    ty = cy + hr * .3 + sr * .95
    if k >= 1:
        for i in range(3): f.px(tipx - 1 - i * 2, ty, TOOTH)
        if jaw > 0:
            for i in range(2):
                f.px(tipx - 1 - i * 3, ty + 1, TOOTH); f.px(tipx - 2.4 - i * 2.4, cy + hr * .45 + jaw * 3.4 * k - 1, TOOTH)
            f.px(tipx - 3, ty + 3 + jaw * 2, hexc('#9fd45a')); f.px(tipx - 3, ty + 4 + jaw * 2, hexc('#9fd45a'))
    else:
        f.px(tipx - 1, ty, TOOTH)
    ex, ey = cx + hr * .32, cy - hr * .16
    f.px(ex - 1, ey, cfg['glow']); f.px(ex, ey, cfg['eye'])
    if k >= 1: f.px(ex + 1, ey, cfg['eye']); f.px(ex, ey - 1, LINE); f.px(ex - 1, ey - 1, LINE); f.px(ex + 1, ey - 1, F[0])
    if k > 1.1: f.px(ex + 1, ey + 1, cfg['glow']); f.cap(cx - 1, cy + 2, cx + 2, cy + 4, 1.2, .8, FLESH)
    return f.image()


def quad_set(cfg):
    S = math.sin
    T = 2 * math.pi
    amp = 0.62 if cfg['k'] <= 1 else 0.4
    walk = []
    for i in range(8):
        p = i / 8 * T
        if cfg['k'] <= 1:  # phi: hai chân trước / hai chân sau gần như cùng nhịp
            L = [S(p) * amp, S(p - .7) * amp, S(p + 2.6) * amp, S(p + 1.9) * amp]
            walk.append(quad(cfg, L, bob=-abs(S(p)) * 1.8, lean=S(p) * 1.2, stretch=S(p + .6) * .9, tail=.5 + S(p) * .3, headdy=S(p) * .8))
        else:
            walk.append(quad(cfg, [S(p) * amp, S(p + 3.14) * amp, S(p + 3.9) * amp, S(p + .76) * amp], bob=-abs(S(p)) * .8, headdy=S(p * 2) * .8, tail=0))
    idle = [quad(cfg, [.06, -.1, -.05, .12], bob=S(i / 6 * T) * .5, headdy=2.4 + S(i / 6 * T) * 1.1, jaw=.35 if i in (2, 3) else 0, tail=S(i / 6 * T) * .2) for i in range(6)]
    att = [quad(cfg, [.35, .2, .3, .15], crouch=c, headdy=2 + c * .3, jaw=j, tail=-.2) for c, j in ((1.5, .2), (3, .5), (3.6, .8))]
    att += [quad(cfg, [a, a * .8, -b, -b * .8], bob=-3, lean=1.6, stretch=st, jaw=j, headdy=-1, tail=.8) for a, b, st, j in ((1.0, .9, 1.6, 1), (1.25, 1.1, 2.2, 1.3), (.8, .6, 1.4, 1.1))]
    att += [quad(cfg, [.3, .1, -.2, .1], headdy=1, jaw=.3), quad(cfg, [.1, -.1, -.05, .1], headdy=1.5)]
    # ngã: xoay nghiêng rồi nằm bẹp
    die = []
    for i, (sq, cr) in enumerate(((1, 2), (.86, 4), (.7, 5), (.56, 6), (.5, 6), (.5, 6))):
        im = quad(cfg, [.5 + i * .18, .3 + i * .2, .4 + i * .18, .2 + i * .2], crouch=cr, headdy=2 + i * 1.3, jaw=.6, tail=-.4)
        h = int(N * sq); im = im.resize((N, h), Image.NEAREST)
        o = Image.new('RGBA', (N, N)); o.paste(im, (0, N - h)); die.append(o)
    return walk, idle, att, die


def bat(fl, y=0.0, jaw=0.0, tilt=0.0, fold=0.0):
    """Dơi nhìn chính diện hơi nghiêng. fl: -1 (cánh hạ) .. 1 (cánh giương)."""
    f = Fig()
    cx, cy = 32, 38 + y
    M = ramp('#2a1018', '#4a1c26', '#6e2c34', '#8c4040')
    F = ramp('#17131a', '#2c2430', '#463a48', '#62525f')
    for s in (-1, 1):
        w = 1 - fold * .55
        sh = (cx + s * 3, cy - 1)
        el = (cx + s * (10 * w), cy - 3 - fl * 7 + s * tilt)
        tip = (cx + s * (20 * w), cy - fl * 11 + 2 + s * tilt * 2)
        pts = [sh, el, tip, (cx + s * 15.5 * w, cy + 3 - fl * 5 + s * tilt), (cx + s * 12 * w, cy + 7 - fl * 2.5), (cx + s * 8.5 * w, cy + 4 - fl * 1.5), (cx + s * 5 * w, cy + 7), (cx + s * 2, cy + 4)]
        f.poly(pts, M[1])
        inner = [(a * .82 + el[0] * .18, b * .82 + el[1] * .18) for a, b in pts]
        f.poly(inner, M[2] if s < 0 else M[1])
        for q in (pts[2], pts[4], pts[6]): f.cap(*el, *q, .8, .5, F[1:])
        f.cap(*sh, *el, 1.3, .9, F)
        # lỗ rách trên màng cánh
        hx, hy = (el[0] + pts[3][0]) / 2, (el[1] + pts[3][1]) / 2 + 1
        f.a[int(hy):int(hy) + 2, int(hx):int(hx) + 1] = 0
    f.ell(cx, cy + 1, 4.6, 5.6, F); f.ell(cx, cy + 3, 2.2, 2.6, FLESH, 0, .5)
    f.poly([(cx - 4.5, cy - 4), (cx - 5, cy - 10.5), (cx - .8, cy - 6)], F[1]); f.poly([(cx + 4.5, cy - 4), (cx + 5, cy - 10.5), (cx + .8, cy - 6)], F[2])
    f.poly([(cx - 3.8, cy - 5.5), (cx - 4.2, cy - 8.6), (cx - 2, cy - 6)], FLESH[1])
    f.ell(cx, cy - 3.6, 4.4, 3.9, F)
    for s in (-1, 1):
        f.px(cx - .5 + s * 2, cy - 4.4, hexc('#ff4a2a')); f.px(cx - .5 + s * 2, cy - 5.2, hexc('#ffb040'))
    f.px(cx - .5, cy - 3, FLESH[2])
    if jaw:
        for dx in range(-2, 2): f.px(cx + dx, cy - 1.6, GUM); f.px(cx + dx, cy - .8, GUM)
    f.px(cx - 2, cy - 1.4, TOOTH); f.px(cx + 1, cy - 1.4, TOOTH); f.px(cx - 2, cy - .5, TOOTH); f.px(cx + 1, cy - .5, TOOTH)
    return f.image()


def bat_set():
    S, T = math.sin, 2 * math.pi
    walk = [bat(math.cos(i / 8 * T), y=S(i / 8 * T) * 2) for i in range(8)]
    idle = [bat(math.cos(i / 6 * T) * .8, y=S(i / 6 * T) * 1.6) for i in range(6)]
    att = [bat(.9, -1), bat(1, -2, .6), bat(1.1, -3, 1), bat(-.2, 1, 1, 0, .7), bat(-.5, 2, 1, 0, .8), bat(-.2, 1, 1, 0, .5), bat(.5), bat(0)]
    die = [bat(1, 0, 1, 4), bat(.6, 7, 1, 6, .3), bat(.2, 14, 1, 5, .5), bat(-.4, 19, 1, 2, .3)]
    for h in (.72, .6):
        im = bat(-.5, 19, 1, 0, .1); hh = int(N * h); im = im.crop((0, 20, N, N)).resize((N, int(44 * h)), Image.NEAREST)
        o = Image.new('RGBA', (N, N)); o.paste(im, (0, N - im.height)); die.append(o)
    return walk, idle, att, die


meta_path = os.path.join(OUT, 'zom_meta.json')
meta = json.load(open(meta_path))
for z in ('wolf', 'bear', 'rat', 'bat'):
    walk, idle, att, die = bat_set() if z == 'bat' else quad_set(BEASTS[z])
    sheet = Image.new('RGBA', (N * 8, N * 14))
    flip = lambda im: im.transpose(Image.FLIP_LEFT_RIGHT)
    for r0, fr in ((0, walk), (4, idle), (8, att)):
        for d in range(4):
            for i, im in enumerate(fr): sheet.paste(flip(im) if d == 2 else im, (i * N, (r0 + d) * N))
    for i, im in enumerate(die): sheet.paste(im, (i * N, 12 * N)); sheet.paste(flip(im), (i * N, 13 * N))
    sheet.save(os.path.join(OUT, f'zom_{z}.png'), optimize=True)
    # vị trí mắt (để phát sáng trong tối) & chiều cao: đo ngay trên khung đứng
    a = np.array(idle[0]); ys = np.where(a[..., 3] > 0)[0]; h = int(N - ys.min())
    if z == 'bat': e, ex = 31, 0
    else:
        ey, exx = np.where((a[..., :3] == BEASTS[z]['eye']).all(-1)); e, ex = int(N - ey.mean()), int(round(exx.mean() - 32))
    meta[z] = dict(walk=len(walk), idle=len(idle), attack=len(att), death=len(die), eye=e, height=h, eyeX=ex)
json.dump(meta, open(meta_path, 'w'), indent=1)
print('ok')
