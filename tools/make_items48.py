"""Icon 48x48 cho thanh đồ, túi, cửa hàng (atlas 'items24' trong game).
Nguồn: bộ 496 icon của 7Soul (Henrique Lazarini, CC0) ở tools/src_art/seven; món còn thiếu vẽ theo cùng bảng màu
từ khung của make_items24.py. Cạnh được làm mịn (scale2x/3x) nên hiện đúng 1:1, không vỡ hạt.
→ public/assets/icons/items24.png + .json. Chạy: python3 tools/make_items48.py [xem_trước.png]"""
import json, math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_items24 as M  # noqa: E402
from make_flora import R  # noqa: E402

SEVEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src_art', 'seven')
# Bảng màu trầm: thép ánh tím, gỗ ngả vàng, sơn phai
PAL = dict(HANDLE=R('4a2c1c', '7a4c2e', 'a87444', 'cc9c64', 'e8c490'), STEEL=R('38343f', '625c70', '948ea2', 'c4c0d0', 'f0eef6'), DARK=R('1c1a22', '34303c', '56505e', '7c7686', 'aaa4b2'), GRIP=R('2a1a18', '48302a', '6a4a3c', '8c6852', 'b49070'),
           BLUE=R('20303c', '34505e', '527682', '7a9ea4', 'b4d0cc'), RED=R('4a1614', '7c2a22', 'a84434', 'c86a50', 'e8a084'), WHITE=R('6e6670', '9c949a', 'c8c0bc', 'e4dcd0', 'f8f2e4'), CREAM=R('6e5438', '9c7e56', 'c4a878', 'e0cca0', 'f6eacc'),
           BRASS=R('5a3a14', '8c6424', 'bc9040', 'dcbc6c', 'f6e6ac'), OLIVE=R('2a2e1c', '444a2e', '646c44', '8a9262', 'b6bc8c'), SACK=R('4c3620', '74562f', '9c7a48', 'c0a06c', 'dfc898'), LEAF=R('1e3420', '35562c', '567c3c', '84a858', 'bcd48a'))
M.__dict__.update(PAL)


def epx(a):
    """scale2x: giữ nét, bo mềm bậc thang"""
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), 'edge'); u, d, l, r, c = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:], a
    eq = lambda x, y: (x == y).all(-1)  # noqa: E731
    o = np.repeat(np.repeat(a, 2, 0), 2, 1)
    for (y, x), (m, n, s, t) in {(0, 0): (l, u, d, r), (0, 1): (u, r, l, d), (1, 0): (d, l, r, u), (1, 1): (r, d, u, l)}.items():
        k = eq(m, n) & ~eq(m, s) & ~eq(n, t); o[y::2, x::2][k] = m[k]
    return o


