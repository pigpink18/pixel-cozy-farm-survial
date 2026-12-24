"""Đồ cho bãi mỏ & hang: đá, mạch quặng, tinh thể, than, lò luyện (Pixel Crawler — Free Pack) +
cửa hầm, tháp tời, xe goòng, đường ray, khung chống, đèn, xương, nấm (vẽ bằng code).
Chạy: python3 tools/make_mine_pc.py (cần numpy + pillow) → public/assets/mine/mine.png + mine.json
"""
import colorsys, json, math, os, random
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PC = os.path.join(ROOT, 'Pixel Crawler - Free Pack/Environment')
OUT = os.path.join(ROOT, 'public/assets/mine')
os.makedirs(OUT, exist_ok=True)
op = lambda p: Image.open(os.path.join(PC, p)).convert('RGBA')
ROCKS, RES, TOOLS = op('Props/Static/Rocks.png'), op('Props/Static/Resources.png'), op('Props/Static/Tools.png')
FURN = op('Structures/Stations/Furnace/Bricks_02-Sheet.png')
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
LINE = hx('#120b0c')
S = {}


def comp(sheet, x, y):
    """Cắt đúng một món: vùng điểm ảnh liền nhau chứa điểm gần (x, y) nhất."""
    a = np.array(sheet)[..., 3] > 0
    ys, xs = np.where(a[max(0, y - 14):y + 14, max(0, x - 14):x + 14])
    i = np.argmin((ys - min(14, y)) ** 2 + (xs - min(14, x)) ** 2)
    st = [(ys[i] + max(0, y - 14), xs[i] + max(0, x - 14))]
    seen = set(st)
    while st:
        cy, cx = st.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                n = (cy + dy, cx + dx)
                if n not in seen and 0 <= n[0] < a.shape[0] and 0 <= n[1] < a.shape[1] and a[n]: seen.add(n); st.append(n)
    ys, xs = [p[0] for p in seen], [p[1] for p in seen]
    o = Image.new('RGBA', (max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    for p in seen: o.putpixel((int(p[1] - min(xs)), int(p[0] - min(ys))), sheet.getpixel((int(p[1]), int(p[0]))))
    return o


def hue(im, h, sat=1.0, val=1.0):
    o = im.copy(); px = o.load()
    for y in range(o.height):
        for x in range(o.width):
            r, g, b, a = px[x, y]
            if not a: continue
            H, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s < .12: continue
            px[x, y] = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * val))) + (a,)
    return o


def stack(w, h, *items):
    """Ghép: (hình, x giữa, y đáy)"""
    o = Image.new('RGBA', (w, h))
    for im, x, y in items: o.alpha_composite(im, (max(0, int(x - im.width / 2)), max(0, int(y - im.height))))
    return o


# ---------- Đá ----------
g_tall, g_mid, g_big, g_med = comp(ROCKS, 112, 45), comp(ROCKS, 144, 33), comp(ROCKS, 184, 24), comp(ROCKS, 168, 24)
b_tall, b_mid, b_big, b_med = comp(ROCKS, 16, 45), comp(ROCKS, 48, 33), comp(ROCKS, 88, 24), comp(ROCKS, 72, 24)
g_s1, g_s2 = comp(ROCKS, 151, 56), comp(ROCKS, 136, 56)
print('đá', [i.size for i in (g_tall, g_mid, g_big, g_med, g_s1, g_s2)])
S['rock_tall'], S['rock_mid'] = g_tall, g_mid
S['cliff_tall'], S['cliff_mid'] = b_tall, b_mid
S['rock0'] = stack(20, 19, (g_med, 6, 14), (g_big, 11, 18), (g_s2, 5, 19))
S['rock1'] = stack(20, 19, (g_big, 9, 16), (g_med, 14, 19))
S['rock2'] = stack(18, 17, (g_big, 9, 16), (g_s2, 14, 17))

# ---------- Mạch quặng: đá + hạt kim loại óng ánh ----------
def nug(dr, x, y, c, big):
    d, m, l, w = c
    if big: dr.rectangle((x, y, x + 3, y + 2), fill=m); dr.line((x + 1, y - 1, x + 2, y - 1), fill=l); dr.line((x, y + 2, x + 3, y + 2), fill=d); dr.line((x, y, x + 1, y), fill=l); dr.point((x + 1, y), fill=w); dr.point((x + 4, y + 1), fill=d); dr.point((x - 1, y + 1), fill=LINE); dr.line((x, y + 3, x + 3, y + 3), fill=LINE)
    else: dr.rectangle((x, y, x + 1, y + 1), fill=m); dr.point((x, y), fill=w); dr.point((x + 1, y + 1), fill=d); dr.line((x, y + 2, x + 1, y + 2), fill=LINE)
