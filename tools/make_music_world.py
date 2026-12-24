"""Nhạc nền viết tay (giai điệu + hợp âm soạn từng ô nhịp, không ngẫu nhiên), stereo, tạo hoàn toàn bằng code.
Màn tựa, mùa / mưa, tiệm, bãi phế liệu, 4 tầng hầm, 4 bài đánh nhau (lặp liền mạch).

Cần numpy + macOS afconvert. Chạy: python3 tools/make_music_world.py [--check] [tên bài ...]
→ public/assets/audio/music/<tên>.m4a, src/musicLoops.js (độ dài vòng lặp)

Cách ghi giai điệu: bậc của âm giai (1..7), ' = lên quãng 8, , = xuống quãng 8, # = thăng, - = lặng,
trường độ: (không) 1 phách, h ½, q ¼, d 1½, w 2, t 3, x 4. Dấu | ngăn ô nhịp.
"""
import functools, json, os, re, subprocess, sys, tempfile, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'assets', 'audio', 'music')
LOOPJS = os.path.join(ROOT, 'src', 'musicLoops.js')
SR = 32000
PRE, POST = 0.25, 0.5  # phần đệm trước / sau vòng lặp (giây)
MODES = {'maj': [0, 2, 4, 5, 7, 9, 11], 'min': [0, 2, 3, 5, 7, 8, 10], 'dor': [0, 2, 3, 5, 7, 9, 10], 'lyd': [0, 2, 4, 6, 7, 9, 11], 'mix': [0, 2, 4, 5, 7, 9, 10]}
QUAL = {'': [0, 4, 7], 'm': [0, 3, 7], '7': [0, 4, 7, 10], 'm7': [0, 3, 7, 10], 'maj7': [0, 4, 7, 11], 'maj9': [0, 4, 7, 11, 14], 'm9': [0, 3, 7, 10, 14],
        'add9': [0, 4, 7, 14], 'madd9': [0, 3, 7, 14], '6': [0, 4, 7, 9], 'm6': [0, 3, 7, 9], 'sus2': [0, 2, 7], 'sus4': [0, 5, 7], '5': [0, 7], '7sus4': [0, 5, 7, 10]}
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
LEN = {'': 1, 'h': .5, 'q': .25, 'd': 1.5, 'w': 2, 't': 3, 'x': 4}
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)
tt = lambda d: np.arange(int(d * SR)) / SR
sin = lambda f, t: np.sin(2 * np.pi * f * t)


def pc(s): return (PC[s[0]] + s.count('#') - s[1:].count('b')) % 12


def chord(s):
    s, _, low = s.partition('/')
    m = re.match(r'([A-G][#b]?)(.*)$', s)
    r = pc(m[1])
    return r, QUAL[m[2]], pc(low) if low else r


def melody(txt, beats, name):
    out, bars = [], [b.split() for b in txt.split('|')]
    for i, bar in enumerate(bars):
        at = 0
        for tok in bar:
            m = re.match(r"^(-|[1-7])([',#]*)([hqdwtx]?)$", tok)
            assert m, f'{name}: nốt lạ {tok}'
            if m[1] != '-': out.append((i * beats + at, LEN[m[3]], int(m[1]) - 1, m[2].count("'") - m[2].count(','), m[2].count('#')))
            at += LEN[m[3]]
        assert at == beats, f'{name}: ô {i + 1} có {at} phách, cần {beats}: {" ".join(bar)}'
    return out, len(bars)


# ---------------- Lọc & nhạc cụ (mỗi tiếng trả về mono) ----------------
def filt(x, lo=None, hi=None, o=4):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones(len(f))
    if hi: g /= np.sqrt(1 + (f / hi) ** o)
    if lo: g /= np.sqrt(1 + (lo / np.maximum(f, 1)) ** o)
    return np.fft.irfft(X * (g[:, None] if x.ndim > 1 else g), len(x), axis=0)


def env(t, dur, a, r):
    """Vào a giây, giữ, buông mũ r (1/giây)"""
    return np.clip(t / a, 0, 1) * np.where(t > dur, np.exp(-(t - dur) * r), 1) * np.clip((t[-1] - t) / .03, 0, 1)


def noise(n, seed): return np.random.default_rng(seed).standard_normal(n)


def guitar(f, d):
    t = tt(max(d, .3) + 1.3); s = np.zeros(len(t))
    for k in range(1, 12):
        fk = f * k * np.sqrt(1 + 7e-5 * k * k)
        if fk > 9000: break
        s += sin(fk, t) * abs(np.sin(np.pi * k * .19)) / k ** .95 * np.exp(-t * (1.1 + .55 * k + f / 500))
    s += filt(noise(len(t), 5), 900, 3500) * np.exp(-t * 160) * .12
    return s * env(t, d + .35, .002, 5) * .8


def rhodes(f, d):
    t = tt(d + .9)
    s = np.sin(2 * np.pi * f * t + 1.0 * np.exp(-t * 5) * sin(f, t)) + .28 * sin(f * 2, t) * np.exp(-t * 2.4) + .1 * sin(f * 7, t) * np.exp(-t * 16)
    return s * np.exp(-t * .9) * env(t, d, .005, 6) * .75


def flute(f, d):
    t = tt(d + .28)
    vib = 1 + .0045 * np.clip((t - .22) / .4, 0, 1) * sin(5.1, t)
    ph = 2 * np.pi * np.cumsum(f * vib * (1 - .012 * np.exp(-t * 38))) / SR
    s = np.sin(ph) + .24 * np.sin(2 * ph) + .09 * np.sin(3 * ph) + .03 * np.sin(4 * ph)
    s += filt(noise(len(t), 8), f * .8, f * 2.4) * (.05 + .16 * np.exp(-t * 22))
    return s * env(t, d * .94, .045, 16) * .62


