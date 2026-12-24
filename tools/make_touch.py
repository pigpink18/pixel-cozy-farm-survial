"""Nút điều khiển cảm ứng (điện thoại): cần đi, nút tròn nổi khối, hình tay / nói chuyện / cửa / lục đồ...
→ public/assets/ui/touch.png + .json. Vẽ hoàn toàn bằng code. Chạy: python3 tools/make_touch.py (cần pillow)"""
import json, math, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'ui')
h = lambda s, a=255: tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (a,)
OL = h('1f1513')


def disc(d, edge, hi, mid, lo, press=False):
    """Nút tròn pixel nổi khối: viền tối, gờ sáng trên, thành nút tối phía dưới"""
    im = Image.new('RGBA', (d, d + 3)); p = im.load(); r = d / 2; dy = 2 if press else 0
    for y in range(d + 3):
        for x in range(d):
            u = x + .5 - r; top = math.hypot(u, y + .5 - r - dy); low = math.hypot(u, y + .5 - r - 3)
            if top <= r - 1.2:
                k = math.hypot(u, y + .5 - r - dy) / (r - 1.2); v = (y - dy) / d
                p[x, y] = h(hi) if k > .86 and v < .42 else h(edge) if k > .86 else h(mid) if v < .5 else h(lo)
            elif top <= r or low <= r: p[x, y] = OL if top <= r or low > r - 1.2 else h(edge)
    return im


def base(d=44):
    im = Image.new('RGBA', (d, d)); p = im.load(); r = d / 2
    for y in range(d):
        for x in range(d):
            q = math.hypot(x + .5 - r, y + .5 - r)
            if q <= r: p[x, y] = h('1f1513', 220) if q > r - 1.2 else h('f4cf7c', 200) if q > r - 2.3 else h('1f1513', 120 if q > r * .45 else 150)
    for i in range(4):                                   # 4 mũi tên chỉ hướng
        for a in range(4):
            for b in range(-a, a + 1):
                x, y = b, -(r - 5) + a
                for _ in range(i): x, y = -y, x
                p[int(r + x - (0 if x >= 0 else 0)), int(r + y)] = h('ffe9b0', 235)
    return im