METAL = {'copper': [hx(c) for c in ('#7c2f16', '#c8602c', '#f0935a', '#ffd0a0')], 'iron': [hx(c) for c in ('#56687a', '#9db2c0', '#d0e0e8', '#ffffff')], 'gold': [hx(c) for c in ('#9a5c10', '#e8a420', '#ffd95a', '#fff6c0')]}
for m, c in METAL.items():
    for v, spots in enumerate(([(8, 6, 1), (12, 10, 1), (4, 9, 0), (7, 13, 1), (14, 6, 0), (11, 15, 0)], [(6, 5, 1), (10, 9, 1), (4, 10, 0), (13, 13, 1), (11, 4, 0), (7, 12, 0)])):
        im = S[f'rock{v}'].copy(); dr = ImageDraw.Draw(im)
        for x, y, b in spots: nug(dr, x, y, c, b)
        S[f'ore_{m}{v}'] = im
    # icon vật phẩm 16x16
    ic = Image.new('RGBA', (16, 16)); ic.alpha_composite(g_s2.resize((g_s2.width, g_s2.height)), (0, 16 - g_s2.height)); ic = stack(16, 16, (g_med, 8, 15)); dr = ImageDraw.Draw(ic)
    for x, y, b in ((4, 5, 1), (9, 8, 1), (5, 11, 1), (10, 4, 0)): nug(dr, x, y, c, b)
    S[f'i_{m}'] = ic
im = stack(34, 36, (g_med, 6, 30), (g_mid, 17, 33), (g_big, 26, 35), (g_s1, 9, 36))
dr = ImageDraw.Draw(im)
for x, y, m, b in ((14, 10, 'iron', 1), (19, 16, 'copper', 1), (11, 18, 'iron', 0), (24, 25, 'iron', 1), (15, 25, 'copper', 0)): nug(dr, x, y, METAL[m], b)
S['boulder'] = im

# ---------- Tinh thể ----------
cr = [comp(ROCKS, x, y) for x, y in ((151, 294), (168, 298), (184, 297), (200, 301))]
print('tinh thể', [i.size for i in cr])
for name, h, s, v in (('blue', .55, .9, 1.05), ('purple', .78, .8, 1.1), ('green', .4, .85, 1), ('red', .98, .95, 1.05), ('yellow', .13, .95, 1.1)):
    c = [hue(i, h, s, v) for i in cr]
    fl = c[0].transpose(Image.FLIP_LEFT_RIGHT)
    S[f'cry_{name}'] = stack(34, 30, (c[0], 21, 27), (fl.crop((0, 4, fl.width, fl.height)), 10, 27), (c[2], 16, 29), (c[1], 26, 29), (c[3], 6, 29))
    S[f'cry_{name}_s'] = stack(18, 18, (c[2], 9, 17), (c[3], 4, 18), (c[3], 14, 18))
    n = S['rock1'].copy(); n.alpha_composite(c[3], (4, 1)); n.alpha_composite(c[3].transpose(Image.FLIP_LEFT_RIGHT), (11, 6)); S[f'gem_{name}'] = n

# ---------- Than, thùng, đe, lò ----------
S['coal'] = comp(RES, 25, 28); S['crate'] = comp(RES, 7, 168); S['crate_coal'] = comp(RES, 23, 168)
S['plank'] = comp(RES, 48, 72); S['anvil'] = comp(TOOLS, 160, 132); S['grind'] = comp(TOOLS, 160, 168)
for i in range(4): S[f'smelter{i}'] = FURN.crop((i % 2 * 48, i // 2 * 64, i % 2 * 48 + 48, i // 2 * 64 + 64))

# ---------- Vẽ bằng code ----------
W0, W1, W2, W3 = hx('#2c1a14'), hx('#5a3822'), hx('#82542f'), hx('#a97544')
M0, M1, M2, M3 = hx('#1e2229'), hx('#424b56'), hx('#6d7a86'), hx('#a3b2ba')


def canvas(w, h):
    im = Image.new('RGBA', (w, h)); return im, ImageDraw.Draw(im)


def beam(d, x0, y0, x1, y1, seed=0):
    """Xà gỗ có vân, viền tối"""
    d.rectangle((x0, y0, x1, y1), fill=LINE)
    r = random.Random(seed + x0 * 7 + y0)
    v = (y1 - y0) > (x1 - x0)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=W2)
    if v:
        d.line((x0 + 1, y0 + 1, x0 + 1, y1 - 1), fill=W3); d.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=W1)
        for y in range(y0 + 4, y1 - 3, 6): d.line((x0 + 3, y + r.randint(-1, 1), x0 + 3, y + r.randint(1, 3)), fill=W1)
    else:
        d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=W3); d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=W1)
        for x in range(x0 + 4, x1 - 5, 7): d.line((x + r.randint(0, 2), y0 + 3, x + r.randint(3, 5), y0 + 3), fill=W1)


