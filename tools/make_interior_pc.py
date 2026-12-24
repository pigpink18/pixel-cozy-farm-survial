"""Nội thất + đồ cửa hàng + tường/sàn từ Pixel Crawler (Interior_Props_01, Furniture, Interior_Walls_01).
Cùng nét với nhân vật & nhà ngoài trời. Món bộ này không có (tủ lạnh, piano, bể cá...) lấy từ
make_furniture.py rồi đổi sang bảng màu gỗ của Pixel Crawler cho đồng bộ.

Tên frame giữ nguyên như trước → save cũ và các bản đồ dùng lại được.
Chạy: python3 tools/make_interior_pc.py → public/assets/furn/furn.png + furn.json
"""
import colorsys
import json
import os

from PIL import Image, ImageDraw

import make_furniture as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, 'Pixel Crawler - Free Pack', 'Environment')
OUT = os.path.join(ROOT, 'public', 'assets', 'furn')


def load(*p):
    return Image.open(os.path.join(ENV, *p)).convert('RGBA')


IP = load('Structures', 'Buildings', 'Interior', 'Interior_Props_01.png')
IW = load('Structures', 'Buildings', 'Interior', 'Interior_Walls_01.png')
FU = load('Props', 'Static', 'Furniture.png')


def mapc(im, fn):
    im = im.copy()
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = tuple(max(0, min(255, int(v))) for v in fn(r, g, b)) + (a,)
    return im


def warm(r, g, b):
    """Gỗ tím xám của bộ nội thất → nâu ấm; màu khác (kim loại, vải, kính) giữ nguyên."""
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if v > 0.1 and s < 0.45 and (h < 0.09 or h > 0.93) and r >= b:
        return r * 1.32, g * 1.12, b * 0.92
    return r, g, b


def cut(src, x0, y0, x1, y1, tone=True):
    im = src.crop((x0, y0, x1, y1))
    im = im.crop(im.getbbox())
    return mapc(im, warm) if tone else im


def cloth(im, hue, sat=1.0, val=1.0):
    """Đổi màu vải xanh dương → màu khác, giữ sáng tối."""
    def f(r, g, b):
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if 0.48 < h < 0.68 and s > 0.4:
            return tuple(c * 255 for c in colorsys.hsv_to_rgb(hue, min(1, s * sat), min(1, v * val)))
        return r, g, b
    return mapc(im, f)


# Đồ vẽ bằng code: đổi sang gỗ/viền của Pixel Crawler
WOOD = {'3d3333': '1a1114', 'de9f47': 'a8643a', 'a57855': '84492d', '734c44': '5a3022', '5a3a36': '3d2019', 'fdd179': 'c98a50'}
WOOD = {tuple(int(k[i:i + 2], 16) for i in (0, 2, 4)): tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in WOOD.items()}


def restyle(im):
    def f(r, g, b):
        if (r, g, b) in WOOD:
            return WOOD[(r, g, b)]
        m = (r + g + b) / 3
        return tuple((m + (c - m) * 0.88) * 0.86 for c in (r, g, b))
    return mapc(im, f)


def over(base, im, x, y):
    base.alpha_composite(im, (x, y))
    return base


# ---------------- Tường 16x32: giấy / vữa phía trên, ốp gỗ phía dưới ----------------
def plaster_wall(tint=None, pattern=None):
    c = Image.new('RGBA', (16, 32))
    c.paste(IW.crop((512, 97, 528, 114)), (0, 0))     # vữa
    c.paste(IW.crop((512, 114, 528, 129)), (0, 17))   # nẹp + ốp gỗ
    px = c.load()
    for y in range(24):
        for x in range(16):
            r, g, b, a = px[x, y]
            if tint and b > 78:
                k = (r + g + b) / 3 / 165
                px[x, y] = tuple(min(255, int(t * k)) for t in tint) + (a,)
                if pattern and pattern(x, y):
                    px[x, y] = tuple(min(255, int(v * 0.84)) for v in px[x, y][:3]) + (a,)
    for x in range(16):  # bóng trần
        for y, k in ((0, 0.55), (1, 0.75), (2, 0.9)):
            px[x, y] = tuple(int(v * k) for v in px[x, y][:3]) + (255,)
    return c


def raw_wall(x, y, gain=1.0):
    c = IW.crop((x, y, x + 16, y + 32))
    px = c.load()
    for i in range(16):
        for j in range(32):
            k = gain * {0: 0.55, 1: 0.75, 2: 0.9}.get(j, 1)
            px[i, j] = tuple(min(255, int(v * k)) for v in px[i, j][:3]) + (255,)
    return c


def floor(col, row, gain):
    c = IW.crop((col * 16, row * 16, col * 16 + 16, row * 16 + 16))
    return mapc(c, lambda r, g, b: (r * gain[0], g * gain[1], b * gain[2]))


