"""Chất liệu nền cỏ + bụi cỏ khô / cỏ cháy.
Xuất:
  public/assets/pc/groundmat.png  8 ô 128x128 lặp liền mạch, xếp ngang:
      0 cỏ đậm, 1 cỏ xanh, 2 cỏ non, 3 cỏ khô, 4 cỏ sém, 5 cháy đen, 6 tuyết, 7 tuyết lẫn cỏ
      (src/ground.js trộn theo từng điểm ảnh thành nền cả bản đồ)
  public/assets/pc/tufts2.png     18 khung 16x14: 0–5 xanh, 6–11 khô, 12–17 cháy (đổi màu từ tufts.png)
Chạy: python3 tools/make_ground.py   (sau make_tufts.py)
"""
import os
import random
from PIL import Image

PC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'public', 'assets', 'pc')
N = 128
# (nền, nền 2, tối, sáng, ngọn), số lá cỏ, chiều cao lá
MATS = [
    ((41, 101, 9), (37, 94, 10), (28, 77, 9), (55, 119, 15), (74, 138, 26), 330, (3, 5)),
    ((52, 118, 8), (48, 111, 8), (38, 96, 8), (68, 136, 18), (88, 154, 32), 250, (2, 4)),
    ((74, 136, 20), (68, 129, 17), (52, 112, 12), (96, 158, 34), (128, 184, 58), 250, (2, 4)),
    ((146, 134, 56), (137, 124, 50), (108, 94, 38), (174, 160, 76), (204, 190, 106), 330, (3, 5)),
    ((104, 86, 44), (95, 77, 40), (72, 57, 32), (132, 110, 56), (160, 138, 72), 240, (2, 4)),
    ((52, 45, 38), (46, 40, 34), (32, 28, 26), (72, 63, 53), (92, 82, 70), 150, (2, 4)),
    ((222, 229, 238), (215, 223, 234), (198, 209, 225), (236, 241, 247), (248, 251, 254), 60, (1, 2)),
    ((208, 218, 226), (201, 211, 219), (128, 146, 122), (176, 188, 160), (228, 234, 236), 210, (2, 4)),
]


def material(i):
    base, base2, dark, light, tip, blades, hh = MATS[i]
    r = random.Random(50 + i)
    im = Image.new('RGB', (N, N), base)
    p = im.load()
    put = lambda x, y, c: p.__setitem__((x % N, y % N), c)
    # loang nền: đám nhỏ dẹt
    for _ in range(170):
        x, y, w = r.randrange(N), r.randrange(N), r.randint(3, 9)
        for dy in range(r.randint(1, 3)):
            for dx in range(w - dy):
                if r.random() < 0.85:
                    put(x + dx + dy, y + dy, base2)
    # lá cỏ: chân tối, thân sáng, ngọn sáng nhất; mọc thành khóm 1–3 lá
    for _ in range(blades):
        x, y = r.randrange(N), r.randrange(N)
        for b in range(r.choice((1, 2, 2, 3))):
            h, lean = r.randint(*hh), r.choice((-1, 0, 0, 1))
            bx = x + b * 2
            put(bx, y + 1, dark)
            put(bx + 1, y + 1, dark)
            for k in range(h):
                put(bx + (lean if k >= h - 1 else 0), y - k, dark if k == 0 else tip if k == h - 1 and r.random() < 0.6 else light)
    if i in (3, 4):  # cọng rơm nằm ngang, đất lộ ra
        for _ in range(46):
            x, y = r.randrange(N), r.randrange(N)
            for k in range(r.randint(2, 4)):
                put(x + k, y + (k // 2), tip if i == 3 else light)
        for _ in range(26):
            x, y = r.randrange(N), r.randrange(N)
            for dx, dy in ((0, 0), (1, 0), (2, 0), (1, 1)):
                put(x + dx, y + dy, dark)
    if i == 5:  # tro xám, than vụn, vết nứt
        for _ in range(60):
            x, y = r.randrange(N), r.randrange(N)
            c = r.choice(((118, 111, 102), (98, 91, 83), (140, 133, 124)))
            for dx, dy in ((0, 0), (1, 0), (0, 1))[:r.randint(1, 3)]:
                put(x + dx, y + dy, c)
        for _ in range(40):
            x, y = r.randrange(N), r.randrange(N)
            for dx, dy, c in ((0, 0, (24, 21, 20)), (1, 0, (24, 21, 20)), (0, -1, (66, 58, 50)), (1, -1, (66, 58, 50))):
                put(x + dx, y + dy, c)
    return im


def tufts():
    src = Image.open(os.path.join(PC, 'tufts.png')).convert('RGBA')
    G = [(28, 79, 7), (34, 104, 5), (51, 121, 3), (68, 143, 17), (104, 170, 40)]
    pal = [G, [(98, 84, 34), (124, 108, 44), (150, 134, 56), (182, 166, 78), (216, 200, 114)],
           [(26, 23, 22), (38, 33, 30), (54, 46, 38), (78, 64, 48), (120, 96, 62)]]
    out = Image.new('RGBA', (src.width * 3, src.height))
    for k, P in enumerate(pal):
        for y in range(src.height):
            for x in range(src.width):
                c = src.getpixel((x, y))
                if c[3]:
                    out.putpixel((k * src.width + x, y), P[G.index(c[:3])] + (255,))
    out.save(os.path.join(PC, 'tufts2.png'))


sheet = Image.new('RGB', (N * len(MATS), N))
for i in range(len(MATS)):
    sheet.paste(material(i), (i * N, 0))
sheet.save(os.path.join(PC, 'groundmat.png'))
tufts()
print('ok')