IC = {
 'hand': ['................', '......oo........', '.....owwo.oo....', '..oo.owwoowwo...', '.owwoowwoowwoo..', '.owwoowwoowwowo.', '..owwowwoowwowwo', '..owwwwwwwwwowwo', 'oo.owwwwwwwwwwwo', 'owwoowwwwwwwwwwo', 'owwwowwwwwwwwwso', '.owwwwwwwwwwwwso', '..owwwwwwwwwwso.', '...oswwwwwwwsso.', '....osssssssso..', '.....oooooooo...'],
 'talk': ['................', '..oooooooooooo..', '.owwwwwwwwwwwwo.', 'owwwwwwwwwwwwwwo', 'owwwwwwwwwwwwwwo', 'owwbbwwbbwwbbwwo', 'owwbbwwbbwwbbwwo', 'owwwwwwwwwwwwwwo', 'owwwwwwwwwwwwwso', '.owwwwwwwwwwwso.', '..ooowwwooooooo.', '....owwso.......', '....owso........', '....oso.........', '....oo..........', '................'],
 'door': ['...oooooooooo...', '..obbbbbbbbbbo..', '..obnnnnnnnnbo..', '..obnmmmmmmnbo..', '..obnmmmmmmnbo..', '..obnmmmmmmnbo..', '..obnnnnnnnnbo..', '..obnnnnnnyybo..', '..obnnnnnnyybo..', '..obnmmmmmmnbo..', '..obnmmmmmmnbo..', '..obnmmmmmmnbo..', '..obnnnnnnnnbo..', '..obnnnnnnnnbo..', '..oooooooooooo..', '................'],
 'search': ['................', '....ooooo.......', '..oobbbbboo.....', '.obbcccccbbo....', '.obclwccccbo....', 'obclwwccccc bo..'.replace(' ', ''), 'obcwwcccccbo....', 'obcccccccc bo...'.replace(' ', ''), 'obccccccccbo....', '.obccccccbo.....', '.obbccccbbo.....', '..oobbbbbnno....', '....ooooonnno...', '.........onnno..', '..........onno..', '...........oo...'],
 'heart': ['................', '................', '..oooo...oooo...', '.orrrro.orrrro..', 'orlllrrorrrrrro.', 'orllrrrrrrrrrro.', 'orlrrrrrrrrrrdo.', 'orrrrrrrrrrrrdo.', '.orrrrrrrrrrdo..', '..orrrrrrrrdo...', '...orrrrrrdo....', '....orrrrdo.....', '.....orrdo......', '......odo.......', '.......o........', '................'],
 'use': ['................', '.....oo.........', '....owwo........', '....owwo........', '....owwo........', '....owwooo......', '....owwowwooo...', '....owwowwowwo..', '.oo.owwwwwwwwwo.', 'owwoowwwwwwwwwo.', 'owwwowwwwwwwwwo.', '.owwwwwwwwwwwwo.', '..owwwwwwwwwwso.', '...oswwwwwwwso..', '....osssssssso..', '.....oooooooo...'],
 'dodge_i': ['................', '.........oooo...', '..ooo...owwwwo..', '.owwwo..owwwwo..', '..ooo..owwwwo...', '......owwwwwoo..', '.ooo.owwowwowwo.', 'owwwoowowwwooo..', '.ooo..oowwwo....', '.......owwwwo...', '.oooo.owwoowwo..', 'owwwwowwo..owwo.', '.oooowwo...owwo.', '....owo....owwo.', '.....o......oo..', '................'],
 'moon': ['................', '.....ooooo......', '...oollllo......', '..ollllyo.......', '..ollyyo........', '.ollyyo.........', '.ollyyo.........', '.ollyyo.........', '.ollyyyo.....o..', '.olllyyyo..ooyo.', '..ollyyyyooyyyo.', '..olllyyyyyyyo..', '...ollllyyyyo...', '....oolllyoo....', '......oooo......', '................'],
 'arrow': ['................', '................', '...oooooooooo...', '...oyyyyyyyyo...', '...oyyyyyyyyo...', '....oyyyyyyo....', '.....oyyyyo.....', '......oyyo......', '.......oo.......', '................'],
}
PAL = dict(o=OL, w=h('fff6e4'), s=h('d9c0a0'), b=h('6a4630'), n=h('a86e42'), m=h('c98d58'), y=h('ffd75a'), c=h('8fd0ea', 170), l=h('ffb0a0'), r=h('e8503f'), d=h('a82a30'))


def main():
    fr = {}
    big = dict(edge='a8661c', hi='ffe08a', mid='efab3e', lo='dc9330'); red = dict(edge='7e2320', hi='ff9c84', mid='d9473a', lo='bd3630')
    blue = dict(edge='2f4a72', hi='a8d0f0', mid='5a88bc', lo='4a74a6'); green = dict(edge='35602a', hi='bfe68c', mid='6fae48', lo='5c983c')
    S = {'base': base(), 'thumb': disc(20, 'a8784c', 'ffeccb', 'f3cb9c', 'e2b480')}
    for n, d, c in (('act', 36, big), ('atk', 28, red), ('dodge', 24, blue), ('eat', 24, green)): S[n] = disc(d, **c); S[n + '_on'] = disc(d, press=True, **c)
    for k, rows in IC.items():
        im = Image.new('RGBA', (16, len(rows)))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row[:16]):
                if ch in PAL: im.putpixel((x, y), h('fff2a8') if k == 'moon' and ch == 'l' else PAL[ch])
        S[k] = im
    W = 192; x = y = 1; rh = 0; pos = {}
    for k, im in S.items():
        if x + im.width + 1 > W: x, y, rh = 1, y + rh + 2, 0
        pos[k] = (x, y); x += im.width + 2; rh = max(rh, im.height)
    sh = Image.new('RGBA', (W, y + rh + 1))
    for k, im in S.items():
        sh.paste(im, pos[k]); a, b = pos[k]; w, hh = im.size
        fr[k] = dict(frame=dict(x=a, y=b, w=w, h=hh), rotated=False, trimmed=False, spriteSourceSize=dict(x=0, y=0, w=w, h=hh), sourceSize=dict(w=w, h=hh))
    os.makedirs(OUT, exist_ok=True); sh.save(os.path.join(OUT, 'touch.png'), optimize=True)
    json.dump(dict(frames=fr, meta=dict(image='touch.png', size=dict(w=W, h=sh.height), scale='1')), open(os.path.join(OUT, 'touch.json'), 'w'), separators=(',', ':'))


if __name__ == '__main__': main()