def tinted_floor(col, row, tint, k0):
    c = IW.crop((col * 16, row * 16, col * 16 + 16, row * 16 + 16))
    return mapc(c, lambda r, g, b: tuple(t * ((r + g + b) / 3 / k0) for t in tint))


def fireplace():
    c = cut(IP, 385, 96, 433, 144)
    # lửa trong lò
    w, h = c.size
    px = c.load()
    fire = ['....a....a......', '...aba..aba..a..', '..abcbaabcbaaba.', '.abccbbbccbbbcba', 'abccccbccccbcccb']
    col = {'a': (214, 82, 38), 'b': (244, 146, 52), 'c': (255, 216, 120)}
    for j, row in enumerate(fire):
        for i, ch in enumerate(row):
            if ch in col:
                px[w // 2 - 8 + i, 20 + j] = col[ch] + (255,)
    return c


def build():
    S = {}
    # đồ cũ đổi màu (các món không có trong bộ mới)
    f = F
    old = {
        'armchair_red': f.armchair(f.RED, f.RED_D, f.RED_L), 'armchair_teal': f.armchair(f.TEAL, f.TEAL_D, f.TEAL_L),
        'desk': f.desk(), 'bookshelf': f.bookshelf(), 'fridge': f.fridge(), 'piano': f.piano(), 'aquarium': f.aquarium(), 'radio': f.tv_radio(),
        'toy_box': f.toy_box(), 'floor_lamp': f.floor_lamp(), 'table_lamp': f.table_lamp(), 'cactus': f.cactus(),
        'vase_pink': f.flower_vase(f.PINK, f.PINK_L), 'vase_yellow': f.flower_vase(f.YELLOW, f.WHITE), 'hanging_plant': f.hanging_plant(),
        'painting_mountain': f.painting('mountain'), 'painting_sun': f.painting('sun'), 'painting_flower': f.painting('flower'), 'painting_farm': f.painting('farm'),
        'clock': f.clock(), 'wall_shelf': f.wall_shelf(), 'mirror': f.mirror(), 'calendar': f.calendar(), 'garland': f.garland(),
        'rug_red': f.rug(32, 32, f.RED, f.RED_D, f.RED_L), 'rug_blue': f.rug(48, 32, f.BLUE, f.BLUE_D, f.BLUE_L, 'stripe'),
        'rug_green': f.rug_round(48, 32, f.GREEN, f.GREEN_D, f.GREEN_L), 'rug_check': f.rug(32, 32, f.YELLOW, f.ORANGE, f.CREAM, 'check'),
        'rug_pink': f.rug_round(32, 32, f.PINK, f.PINK_D, f.PINK_L), 'rug_long': f.rug(48, 16, f.PURPLE, f.PURPLE_D, f.rgb('#c9b2d6')),
    }
    for k, c in old.items():
        im = restyle(c.im)
        S[k] = im.crop((0, 0, im.width, im.getbbox()[3]))
    # giường
    one, two = cut(IP, 0, 292, 32, 350), cut(IP, 32, 292, 80, 350)
    S['bed_basic'] = cloth(one, 0.09, 0.62, 1.15)
    S['bed_blue'], S['bed_pink'], S['bed_green'] = one, cloth(one, 0.94, 0.62, 1.75), cloth(one, 0.27, 0.7, 1.15)
    S['bed_double'], S['bed_double_purple'] = cloth(two, 0.005, 0.85, 1.45), cloth(two, 0.78, 0.6, 1.3)
    # ghế
    so = cut(IP, 82, 299, 126, 319)
    S['sofa_blue'], S['sofa_red'], S['sofa_green'] = so, cloth(so, 0.005, 0.85, 1.45), cloth(so, 0.27, 0.7, 1.2)
    S['chair_wood'] = cut(IP, 65, 32, 80, 60)
    S['chair_side'] = cut(IP, 65, 2, 80, 28)
    S['chair_blue'] = cloth(cut(IP, 65, 32, 80, 60), 0.6)
    px = S['chair_blue'].load()
    for y in range(13, 18):
        for x in range(2, S['chair_blue'].width - 2):
            if px[x, y][3] and sum(px[x, y][:3]) > 150:
                px[x, y] = (62, 104, 156, 255) if y < 16 else (42, 74, 118, 255)
    S['stool_round'] = cut(IP, 97, 60, 112, 81)
    S['stool'] = cut(IP, 80, 61, 96, 81)
    # bàn
    S['table_basic'] = cut(IP, 6, 97, 42, 129)
    S['table_long'] = cloth(cut(IP, 6, 162, 42, 193), 0.005, 0.85, 1.15)
    S['table_round'] = cut(IP, 80, 5, 112, 42)
    S['coffee_table'] = cut(IP, 230, 33, 266, 64)
    S['coffee_table'] = cut(FU, 48, 24, 80, 48, False)
    # tủ
    S['wardrobe'] = cut(IP, 0, 32, 32, 91)
    # Tủ gốc cao 59px, một cánh: rút còn 46px cho lọt dưới trần và vẽ lại thành hai cánh
    w0 = S['wardrobe']; body = w0.getpixel((8, 30)); w1 = Image.new('RGBA', (w0.width, w0.height - 13))
    w1.paste(w0.crop((0, 0, w0.width, 14)), (0, 0)); w1.paste(w0.crop((0, 27, w0.width, w0.height)), (0, 14))
    dk, hi = tuple(int(c * 0.62) for c in body[:3]) + (255,), tuple(min(255, int(c * 1.22)) for c in body[:3]) + (255,)
    dd = ImageDraw.Draw(w1); bot = w1.height - 11
    dd.rectangle((3, 3, w1.width - 4, bot), fill=body)
    for x0, x1 in ((4, w1.width // 2 - 2), (w1.width // 2 + 1, w1.width - 5)):
        for y0, y1 in ((5, 18), (21, bot - 1)):
            dd.rectangle((x0 + 1, y0, x1 - 1, y1), outline=dk); dd.line((x0 + 2, y1, x1 - 1, y1), fill=hi)
    m = w1.width // 2; dd.line((m - 1, 2, m - 1, bot), fill=(20, 13, 13, 255))
    for x in (m - 3, m + 1): dd.rectangle((x, 19, x, 21), fill=(226, 178, 92, 255))
    S['wardrobe'] = w1
    S['dresser'] = cut(IP, 112, 66, 144, 97)
    S['cabinet'] = cut(IP, 96, 89, 112, 112)
    S['nightstand'] = cut(IP, 101, 112, 123, 137)
    S['shelf_wood'] = cut(FU, 0, 97, 32, 144, False)
    S['chest_big'] = cut(IP, 178, 74, 206, 97)
    # bếp
    S['stove'] = cut(IP, 144, 0, 176, 48)
    S['kitchen_counter'] = cut(IP, 160, 104, 176, 128)
    S['sink'] = cut(IP, 176, 96, 192, 128)
    S['bathtub'] = cut(IP, 128, 146, 176, 174)
    S['fireplace'] = fireplace()
    # cây
    S['plant_big'] = cut(IP, 64, 353, 80, 384)
    S['plant_small'] = cut(IP, 32, 359, 48, 384)
    S['plant_low'] = cut(IP, 48, 362, 64, 384)
    S['flower_pot'] = cut(IP, 16, 351, 32, 384)
    # tường
    win = cut(IP, 67, 176, 92, 208)

    def curtain(dark, light):
        c = Image.new('RGBA', (win.width + 6, win.height))
        c.alpha_composite(win, (3, 0))
        p = c.load()
        for y in range(1, win.height - 4):
            w = 7 if y < 14 else 6 if y < 20 else 5
            for x in range(w):
                for xx, k in ((x, x), (c.width - 1 - x, x)):
                    p[xx, y] = (26, 17, 20, 255) if k in (0, w - 1) or y == 1 else (light if (k + y // 9) % 3 else dark) + (255,)
        for x in range(c.width):
            p[x, 0] = (26, 17, 20, 255)
            p[x, 1] = (168, 100, 58, 255)
        return c
    S['window_red'], S['window_blue'] = curtain((132, 44, 40), (182, 70, 58)), curtain((44, 72, 116), (74, 112, 164))
    S['window_plain'] = win
    S['picture'] = cut(IP, 80, 320, 96, 336)
    p = f.C(16, 14)
    p.box(0, 0, 15, 13, f.WL), p.rect(2, 2, 13, 11, f.CREAM), p.ellipse(8, 7.5, 4.5, 3.5, f.ORANGE), p.rect(7, 5, 8, 9, f.YELLOW), p.rect(7, 3, 8, 3, f.GREEN_D)
    S['picture_pumpkin'] = restyle(p.im)
    S['board_menu'] = cut(IP, 225, 259, 256, 284)
    S['sword_wall'] = cut(IP, 97, 260, 128, 272, False)
    S['axe_wall'] = cut(IP, 130, 260, 158, 272, False)
    S['shield_wall'] = cut(IP, 128, 272, 144, 288, False)
    S['wolf_head'] = cut(IP, 550, 6, 570, 28, False)
    S['candle'] = restyle(f.C(8, 14).im)
    c = f.C(8, 14)
    c.box(1, 10, 6, 13, f.rgb('#8a5a34'), f.rgb('#1a1114')), c.rect(3, 4, 4, 10, f.rgb('#efe2c4')), c.set(4, 6, f.rgb('#cdb98e')), c.rect(3, 1, 4, 2, f.rgb('#ffd878')), c.set(3, 0, f.rgb('#f49234')), c.set(4, 3, f.rgb('#f49234'))
    S['candle'] = c.im
    S['mat'] = restyle(f.rug(16, 16, f.RED, f.RED_D, f.RED_L).im)
    # cửa hàng
    S['shop_counter'] = cut(FU, 32, 120, 80, 145, False)
    S['shop_table'] = cut(FU, 0, 17, 48, 48, False)
    S['glass_case'] = cut(FU, 32, 50, 80, 81, False)
    S['crate_open'], S['crate_shut'] = cut(FU, 720, 73, 736, 96, False), cut(FU, 736, 73, 752, 96, False)
    S['barrel'] = cut(FU, 752, 73, 768, 96, False)
    S['jug'], S['jug_tall'] = cut(FU, 768, 79, 784, 96, False), cut(FU, 784, 74, 800, 96, False)
    S['bucket'], S['bucket_water'] = cut(IP, 129, 129, 143, 144, False), cut(IP, 145, 129, 159, 144, False)
    S['basket'] = cut(IP, 495, 288, 513, 305, False)
    S['firewood'] = cut(IP, 432, 272, 448, 288, False)
    S['broom'] = cut(IP, 592, 336, 608, 368, False)
    S['bottles'] = Image.new('RGBA', (22, 9))
    for i, (x, y) in enumerate(((513, 289), (513, 305), (513, 321), (530, 289))):
        b = cut(IP, x, y, x + 14, y + 14, False)
        S['bottles'].alpha_composite(b, (i * 5 + 1, 9 - b.height)) if b.height <= 9 else None
    S['door_wood'] = cut(IP, 229, 209, 268, 256, False)
    # tường & sàn
    dots = lambda x, y: (x % 8 in (3, 4) and y % 8 in (3, 4))  # noqa: E731
    stripe = lambda x, y: x % 8 in (0, 1)  # noqa: E731
    leaf = lambda x, y: (x + y) % 8 == 2 and x % 8 in (3, 4, 5)  # noqa: E731
    S['wall_cream'] = plaster_wall()
    S['wall_green'] = plaster_wall((146, 164, 112), leaf)
    S['wall_blue'] = plaster_wall((120, 146, 166), stripe)
    S['wall_pink'] = plaster_wall((206, 152, 144), dots)
    S['wall_purple'] = plaster_wall((152, 130, 164), dots)
    S['wall_mint'] = plaster_wall((140, 174, 158), stripe)
    S['wall_wood'] = raw_wall(32, 96, 1.1)
    S['wall_brick'] = raw_wall(32, 320, 0.86)
    S['floor_wood'] = floor(2, 38, (1.12, 0.98, 1.3))
    S['floor_wood_dark'] = floor(12, 38, (1.3, 1.12, 1.0))
    S['floor_check'] = floor(17, 38, (1.45, 1.15, 1.25))
    S['floor_stone'] = floor(7, 38, (1.55, 1.4, 1.35))
    S['floor_tile_blue'] = tinted_floor(7, 38, (112, 140, 158), 62)
    S['floor_pink'] = tinted_floor(7, 38, (186, 130, 122), 62)
    S['floor_carpet'] = tinted_floor(12, 38, (158, 116, 88), 66)
    S['floor_grass'] = restyle(f.floor_tile('grass').im)
    return S


def main():
    S = build()
    W_MAX, x, y, rh, places = 512, 0, 0, 0, {}
    for n, im in sorted(S.items(), key=lambda t: -t[1].height):
        if x + im.width > W_MAX:
            x, y, rh = 0, y + rh + 1, 0
        places[n] = (x, y)
        x, rh = x + im.width + 1, max(rh, im.height)
    sheet = Image.new('RGBA', (W_MAX, y + rh + 1))
    frames = {}
    for n, im in S.items():
        px, py = places[n]
        sheet.paste(im, (px, py))
        w, h = im.size
        frames[n] = {'frame': {'x': px, 'y': py, 'w': w, 'h': h}, 'rotated': False, 'trimmed': False,
                     'spriteSourceSize': {'x': 0, 'y': 0, 'w': w, 'h': h}, 'sourceSize': {'w': w, 'h': h}}
    sheet.save(os.path.join(OUT, 'furn.png'))
    json.dump({'frames': frames, 'meta': {'image': 'furn.png', 'size': {'w': sheet.width, 'h': sheet.height}, 'scale': '1'}}, open(os.path.join(OUT, 'furn.json'), 'w'))
    print('ok', len(S), 'hình', sheet.size)


if __name__ == '__main__':
    main()
