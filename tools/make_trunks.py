"""Thân cây dày hơn + rễ xoè, và gốc cây (sau khi chặt) đúng cỡ, đúng màu vỏ của cây đó.
  sửa public/assets/pc/trees.png (chạy lại nhiều lần vẫn ra như cũ)
  tạo public/assets/pc/stumps.png  khung 24x24: cột = mùa, hàng 0 = cây tán tròn, hàng 1 = cây cao vỏ sáng
Chạy SAU make_nature_pc.py: python3 tools/make_trunks.py (cần pillow)"""
import math, os
from PIL import Image

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'assets', 'pc')
h = lambda s: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
R = lambda *a: [h(x) for x in a]
OL = h('2a1a10')
BROWN, REDDISH = R('4a2c1a', '6b4226', '8c5a34', 'a9713f', 'c48d58'), R('4c2a22', '6e4034', '8e5846', 'aa7058', 'c68e74')
PALE, PINE = R('5e3a24', '86583a', 'b0804e', 'd2a566', 'ecca92'), R('33211f', '4a3330', '644844', '7e5c54', '9a766a')
SNOW = R('a8c8e0', 'd4e8f4', 'ffffff')
WOOD = R('a87444', 'd09c62', 'ecc489', 'fbe2b0')
BARK = [[BROWN, BROWN, REDDISH, BROWN], [PINE] * 4, [PALE, PALE, PALE, BROWN]]
#        tâm x (theo mùa), hàng bắt đầu, nửa bề rộng trên → dưới
SHAPE = [((19.5, 19.5, 19.5, 21.5), 61, 2.6, 4.2), ((21, 21, 21, 21), 72, 3.6, 4.4), ((21, 21, 21, 21.5), 63, 2.4, 3.9)]


def column(cx, y0, y1, a, b, r, flare=2.6, seed=0):
    """Khối vỏ cây: sáng bên trái, tối bên phải, thớ dọc, rễ xoè ở chân. Trả về {(x, y): màu}"""
    out = {}
    for y in range(y0, y1):
        t = (y - y0) / (y1 - 1 - y0); f = max(0, (t - .62) / .38) ** 2 * flare; hw = a + (b - a) * t + f
        for x in range(int(cx - hw - 1), int(cx + hw + 2)):
            u = (x + .5 - cx) / hw
            if abs(u) > 1: continue
            if y == y1 - 1 and f and (x + seed) % 5 == 2: continue      # kẽ giữa các rễ
            l = 3.7 - (u + 1) * 1.55 - (.9 if (x * 3 + (y + seed) // 6) % 4 == 0 else 0) + (.5 if (x + y * 2) % 11 == 0 else 0)
            out[x, y] = r[max(0, min(4, int(l)))]
    return out


def edge(px):
    return {(x + a, y + b) for x, y in px for a, b in ((1, 0), (-1, 0), (0, 1))} - set(px)


def main():
    p = os.path.join(P, 'trees.png'); im = Image.open(p).convert('RGBA'); st = Image.new('RGBA', (4 * 24, 2 * 24))
    for k, (cxs, y0, a, b) in enumerate(SHAPE):
        for s in range(4):
            r = BARK[k][s]; c = im.crop((s * 40, k * 80, s * 40 + 40, k * 80 + 80)); q = c.load(); body = column(cxs[s], y0, 79, a, b, r, 2.6 if k != 1 else 1.6, s)
            leaf = lambda x, y: q[x, y][3] and k == 1 and y < 75 and q[x, y][1] > q[x, y][0]        # thông: thân nằm sau tán
            if k != 1:
                for y in range(y0 + 5, 80):               # bỏ thân cũ + mẩu cành sát đất
                    for x in range(40): q[x, y] = (0, 0, 0, 0)
            for x, y in edge(body):
                if 0 <= y < 80 and not leaf(x, y) and not (y == y0): q[x, y] = OL if not (k != 1 and y < y0 + 3 and q[x, y][3]) else q[x, y]
            for (x, y), col in body.items():
                if not leaf(x, y): q[x, y] = col
            if s == 3 and k == 0:                                      # tuyết bám chân thân
                for (x, y) in body:
                    if y > 73 + abs(math.sin(x * 1.7)) * 3: q[x, y] = SNOW[2 if x < cxs[s] else 1]
            im.paste(c, (s * 40, k * 80))
            if k == 1: continue
            # Gốc: cùng bề rộng với chân thân, mặt cắt có vòng năm
            g = Image.new('RGBA', (24, 24)); d = g.load(); hw = b + 1.1; B = column(12, 14, 23, hw, hw + .4, r, 2, s); top = {}
            for y in range(8, 18):
                for x in range(24):
                    e = ((x + .5 - 12) / (hw + .2)) ** 2 + ((y + .5 - 13.6) / 2.9) ** 2
                    if e <= 1: top[x, y] = r[3] if e > .74 else WOOD[2] if x + y * .6 < 19 else WOOD[1]
            al = {**B, **top}
            for x, y in edge(al) | {(x, y - 1) for x, y in top if (x, y - 1) not in al}:
                if 0 <= x < 24 and 0 <= y < 24: d[x, y] = OL
            for (x, y), col in al.items(): d[x, y] = col
            for i in range(24): n = i * math.pi / 12; d[int(12 + math.cos(n) * 2.7), int(13.6 + math.sin(n) * 1.3)] = WOOD[0]
            d[11, 13] = WOOD[3]; d[14, 14] = WOOD[0]; d[15, 15] = WOOD[0]
            if s == 3:
                for (x, y) in top:
                    if x < 13 + (y % 2) or y < 13: d[x, y] = SNOW[2 if x + y < 25 else 1]
            else:
                for x, y, m in ((8, 18, 0), (8, 19, 1), (7, 20, 0), (9, 19, 0), (7, 21, 1)):
                    if (x, y) in B: d[x, y] = R('4b8f35', '7cbc48')[m]
            st.paste(g, (s * 24, (k // 2) * 24))
    im.save(p, optimize=True); st.save(os.path.join(P, 'stumps.png'), optimize=True); print('ok')


if __name__ == '__main__': main()
