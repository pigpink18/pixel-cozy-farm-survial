// ============================================================
//  Nền cỏ cả bản đồ, trộn từng điểm ảnh từ groundmat.png (tools/make_ground.py):
//  cỏ đậm / xanh / non loang vào nhau, xen mảng cỏ khô vàng và vết cháy
//  (giữa đen tro → sém nâu → viền khô). Mỗi bản đồ một kiểu cố định, tỉ lệ đổi theo mùa.
// ============================================================
import { TILE } from './config.js';

const N = 128; // cạnh một ô chất liệu
const STEP = 4; // lưới tính nhiễu (px), ở giữa nội suy
export const MAT = { deep: 0, green: 1, light: 2, dry: 3, singed: 4, burnt: 5, snow: 6, frost: 7 };

const DRY = { spring: 0.08, summer: 0.13, autumn: 0.2, winter: 0.07 }; // phần diện tích cỏ khô
const BURNT = { farm: 0.018, village: 0.012, forest: 0.035, town: 0.055, base: 0.06, cliff: 0.03, beach: 0.02 }; // lõi cháy đen

const hash = (x, y, s) => {
  let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(s, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
const noise = (x, y, s) => {
  const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  return (hash(i, j, s) * (1 - u) + hash(i + 1, j, s) * u) * (1 - v) + (hash(i, j + 1, s) * (1 - u) + hash(i + 1, j + 1, s) * u) * v;
};

// Trả về { key, at(px, py) }: texture nền và chất liệu tại một điểm
export function makeGround(scene, mapId, mapW, mapH, sid) {
  const W = mapW * TILE, H = mapH * TILE;
  const seed = [...mapId].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 9973;
  const gw = Math.ceil(W / STEP) + 1, gh = Math.ceil(H / STEP) + 1;
  // Ba trường nhiễu (đơn vị: ô gạch)
  const field = (s, big, small, mix) => {
    const f = new Float32Array(gw * gh);
    for (let j = 0; j < gh; j++)
      for (let i = 0; i < gw; i++) {
        const x = (i * STEP) / TILE, y = (j * STEP) / TILE;
        f[j * gw + i] = noise(x / big, y / big, seed + s) * (1 - mix) + noise(x / small, y / small, seed + s + 50) * mix;
      }
    return f;
  };
  const tone = field(1, 5, 1.8, 0.35), dry = field(2, 6, 1.6, 0.3), burn = field(3, 5.5, 1.5, 0.26);
  // Ngưỡng theo tỉ lệ diện tích mong muốn → bản đồ nào cũng có đúng lượng khô / cháy
  const cut = (f, share) => {
    const s = Float32Array.from(f).sort();
    return s[Math.max(0, Math.min(s.length - 1, Math.floor(s.length * (1 - share))))];
  };
  const b = BURNT[mapId] ?? 0.02;
  const cB = cut(burn, b), cS = cut(burn, b * 2), cR = cut(burn, b * 3.1);
  const cD = cut(dry, DRY[sid] ?? 0.1), cDeep = cut(tone, 0.3), cLight = cut(tone, 0.72);
  const snow = sid === 'winter';
  const pick = (t, d, r) => {
    if (r > cB) return snow ? MAT.singed : MAT.burnt;
    if (r > cS) return snow ? MAT.frost : MAT.singed;
    if (!snow && r > cR) return MAT.dry;
    if (d > cD) return snow ? MAT.frost : MAT.dry;
    if (snow) return t > cDeep ? MAT.frost : MAT.snow;
    return t > cDeep ? MAT.deep : t > cLight ? MAT.green : MAT.light;
  };
  const at = (px, py) => {
    const i = Math.max(0, Math.min(gw - 1, Math.round(px / STEP))), j = Math.max(0, Math.min(gh - 1, Math.round(py / STEP)));
    const n = j * gw + i;
    return pick(tone[n], dry[n], burn[n]);
  };

  const key = `ground_${mapId}_${sid}`;
  if (scene.textures.exists(key)) return { key, at };
  // Chỉ giữ nền của bản đồ đang đứng (mỗi tấm vài MB)
  for (const k of scene.textures.getTextureKeys()) if (k.startsWith('ground_')) scene.textures.remove(k);

  const read = (k) => {
    const im = scene.textures.get(k).getSourceImage();
    const c = document.createElement('canvas');
    c.width = im.width, c.height = im.height;
    const x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(im, 0, 0);
    return { w: im.width, d: new Uint32Array(x.getImageData(0, 0, im.width, im.height).data.buffer) };
  };
  const M = read('pc_groundmat');
  const tex = scene.textures.createCanvas(key, W, H);
  const ctx = tex.getContext();
  const img = ctx.createImageData(W, H);
  const out = new Uint32Array(img.data.buffer);
  // Rung mép: mỗi cột 1px, cao 3–4px → ranh giới lởm chởm như ngọn cỏ
  const J = new Float32Array(64 * 64).map((_, i) => hash(i & 63, (i >> 6) >> 2, 91) - 0.5 + (hash(i & 63, i >> 6, 17) - 0.5) * 0.3);
  for (let y = 0; y < H; y++) {
    const j = (y / STEP) | 0, fy = (y % STEP) / STEP, my = (y % N) * M.w;
    for (let x = 0; x < W; x++) {
      const i = (x / STEP) | 0, fx = (x % STEP) / STEP, n = j * gw + i;
      const a = (1 - fx) * (1 - fy), p = fx * (1 - fy), q = (1 - fx) * fy, r = fx * fy;
      const e = J[((y & 63) << 6) | (x & 63)] * 0.07;
      const t = tone[n] * a + tone[n + 1] * p + tone[n + gw] * q + tone[n + gw + 1] * r + e;
      const d = dry[n] * a + dry[n + 1] * p + dry[n + gw] * q + dry[n + gw + 1] * r + e;
      const u = burn[n] * a + burn[n + 1] * p + burn[n + gw] * q + burn[n + gw + 1] * r + e;
      out[y * W + x] = M.d[my + pick(t, d, u) * N + (x % N)];
    }
  }
  // Điểm hoa li ti (ô 4–7 của pc_grass: chép riêng phần hoa, bỏ nền) trên chỗ cỏ xanh
  if (!snow) {
    const F = read('pc_grass');
    const plain = new Set(F.d.subarray(0, 48));
    for (let y = 1; y < 16; y++) for (let x = 0; x < 48; x++) plain.add(F.d[y * F.w + x]);
    for (let ty = 0; ty < mapH; ty++)
      for (let tx = 0; tx < mapW; tx++) {
        if (hash(tx, ty, seed + 5) > 0.075 || at(tx * TILE + 8, ty * TILE + 8) > MAT.light) continue;
        const f = 4 + Math.floor(hash(tx, ty, seed + 6) * 3.99);
        for (let y = 0; y < TILE; y++)
          for (let x = 0; x < TILE; x++) {
            const c = F.d[y * F.w + f * TILE + x];
            if (!plain.has(c)) out[(ty * TILE + y) * W + tx * TILE + x] = c;
          }
      }
  }
  ctx.putImageData(img, 0, 0);
  tex.refresh();
  return { key, at };
}

// ============================================================
//  Mặt đất (đường đi, sân đất). Nguyên tắc: nền sạch ít màu, chi tiết là từng hình rõ ràng
//  (mô đất, hố lõm, vệt bánh xe, vết nứt, đá) có mặt sáng phía trên trái, mặt tối phía dưới.
//  Viền lấy từ ter_path rồi cho lượn vào ra vài px để đường không thẳng đuột.
// ============================================================
const rgba = (r, g, b) => (255 << 24) | (b << 16) | (g << 8) | r;
const D = {
  o: rgba(70, 46, 38), // viền sát cỏ
  s: rgba(104, 71, 53), // bóng
  d: rgba(131, 92, 66), // mảng sẫm
  m: rgba(153, 111, 78), // nền
  l: rgba(174, 132, 94), // mảng sáng
  h: rgba(204, 167, 124), // sáng nhất
  1: rgba(96, 86, 84), 2: rgba(140, 130, 124), 3: rgba(176, 166, 156), 4: rgba(212, 204, 192), // đá
  g: rgba(62, 116, 30), G: rgba(112, 166, 52), // cỏ con
};
// Hình đóng lên nền ('.' = giữ nguyên)
const STAMPS = {
  mound: [
    ['...hhhhhh.....', '.hhllllllll...', 'hlllllllmmmm..', 'llllmmmmmmmdd.', '.mmmmmmmddddss', '..dddddddsssss', '....sssssss...'],
    ['....hhhhh...', '..hhlllllm..', '.hllllmmmmd.', 'hlllmmmmmdds', '.mmmmmddddss', '..ddddsssss.', '...sssss....'],
    ['..hhhh....', '.hlllllh..', 'hllllmmms.', '.mmmmmmdss', '..ddddsss.', '...sssss..'],
    ['..hhhhhh...', '.hllllllmm.', 'hllllmmmmds', '.mmmmmddds.', '..sssssss..'],
    ['.hhh...', 'hlllmm.', 'lmmmdds', '.sssss.'],
    ['.hhhhh..', 'hlllllm.', 'llmmmmds', '.dddsss.', '..sss...'],
  ],
  clod: [['.hh.', 'hlms', '.ss.'], ['hh.', 'lms', '.s.'], ['.hhh.', 'hllms', '.dss.'], ['hl', 'ss']],
  dent: [['.ssss.', 'sddddh', '.hhhh.'], ['..sssss..', '.sddddddh', '..hhhhhh.'], ['.sss.', 'sdddh', '.hhh.'], ['..ssssss...', '.sdddddddh.', 'sddddddddh.', '.hhhhhhhh..']],
  stone: [
    ['.444..', '44333.', '433332', '332221', '.1111.'],
    ['..4444..', '.443333.', '44333332', '43333322', '.3322221', '..11111.'],
    ['.44.', '4332', '3221', '.11.'],
    ['.4443.', '433332', '222211'],
  ],
  pebble: [['43', '21'], ['443', '221'], ['4', '1'], ['43.', '21.', '..4', '..1']],
  crack: [['s....', '.ss..', '..hss', '....h'], ['..s..', '.s...', '.hs..', '..hss', '....h'], ['s......', '.ss.s..', '..hs.s.', '.....hs']],
  crumb: [['s..h', '....', '.h..'], ['h...s', '..s..'], ['.s', 'h.', '..', '.h']],
  sprig: [['G..G.', '.GgG.', '..g..'], ['.G.', 'GgG']],
};
export function makeDirt(scene, mapId, mapW, mapH, set, maskOf) {
  for (const k of scene.textures.getTextureKeys()) if (k.startsWith('dirt_')) scene.textures.remove(k);
  const W = mapW * TILE, H = mapH * TILE;
  const seed = [...mapId].reduce((a, c) => a * 31 + c.charCodeAt(0), 3) % 9973;
  const im = scene.textures.get('ter_path').getSourceImage();
  const c0 = document.createElement('canvas');
  c0.width = im.width, c0.height = im.height;
  const x0 = c0.getContext('2d', { willReadFrequently: true });
  x0.drawImage(im, 0, 0);
  const src = new Uint32Array(x0.getImageData(0, 0, im.width, im.height).data.buffer), sw = im.width, cols = sw / TILE;
  const tiles = [];
  const raw = new Uint8Array(W * H);
  for (const k of set) {
    const [tx, ty] = k.split(',').map(Number);
    if (tx < 0 || ty < 0 || tx >= mapW || ty >= mapH) continue;
    tiles.push([tx, ty]);
    const m = maskOf(tx, ty), sx = (m % cols) * TILE, sy = Math.floor(m / cols) * TILE;
    for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) if (src[(sy + y) * sw + sx + x] >>> 24 > 127) raw[(ty * TILE + y) * W + tx * TILE + x] = 1;
  }
  const at = (a, x, y) => (x < 0 || y < 0 || x >= W || y >= H ? 1 : a[y * W + x]);
  // 1. Mép lượn: lấy mẫu lệch đi 0–3 px theo nhiễu mượt → bờ đường ăn ra ăn vào thành từng múi
  const solid = new Uint8Array(W * H);
  for (const [tx, ty] of tiles)
    for (let y = ty * TILE; y < (ty + 1) * TILE; y++)
      for (let x = tx * TILE; x < (tx + 1) * TILE; x++) {
        const w = Math.round((noise(x / 9, y / 9, seed + 1) * 1.3 + noise(x / 3.6, y / 3.6, seed + 2) * 0.7 - 0.55) * 3);
        solid[y * W + x] = w <= 0 ? at(raw, x, y) : at(raw, x, y) & at(raw, x - w, y) & at(raw, x + w, y) & at(raw, x, y - w) & at(raw, x, y + w);
      }
  const S = (x, y) => at(solid, x, y) === 1;
  // 2. Nền: mảng lớn, ranh giới gọn
  const tex = scene.textures.createCanvas(`dirt_${mapId}`, W, H);
  const ctx = tex.getContext();
  const img = ctx.createImageData(W, H);
  const out = new Uint32Array(img.data.buffer);
  for (const [tx, ty] of tiles)
    for (let y = ty * TILE; y < (ty + 1) * TILE; y++)
      for (let x = tx * TILE; x < (tx + 1) * TILE; x++) {
        const n = y * W + x;
        if (!solid[n]) continue;
        const v = noise(x / 19, y / 12, seed + 3) * 0.75 + noise(x / 6, y / 4, seed + 4) * 0.25;
        let c = v < 0.33 ? D.d : v > 0.66 ? D.l : D.m;
        // bờ: viền sẫm, phía trên có bóng cỏ dày hơn, phía dưới có gờ sáng
        if (!S(x, y - 1) || !S(x - 1, y) || !S(x + 1, y) || !S(x, y + 1)) c = D.o;
        else if (!S(x, y - 2) || !S(x, y - 3)) c = D.s;
        else if (!S(x - 2, y) || !S(x + 2, y)) c = D.s;
        else if (!S(x, y - 4)) c = D.d;
        else if (!S(x, y + 2)) c = D.l;
        out[n] = c;
      }
  // 3. Hình khối: rải có khoảng cách, không chồng nhau
  const used = new Uint8Array(W * H);
  const stamp = (rows, px, py, pad = 2) => {
    const w = rows[0].length, h = rows.length;
    for (let y = -pad; y < h + pad; y++) for (let x = -pad; x < w + pad; x++) if (!S(px + x, py + y) || at(used, px + x, py + y)) return false;
    if (!S(px - 4, py + 1) || !S(px + w + 3, py + 1) || !S(px + 1, py - 5) || !S(px + 1, py + h + 3)) return false;
    if (px < 4 || py < 4 || px + w > W - 4 || py + h > H - 4) return false;
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const n = (py + y) * W + px + x;
        used[n] = 1;
        if (rows[y][x] !== '.') out[n] = D[rows[y][x]];
      }
    return true;
  };
  const pick = (kind, q) => STAMPS[kind][Math.floor(q * STAMPS[kind].length * 0.9999)];
  const has = (x, y) => set.has(`${x},${y}`);
  // vệt bánh xe: từng đoạn nối đuôi nhau dọc theo đường hẹp
  for (const [tx, ty] of tiles) {
    const run = (dx, dy) => {
      let n = 0;
      while (n < 7 && has(tx + dx * (n + 1), ty + dy * (n + 1))) n++;
      return n;
    };
    const u = run(0, -1), d = run(0, 1), l = run(-1, 0), r = run(1, 0);
    const horiz = u + d === 1 && l + r > 4, vert = l + r === 1 && u + d > 4;
    if (!horiz && !vert) continue;
    if ((horiz ? u : l) !== 0) continue; // mỗi mặt cắt tính một lần
    // rãnh mềm, lúc sâu lúc mất, lượn nhẹ: lòng sẫm, bờ dưới (hoặc phải) hắt sáng
    for (const side of [-6, 6])
      for (let a = 0; a < TILE; a++) {
        const along = (horiz ? tx : ty) * TILE + a;
        const deep = noise(along / 13, side + 40, seed + 31);
        if (deep < 0.42) continue;
        const b = ((horiz ? ty : tx) + 1) * TILE + side + Math.round((noise(along / 21, side, seed + 32) - 0.5) * 6);
        const rut = deep > 0.62 ? ['d', 's', 'd', 'l'] : ['d', 'd', 'l'];
        rut.forEach((c, i) => {
          const x = horiz ? along : b + i, y = horiz ? b + i : along;
          if (S(x, y) && S(x + 3, y + 3) && S(x - 3, y - 3)) (out[y * W + x] = D[c]), (used[y * W + x] = 1);
        });
      }
  }
  for (const [tx, ty] of tiles) {
    const rocky = noise(tx / 3.4, ty / 3.4, seed + 20);
    const order = rocky > 0.56 ? ['stone', 'mound', 'pebble', 'clod', 'pebble', 'crumb'] : rocky > 0.4 ? ['mound', 'dent', 'clod', 'crumb', 'pebble', 'clod'] : ['mound', 'crack', 'dent', 'clod', 'crumb', 'clod'];
    order.forEach((kind, i) => {
      const q = (s) => hash(tx * 11 + i, ty * 7 + s, seed + 40);
      if (q(0) > [0.72, 0.7, 0.7, 0.75, 0.6, 0.6][i]) return;
      stamp(pick(kind, q(1)), tx * TILE + Math.floor(q(2) * 13), ty * TILE + Math.floor(q(3) * 13), 1);
    });
    if (hash(tx, ty, seed + 41) < 0.07) stamp(pick('sprig', hash(tx, ty, seed + 42)), tx * TILE + 5, ty * TILE + 6, 1);
  }
  ctx.putImageData(img, 0, 0);
  tex.refresh();
  return tex.key;
}

