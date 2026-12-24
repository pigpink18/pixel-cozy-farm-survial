"""Đất cuốc: luống xới liền mạch, chỉ viền ở mép ngoài của cả đám ruộng (không lộ ô bàn cờ).
Dùng: python3 tools/make_soil.py → public/assets/fp/soil.png
64 khung 16x16, 16 cột: cột = mặt nạ ô bên cạnh cũng là đất cuốc (1 trên, 2 dưới, 4 trái, 8 phải)
hàng 0–1: khô (2 biến thể) · hàng 2–3: đã tưới
"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'fp', 'soil.png')
# viền, rãnh, bóng, thân, sáng, ngọn luống
DRY = [(66, 43, 36), (86, 57, 44), (109, 74, 54), (132, 93, 66), (156, 114, 80), (184, 143, 103)]
WET = [(38, 25, 25), (52, 34, 31), (70, 46, 38), (88, 59, 46), (108, 75, 56), (134, 98, 74)]
# Một chu kỳ luống cao 8 px: sống luống tròn, rãnh hẹp
ROW = [1, 4, 4, 3, 3, 3, 2, 1]
# Đường lượn sống luống theo x (khép kín ở 16 px)
WAVE = {0: [0, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0], 1: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0]}
CLODS = {0: [(2, 1, 0), (9, 2, 1), (6, 9, 1), (13, 10, 0)], 1: [(5, 1, 1), (12, 2, 0), (2, 10, 0), (9, 9, 1)]}
CL = [['.55.', '5443', '.22.'], ['.555.', '54433', '.322.']]


def tile(P, m, v, wet):
    g = [[0] * 16 for _ in range(16)]
    for x in range(16):
        for y in range(16):
            g[y][x] = ROW[(y - WAVE[v][(x + (y // 8) * 7) % 16 if 0 < x < 15 else 0]) % 8]
    for cx, cy, k in CLODS[v]:
        for j, row in enumerate(CL[k]):
            for i, ch in enumerate(row):
                if ch != '.' and cx + i < 16 and cy + j < 16:
                    g[cy + j][cx + i] = int(ch)
    up, dn, lf, rt = m & 1, m & 2, m & 4, m & 8
    im = Image.new('RGBA', (16, 16))
    for x in range(16):
        for y in range(16):
            c = g[y][x]
            # khoảng cách tới mép ngoài
            e = min([99] + ([y] if not up else []) + ([15 - y] if not dn else []) + ([x] if not lf else []) + ([15 - x] if not rt else []))
            corner = ((not up and not lf and x + y < 3) or (not up and not rt and 15 - x + y < 3) or
                      (not dn and not lf and x + 15 - y < 3) or (not dn and not rt and 30 - x - y < 3))
            bump = (x * 5 + y * 3) % 7 == 0 and e == 0
            if corner or bump:
                continue
            if e == 0:
                c = 0
            elif e == 1:
                c = 4 if (not dn and 15 - y == 1) else 2
            im.putpixel((x, y), P[c] + (255,))
    return im


sheet = Image.new('RGBA', (256, 64))
for w, P in enumerate((DRY, WET)):
    for v in range(2):
        for m in range(16):
            sheet.paste(tile(P, m, v, w == 1), (m * 16, (w * 2 + v) * 16))
sheet.save(OUT)
print('ok')
