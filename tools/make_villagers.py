"""9 người dân làng, cùng kiểu với nhân vật chính (tools/make_survivors.py): hình đi lại ghép từ Liberated Pixel Cup, chân dung là tranh sơn.
→ public/assets/fp/npc_<id>.png       khung 96x96, 8 cột: hàng 0–3 đi (xuống, lên, trái, phải), 4–7 đứng (4 khung); bàn chân ở hàng 86.7
  public/assets/fp/npc_<id>_face.png  96x96
Tác giả: public/assets/hero/CREDITS.txt. Chạy: python3 tools/make_villagers.py [thư_mục_xem_trước]"""
import os, sys
import numpy as np
from PIL import Image, ImageEnhance, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_survivors as M  # noqa: E402
from make_survivors import ramp, tint, over, load, SKIN  # noqa: E402
FP = os.path.join(M.HERE, '..', 'public', 'assets', 'fp'); ART = os.path.join(M.HERE, 'src_art', 'villagers')
K = dict(M.K, silver=ramp('4a4648', '8a8686', 'bcb8b4', 'ece8e2'), wool=ramp('5a4c38', '94805c', 'c8b48c', 'ecdcb8'), plum=ramp('241828', '4a3450', '74547a', 'a07ea4'), olive=ramp('1c2016', '3a4228', '5c6840', '88945e'), wine=ramp('24100e', '56201c', '86352a', 'b45e48'),
         slate=ramp('161c24', '303e4c', '506676', '8098a4'), ochre=ramp('2e1c0c', '6a4418', 'a0702a', 'cc9e50'), raven=ramp('0c0c10', '1a1a22', '30303c', '54546a'), fur=ramp('20100c', '4a2218', '6e3828', '98563e'))
DARKSKIN = ramp('2e1610', '6a3c28', '986040', 'c08a62'); L = 'torso/clothes/'
boots = lambda s: (f'feet/boots/fold/{s}', 'leather')  # noqa: E731
# id: (thân, đầu, da, [sau lưng], [mặc], [trên đầu])
CAST = {
    'nam': ('male', 'male_elderly', SKIN, [], [boots('male'), ('legs/pants2/male', 'char'), (L + 'longsleeve/longsleeve2/male', 'wool'), (L + 'sleeveless/sleeveless2_cardigan/male', 'navy')], [('beards/beard/winter/male', 'silver'), ('hair/buzzcut/adult', 'wine')]),
    'lan': ('female', 'female_elderly', SKIN, [], [boots('thin'), ('legs/skirts/plain/thin', 'plum'), (L + 'longsleeve/longsleeve2/female', 'plum'), (L + 'sleeveless/sleeveless2_cardigan/female', 'char')], [('hair/plain/adult', 'silver'), ('hat/cloth/hijab/thin', 'slate')]),
    'tu': ('male', 'male_plump', DARKSKIN, [], [boots('male'), ('legs/pants2/male', 'khaki'), (L + 'longsleeve/longsleeve2_buttoned/male', 'wool'), ('torso/aprons/suspenders/male', 'leather')], [('beards/beard/trimmed', 'silver'), ('hair/dreadlocks_short/adult', 'raven')]),
    'mai': ('female', 'female', SKIN, [('hair/braid/adult/bg', 'raven')], [boots('thin'), ('legs/pants2/thin', 'leather'), (L + 'longsleeve/longsleeve2/female', 'olive'), (L + 'sleeveless/sleeveless2_cardigan/female', 'wool'), ('neck/scarf', 'wool')], [('hair/braid/adult/fg', 'raven')]),
    'ba': ('male', 'male', SKIN, [], [boots('male'), ('legs/pants2/male', 'char'), (L + 'longsleeve/longsleeve2/male', 'olive'), ('torso/armour/leather/male', 'black')], [('beards/beard/5oclock_shadow', 'dark'), ('hat/cloth/hood/adult', 'char')]),
    'sau': ('male', 'male_elderly', SKIN, [], [boots('male'), ('legs/pants2/male', 'leather'), (L + 'longsleeve/longsleeve2/male', 'wine'), (L + 'longsleeve/longsleeve2_cardigan/male', 'olive')], [('beards/beard/5oclock_shadow', 'silver'), ('hair/buzzcut/adult', 'fur')]),
    'hoa': ('female', 'female', SKIN, [], [boots('thin'), ('legs/skirts/plain/thin', 'leather'), (L + 'longsleeve/longsleeve2/female', 'ochre'), ('torso/aprons/overalls/female', 'wool')], [('hair/bangs_bun/adult', 'dark'), ('hat/headband/thick/adult', 'silver')]),
    'ti': ('child', 'child', SKIN, [], [], [('hair/parted_side_bangs/child', 'dark')]),
    'bin': ('child', 'child', SKIN, [], [], [('hair/relm_short/child', 'brown')]),
}
KID = {'ti': ('slate', 'khaki'), 'bin': ('wine', 'char')}  # áo, quần trẻ con
GOG = {'sau'}