// ============================================================
//  Mặt lát: sân đá làng ('cobble'), vỉa hè & sân bê tông ('slab'), đường nhựa ('asphalt').
//  Chỗ khuyết viên để trong suốt → lộ lớp đất ở dưới. Cỏ, rêu mọc theo kẽ.
// ============================================================
const PAVE = {
  cobble: { gap: rgba(78, 62, 54), lo: rgba(108, 96, 88), hi: rgba(196, 184, 166), t: [rgba(140, 126, 114), rgba(156, 142, 127), rgba(170, 156, 138), rgba(148, 128, 110)] },
  slab: { gap: rgba(66, 60, 56), lo: rgba(104, 98, 90), hi: rgba(182, 174, 158), t: [rgba(136, 129, 117), rgba(146, 139, 126), rgba(155, 148, 134), rgba(126, 119, 108)] },
  asphalt: { gap: rgba(40, 41, 46), lo: rgba(54, 56, 61), hi: rgba(112, 114, 116), t: [rgba(70, 72, 77), rgba(78, 80, 85), rgba(87, 89, 93)] },
};
const MOSS = [rgba(58, 92, 36), rgba(84, 124, 46), rgba(116, 158, 62)];
const WEED = [['..2..', '2.1.2', '.111.', '..0..'], ['.2.', '21.', '.12', '.0.'], ['2..2.', '.12.2', '.111.', '.00..'], ['.2', '1.', '01']];