def lantern(d, x, y, lit=True):
    d.rectangle((x, y, x + 6, y + 8), fill=LINE); d.rectangle((x + 1, y + 2, x + 5, y + 6), fill=hx('#ffb43c') if lit else M1)
    d.rectangle((x + 2, y + 3, x + 4, y + 5), fill=hx('#fff2b0') if lit else M2); d.line((x + 1, y + 1, x + 5, y + 1), fill=M2); d.line((x + 1, y + 7, x + 5, y + 7), fill=M1); d.line((x + 3, y - 2, x + 3, y), fill=LINE)


def rod(d, a, b, c0, c1, w=3):
    d.line((*a, *b), fill=LINE, width=w + 2); d.line((*a, *b), fill=c1, width=w); d.line((a[0] - 1, a[1], b[0] - 1, b[1]), fill=c0, width=1)


# Cửa hầm khung gỗ
im, d = canvas(60, 54)
for i, c in enumerate(('#2a1a18', '#1c1012', '#120a0c', '#0a0607')):
    d.rectangle((9 + i * 3, 12 + i * 3, 50 - i * 3, 53), fill=hx(c))
for y in (44, 50): d.line((18, y, 41, y), fill=hx('#3a261c'))
beam(d, 4, 12, 11, 53); beam(d, 48, 12, 55, 53); beam(d, 0, 5, 59, 13); beam(d, 13, 14, 16, 53, 3); beam(d, 43, 14, 46, 53, 4)
d.polygon([(12, 14), (20, 14), (12, 22)], fill=W1, outline=LINE); d.polygon([(47, 14), (39, 14), (47, 22)], fill=W1, outline=LINE)
for x in (7, 51): d.point((x, 9), fill=M3); d.point((x + 1, 9), fill=M1)
lantern(d, 26, 16)
S['portal'] = im
# Cửa hang thú: lỗ đen ở chân vách + đá
im, d = canvas(40, 30)
d.pieslice((3, 2, 36, 50), 180, 360, fill=LINE); d.pieslice((6, 6, 33, 50), 180, 360, fill=hx('#050304'))
for x, y, c in ((12, 17, '#ff5a2a'), (15, 17, '#ff5a2a'), (24, 20, '#e8b030'), (27, 20, '#e8b030')): d.point((x, y), fill=hx(c))
im.alpha_composite(comp(ROCKS, 40, 56).crop((0, 0, 10, 9)), (0, 21)); im.alpha_composite(comp(ROCKS, 40, 56).crop((0, 0, 10, 9)), (30, 21))
S['den'] = im

# Tháp tời (headframe)
im, d = canvas(66, 92)
for a, b in (((14, 90), (25, 22)), ((52, 90), (41, 22))): rod(d, a, b, W3, W2, 4)
for y0, y1 in ((84, 64), (64, 46), (46, 30)):
    t = lambda y: (90 - y) / 68
    l0, r0, l1, r1 = 14 + 11 * t(y0), 52 - 11 * t(y0), 14 + 11 * t(y1), 52 - 11 * t(y1)
    rod(d, (l0, y0), (r1, y1), W2, W1, 2); rod(d, (r0, y0), (l1, y1), W2, W1, 2)
    d.rectangle((l1 - 2, y1 - 2, r1 + 2, y1 + 1), fill=LINE); d.line((l1 - 1, y1 - 1, r1 + 1, y1 - 1), fill=W3); d.line((l1 - 1, y1, r1 + 1, y1), fill=W1)
beam(d, 18, 19, 48, 25)
d.ellipse((21, 1, 45, 25), outline=LINE, width=4); d.ellipse((22, 2, 44, 24), outline=M2, width=2); d.arc((22, 2, 44, 24), 180, 300, fill=M3)
for k in range(6):
    a = k * math.pi / 3 + .3; d.line((33, 13, 33 + math.cos(a) * 9, 13 + math.sin(a) * 9), fill=M1)
d.rectangle((31, 11, 35, 15), fill=LINE); d.rectangle((32, 12, 34, 14), fill=M3)
d.line((33, 25, 33, 74), fill=hx('#241a18')); d.rectangle((27, 72, 39, 84), fill=LINE); d.rectangle((28, 73, 38, 83), fill=M1); d.line((28, 73, 38, 73), fill=M3); d.line((28, 78, 38, 78), fill=M0); d.rectangle((30, 70, 36, 72), fill=M2)
S['headframe'] = im

