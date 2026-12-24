"""Đổi đồ hiện đại thành đồ thời loạn, vẽ đè đúng ô cũ trong atlas (giữ nguyên tên & cỡ nên save cũ không lỗi).
  furn.png : tủ lạnh → hòm ướp đá, bồn rửa → chậu rửa gỗ, đèn → đèn dầu / giá nến, bàn máy tính → bàn viết, bể kính → bồn gỗ nuôi cá
  props.png: hòm thư sắt → hòm thư gỗ, sạp chợ bạc màu vá vải
Chạy: python3 tools/make_survivor.py   (sau make_furniture.py / patch_furn_pc.py / make_props.py)
"""
import json
import os
from make_village import Art, INK, WOOD, LEAF, mix, ROOT

A = os.path.join(ROOT, 'public', 'assets')
FLAME = [(255, 246, 206), (255, 206, 92), (240, 130, 44)]


def flame(a, x, y):
    a.px(x, y - 3, FLAME[2]); a.px(x, y - 2, FLAME[1]); a.px(x, y - 1, FLAME[0]); a.px(x + 1, y - 1, FLAME[1]); a.px(x - 1, y - 1, FLAME[2]); a.px(x, y, FLAME[1])


def body(a, x, y, w, h):
    a.box(x, y, w, h, WOOD[2]); a.rect(x + 1, y + 1, w - 2, 1, WOOD[3]); a.rect(x + w - 2, y + 1, 1, h - 2, WOOD[1])


def fridge(w, h):  # hòm ướp đá: thùng gỗ bọc tôn, rơm và đá
    a = Art(w, h, 1)
    body(a, 0, 6, w, 22); a.rect(0, 16, w, 1, INK)
    for y in (8, 18):
        for i in range(3, w - 3, 3):
            a.rect(i, y, 1, 6, WOOD[1])
    a.rect(0, 9, w, 1, (150, 156, 164)); a.rect(0, 25, w, 1, (150, 156, 164)); a.rect(w - 5, 13, 2, 3, (226, 190, 96)); a.rect(w - 5, 20, 2, 3, (226, 190, 96))
    a.rect(1, 3, w - 2, 3, (222, 184, 92))
    for i in range(1, w - 1):
        a.px(i, 2 + i % 2, (246, 218, 130) if i % 3 else (178, 138, 60))
    a.rect(4, 1, 4, 3, (190, 226, 238)); a.rect(9, 2, 4, 2, (160, 206, 226)); a.px(4, 1, (244, 252, 255))
    a.rect(1, h - 2, 3, 2, WOOD[0]); a.rect(w - 4, h - 2, 3, 2, WOOD[0])
    return a