export function makePaving(scene, style, mapId, mapW, mapH, set, maskOf, texKey) {
  const out0 = `pave_${style}_${mapId}`;
  for (const k of scene.textures.getTextureKeys()) if (k.startsWith('pave_') && !k.endsWith(`_${mapId}`)) scene.textures.remove(k);
  if (scene.textures.exists(out0)) return out0;
  const W = mapW * TILE, H = mapH * TILE;
  const seed = ([...mapId].reduce((a, c) => a * 31 + c.charCodeAt(0), 5) % 9973) + style.length;
  const P = PAVE[style];
  const im = scene.textures.get(texKey).getSourceImage();
  const c0 = document.createElement('canvas');
  c0.width = im.width, c0.height = im.height;
  const x0 = c0.getContext('2d', { willReadFrequently: true });
  x0.drawImage(im, 0, 0);
  const src = new Uint32Array(x0.getImageData(0, 0, im.width, im.height).data.buffer), sw = im.width, cols = sw / TILE;
  const tiles = [];
  const raw = new Uint8Array(W * H);
  for (const k of set) {
    const [tx, ty] = k.split(',').map(Number);
    if (tx < 0 || ty < 0 || tx >= mapW || ty >= mapH) continue;
    tiles.push([tx, ty]);
    const m = maskOf(tx, ty), sx = (m % cols) * TILE, sy = Math.floor(m / cols) * TILE;
    for (let y = 0; y < TILE; y++) for (let x = 0; x < TILE; x++) if (src[(sy + y) * sw + sx + x] >>> 24 > 127) raw[(ty * TILE + y) * W + tx * TILE + x] = 1;
  }
  const S = (x, y) => x < 0 || y < 0 || x >= W || y >= H || raw[y * W + x] === 1;
  const tex = scene.textures.createCanvas(out0, W, H);
  const ctx = tex.getContext();
  const img = ctx.createImageData(W, H);
  const out = new Uint32Array(img.data.buffer);
  const each = (fn) => {
    for (const [tx, ty] of tiles)
      for (let y = ty * TILE; y < (ty + 1) * TILE; y++) for (let x = tx * TILE; x < (tx + 1) * TILE; x++) if (raw[y * W + x]) fn(x, y, y * W + x);
  };

  if (style === 'cobble') {
    // Đá lát tay: mỗi viên một ô Voronoi dẹt, viên to nhỏ khác nhau
    const CW = 11, CH = 9;
    const site = (i, j) => [(i + 0.5 + (j & 1) * 0.5 + (hash(i, j, seed) - 0.5) * 0.62) * CW, (j + 0.5 + (hash(i, j, seed + 1) - 0.5) * 0.6) * CH];
    const cell = (x, y) => {
      const ci = Math.floor(x / CW), cj = Math.floor(y / CH);
      let d1 = 1e9, d2 = 1e9, bi = 0, bj = 0;
      for (let j = cj - 1; j <= cj + 1; j++)
        for (let i = ci - 2; i <= ci + 1; i++) {
          const [sx, sy] = site(i, j);
          const d = Math.hypot(x - sx, (y - sy) * 1.2);
          if (d < d1) (d2 = d1), (d1 = d), (bi = i), (bj = j);
          else if (d < d2) d2 = d;
        }
      return [bi, bj, d2 - d1];
    };
    const gone = new Map();
    const lost = (i, j) => {
      const k = i * 4096 + j;
      if (!gone.has(k)) {
        const [sx, sy] = site(i, j).map(Math.round);
        const edge = !S(sx - 8, sy) || !S(sx + 8, sy) || !S(sx, sy - 7) || !S(sx, sy + 7);
        gone.set(k, !S(sx, sy) || hash(i, j, seed + 2) < (edge ? 0.3 : 0.035));
      }
      return gone.get(k);
    };
    each((x, y, n) => {
      const [i, j, e] = cell(x, y);
      if (lost(i, j)) return; // khuyết viên → lộ đất
      const mossy = noise(x / 34, y / 26, seed + 3);
      if (e < 1.5) {
        out[n] = mossy > 0.6 ? MOSS[hash(x >> 1, y >> 1, seed + 4) < 0.5 ? 0 : 1] : P.gap;
        return;
      }
      const up = cell(x, y - 1), lf = cell(x - 1, y), dn = cell(x, y + 1), rt = cell(x + 1, y);
      out[n] = up[2] < 1.5 || lf[2] < 1.5 ? P.hi : dn[2] < 1.5 || rt[2] < 1.5 ? P.lo : P.t[Math.floor(hash(i, j, seed + 5) * 3.99)];
    });
    // viên có vết sứt / nứt
    for (const [tx, ty] of tiles) {
      if (hash(tx, ty, seed + 6) > 0.3) continue;
      let x = tx * TILE + 4 + Math.floor(hash(tx, ty, seed + 7) * 8), y = ty * TILE + 4 + Math.floor(hash(tx, ty, seed + 8) * 8);
      for (let k = 0; k < 4; k++, x += 1, y += hash(x, y, seed) < 0.5 ? 1 : 0) if (S(x, y) && P.t.includes(out[y * W + x])) out[y * W + x] = P.lo;
    }
  } else if (style === 'slab') {
    // Tấm bê tông 16x16 so le; tấm nứt, tấm lún, tấm vỡ góc, tấm mất hẳn
    const slab = (x, y) => {
      const j = Math.floor(y / TILE), ox = (j & 1) * 8;
      return [Math.floor((x + ox) / TILE), j, (x + ox) % TILE, y % TILE];
    };
    each((x, y, n) => {
      const [i, j, u, v] = slab(x, y);
      const q = hash(i, j, seed), r = hash(i, j, seed + 1);
      const weedy = noise(x / 40, y / 30, seed + 3);
      if (q < 0.03) return; // mất tấm
      if (q < 0.15) {
        // vỡ góc: cắt chéo một góc, mép lởm chởm
        const cu = r < 0.5 ? u : 15 - u, cv = r * 7.3 % 1 < 0.5 ? v : 15 - v, cutAt = 6 + Math.floor(hash(i, j, seed + 2) * 5) + (hash(x >> 1, y >> 1, seed + 9) < 0.5 ? 1 : 0);
        if (cu + cv < cutAt) return;
        if (cu + cv < cutAt + 1) return void (out[n] = P.gap);
      }
      if (u === 0 || v === 0) return void (out[n] = weedy > 0.6 && hash(x >> 1, y >> 1, seed + 4) < 0.7 ? MOSS[hash(x, y, seed + 5) < 0.6 ? 0 : 1] : P.gap);
      const sunk = q > 0.9;
      let c = u === 1 || v === 1 ? (sunk ? P.lo : P.hi) : u === 15 || v === 15 ? (sunk ? P.t[1] : P.lo) : sunk ? P.t[3] : P.t[Math.floor(r * 2.99)];
      if (c === P.hi && hash(x >> 2, y >> 2, seed + 6) < 0.3) c = P.t[2]; // cạnh mòn
      out[n] = c;
    });
    // vết nứt chạy qua nhiều tấm
    for (const [tx, ty] of tiles) {
      if (hash(tx, ty, seed + 10) > 0.13) continue;
      crackLine(tx * TILE + 8, ty * TILE + 2, 14 + Math.floor(hash(tx, ty, seed + 11) * 16), hash(tx, ty, seed + 12) * 6.28, P.gap, P.hi);
    }
  } else {
    // Đường nhựa: mảng màu lớn, miếng vá, vệt nứt dài, ổ gà lộ đá dăm, vạch sơn mòn
    const patch = (tx, ty) => hash(tx >> 1, ty, seed + 20) < 0.05;
    each((x, y, n) => {
      const v = noise(x / 27, y / 18, seed + 1) * 0.75 + noise(x / 7, y / 5, seed + 2) * 0.25;
      const tx = (x / TILE) | 0, ty = (y / TILE) | 0;
      let c = v < 0.38 ? P.t[0] : v > 0.64 ? P.t[2] : P.t[1];
      if (patch(tx, ty)) {
        const u = x % 32, w = y % TILE;
        c = u < 1 || w < 1 || u > 30 || w > 14 ? P.gap : P.lo;
      }
      // bó vỉa: viền sáng sứt mẻ, sát trong là rãnh nước sẫm
      if (!S(x, y - 1) || !S(x, y + 1) || !S(x - 1, y) || !S(x + 1, y)) c = hash(x >> 2, y >> 2, seed + 3) < 0.16 ? P.lo : rgba(186, 178, 158);
      else if (!S(x, y - 2) || !S(x, y + 2) || !S(x - 2, y) || !S(x + 2, y)) c = P.gap;
      else if (!S(x, y - 3) || !S(x - 3, y)) c = P.t[0];
      out[n] = c;
    });
    const has = (x, y) => set.has(`${x},${y}`);
    const paint = rgba(168, 156, 118), paint2 = rgba(132, 125, 102);
    for (const [tx, ty] of tiles) {
      const run = (dx, dy) => {
        let n = 0;
        while (n < 8 && has(tx + dx * (n + 1), ty + dy * (n + 1))) n++;
        return n;
      };
      const u = run(0, -1), d = run(0, 1), l = run(-1, 0), r = run(1, 0);
      // vạch giữa đường: nét đứt, mòn lỗ chỗ
      const horiz = u + d <= 3 && l + r > 5 && u === Math.floor((u + d) / 2), vert = l + r <= 3 && u + d > 5 && l === Math.floor((l + r) / 2);
      if (horiz !== vert && (horiz ? tx : ty) % 3 !== 0) {
        const odd = ((horiz ? u + d : l + r) + 1) % 2; // bề ngang lẻ: vạch nằm giữa ô, chẵn: ở mép ô
        const mid = (horiz ? ty : tx) * TILE + (odd ? 7 : 15);
        for (let a = 0; a < TILE; a++)
          for (let b = 0; b < 2; b++) {
            const x = horiz ? tx * TILE + a : mid + b, y = horiz ? mid + b : ty * TILE + a;
            const wear = noise(x / 3.2, y / 3.2, seed + 7);
            if (S(x, y) && wear > 0.42) out[y * W + x] = wear > 0.56 ? paint : paint2;
          }
      }
      const q = hash(tx, ty, seed + 8);
      if (q < 0.09) crackLine(tx * TILE + 6, ty * TILE + 6, 18 + Math.floor(q * 260), hash(tx, ty, seed + 9) * 6.28, P.gap, P.t[2]);
      else if (q < 0.125) {
        // ổ gà
        const cx = tx * TILE + 8, cy = ty * TILE + 8, rx = 5 + q * 25, ry = 3.4;
        for (let y = -6; y <= 6; y++)
          for (let x = -10; x <= 10; x++) {
            const e = (x / rx) ** 2 + (y / ry) ** 2 + (noise((cx + x) / 2.7, (cy + y) / 2.7, seed) - 0.5) * 0.7;
            if (e > 1.25 || !S(cx + x - 2, cy + y - 2) || !S(cx + x + 2, cy + y + 2)) continue;
            out[(cy + y) * W + cx + x] = e > 0.95 ? (y > 0 ? P.hi : P.gap) : hash((cx + x) >> 1, cy + y, seed + 13) < 0.2 ? rgba(138, 126, 112) : y < -1 ? rgba(66, 52, 46) : rgba(98, 78, 62);
          }
      }
    }
  }

  // Vệt nứt gãy khúc, có mép sáng và cỏ chen
  function crackLine(x, y, len, a, dark, light) {
    let fx = x, fy = y;
    for (let k = 0; k < len; k++) {
      if (k % 5 === 0) a += (hash(x + k, y, seed + 14) - 0.5) * 1.5;
      fx += Math.cos(a), fy += Math.sin(a) * 0.8;
      const px = Math.round(fx), py = Math.round(fy);
      if (!S(px - 3, py - 3) || !S(px + 3, py + 3)) return;
      const n = py * W + px;
      if (!out[n]) continue;
      out[n] = dark;
      if (out[n + W] && out[n + W] !== dark) out[n + W] = light;
      if (k % 9 === 4 && hash(px, py, seed + 15) < 0.4) weed(px - 2, py - 3);
    }
  }
  function weed(px, py) {
    const w = WEED[Math.floor(hash(px, py, seed + 16) * 3.99)];
    w.forEach((row, y) => [...row].forEach((c, x) => {
      if (c !== '.' && S(px + x, py + y) && px + x >= 0 && py + y >= 0 && px + x < W && py + y < H) out[(py + y) * W + px + x] = MOSS[+c];
    }));
  }
  // cỏ mọc ở kẽ, nhiều hơn sát mép
  if (style !== 'asphalt')
    for (const [tx, ty] of tiles) {
      const rim = !set.has(`${tx - 1},${ty}`) || !set.has(`${tx + 1},${ty}`) || !set.has(`${tx},${ty - 1}`) || !set.has(`${tx},${ty + 1}`);
      if (hash(tx, ty, seed + 17) < (rim ? 0.45 : style === 'slab' ? 0.2 : 0.09)) weed(tx * TILE + Math.floor(hash(tx, ty, seed + 18) * 11), ty * TILE + Math.floor(hash(tx, ty, seed + 19) * 11));
    }
  ctx.putImageData(img, 0, 0);
  tex.refresh();
  return out0;
}