# Xe goòng (nhìn ngang) rỗng / đầy quặng / đầy than
def cart(load):
    im, d = canvas(32, 26 + (5 if load else 0))
    oy = 5 if load else 0
    if load:
        r = random.Random(2)
        for i in range(16):
            x = 4 + (i * 7 % 20) + r.random() * 2; y = 5 + abs(x - 14) * .3 + r.random() * 4; c = load[i % len(load)]
            d.ellipse((x - 1, y - 1, x + 4, y + 4), fill=LINE); d.ellipse((x, y, x + 3, y + 3), fill=c); d.point((x + 1, y), fill=tuple(min(255, v + 60) for v in c[:3]) + (255,))
    top, im = im, Image.new('RGBA', (32, 26)); d = ImageDraw.Draw(im)
    d.polygon([(1, 8), (30, 8), (27, 20), (4, 20)], fill=M1, outline=LINE)
    d.line((2, 9, 29, 9), fill=M3); d.line((3, 10, 28, 10), fill=M2)
    for x in (8, 15, 22): d.line((x, 11, x, 18), fill=M0); d.line((x + 1, 11, x + 1, 18), fill=M2)
    d.rectangle((5, 13, 7, 14), fill=hx('#8a4a2a')); d.rectangle((18, 16, 21, 17), fill=hx('#8a4a2a'))
    for x in (5, 20):
        d.ellipse((x, 18, x + 7, 25), fill=LINE); d.ellipse((x + 1, 19, x + 6, 24), fill=M1); d.rectangle((x + 3, 21, x + 4, 22), fill=M3)
    top.alpha_composite(im, (0, oy)); return top
S['cart'] = cart(None); S['cart_ore'] = cart([METAL['copper'][1], METAL['iron'][1], hx('#6c6660'), METAL['gold'][1]]); S['cart_coal'] = cart([hx('#26262c'), hx('#34343c')])

# Đường ray ngang / dọc / cong, đầu chặn
def rails(kind):
    im, d = canvas(16, 16)
    for i in (1, 9):
        b = (i, 0, i + 4, 15) if kind == 'h' else (0, i, 15, i + 4)
        d.rectangle(b, fill=hx('#3a241a')); d.rectangle((b[0] + 1, b[1] + 1, b[2] - 1, b[3] - 1), fill=hx('#66432b'))
        d.line((b[0] + 1, b[1] + 1, b[0] + 1, b[3] - 1) if kind == 'h' else (b[0] + 1, b[1] + 1, b[2] - 1, b[1] + 1), fill=hx('#80573a'))
    for r in (3, 11):
        if kind == 'h': d.line((0, r, 15, r), fill=M3); d.line((0, r + 1, 15, r + 1), fill=M1); d.line((0, r + 2, 15, r + 2), fill=hx('#20161480'))
        else: d.line((r, 0, r, 15), fill=M3); d.line((r + 1, 0, r + 1, 15), fill=M1)
    return im
S['rail_h'], S['rail_v'] = rails('h'), rails('v')
im, d = canvas(32, 32)  # từ mép trái (hàng dưới) lên mép trên (cột phải): tâm cong ở góc trên-trái
for k in range(6):
    a = math.radians(8 + k * 15); c, s_ = math.cos(a), math.sin(a)
    d.line((c * 17, s_ * 17, c * 31, s_ * 31), fill=hx('#3a241a'), width=5); d.line((c * 18, s_ * 18, c * 30, s_ * 30), fill=hx('#66432b'), width=3)
for r in (19.5, 27.5):
    for dr, c in ((0, M3), (1, M1)): d.arc((-r - dr, -r - dr, r + dr, r + dr), 0, 90, fill=c)
S['rail_c'] = im
im, d = canvas(14, 18); beam(d, 0, 2, 5, 17); beam(d, 8, 2, 13, 17, 2); d.rectangle((0, 4, 13, 9), fill=LINE); d.rectangle((1, 5, 12, 8), fill=hx('#b8442c'))
for x in (2, 6, 10): d.line((x, 5, x + 2, 8), fill=hx('#e8d8b0'))
S['stopper'] = im