def sink(w, h):  # chậu rửa gỗ, bình nước, khăn vắt
    a = Art(w, h, 2)
    body(a, 0, 15, w, 14); a.rect(2, 19, w - 4, 8, WOOD[1]); a.rect(w // 2, 19, 1, 8, WOOD[0])
    a.box(1, 11, w - 2, 5, (150, 112, 74)); a.rect(3, 12, w - 6, 2, (122, 184, 206)); a.rect(4, 12, 4, 1, (206, 238, 244))
    a.box(9, 2, 6, 9, (176, 108, 74)); a.rect(10, 3, 1, 7, (220, 160, 118)); a.rect(10, 1, 4, 2, INK); a.px(15, 5, INK); a.px(15, 6, INK)
    a.rect(1, 20, 4, 6, (222, 206, 172)); a.rect(1, 24, 4, 1, (184, 92, 76)); a.rect(1, h - 2, 3, 2, WOOD[0]); a.rect(w - 4, h - 2, 3, 2, WOOD[0])
    return a


def table_lamp(w, h):  # tủ con + đèn dầu
    a = Art(w, h, 3)
    body(a, 0, 10, w, 8); a.rect(3, 13, w - 6, 3, WOOD[1]); a.px(w // 2, 14, (240, 196, 90))
    a.rect(6, 8, 5, 2, (128, 104, 70)); a.box(5, 2, 7, 7, (255, 220, 140)); a.rect(6, 1, 5, 1, (120, 110, 104)); flame(a, 8, 6); a.rect(7, 0, 3, 1, INK)
    return a


def floor_lamp(w, h):  # giá nến đứng
    a = Art(w, h, 4)
    a.rect(7, 9, 2, 17, WOOD[2]); a.rect(7, 9, 1, 17, WOOD[3]); a.rect(4, h - 3, 8, 2, WOOD[1]); a.rect(3, h - 2, 10, 2, WOOD[0])
    a.rect(2, 10, 12, 2, WOOD[2]); a.rect(2, 10, 12, 1, WOOD[3])
    for x, y in ((3, 6), (8, 4), (12, 7)):
        a.rect(x - 1, y, 3, 10 - y, (240, 228, 200)); a.rect(x + 1, y, 1, 10 - y, (204, 184, 148)); flame(a, x, y - 1)
    return a.outline()


def desk(w, h):  # bàn viết: bản đồ, nến, sổ tay
    a = Art(w, h, 5)
    body(a, 0, 9, w, 5); body(a, 1, 14, 11, 10); a.rect(3, 17, 7, 1, INK); a.px(6, 19, (240, 196, 90)); a.rect(w - 4, 14, 3, 10, WOOD[1]); a.rect(w - 4, 14, 1, 10, WOOD[3])
    a.box(5, 5, 15, 7, (226, 204, 156)); a.rect(7, 7, 5, 1, (150, 110, 70)); a.rect(11, 9, 5, 1, (110, 140, 90)); a.px(16, 7, (200, 60, 48)); a.px(15, 8, (200, 60, 48)); a.px(17, 8, (200, 60, 48))
    a.rect(24, 5, 3, 5, (240, 228, 200)); a.rect(23, 9, 5, 2, (150, 150, 156)); flame(a, 25, 4)
    return a


def aquarium(w, h):  # bồn gỗ nuôi cá giống
    a = Art(w, h, 6)
    a.box(0, 7, w, 17, WOOD[2])
    for i in range(3, w - 2, 5):
        a.rect(i, 13, 1, 10, WOOD[0]); a.rect(i + 1, 13, 1, 10, WOOD[3])
    a.rect(0, 15, w, 1, (132, 138, 146)); a.rect(0, 21, w, 1, (132, 138, 146))
    a.box(1, 5, w - 2, 8, (84, 142, 160)); a.rect(2, 6, w - 4, 1, (50, 96, 116))
    for x, y in ((6, 9), (17, 8), (22, 10)):
        a.rect(x, y, 4, 2, (236, 140, 60)); a.px(x - 1, y, (250, 190, 110)); a.px(x - 1, y + 1, (200, 96, 40)); a.px(x + 3, y, INK)
    a.rect(12, 7, 4, 1, (180, 220, 226)); a.rect(24, 7, 3, 2, LEAF[2]); a.px(25, 7, LEAF[3]); a.rect(2, 24, 4, 2, WOOD[0]); a.rect(w - 6, 24, 4, 2, WOOD[0])
    return a


def mailbox(w, h):  # hòm thư gỗ mái xuôi
    a = Art(w, h, 7)
    a.rect(6, 13, 3, 13, WOOD[2]); a.rect(6, 13, 1, 13, WOOD[3]); a.rect(4, 24, 7, 2, (128, 120, 114))
    body(a, 1, 5, 12, 9); a.rect(3, 8, 8, 2, INK); a.rect(4, 11, 5, 1, (240, 226, 190))
    for d in range(7):
        a.rect(6 - d, 1 + d // 2 * 1, 2 + 2 * d, 1, INK if d == 0 else WOOD[1]); 
    a.rect(0, 4, 14, 2, WOOD[1]); a.rect(0, 4, 14, 1, WOOD[3]); a.rect(11, 6, 2, 5, (176, 76, 58))
    return a.outline()


def put(atlas, name, make):
    j = json.load(open(os.path.join(A, atlas + '.json')))['frames'][name]['frame']
    p = os.path.join(A, atlas + '.png')
    from PIL import Image
    im = Image.open(p).convert('RGBA')
    im.paste(make(j['w'], j['h']).im, (j['x'], j['y']))
    im.save(p)


def worn_stall(name, cloth):
    """Sạp chợ: vải bạt phai màu, vá víu (chỉ đổi các màu rực của mái)."""
    from PIL import Image
    j = json.load(open(os.path.join(A, 'props/props.json')))['frames'][name]['frame']
    p = os.path.join(A, 'props/props.png'); im = Image.open(p).convert('RGBA'); q = im.load()
    x0, y0, w, h = j['x'], j['y'], j['w'], j['h']
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            c = q[x, y]
            if not c[3] or y - y0 > 17:
                continue
            if min(c[:3]) > 175:
                n = mix((206, 188, 150), cloth, .12)
            elif max(c[:3]) - min(c[:3]) > 40 and sum(c[:3]) > 200:
                n = cloth
            else:
                continue
            q[x, y] = mix(n, (40, 24, 24), .12 if (x * 3 + y * 5) % 11 < 2 else 0) + (255,)
    for ax, ay, c in ((9, 4, (156, 128, 84)), (31, 6, (120, 118, 92))):
        for i in range(7):
            for k in range(6):
                q[x0 + ax + i, y0 + ay + k] = (mix(c, (240, 224, 180), .5) if (i in (0, 6) or k in (0, 5)) and (i + k) % 2 == 0 else c) + (255,)
    im.save(p)


if __name__ == '__main__':
    for n, f in (('fridge', fridge), ('sink', sink), ('table_lamp', table_lamp), ('floor_lamp', floor_lamp), ('desk', desk), ('aquarium', aquarium)):
        put('furn/furn', n, f)
    put('props/props', 'mailbox', mailbox)
    for n, c in (('stall_red', (150, 84, 66)), ('stall_green', (110, 120, 74)), ('stall_blue', (92, 112, 122))):
        worn_stall(n, c)
    print('ok')