// ============================================================
//  Nước nhiều lớp: bờ đất → cát ướt → nông xanh ngọc → sâu xanh thẫm, mép loang theo nét cọ.
//  Mặt nước do các vệt sáng (fx.glints) làm động; bờ vẽ lấn ra cỏ vài px.
// ============================================================
const WATER = {
  foam: rgba(214, 240, 226), sand: rgba(176, 150, 108), wet: rgba(122, 94, 72),
  t: [rgba(142, 206, 178), rgba(72, 176, 178), rgba(36, 140, 170), rgba(28, 104, 154), rgba(26, 74, 132), rgba(24, 54, 108)],
  bank: [rgba(40, 28, 40), rgba(70, 48, 44), rgba(100, 70, 54), rgba(136, 102, 70)],
};
const ICE = { foam: rgba(244, 250, 255), sand: rgba(214, 224, 234), wet: rgba(166, 178, 196), t: [rgba(214, 232, 242), rgba(190, 216, 234), rgba(168, 200, 224), rgba(148, 184, 214), rgba(132, 170, 204), rgba(118, 156, 194)], bank: [rgba(70, 60, 72), rgba(110, 98, 106), rgba(168, 166, 178), rgba(226, 232, 240)] };

export function makeWater(scene, mapId, mapW, mapH, set, winter) {
  const id = `water_${mapId}_${winter ? 'w' : 'n'}`;
  for (const k of scene.textures.getTextureKeys()) if (k.startsWith('water_') && k !== id) scene.textures.remove(k);
  if (scene.textures.exists(id)) return id;
  const W = mapW * TILE, H = mapH * TILE, seed = mapId.length * 131 + 7, C = winter ? ICE : WATER;
  const wet = (tx, ty) => set.has(`${Math.max(0, Math.min(mapW - 1, tx))},${Math.max(0, Math.min(mapH - 1, ty))}`); // hết bản đồ thì coi như nước kéo dài
  // Khoảng cách tới bờ (dương: trong nước) — chamfer hai lượt trên hình ao đã bo tròn
  const inw = new Uint8Array(W * H), near = new Uint8Array(mapW * mapH);
  for (const k of set) {
    const [x, y] = k.split(',').map(Number);
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) if (x + a >= 0 && y + b >= 0 && x + a < mapW && y + b < mapH) near[(y + b) * mapW + x + a] = 1;
  }
  const each = (fn) => {
    for (let ty = 0; ty < mapH; ty++) for (let tx = 0; tx < mapW; tx++) if (near[ty * mapW + tx]) for (let y = ty * TILE; y < (ty + 1) * TILE; y++) for (let x = tx * TILE; x < (tx + 1) * TILE; x++) fn(x, y, y * W + x);
  };
  each((x, y, n) => {
    // độ phủ nội suy giữa bốn tâm ô → góc ô tự bo tròn
    const fx = (x + 0.5) / TILE - 0.5, fy = (y + 0.5) / TILE - 0.5, i = Math.floor(fx), j = Math.floor(fy), u = fx - i, v = fy - j;
    const c = (wet(i, j) * (1 - u) + wet(i + 1, j) * u) * (1 - v) + (wet(i, j + 1) * (1 - u) + wet(i + 1, j + 1) * u) * v;
    inw[n] = c + (noise(x / 13, y / 11, seed) - 0.5) * 0.3 > 0.46 ? 1 : 0;
  });
  const chamfer = (ok) => {
    const d = new Float32Array(W * H).fill(99);
    for (let n = 0; n < W * H; n++) if (!ok(n)) d[n] = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const n = y * W + x;
      if (!d[n]) continue;
      if (x) d[n] = Math.min(d[n], d[n - 1] + 1);
      if (y) d[n] = Math.min(d[n], d[n - W] + 1, x ? d[n - W - 1] + 1.4 : 99, x < W - 1 ? d[n - W + 1] + 1.4 : 99);
    }
    for (let y = H - 1; y >= 0; y--) for (let x = W - 1; x >= 0; x--) {
      const n = y * W + x;
      if (!d[n]) continue;
      if (x < W - 1) d[n] = Math.min(d[n], d[n + 1] + 1);
      if (y < H - 1) d[n] = Math.min(d[n], d[n + W] + 1, x ? d[n + W - 1] + 1.4 : 99, x < W - 1 ? d[n + W + 1] + 1.4 : 99);
    }
    return d;
  };
  const din = chamfer((n) => inw[n]), dout = chamfer((n) => !inw[n]);
  const tex = scene.textures.createCanvas(id, W, H), ctx = tex.getContext(), img = ctx.createImageData(W, H), out = new Uint32Array(img.data.buffer);
  each((x, y, n) => {
    if (inw[n]) {
      // nét cọ nằm ngang: nhiễu kéo dài theo trục x, lệch nhẹ
      const brush = noise(x / 19, y / 5, seed + 1) - 0.5, big = noise(x / 46, y / 34, seed + 2) - 0.5;
      const topD = y >= 7 && inw[n - 7 * W] ? 0 : 1; // sát bờ trên: bóng của bờ đổ xuống nước
      const d = din[n] + brush * 9 + big * 12;
      if (din[n] < 1.5) return void (out[n] = topD ? C.bank[0] : C.foam);
      if (topD) return void (out[n] = y >= 4 && !inw[n - 4 * W] ? C.t[4] : C.t[3]);
      if (din[n] < 3 && brush > -0.12) return void (out[n] = C.sand);
      out[n] = d < 5 ? C.t[0] : d < 11 ? C.t[1] : d < 20 ? C.t[2] : d < 32 ? C.t[3] : d < 47 ? C.t[4] : C.t[5];
      if (din[n] > 8 && noise(x / 11, y / 2.2, seed + 3) > 0.8) out[n] = d < 11 ? C.t[0] : d < 20 ? C.t[1] : d < 32 ? C.t[2] : C.t[3]; // vệt sáng tĩnh
    } else {
      // bờ: phía trên là vách đất, ba phía kia là dải cát ướt lẫn đất, mép răng cưa
      const e = dout[n], w = 4.5 + (noise(x / 6, y / 6, seed + 4) - 0.5) * 6;
      if (e > w) return;
      let below = false;
      for (let k = 1; k < 8 && y + k < H; k++) if (inw[n + k * W]) { below = true; break; }
      if (below) out[n] = e < 1.5 ? C.bank[1] : noise(x / 3, y / 5, seed + 5) > 0.6 ? C.bank[1] : e > w - 1.4 ? C.bank[3] : C.bank[2];
      else out[n] = e < 2 ? C.wet : e > w - 1.2 ? C.bank[1] : noise(x / 5, y / 4, seed + 6) > 0.5 ? C.bank[3] : C.sand;
    }
  });
  // Đá ven bờ
  const px = (x, y, c) => x >= 0 && y >= 0 && x < W && y < H && (out[y * W + x] = c);
  const ST = [rgba(58, 60, 76), rgba(98, 102, 116), rgba(138, 144, 152), rgba(186, 192, 190)];
  for (const k of set) {
    const [tx, ty] = k.split(',').map(Number);
    const q = hash(tx, ty, seed + 7);
    if (q > 0.42) continue;
    const cx = tx * TILE + Math.floor(hash(tx, ty, seed + 8) * 16), cy = ty * TILE + Math.floor(hash(tx, ty, seed + 9) * 16), dd = din[cy * W + cx];
    if (!(dd > 0.5 && dd < 6)) continue;
    const rx = 2.5 + q * 7, ry = 1.8 + q * 4;
    for (let y = -6; y <= 6; y++) for (let x = -7; x <= 7; x++) {
      const e = (x / rx) ** 2 + (y / ry) ** 2;
      if (e > 1.35) continue;
      px(cx + x, cy + y, e > 0.95 ? (y > 0 ? C.t[3] : ST[0]) : y / ry + x / rx < -0.5 ? ST[3] : y / ry + (x / rx) * 0.4 > 0.35 ? ST[1] : ST[2]);
    }
  }
  ctx.putImageData(img, 0, 0);
  tex.refresh();
  return id;
}
