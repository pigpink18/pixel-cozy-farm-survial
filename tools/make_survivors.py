"""4 người sống sót: hình đi lại (ghép từ bộ Liberated Pixel Cup) + chân dung (tranh sơn, xem public/assets/hero/CREDITS.txt).
→ public/assets/hero/surv_{0..3}.png (khung 128, 16 cột: mỗi động tác × hướng = 8 khung liền nhau, thứ tự ROWS × trước/sau/ngang),
  surv_prev.png (đứng + đi, cho màn chọn), por_{0..3}.jpg (tranh lớn), por_s.png (4 ô 96, cho hộp thoại).
Lớp hình gốc tự tải về tools/src_art/lpc ở lần chạy đầu. Chạy: python3 tools/make_survivors.py [thư_mục_xem_trước]"""
import os, sys, urllib.request
import numpy as np
from PIL import Image, ImageEnhance
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'public', 'assets', 'hero'); SRC = os.path.join(HERE, 'src_art', 'lpc')
URL = 'https://raw.githubusercontent.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator/master/spritesheets/'
F, C = 128, 96  # khung xuất, khung ghép (thân 64 nằm giữa)
ROWS = ['walk', 'idle', 'hoe', 'pick', 'axe', 'water', 'collect', 'blade', 'bat', 'hit', 'death', 'run']  # khớp BootScene HERO_ROWS
VIEW = [2, 0, 3]  # hàng LPC: xuống, lên, phải
used = set()


def load(p):
    f = os.path.join(SRC, p.replace('/', '__')); used.add(p)
    if not os.path.exists(f):
        os.makedirs(SRC, exist_ok=True); open(f, 'wb').write(urllib.request.urlopen(URL + p, timeout=30).read())
    return np.array(Image.open(f).convert('RGBA'))


def ramp(*h): return np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in h], float)
def tint(a, R):
    a = a.copy(); m = a[..., 3] > 0
    if not m.any(): return a
    l = a[..., :3].astype(float) @ [.3, .59, .11]; lo, hi = l[m].min(), np.percentile(l[m], 99); k = np.clip((l - lo) / max(hi - lo, 1), 0, 1) * (len(R) - 1)
    i = np.minimum(k.astype(int), len(R) - 2); f = (k - i)[..., None]; a[m, :3] = (R[i] * (1 - f) + R[i + 1] * f)[m]; return a


SKIN = ramp('4a2418', '9a5c3c', 'cc8c60', 'ecb888')
K = dict(leather=ramp('24140f', '4c2e1e', '7a5032', 'a67a4e'), char=ramp('1a1920', '34323e', '545262', '7c7a8c'), black=ramp('0e0d12', '1e1d24', '34343e', '565664'), white=ramp('5a5854', '98948a', 'c8c4b4', 'e8e4d4'), green=ramp('0c2018', '1c4430', '347050', '5ca478'),
         khaki=ramp('2c2214', '5c4a2c', '8e784c', 'bca878'), navy=ramp('0e1220', '1e2840', '344464', '566a90'), rusty=ramp('2c140c', '602e1a', '944a28', 'c0764a'), cap=ramp('1a120e', '3a2a20', '5e4632', '84684a'), dark=ramp('0c0a0c', '1c1618', '33292a', '544442'), brown=ramp('160c0a', '3a2018', '5c3626', '86563a'), auburn=ramp('24100c', '4c281c', '7c4a30', 'aa7450'))
LS = 'torso/clothes/longsleeve/'
# (giới, tóc sau, [(lớp, màu)] từ trong ra ngoài, [(lớp trên đầu, màu)], có kính bay)
WHO = [
    ('m', None, [('feet/boots/fold/male', 'leather'), ('legs/pants2/male', 'khaki'), (LS + 'longsleeve2/male', 'black'), (LS + 'longsleeve2_cardigan/male', 'navy'), ('neck/scarf', 'char')], [('beards/beard/5oclock_shadow', 'dark'), ('hair/buzzcut/adult', 'cap')], 1),
    ('f', ('hair/high_ponytail/adult/bg', 'brown'), [('feet/boots/fold/thin', 'leather'), ('legs/pants2/thin', 'char'), (LS + 'longsleeve2/female', 'khaki'), ('torso/armour/leather/female', 'black'), ('neck/scarf', 'green')], [('hair/high_ponytail/adult/fg', 'brown')], 1),
    ('m', None, [('feet/boots/fold/male', 'leather'), ('legs/pants2/male', 'char'), (LS + 'longsleeve2_buttoned/male', 'black'), ('torso/aprons/suspenders/male', 'white')], [('beards/beard/5oclock_shadow', 'dark'), ('hair/buzzcut/adult', 'dark')], 0),
    ('f', None, [('feet/boots/fold/thin', 'leather'), ('legs/pants2/thin', 'khaki'), (LS + 'longsleeve2/female', 'rusty'), ('neck/scarf', 'navy')], [('hair/bangs_bun/adult', 'auburn')], 0),
]