# Khung chống hầm: gắn lên vách
im, d = canvas(44, 40)
beam(d, 2, 8, 8, 39); beam(d, 35, 8, 41, 39, 1); beam(d, 0, 2, 43, 9, 2)
d.polygon([(9, 10), (16, 10), (9, 17)], fill=W1, outline=LINE); d.polygon([(34, 10), (27, 10), (34, 17)], fill=W1, outline=LINE)
S['frame'] = im
im, d = canvas(8, 36); beam(d, 1, 3, 6, 35); d.rectangle((0, 0, 7, 4), fill=LINE); d.rectangle((1, 1, 6, 3), fill=W3); S['post'] = im
im, d = canvas(9, 13); d.line((0, 1, 5, 1), fill=M1); lantern(d, 2, 4); S['lantern'] = im
im, d = canvas(16, 38); beam(d, 2, 4, 6, 37); d.rectangle((2, 4, 14, 7), fill=LINE); d.line((3, 5, 13, 5), fill=W3); d.line((3, 6, 13, 6), fill=W1); lantern(d, 9, 10); S['lamp_post'] = im
# Xương, sọ, nấm phát sáng, mạng nhện, nhũ băng
BN, BD = hx('#e2d6b8'), hx('#a8977a')
im, d = canvas(22, 13)
for i in range(4): d.arc((3 + i * 4, 1, 10 + i * 4, 14), 190, 300, fill=LINE, width=3); d.arc((4 + i * 4, 2, 9 + i * 4, 13), 190, 300, fill=BN)
d.line((2, 11, 20, 11), fill=LINE, width=3); d.line((3, 11, 19, 11), fill=BD); S['ribs'] = im
im, d = canvas(11, 10); d.rounded_rectangle((0, 0, 10, 7), 3, fill=BN, outline=LINE); d.rectangle((2, 7, 8, 9), fill=BD, outline=LINE); d.rectangle((2, 3, 3, 4), fill=LINE); d.rectangle((6, 3, 7, 4), fill=LINE); d.point((5, 6), fill=LINE); S['skull'] = im
im, d = canvas(12, 6); d.line((2, 3, 9, 2), fill=LINE, width=4); d.line((2, 3, 9, 2), fill=BN, width=2); [d.rectangle((x, y, x + 1, y + 1), fill=BN) for x, y in ((0, 1), (0, 4), (10, 0), (10, 3))]; S['bone'] = im
for n, c0, c1, c2 in (('teal', '#145a5e', '#2cb8a4', '#a8ffe0'), ('pink', '#6a2060', '#d05aa8', '#ffc8e8')):
    im, d = canvas(18, 15)
    for x, y, r in ((5, 6, 4), (12, 4, 3), (14, 9, 2)):
        d.rectangle((x - 1, y, x + 1, 14), fill=LINE); d.line((x, y, x, 13), fill=hx('#d8ccb8')); d.pieslice((x - r - 1, y - r - 1, x + r + 1, y + r + 1), 180, 360, fill=LINE); d.pieslice((x - r, y - r, x + r, y + r), 180, 360, fill=hx(c1)); d.line((x - r + 1, y, x + r - 1, y), fill=hx(c0)); d.point((x - 1, y - r + 1), fill=hx(c2)); d.point((x + 1, y - 1), fill=hx(c2))
    S[f'shroom_{n}'] = im
im, d = canvas(18, 18); wc = hx('#c8ccd4')[:3] + (150,)
for a in (0, 22, 45, 68, 90): d.line((0, 0, math.cos(math.radians(a)) * 17, math.sin(math.radians(a)) * 17), fill=wc)
for r in (6, 11, 15): d.arc((-r, -r, r, r), 0, 90, fill=wc)
S['web'] = im
im, d = canvas(30, 14)
for x, l in ((1, 7), (6, 12), (11, 5), (15, 10), (20, 13), (25, 6)): d.polygon([(x, 0), (x + 4, 0), (x + 2, l)], fill=hx('#a8dcf0'), outline=hx('#3c7090')); d.line((x + 1, 1, x + 2, l - 3), fill=hx('#f0fcff'))
S['icicle'] = im

# ---------- Xuất atlas ----------
W, x, y, rh, pos = 512, 0, 0, 0, {}
for k, i in sorted(S.items(), key=lambda t: -t[1].height):
    if x + i.width + 2 > W: x, y, rh = 0, y + rh + 2, 0
    pos[k] = (x, y); x += i.width + 2; rh = max(rh, i.height)
at = Image.new('RGBA', (W, y + rh)); fr = {}
for k, i in S.items(): at.paste(i, pos[k]); fr[k] = {'frame': {'x': pos[k][0], 'y': pos[k][1], 'w': i.width, 'h': i.height}}
at.save(os.path.join(OUT, 'mine.png'), optimize=True)
json.dump({'frames': fr, 'meta': {'size': {'w': at.width, 'h': at.height}}}, open(os.path.join(OUT, 'mine.json'), 'w'))
print('ok', len(S), at.size)