def person(k):
    body, head, skin, back, wear, top = CAST[k]; a0 = tint(load(f'body/bodies/{body}/walk.png'), skin); out = np.zeros_like(a0)
    for p, c in back: over(out, tint(load(p + '/walk.png'), K[c]))
    over(out, a0)
    if k in KID:
        for p, c in zip(('legs/pants/child/walk/white.png', 'torso/clothes/shirt/child/walk/white.png'), KID[k][::-1]): over(out, tint(load(p), K[c]))
    for p, c in wear: over(out, tint(load(p + '/walk.png'), K[c]))
    over(out, tint(load(f'head/heads/human/{head}/walk.png'), skin))
    over(out, load('eyes/human/child/walk/brown.png' if body == 'child' else 'eyes/human/adult/default/walk/brown.png'))
    for p, c in top:
        a = tint(load(p + '/walk.png'), K[c])
        if '5oclock' in p: m = a[..., 3] > 0; a[m, :3] = (a[m, :3] * .36 + out[m][:, :3] * .64).astype(np.uint8)
        over(out, a)
    if k in GOG: M.goggles(out, 'walk')
    return out


def small(f): return M.smooth(f).crop((16, 16, 112, 112))  # giữ 96px giữa khung 128
VEL = lambda r, c: ('velazquez.png', (4 + c * 128, 3 + r * 126, 124 + c * 128, 123 + r * 126), 0)  # noqa: E731
FACE = {  # tệp, khung cắt, (nền xám thay bằng màu…)
    'nam': ('Farmer.png', (90, 0, 590, 500), 0), 'sau': ('Hatman.png', (0, 60, 450, 510), 0), 'tu': ('Buttonman2.png', (20, 90, 520, 590), 0),
    'lan': VEL(0, 1), 'hoa': VEL(0, 0), 'ti': VEL(5, 1), 'bin': VEL(5, 2),
    'ba': ('nichol_pack1.jpg', (355, 330, 645, 620), (74, 70, 62)), 'mai': ('nichol_female.png', (600, 530, 960, 890), (104, 92, 70)),
}


def face(k):
    n, box, bg = FACE[k]; im = Image.open(os.path.join(ART, n)).convert('RGB').crop(box)
    if bg:  # nền xám phẳng → vệt cọ tối cho cùng chất tranh
        im = im.resize((400, 400), Image.LANCZOS); a = np.array(im).astype(int); ref = a[6, 6]; near = (abs(a - ref).max(-1) < 15).astype(np.uint8) * 255; q = Image.fromarray(np.pad(near, 1, constant_values=255)).copy(); ImageDraw.floodfill(q, (0, 0), 128)
        m = Image.fromarray(((np.array(q)[1:-1, 1:-1] == 128) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
        rs = np.random.RandomState(4); w = np.array(Image.fromarray((rs.rand(9, 26) * 255).astype(np.uint8)).resize((560, 560), Image.BICUBIC).rotate(35).crop((80, 80, 480, 480))) / 255.
        im = Image.composite(Image.fromarray((np.array(bg)[None, None] * (.62 + .6 * w[..., None])).clip(0, 255).astype(np.uint8)), im, m)
    if 'velaz' in n and k != 'lan': im = im.point(lambda v: int(255 * (v / 255) ** .78))
    return ImageEnhance.Color(im).enhance(.95).resize((96, 96), Image.LANCZOS).quantize(40, dither=0).convert('RGB')


def main():
    pv = sys.argv[1] if len(sys.argv) > 1 else None; big = Image.new('RGB', (9 * 200, 440), (74, 62, 52))
    for n, k in enumerate(CAST):
        a = person(k); sh = Image.new('RGBA', (8 * 96, 8 * 96))
        for i, r in enumerate((2, 0, 1, 3)):
            st = M.frame(a, r, 0); br = st.copy(); br[17:62] = st[16:61]; br[16] = 0
            for c in range(8): sh.paste(small(M.frame(a, r, c + 1)), (c * 96, i * 96))
            for c in range(4): sh.paste(small(st if c < 2 else br), (c * 96, (4 + i) * 96))
        sh.quantize(255, method=Image.FASTOCTREE, dither=0).save(os.path.join(FP, f'npc_{k}.png'), optimize=True)
        f = face(k); f.save(os.path.join(FP, f'npc_{k}_face.png'), optimize=True)
        big.paste(f.resize((192, 192), 0), (n * 200 + 4, 4))
        for i, r in enumerate((4, 5, 7, 0)): s = sh.crop((96 if r == 0 else 0, r * 96, 192 if r == 0 else 96, r * 96 + 96)); big.paste(s, (n * 200 + 4 + i % 2 * 96, 215 + i // 2 * 104), s)
    if pv: big.save(os.path.join(pv, 'lang.png')); open(os.path.join(pv, 'used_v.txt'), 'w').write('\n'.join(sorted(M.used)))
    print('ok')


if __name__ == '__main__': main()