def over(d, s):
    m = s[..., 3] > 127; d[m] = s[m]; d[m, 3] = 255


def goggles(a, anim):
    """Kính bay đẩy lên trán: dây theo băng đầu của từng khung, tròng vẽ thêm"""
    band = tint(load(f'hat/headband/thick/adult/{anim}.png'), ramp('100c0c', '241a18', '3a2a24', '54403a')); over(a, band)
    G = {'o': (22, 18, 22), 'r': (120, 92, 60), 'b': (92, 124, 140), 'w': (206, 226, 226), 'd': (52, 72, 88)}
    front, side = ['.ooo..ooo.', 'orrroorrro', 'owbboowbbo', 'obbdoobbdo', '.ooo..ooo.'], ['.oooo', 'orrro', 'owbbo', 'obbdo', '.ooo.']
    for r in range(a.shape[0] // 64):
        for c in range(a.shape[1] // 64):
            b = band[r * 64:r * 64 + 64, c * 64:c * 64 + 64, 3] > 0; v = 2 if a.shape[0] == 64 else r
            if v in (0, 1) or not b.any() or anim == 'hurt' and c > 2: continue
            ys, xs = np.nonzero(b); pat = front if v == 2 else side
            x = (xs.min() + xs.max() + 1) // 2 - 5 if v == 2 else xs.max() - 3; y = round(ys.mean()) - 3 if v == 2 else round(ys[xs > xs.max() - 5].mean()) - 3
            for j, s in enumerate(pat):
                for i, ch in enumerate(s):
                    if ch != '.': a[r * 64 + y + j, c * 64 + min(63, x + i)] = (*G[ch], 255)


def person(who, anim):
    sex, back, wear, top, gog = WHO[who]; b = 'male' if sex == 'm' else 'female'; out = None
    L = ([(back[0], K[back[1]])] if back else []) + [(f'body/bodies/{b}', SKIN)] + [(p, K[c]) for p, c in wear] + [(f'head/heads/human/{b}', SKIN)]
    for p, c in L:
        a = tint(load(f'{p}/{anim}.png'), c)
        if out is None: out = np.zeros_like(a)
        over(out, a)
    over(out, load(f'eyes/human/adult/default/{anim}/brown.png'))
    for p, c in top:
        a = tint(load(f'{p}/{anim}.png'), K[c])
        if 'beard' in p:  # râu lún phún: pha với màu da
            m = a[..., 3] > 0; a[m, :3] = (a[m, :3] * .36 + out[m][:, :3] * .64).astype(np.uint8)
        over(out, a)
    if gog: goggles(out, anim)
    return out


def cell(a, r, c, n): return a[r * n:r * n + n, c * n:c * n + n]
def frame(body, r, c, tool=None, tc=None, n=64):
    o = np.zeros((C, C, 4), np.uint8)
    def put(s):
        k = (C - n) // 2
        if k >= 0: over(o[k:k + n, k:k + n], s)
        else: over(o, s[-k:-k + C, -k:-k + C])
    if tool: put(cell(tool[0], r, tc, n))
    over(o[16:80, 16:80], cell(body, r, c, 64))
    if tool: put(cell(tool[1], r, tc, n))
    return o


def pair(p, q): return load(p), load(q)
def build(who):
    P = {a: person(who, a) for a in ('walk', 'slash', 'thrust', 'spellcast', 'hurt', 'run')}; R = {}
    hoe, can = [pair(f'tools/{t}/bg/thrust.png', f'tools/{t}/fg/thrust.png') for t in ('hoe', 'watering_can')]
    axe, pick = [pair(f'tools/{t}/bg.png', f'tools/{t}/fg.png') for t in ('axe', 'pickaxe')]
    club, sword = pair('weapon/blunt/club/background/club.png', 'weapon/blunt/club/club.png'), pair('weapon/sword/arming/attack_slash/bg/steel.png', 'weapon/sword/arming/attack_slash/fg/steel.png')
    for v, r in enumerate(VIEW):
        st = frame(P['walk'], r, 0); br = st.copy(); br[17:62] = st[16:61]; br[16] = 0  # thở: nửa trên nhún 1px
        R['idle', v] = [st, st, br, br]
        R['walk', v] = [frame(P['walk'], r, i) for i in range(1, 9)]
        R['run', v] = [frame(P['run'], r, i) for i in range(8)]
        R['hoe', v] = [frame(P['thrust'], r, i, hoe, i) for i in (0, 1, 2, 3, 4, 5, 6, 7)]
        R['water', v] = [frame(P['thrust'], r, i, can, i) for i in (0, 1, 4, 5, 5, 5, 4, 1)]
        for k, t in (('axe', axe), ('pick', pick)): R[k, v] = [frame(P['slash'], r, i, t, i, 128) for i in (5, 4, 3, 1, 0, 0)]
        for k, t in (('blade', sword), ('bat', club)): R[k, v] = [frame(P['slash'], r, i, t, i, t[1].shape[1] // 6) for i in range(6)]
        R['collect', v] = [frame(P['spellcast'], r, i) for i in (0, 1, 2, 3, 3, 2, 1)]
        R['hit', v] = [frame(P['hurt'], 0, i) for i in (0, 1, 1, 0)] if v == 0 else [frame(P['slash'], r, i) for i in (0, 1, 1, 0)]
        R['death', v] = [frame(P['hurt'], 0, i) for i in range(6)]
    return R


def epx(a):
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), 'edge'); u, d, l, r = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]; eq = lambda x, y: (x == y).all(-1)  # noqa: E731
    o = np.repeat(np.repeat(a, 2, 0), 2, 1)
    for (y, x), (m, n, s, t) in {(0, 0): (l, u, d, r), (0, 1): (u, r, l, d), (1, 0): (d, l, r, u), (1, 1): (r, d, u, l)}.items():
        k = eq(m, n) & ~eq(m, s) & ~eq(n, t); o[y::2, x::2][k] = m[k]
    return o
def smooth(f):
    """96 → 128 (4/3): bo nét rồi thu lại, để trong game (thu nửa, zoom 2) hiện đúng 1:1, không méo hạt"""
    return Image.fromarray(epx(epx(f))).convert('RGBa').resize((F, F), Image.BOX if F * 3 == C * 4 else Image.LANCZOS).convert('RGBA')


ART = [('Kimmo', (0, 0, 605, 740)), ('Guard-1', (60, 60, 819, 988)), ('Jacob', (0, 0, 750, 917)), ('Synnove_new', (0, 20, 808, 1000))]


def main():
    pv = sys.argv[1] if len(sys.argv) > 1 else None; prev = Image.new('RGBA', (16 * F, 4 * F)); small = Image.new('RGB', (4 * 96, 96))
    for w in range(4):
        R = build(w); sh = Image.new('RGBA', (16 * F, -(-len(ROWS) * 3 // 2) * F))
        for i, a in enumerate(ROWS):
            for v in range(3):
                for k, f in enumerate(R[a, v]): n = (i * 3 + v) * 8 + k; sh.paste(smooth(f), (n % 16 * F, n // 16 * F))
        sh.quantize(255, method=Image.FASTOCTREE, dither=0).save(os.path.join(OUT, f'surv_{w}.png'), optimize=True)
        for k in range(16): prev.paste(smooth(R['walk', 0][k] if k < 8 else R['idle', 0][k - 8] if k < 12 else R['idle', 0][0]), (k * F, w * F))
        if pv:
            o = Image.new('RGBA', (8 * C, 36 * C), (74, 62, 52, 255))
            for i, a in enumerate(ROWS):
                for v in range(3):
                    for k, f in enumerate(R[a, v]): o.alpha_composite(Image.fromarray(f), (k * C, (i * 3 + v) * C))
            o.save(os.path.join(pv, f'surv{w}.png'))
        n, c = ART[w]; g = Image.open(os.path.join(HERE, 'src_art', 'portraits', n + '.png')).convert('RGB').crop(c)
        ImageEnhance.Color(g.resize((400, 489), Image.LANCZOS)).enhance(.92).save(os.path.join(OUT, f'por_{w}.jpg'), quality=88, optimize=True)
        small.paste(g.crop((0, 0, g.width, g.width)).resize((96, 96), Image.LANCZOS).quantize(40, dither=0).convert('RGB'), (w * 96, 0))
    prev.save(os.path.join(OUT, 'surv_prev.png'), optimize=True); small.save(os.path.join(OUT, 'por_s.png'), optimize=True)
    if pv: open(os.path.join(pv, 'used.txt'), 'w').write('\n'.join(sorted(used)))
    print('ok')


if __name__ == '__main__': main()