def musicbox(f, d):
    t = tt(2.2)
    s = sin(f, t) * np.exp(-t * 2.3) + .4 * sin(f * 3.01, t) * np.exp(-t * 6) + .16 * sin(f * 6.2, t) * np.exp(-t * 13)
    return s * env(t, 2, .002, 3) * .7


def glass(f, d):
    t = tt(d + 2)
    s = sin(f, t) + .5 * sin(f * 1.003, t) + .3 * sin(f * 2.005, t) * np.exp(-t * 1.6) + .12 * sin(f * 4.2, t) * np.exp(-t * 5)
    return s * np.exp(-t * .8) * env(t, d, .03, 1.6) * .5


def marimba(f, d):
    t = tt(1.1)
    s = sin(f, t) * np.exp(-t * 5.5) + .32 * sin(f * 3.93, t) * np.exp(-t * 18) + .1 * sin(f * 9.2, t) * np.exp(-t * 42)
    return s * env(t, 1, .002, 8) * .9


def saws(f, t, n, det=(-.07, .06)):
    s = np.zeros(len(t))
    for i, c in enumerate(det):
        ff = f * 2 ** (c / 12)
        for k in range(1, n + 1):
            if ff * k > 7000: break
            s += sin(ff * k, t + i * .0031) / k * (1 / (1 + (k * f / 1700) ** 2))
    return s / len(det)


def strings(f, d):
    t = tt(d + .9)
    return saws(f, t, 14, (-.09, .02, .1)) * env(t, d, min(.5, d * .35), 4) * .5


def chug(f, d):
    """Dây trầm kéo ngắn: nhịp chạy cho nhạc đánh nhau"""
    t = tt(d + .16)
    return saws(f, t, 16) * (.45 + .55 * np.exp(-t * 11)) * env(t, d * .7, .008, 22) * .9


def brass(f, d):
    t = tt(d + .3); s = np.zeros(len(t)); a = np.clip(t / .07, 0, 1) * (.75 + .25 * np.exp(-t * 4))
    vib = t + .00012 * np.clip((t - .3) / .4, 0, 1) * sin(5, t)
    for k in range(1, 12):
        if f * k > 6500: break
        s += np.sin(2 * np.pi * f * k * vib) / k ** .85 * a ** (1 + k * .22) / (1 + (k * f / 1500) ** 2)
    return s * env(t, d * .92, .02, 13) * .6


def choir(f, d):
    t = tt(d + 1.1); s = np.zeros(len(t))
    for c in (-.08, .05):
        ff = f * 2 ** (c / 12); w = t + .0006 * sin(4.6 + c * 4, t) / 6
        for k in range(1, 14):
            h = ff * k
            if h > 4200: break
            s += np.sin(2 * np.pi * h * w + k) / k * (np.exp(-((h - 620) / 260) ** 2) + .7 * np.exp(-((h - 1080) / 300) ** 2) + .16 + .8 * (k == 1))
    return s * env(t, d, min(.6, d * .4), 3) * .4


def upright(f, d):
    t = tt(d + .25)
    s = sin(f, t) + .42 * sin(2 * f, t) * np.exp(-t * 3) + .2 * sin(3 * f, t) * np.exp(-t * 6) + .08 * sin(5 * f, t) * np.exp(-t * 12)
    return s * (.5 + .5 * np.exp(-t * 3.5)) * env(t, d * .92, .006, 14)


def kick(v=0):
    t = tt(.4); return np.sin(2 * np.pi * np.cumsum(46 + 90 * np.exp(-t * 30)) / SR) * np.exp(-t * 9.5) + filt(noise(len(t), 2), None, 2500) * np.exp(-t * 200) * .15


def brush(v=0):
    t = tt(.28); return filt(noise(len(t), 31 + v), 500, 4200) * (np.exp(-t * 20) * .5 + np.exp(-t * 90) * .3) + sin(190, t) * np.exp(-t * 32) * .35


def snare(v=0):
    t = tt(.3); return filt(noise(len(t), 41 + v), 700, 5500) * np.exp(-t * 19) * .75 + (sin(196, t) + .5 * sin(330, t)) * np.exp(-t * 26) * .6


def shaker(v=0):
    t = tt(.09); return filt(noise(len(t), 51 + v), 3200, 8000) * np.sin(np.pi * np.clip(t / .08, 0, 1)) ** 2 * .7


def tom(v=0):
    """Trống da lớn"""
    t = tt(.8); return np.sin(2 * np.pi * np.cumsum((74 - v * 0) * (1 + .5 * np.exp(-t * 24))) / SR) * np.exp(-t * 5.5) + filt(noise(len(t), 61), 120, 1400) * np.exp(-t * 34) * .35


def conga(v=0):
    t = tt(.35); return np.sin(2 * np.pi * np.cumsum(205 * (1 + .16 * np.exp(-t * 45))) / SR) * np.exp(-t * 15) + filt(noise(len(t), 66), 600, 3000) * np.exp(-t * 120) * .25


def anvil(v=0):
    """Gõ sắt: thùng phuy, ray hầm mỏ"""
    t = tt(.9); return sum(sin(f, t) * np.exp(-t * d) * a for f, d, a in ((523, 6, .5), (1370, 9, .4), (2210, 13, .25), (3130, 20, .15)))