def fit(im, k):
    """Phóng k lần rồi thu về 48, căn giữa theo hình"""
    a = np.array(im.convert('RGBA')); a[a[..., 3] < 128] = 0; a[..., 3][a[..., 3] > 0] = 255
    ys, xs = np.nonzero(a[..., 3]); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    b = Image.fromarray(epx(epx(a))).convert('RGBa'); w, h = round(a.shape[1] * k), round(a.shape[0] * k); s = min(1, 46 / max(w, h)); w, h = round(w * s), round(h * s)
    b = b.resize((w, h), Image.BOX if k == 2 and s == 1 else Image.LANCZOS).convert('RGBA'); o = Image.new('RGBA', (48, 48)); o.paste(b, ((48 - w) // 2, (48 - h) // 2)); return o


def draw(fn): c = M.I(); fn(c); c.outline(); return fit(c.im, 2)
def seven(n): return fit(Image.open(os.path.join(SEVEN, n + '.png')), 1.5)


def hoe(c):
    c.bar(3, 21.5, 16.5, 5.5, 2.8, M.HANDLE, grain=5)
    c.over(lambda n: (n.poly([(3.5, 4.4), (15, 1.6), (18.6, 3), (18, 7.4), (14, 7.6), (6, 12.4), (3, 11)], M.STEEL, lambda u, v: .5 + (1 - u) * .3 - v * .32), n.line(4, 6, 4, 10, M.STEEL[4]), n.line(5, 5, 13, 3, M.STEEL[4]), n.box(14, 3, 17, 6, M.DARK, .5)))
def can(c):
    c.over(lambda n: [n.px(round(8 + 5.6 * math.cos(a / 20)), round(8 - 6 * math.sin(a / 20)), M.STEEL[2 if a > 24 else 1]) for a in range(0, 63)])
    c.over(lambda n: (n.bar(12, 18.4, 20.4, 8.6, 2.8, M.STEEL, 2), n.poly([(17.4, 8), (20.6, 5), (23.4, 8.6), (20.6, 11.2)], M.BRASS)))
    def b(n):
        n.cyl(2, 9, 14, 20, M.STEEL, .3); n.ball(8.5, 20, 6.4, 1.8, M.STEEL[:3]); n.ball(8.5, 9, 6.5, 2.1, M.STEEL[1:4]); n.ball(8.5, 9, 4.8, 1.1, M.DARK[:3]); n.row(12, 2, 14, M.STEEL[1]); n.row(18, 2, 14, M.STEEL[0])
        ru = R('5e3420', '8a4e2c', 'b07444'); n.dots(ru[1], (10, 15), (11, 15), (11, 16), (12, 16), (12, 17), (4, 19), (5, 19)); n.dots(ru[2], (10, 16), (12, 15)); n.dots(ru[0], (11, 17), (13, 17)); n.dots(M.STEEL[4], (4, 13), (4, 14), (4, 15))
    c.over(b)
def bat(c):
    c.bar(3, 21.5, 20.4, 3.6, 2.4, M.HANDLE, 6.8, grain=7); c.ball(19.4, 4.6, 3.2, 3.2, M.HANDLE)
    c.over(lambda n: n.bar(3, 21.4, 8, 16.2, 2.9, M.CREAM, band=1.5))
    for x, y, a, b in ((11, 8, -2, -1), (15, 4, -1, -2), (21, 9, 2, 1), (16, 13, 2, 2)): c.line(x, y, x + a, y + b, M.STEEL[2]); c.px(x + a, y + b, M.STEEL[4])
    c.dots(M.STEEL[4], (16, 7), (13, 10), (18, 9)); c.dots(M.DARK[1], (17, 8), (14, 11), (19, 10)); c.dots(M.RED[1], (20, 4), (21, 5), (19, 6), (18, 5))
def canned(c):
    def b(n):
        n.cyl(4, 4, 18, 20, M.STEEL); n.ball(11, 20, 7.4, 2.2, M.STEEL[:3]); n.cyl(4, 8, 18, 17, M.RED); n.row(8, 4, 18, M.CREAM[2]); n.row(17, 4, 18, M.CREAM[1])
        n.ball(11, 4, 7.4, 2.7, M.STEEL); n.ball(11, 4, 5.6, 1.6, M.STEEL[1:4]); n.dots(M.DARK[1], (12, 3), (13, 4), (12, 5), (11, 4)); n.box(7, 10, 15, 15, M.CREAM, .7); n.row(12, 9, 13, M.RED[1]); n.row(13, 9, 12, M.RED[1])
        n.dots(M.HANDLE[1], (16, 18), (17, 18), (17, 19), (5, 6)); n.dots(M.STEEL[4], (6, 6), (6, 18))
    c.over(b)
def fert(c): M.fert(c)


ITEMS = {k: (lambda f=f: draw(f)) for k, f in M.ITEMS.items()}
ITEMS.update(tool_hoe=lambda: draw(hoe), tool_can=lambda: draw(can), w_bat=lambda: draw(bat), canned=lambda: draw(canned), tool_axe=lambda: seven('W_Axe001'), tool_sword=lambda: seven('W_Sword001'), w_machete=lambda: seven('W_Sword013'), w_pistol=lambda: seven('W_Gun003'),
             torch_i=lambda: seven('I_Torch02'), rotflesh=lambda: tint(seven('I_C_RawMeat')), water=lambda: seven('I_Water'), bandage=lambda: cross(seven('I_Fabric')), bait_poison=lambda: tint(seven('I_C_RawMeat'), 1))


def tint(im, poison=0):
    """Thịt ôi: ngả xanh, lốm đốm mốc"""
    a = np.array(im).astype(float); m = a[..., 3] > 0; g = a[..., :3].mean(-1, keepdims=True); mul = np.array([1.0, .84, 1.12] if poison else [.96, 1.0, .74]); a[..., :3] = np.where(m[..., None], (a[..., :3] * .78 + g * .22) * mul, 0)
    col = (150, 92, 190) if poison else (112, 134, 62); r = np.random.RandomState(5); Y, X = np.mgrid[0:48, 0:48]
    for _ in range(6):
        x, y = r.randint(12, 36), r.randint(16, 32); k = ((X - x) ** 2 + (Y - y) ** 2 <= r.choice([3, 5, 7])) & m; a[k, :3] = a[k, :3] * .35 + np.array(col) * .65
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
def cross(im):
    a = np.array(im); Y, X = np.mgrid[0:48, 0:48]; u, v = X - 23.5 + (Y - 24) * .12, Y - 24
    k = ((abs(u) < 2.6) & (abs(v) < 7.5) | (abs(u) < 7.5) & (abs(v) < 2.6)) & (a[..., 3] > 200); a[k, :3] = np.where((u + v < 0)[k][:, None], (184, 66, 52), (150, 44, 38)); return Image.fromarray(a)


def main():
    cols = 8; sh = Image.new('RGBA', (cols * 50, -(-len(ITEMS) // cols) * 50)); fr = {}
    for i, (k, fn) in enumerate(ITEMS.items()):
        x, y = i % cols * 50 + 1, i // cols * 50 + 1; sh.paste(fn(), (x, y))
        fr[k] = dict(frame=dict(x=x, y=y, w=48, h=48), rotated=False, trimmed=False, spriteSourceSize=dict(x=0, y=0, w=48, h=48), sourceSize=dict(w=48, h=48))
    sh.save(os.path.join(M.OUT, 'items24.png'), optimize=True)
    json.dump(dict(frames=fr, meta=dict(image='items24.png', size=dict(w=sh.width, h=sh.height), scale='1')), open(os.path.join(M.OUT, 'items24.json'), 'w'), separators=(',', ':')); print('ok', len(ITEMS))
    if len(sys.argv) > 1:
        b = Image.new('RGBA', sh.size, (52, 44, 42, 255)); b.alpha_composite(sh); b.resize((sh.width * 3, sh.height * 3), 0).save(sys.argv[1])


if __name__ == '__main__': main()