INST = dict(guitar=guitar, rhodes=rhodes, flute=flute, musicbox=musicbox, glass=glass, marimba=marimba, strings=strings, chug=chug, brass=brass, choir=choir, upright=upright)
DRUM = dict(k=kick, b=brush, s=snare, h=shaker, t=tom, c=conga, a=anvil)
DPAN = dict(k=0, b=.08, s=.05, h=.38, t=-.15, c=-.35, a=.45)


@functools.lru_cache(maxsize=4000)
def note(inst, m, d): return INST[inst](hz(m), d)


@functools.lru_cache(maxsize=64)
def drum(k, v): return DRUM[k](v)


# ---------------- Dàn nhạc ----------------
def voice(notes, prev, lo):
    """Chọn thế bấm gần hợp âm trước nhất để các bè đi mượt"""
    pcs = sorted({n % 12 for n in notes}); best = None
    for r in range(len(pcs)):
        for base in (lo - lo % 12, lo - lo % 12 + 12):
            v = []
            for p in pcs[r:] + pcs[:r]:
                n = base + p
                while v and n <= v[-1]: n += 12
                v.append(n)
            if v[0] < lo - 1 or v[-1] > lo + 19: continue
            c = abs(np.mean(v) - np.mean(prev if prev else [lo + 6])) + .02 * abs(v[0] - lo)
            if best is None or c < best[0]: best = (c, v)
    return best[1]


COMP = {  # mẫu đệm: (phách, dài, nốt nào của thế bấm | 'all', mạnh)
    'arp': [(0, 1, 0, 1), (.5, 1, 1, .7), (1, 1, 2, .8), (1.5, 1, -1, .75), (2, 1, 1, .9), (2.5, 1, 2, .7), (3, 1, -1, .8), (3.5, .8, 1, .65)],
    'slowarp': [(0, 3, 0, 1), (1, 2.5, 1, .75), (2, 2, 2, .85), (3, 1.4, -1, .7)],
    'strum': [(0, 1.2, 'all', 1), (1.5, .5, 'all', .6), (2, .9, 'all', .8), (3, .5, 'all', .65), (3.5, .5, 'all', .6)],
    'lofi': [(0, 1.7, 'all', 1), (2.5, 1.2, 'all', .72)],
    'bossa': [(0, .8, 'all', .9), (1.5, .8, 'all', .75), (3, .7, 'all', .8)],
    'offbeat': [(.5, .35, 'all', .8), (1.5, .35, 'all', .75), (2.5, .35, 'all', .8), (3.5, .35, 'all', .75)],
    'hold': [(0, 3.9, 'all', 1)],
    'waltz': [(0, 2.6, 0, 1), (1, 1.4, 1, .7), (1, 1.4, 2, .7), (2, .9, 1, .65), (2, .9, -1, .65)],
    'waltzarp': [(0, 2.5, 0, 1), (.5, 2, 1, .7), (1, 1.8, 2, .8), (1.5, 1.4, -1, .75), (2, 1, 2, .7), (2.5, .5, 1, .6)],
    'hold3': [(0, 2.9, 'all', 1)],
    'run': [(i / 2, .5, [0, 0, 2, 0, 1, 0, 2, 1][i], 1 if i % 4 == 0 else .72) for i in range(8)],
    'gallop': [x for b in range(4) for x in ((b, .5, 0, 1 if b % 2 == 0 else .85), (b + .5, .25, 0, .6), (b + .75, .25, 1, .65))],
    'heavy': [(0, .9, 'all', 1), (1.5, .4, 'all', .75), (2, .9, 'all', .9), (3.5, .4, 'all', .7)],
}
BASS = {  # (phách, dài, quãng so với nốt gốc)
    'soft': [(0, 2.2, 0, 1), (2.5, 1.3, 7, .7)], 'root5': [(0, 1.4, 0, 1), (1.5, .5, 0, .6), (2, 1.3, 7, .85), (3.5, .5, 7, .55)],
    'bossa': [(0, 1.4, 0, 1), (1.5, .5, 7, .7), (2, 1.4, 7, .9), (3.5, .5, 0, .65)], 'long': [(0, 3.9, 0, 1)], 'long3': [(0, 2.8, 0, 1)],
    'bounce': [(0, .7, 0, 1), (1, .6, 7, .75), (2, .7, 0, .9), (3, .6, 7, .75)],
    'drive': [(i / 2, .42, 12 if i in (3, 6) else 0, 1 if i % 4 == 0 else .75) for i in range(8)], 'half': [(0, 1.8, 0, 1), (2, 1, 0, .8), (3, .9, 7, .75)],
}


def render(name, sp):
    beats, spb = sp.get('beats', 4), 60 / sp['bpm']
    form = sp['form']; secs = {}
    for k, s in sp['sec'].items():
        ch = s['ch'].split(); mel, nb = melody(s['mel'], beats, f'{name}.{k}') if s.get('mel') else ([], len(ch))
        assert nb == len(ch), f'{name}.{k}: giai điệu {nb} ô, hợp âm {len(ch)} ô'
        secs[k] = (ch, mel, s)
    nbar = sum(len(secs[f.split(':')[0]][0]) for f in form)
    loop = nbar * beats * spb
    N = int(round(loop * SR)); tail = 0 if sp.get('loop') else int(3.2 * SR)
    L = N + tail
    dry, wet = np.zeros((L, 2)), np.zeros((L, 2))
    rng = np.random.default_rng(len(name) * 7 + sp['bpm'])
    issues = []

    def put(sig, at, g, pan=0, send=.3):
        i = int(at * SR) % L if sp.get('loop') else int(max(0, at) * SR)
        a = (pan + 1) * np.pi / 4; st = np.outer(sig, (np.cos(a) * g * 1.2, np.sin(a) * g * 1.2))
        while len(st):                                  # nhạc lặp: đuôi vòng lại đầu bài
            n = min(len(st), L - i)
            dry[i:i + n] += st[:n]; wet[i:i + n] += st[:n] * send
            if not sp.get('loop'): break
            st, i = st[n:], 0

    swing = sp.get('swing', 0)
    def when(b): return (b + (swing if abs(b % 1 - .5) < .01 else 0)) * spb   # đảo phách nhẹ
    scale, key = MODES[sp['mode']], sp['key']
    bar0 = 0; prev = {}
    for fi, f in enumerate(form):
        sec, _, mods = f.partition(':'); ch, mel, s = secs[sec]; on = set(mods.split('+')) if mods else None
        for bi, sym in enumerate(ch):
            r, q, low = chord(sym); t0 = (bar0 + bi) * beats
            cps = {(r + i) % 12 for i in q}
            for li, (inst, pat, lo, g, pan) in enumerate(sp['comp']):
                if on is not None and f'c{li}' not in on: continue
                v = prev[li] = voice([r + i for i in (q if len(q) < 5 else q[1:])], prev.get(li), lo)
                for b, d, w, a in COMP[pat]:
                    ns = v if w == 'all' else [v[min(w, len(v) - 1) if w >= 0 else -1]]
                    for j, n in enumerate(ns):
                        roll = j * (.016 if inst == 'guitar' else .006) if w == 'all' and pat != 'hold' else 0
                        put(note(inst, n, round(d * spb, 3)), when(t0 + b) + roll + rng.uniform(0, .006), g * a * rng.uniform(.9, 1.05) / (len(ns) ** .5), pan + (j / max(1, len(ns) - 1) - .5) * .5 * (w == 'all'), .35)
            if sp.get('bass') and (on is None or 'b' in on):
                pat, g = sp['bass']; root = 28 + (low - 4) % 12
                for b, d, iv, a in BASS[pat]:
                    if b >= beats: continue
                    put(note('upright', root + (iv if iv != 7 or 7 in q else 0), round(d * spb, 3)), when(t0 + b), g * a, 0, .06)
            if sp.get('drums') and (on is None or 'd' in on):
                rows = sp['drums'].split('/'); fill = s.get('fill') and bi == len(ch) - 1
                for row in (rows + (s['fill'].split('/') if fill else [])):
                    k, pt = row.split('='); step = beats / len(pt)
                    for i, c in enumerate(pt):
                        if c != '.': put(drum(k, i % 3), when(t0 + i * step) + rng.uniform(0, .004), {'x': 1, 'o': .6, '-': .32}[c] * sp.get('dg', .4) * {'h': .32, 'a': .22, 'b': .7}.get(k, 1), DPAN[k], .16)
        for at, d, deg, octv, sh in mel:
            m = key + scale[deg] + 12 * octv + sh; b = int(at // beats)
            r, q, _ = chord(ch[b]); cps = {(r + i) % 12 for i in q}
            if m % 12 not in cps and (d >= 1.5 or (at % beats == 0 and d >= 1)):
                semi = [(m - c) % 12 for c in cps]
                if 1 in semi: issues.append(f'{sec} ô {b + 1} ({ch[b]}): bậc {deg + 1} chạm nửa cung')
            for li, (inst, octs, g, pan) in enumerate(sp['lead']):
                if (on is None and li == 0) or (on and f'm{li}' in on):
                    put(note(inst, m + 12 * octs, round(d * spb * .97, 3)), when(bar0 * beats + at) + rng.uniform(0, .008), g * rng.uniform(.92, 1.04) * (1.06 if at % beats == 0 else 1), pan, .42)
        bar0 += len(ch)

    # Vang stereo (tích chập vòng nên nhạc lặp không bị đứt đuôi)
    n = int(sp.get('room', 2) * SR); t = np.arange(n) / SR
    ir = np.stack([filt(noise(n, s) * np.exp(-t * 6.9 / sp.get('room', 2)), 180, sp.get('air', 4200)) for s in (101, 202)], 1)
    ir *= np.clip(t / .015, 0, 1)[:, None]; ir /= np.sqrt((ir ** 2).sum(0))
    F = L if sp.get('loop') else L + n
    if F < n: ir = ir[:F]
    rv = np.fft.irfft(np.fft.rfft(wet, F, 0) * np.fft.rfft(ir, F, 0), F, 0)[:L]
    x = filt(dry + rv * sp.get('wet', 1.0), 32, sp.get('lpf', 7000))
    x = x - filt(x, None, 130) * .42  # bớt trầm để loa điện thoại vẫn nghe rõ giai điệu
    if not sp.get('loop'):
        a, z = int(.05 * SR), int(3.4 * SR); x[:a] *= np.linspace(0, 1, a)[:, None]; x[-z:] *= (np.linspace(1, 0, z) ** 1.4)[:, None]
    x *= .11 * sp.get('gain', 1) / np.sqrt((x ** 2).mean())
    x = np.tanh(x / .62) * .62
    if sp.get('loop'): x = np.concatenate([x[-int(PRE * SR):], x, x[:int(POST * SR)]])
    return x, N / SR, issues


# ---------------- Bài nhạc ----------------
S = {
    # Màn tựa: bình minh trên tro tàn, hoài niệm mà hy vọng
    'ashen_dawn': dict(bpm=76, key=62, mode='maj', loop=1, comp=[('guitar', 'arp', 50, .2, -.25), ('strings', 'hold', 54, .13, .1)], lead=[('flute', 0, .27, .12), ('strings', 0, .13, -.2)], bass=('soft', .34),
        drums='k=x.......o.......', dg=.28, room=2.6, form=['I:c0', 'A:c0+m0', 'A2:c0+c1+b+m0', 'B:c0+c1+b+d+m0+m1', 'A2:c0+c1+b+d+m0', 'I:c0+c1+b'], sec={
        'I': dict(ch='D Gmaj7 D Gmaj7'),
        'A': dict(ch='D A/C# Bm7 Gmaj7 D A G A', mel="5w 3 2 | 2d 3h 2 7, | 1w 2 3 | 4d 3h 1w | 5w 3 5 | 7w 5 2 | 1'd 7h 6w | 5t -"),
        'A2': dict(ch='D A/C# Bm7 Gmaj7 Em7 A7 D Dsus4', mel="5w 3 2 | 2d 3h 2 7, | 1w 3 5 | 6d 5h 4w | 4 3h 2h 6w | 5 4h 3h 2w | 1t - | -x"),
        'B': dict(ch='Bm7 G D A Em7 G A7 A7', mel="1'w 7 6 | 6d 5h 4w | 5w 3 1 | 2t - | 4d 5h 6 1' | 2'd 1'h 6w | 5w 7 2' | 7t -")}),
    # Mùa hè: bossa lười biếng
    'cicada_noon': dict(bpm=104, key=67, mode='maj', swing=0, comp=[('guitar', 'bossa', 52, .27, -.2)], lead=[('flute', 0, .24, .15), ('marimba', 0, .24, .2)], bass=('bossa', .36), drums='h=-.-.-.-.-.-.-.-./c=..o..o....o..o..', dg=.3, room=1.4, wet=.8,
        form=['I:c0', 'A:c0+b+d+m1', 'A:c0+b+d+m0', 'B:c0+b+d+m0', 'A:c0+b+d+m0+m1', 'I:c0+b'], sec={
        'I': dict(ch='Gmaj7 Am7 Gmaj7 D7'),
        'A': dict(ch='Gmaj7 Em7 Am7 D7 Gmaj7 Em7 Am7 D7', mel="3d 5h 7w | 6 5h 3h 5w | 4d 3h 2w | 1h 2h 4 6w | 7d 6h 5w | 3 5h 6h 1'w | 6d 4h 2 4 | 5t -"),
        'B': dict(ch='Cmaj7 D7 Bm7 Em7 Am7 D7 Gmaj7 D7', mel="6d 5h 3w | 4 5h 6h 2'w | 7d 5h 3w | 5 3h 2h 3w | 4d 5h 6 1' | 1'h 7h 6 4w | 5t - | -w 2h 4h 6")}),
    # Mùa thu: lá rơi, guitar + rhodes
    'falling_leaves': dict(bpm=78, key=65, mode='maj', swing=.08, comp=[('guitar', 'arp', 50, .19, -.3), ('rhodes', 'lofi', 53, .15, .25)], lead=[('rhodes', 0, .27, .08), ('flute', 0, .2, .15)], bass=('soft', .36), drums='k=x.....o.o......./b=....x.......x...', dg=.3,
        form=['I:c0', 'A:c0+c1+b+m0', 'A:c0+c1+b+d+m0', 'B:c0+c1+b+d+m1', 'A:c0+c1+b+d+m0+m1', 'I:c0+b'], sec={
        'I': dict(ch='Fmaj7 Dm7 Fmaj7 Dm7'),
        'A': dict(ch='Fmaj7 Em7 Dm7 C Bbmaj7 Am7 Gm7 C7', mel="5d 3h 1w | 7,d 2h 4#w | 3 2h 1h 6,w | 5,d 1h 2w | 4 3h 1h 6,w | 7,d 3h 5w | 6 4h 2h 4w | 2t -"),
        'B': dict(ch='Bbmaj7 C Am7 Dm7 Gm7 C7 F F', mel="6d 4h 1w | 2h 3h 5 2'w | 7d 5h 3w | 1h 3h 6 5w | 4 6h 1'h 2'w | 7,h 2h 5 2w | 1t - | -x")}),
    # Mùa đông: hộp nhạc nhịp 3
    'quiet_snow': dict(bpm=92, beats=3, key=70, mode='maj', comp=[('rhodes', 'waltz', 51, .22, -.15), ('strings', 'hold3', 53, .1, .15)], lead=[('musicbox', 0, .26, .15), ('flute', 0, .2, -.1)], bass=('long3', .3), room=2.8, wet=1.1,
        form=['I:c0', 'A:c0+m0', 'A:c0+c1+b+m0', 'B:c0+c1+b+m1', 'A:c0+c1+b+m0+m1', 'B:c0+c1+b+m0', 'I:c0+c1'], sec={
        'I': dict(ch='Bbadd9 Ebmaj7 Bbadd9 Ebmaj7'),
        'A': dict(ch='Bbadd9 Dm7 Ebmaj7 F Gm7 Ebmaj7 Cm7 F Bbadd9 Dm7 Ebmaj7 F Gm7 F7 Bb Bb', mel="5w 3 | 5w 7 | 6 5 4 | 5t | 3w 1 | 4w 6 | 4 3 2 | 5,t | 5w 3 | 5w 7 | 1'w 6 | 2't | 1' 7 6 | 5 4 2 | 1t | -t"),
        'B': dict(ch='Ebmaj7 F Dm7 Gm7 Cm7 F7 Bb Bb', mel="6w 1' | 7 6 5 | 7w 5 | 3t | 4 6 1' | 2'w 6 | 1't | -t")}),
    # Ngày mưa: lo-fi dưới mái tôn
    'rain_on_tin': dict(bpm=70, key=63, mode='maj', swing=.12, comp=[('rhodes', 'lofi', 51, .26, -.1)], lead=[('musicbox', 0, .2, .2), ('guitar', 0, .3, .15)], bass=('soft', .4), drums='k=x......o..x...../b=....x.......x.../h=..-...-...-...-.', dg=.32, lpf=4800,
        form=['I:c0', 'A:c0+b+d+m1', 'B:c0+b+d+m0', 'A:c0+b+d+m1+m0', 'I:c0+b'], sec={
        'I': dict(ch='Abmaj9 Gm7 Fm9 Bb7'),
        'A': dict(ch='Abmaj9 Gm7 Fm9 Bb7 Abmaj9 Gm7 Fm9 Ebmaj7', mel="3d 1h 5,w | 5,h 7,h 2 3w | 1d 6,h 4,w | 4h 2h 7, 5w | 6 5h 3h 1w | 2d 7,h 5,w | 6,h 1h 2 4w | 3t -"),
        'B': dict(ch='Cm7 Gm7 Abmaj7 Bb7 Cm7 Gm7 Fm9 Bb7', mel="5w 3h 1h 3 | 2t - | 1h 3h 4h 6h 5w | 4d 2h 7,w | 1'w 5h 3h 5 | 7d 5h 2w | 4h 5h 6 1w | 2t -")}),
    # Trong tiệm: nhún nhảy, vui mắt
    'shop_bell': dict(bpm=112, key=72, mode='maj', swing=.14, comp=[('guitar', 'offbeat', 55, .24, -.2)], lead=[('marimba', 0, .28, .15), ('flute', 0, .19, -.1)], bass=('bounce', .38), drums='h=-.o.-.o.-.o.-.o./k=x.......x......./b=....o.......o...', dg=.28, room=1.1, wet=.7,
        form=['I:c0+b', 'A:c0+b+d+m0', 'A:c0+b+d+m0', 'B:c0+b+d+m1', 'A:c0+b+d+m0+m1', 'B:c0+b+d+m0', 'I:c0+b+d'], sec={
        'I': dict(ch='C Am7 Dm7 G7'),
        'A': dict(ch='C Am7 Dm7 G7 C Am7 Dm7 C', mel="3h 5h 5 3h 1h 3 | 1h 3h 6, 1w | 2h 4h 4 6h 4h 2 | 7,h 2h 5 4w | 3h 5h 5 6h 5h 3 | 1'h 6h 5 3w | 4h 3h 2 6,h 2h 4 | 1t -"),
        'B': dict(ch='F G Em7 Am7 F G7 C G7', mel="6d 5h 4 1 | 2 4h 5h 7w | 5d 3h 7,w | 1h 3h 6 5w | 4h 6h 1' 6h 4h 6 | 5h 4h 2 7,w | 1t - | -t 5,")}),
    # Bãi phế liệu: bụi đỏ, guitar viễn tây + gõ sắt
    'copper_canyon': dict(bpm=88, key=64, mode='dor', comp=[('guitar', 'arp', 47, .24, -.25), ('strings', 'hold', 52, .09, .2)], lead=[('flute', 0, .22, .1), ('guitar', 0, .34, .12)], bass=('root5', .36), drums='k=x.....o.x......./a=....o.......o..-/h=-.-.-.-.-.-.-.-.', dg=.32, room=2.2,
        form=['I:c0', 'A:c0+b+m1', 'A:c0+b+d+m1', 'B:c0+c1+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'I:c0+b+d'], sec={
        'I': dict(ch='Em7 A Em7 A'),
        'A': dict(ch='Em7 A Em7 A G D A Em', mel="1h 3h 5 5w | 6d 5h 4w | 5h 4h 3 1w | 1h 4h 6 4w | 7d 6h 5w | 4w 2h 3h 4 | 6,h 1h 4 4h 3h 1 | 1t -"),
        'B': dict(ch='G D Em7 A G D Bm7 Em', mel="5w 7 5 | 4d 2h 7,w | 1h 3h 5 7w | 6d 4h 1'w | 7 5h 3h 5w | 4h 2h 4 7w | 5d 4h 2w | 1t -")}),
    # Hầm tầng 1–5: đèn lồng, tò mò
    'lantern_shaft': dict(bpm=76, key=69, mode='dor', comp=[('marimba', 'arp', 52, .2, -.3), ('strings', 'hold', 48, .1, .2)], lead=[('rhodes', -1, .3, .1), ('glass', 0, .12, .3)], bass=('long', .32), drums='t=x.........o...../a=............-...', dg=.24, room=3, wet=1.3, lpf=5000,
        form=['I:c0', 'A:c0+b+m0', 'B:c0+c1+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'I:c0+b'], sec={
        'I': dict(ch='Am7 D Am7 D'),
        'A': dict(ch='Am7 D Am7 D C G D Am', mel="5w 4h 3h 1 | 4t 6h 5h | 3w 1h 3h 5 | 6d 4h 1w | 5d 3h 7w | 7 4h 2h 7,w | 4h 5h 6 4w | 1t -"),
        'B': dict(ch='Fmaj7 C G Am7 C G D D', mel="3w 1h 3h 5 | 5d 3h 7,w | 2h 4h 7 4w | 3d 1h 5w | 7w 5 3 | 2t 4 | 6w 4h 6h 1' | 1't -")}),
    # Hầm băng: trong vắt
    'frost_hollow': dict(bpm=68, key=64, mode='lyd', comp=[('glass', 'slowarp', 56, .17, -.2), ('choir', 'hold', 52, .12, .1)], lead=[('musicbox', 1, .2, .2), ('flute', 0, .17, -.15)], bass=('long', .26), room=3.6, wet=1.5, air=6000,
        form=['I:c0', 'A:c0+c1+m0', 'B:c0+c1+b+m1', 'A:c0+c1+b+m0+m1', 'I:c0+c1'], sec={
        'I': dict(ch='Eadd9 F#/E Eadd9 F#/E'),
        'A': dict(ch='Eadd9 F#/E Eadd9 F#/E C#m7 G#m7 F# Eadd9', mel="5w 3 2 | 4t 6 | 5h 3h 2 1w | 2h 4h 6 4w | 5w 3 1 | 7d 5h 3w | 4 2h 4h 6w | 5t -"),
        'B': dict(ch='C#m7 B G#m7 F# C#m7 B F# F#', mel="1'w 5h 3h 5 | 5d 4#h 2w | 3w 5h 7h 2' | 1'h 6h 4 6w | 5w 6 1' | 7d 5h 2w | 4w 6 2' | 1't -")}),
    # Hầm dung nham: nóng, có nhịp trống da
    'ember_depths': dict(bpm=92, key=62, mode='dor', comp=[('marimba', 'run', 45, .22, -.25), ('strings', 'hold', 50, .12, .2)], lead=[('brass', 0, .17, .05), ('flute', 0, .22, .2)], bass=('half', .36), drums='t=x.....o.x..o..../c=..-.o..-..-.o.-./a=............-...', dg=.34, room=2.6, wet=1.1, lpf=5200,
        form=['I:c0+d', 'A:c0+b+d+m1', 'B:c0+c1+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'I:c0+b+d'], sec={
        'I': dict(ch='Dm Dm C Dm'),
        'A': dict(ch='Dm G Dm C F C G Dm', mel="1d 3h 5w | 6 4h 1h 4w | 5h 4h 3 1w | 2d 4h 7,w | 3d 5h 1'w | 7 4h 2h 4w | 4h 6h 1' 6w | 5t -"),
        'B': dict(ch='Bbmaj7 C Dm7 F Bbmaj7 C Am Dm', mel="5w 3h 1h 3 | 4d 2h 7,w | 1h 3h 5 7w | 7d 5h 3w | 1'w 5h 3h 5 | 7d 4h 2w | 5h 7h 2' 5w | 1't -")}),
    # Hầm pha lê: hợp xướng nhịp 3
    'crystal_choir': dict(bpm=80, beats=3, key=65, mode='lyd', comp=[('glass', 'waltzarp', 57, .15, -.25), ('choir', 'hold3', 53, .17, .1)], lead=[('flute', 0, .2, .1), ('musicbox', 1, .16, .3)], bass=('long3', .3), room=3.8, wet=1.5, air=5600,
        form=['I:c0', 'A:c0+c1+b+m0', 'B:c0+c1+b+m1', 'A:c0+c1+b+m0+m1', 'I:c0+c1'], sec={
        'I': dict(ch='Fadd9 G/F Fadd9 G/F'),
        'A': dict(ch='Fadd9 G/F Am7 Em7 Dm7 C G G Fadd9 G/F Am7 Em7 Dm7 G F F', mel="5w 3 | 4w 6 | 7w 5 | 2t | 1 3 5 | 5w 2 | 6 4 2 | 4t | 5w 3 | 4w 6 | 7w 2' | 7t | 1'w 6 | 6 4 2 | 1t | -t"),
        'B': dict(ch='Dm7 Em7 Fadd9 C Dm7 Em7 G G', mel="1'w 6 | 7 4 2 | 3w 5 | 7t | 6 1' 3' | 2'w 7 | 6w 4 | 2't")}),
    # Đánh zombie: sắt vụn, chạy đều
    'scrap_fight': dict(bpm=126, key=64, mode='min', loop=1, comp=[('chug', 'run', 40, .26, -.3), ('guitar', 'offbeat', 52, .16, .35)], lead=[('brass', 0, .2, .05), ('strings', 0, .16, -.2)], bass=('drive', .32), drums='k=x...x...x...x.../s=....x.......x.../h=o.-.o.-.o.-.o.-./a=..........o.....', dg=.4, room=1.3, wet=.7,
        form=['I:c0+b+d', 'A:c0+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'B:c0+c1+b+d+m1', 'B:c0+c1+b+d+m0+m1'], sec={
        'I': dict(ch='Em Em C D'),
        'A': dict(ch='Em C G D Em C Am B', mel="1h 1h 3 5w | 6h 5h 3 1w | 7d 5h 3w | 2h 4h 7, 2w | 1h 1h 3 5w | 1'h 7h 6 5h 3h 1 | 4h 6h 1' 6w | 5t -", fill='t=........xoxoxxxx'),
        'B': dict(ch='C D Em Em Am C B B', mel="6w 5h 3h 6 | 7w 4 2 | 5t 3h 4h | 5t - | 4h 6h 1' 4w | 6h 5h 3 6w | 5w 7# 2' | 7#t -", fill='t=........xoxoxxxx')}),
    # Thú nhiễm bệnh: phi nước đại
    'pack_hunt': dict(bpm=142, key=69, mode='min', loop=1, comp=[('chug', 'gallop', 45, .25, -.25), ('strings', 'hold', 52, .11, .25)], lead=[('strings', 0, .25, .05), ('brass', -1, .19, -.1)], bass=('drive', .28), drums='t=x..o..x...x.o.../c=o.-oo.-oo.-oo.-o/s=............x...', dg=.42, room=1.4, wet=.7,
        form=['I:c0+d', 'A:c0+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'B:c0+c1+b+d+m1', 'A:c0+c1+b+d+m0+m1'], sec={
        'I': dict(ch='Am Am F G'),
        'A': dict(ch='Am F C G Am F Dm E', mel="5h 3h 1 5w | 6h 5h 3 1w | 3h 5h 7 5w | 4h 2h 7, 4w | 5h 3h 1 1'w | 1'h 6h 5h 3h 6w | 4h 6h 1' 6h 4h 1 | 2t -", fill='t=x.x.x.xxx.x.xxxx'),
        'B': dict(ch='F G Am C F G E E', mel="1'w 6h 3h 6 | 7w 4 2 | 3h 5h 1' 5w | 7d 5h 3w | 6h 1'h 3' 1'w | 2'd 7h 4w | 5w 7# 5 | 2't -", fill='s=x...x...x.x.xxxx')}),
    # Gấu: nặng nề, chậm mà to
    'bear_den': dict(bpm=96, key=62, mode='min', loop=1, comp=[('chug', 'heavy', 38, .34, 0), ('choir', 'hold', 50, .16, .1)], lead=[('brass', -1, .28, .05), ('strings', 0, .17, -.15)], bass=('half', .4), drums='t=x..x..x.x...x.o./k=x.......x......./a=....x.......x.../s=............o...', dg=.46, room=2, wet=.9,
        form=['I:c0+b+d', 'A:c0+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'B:c0+c1+b+d+m0+m1'], sec={
        'I': dict(ch='Dm Dm Bb C'),
        'A': dict(ch='Dm Dm Bb C Dm F Gm A', mel="1d 1h 3 1 | 5w 4h 3h 1 | 1d 3h 6w | 7 4h 2h 4w | 5d 5h 1' 5 | 7w 5h 3h 5 | 6h 4h 1 4w | 5w 7#w", fill='t=x.x.x.x.xxxxxxxx'),
        'B': dict(ch='Bb C Dm F Gm Bb A A', mel="3w 1h 3h 6 | 4d 2h 7w | 5w 3h 4h 5 | 7t 5 | 1'd 6h 4w | 3h 6h 1' 6w | 5w 7# 2' | 7#t -", fill='t=x.x.x.x.xxxxxxxx')}),
    # Thủ trại ban đêm: hào hùng, giữ hàng rào
    'last_fence': dict(bpm=128, key=60, mode='min', loop=1, comp=[('chug', 'gallop', 41, .24, -.25), ('strings', 'hold', 53, .13, .2)], lead=[('brass', 0, .22, .05), ('strings', 1, .12, -.2)], bass=('drive', .32), drums='k=x...x...x...x.../t=x.....o...o...../s=....x..-....x.-./h=o.-.o.-.o.-.o.-.', dg=.4, room=1.7, wet=.8,
        form=['I:c0+b+d', 'A:c0+b+d+m0', 'B:c0+c1+b+d+m0', 'A:c0+c1+b+d+m0+m1', 'B:c0+c1+b+d+m0+m1'], sec={
        'I': dict(ch='Cm Ab Bb Cm'),
        'A': dict(ch='Cm Ab Eb Bb Cm Ab Fm G', mel="1w 5d 4h | 3w 1h 3h 6 | 5t 3h 5h | 4d 2h 7,w | 1w 5d 7h | 1'w 6h 5h 3 | 4h 6h 1' 6w | 5t -", fill='s=x.x.x.x.xxxxxxxx'),
        'B': dict(ch='Ab Bb Eb Cm Fm Ab Bb G', mel="1'w 6h 1'h 3' | 2'd 7h 4w | 5h 7h 3'w 7 | 1't - | 6d 4h 1'w | 3'd 1'h 6w | 7w 2'h 7h 4 | 5t -", fill='s=x.x.x.x.xxxxxxxx')}),
}


def write(name, x):
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'a.wav')
        with wave.open(p, 'wb') as w: w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR), w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '80000', p, os.path.join(OUT, name + '.m4a')], check=True)


def main():
    args = sys.argv[1:]; check = '--check' in args; names = [a for a in args if a != '--check'] or list(S)
    for n in names:
        x, dur, iss = render(n, S[n])
        if not check: write(n, x)
        print(f'{n}: {dur:.1f}s đỉnh {abs(x).max():.2f} rms {np.sqrt((x ** 2).mean()):.3f}', *('  ! ' + i for i in dict.fromkeys(iss)), sep='\n' if iss else ' ', flush=True)
    loops = {}
    for n, sp in S.items():
        if sp.get('loop'):
            bars = sum(len(sp['sec'][f.split(':')[0]]['ch'].split()) for f in sp['form'])
            loops[n] = round(round(bars * sp.get('beats', 4) * 60 / sp['bpm'] * SR) / SR, 6)
    with open(LOOPJS, 'w') as f: f.write(f'// Tạo bởi tools/make_music_world.py: bài lặp liền mạch → độ dài một vòng (giây). Bắt đầu phát từ giây {PRE}.\nexport const LOOP_START = {PRE};\nexport const LOOPS = {json.dumps(loops)};\n')


if __name__ == '__main__':
    main()
