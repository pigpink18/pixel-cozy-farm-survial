// ============================================================
//  Dựng nền hang / hẻm núi bằng cách vẽ từng điểm ảnh lên canvas:
//  vách đá cao có mép tròn sần, chân vách đổ bóng, sàn đất loang tự nhiên, hồ nước / dung nham.
//  Nhận lưới ô "đặc" bất kỳ nên dùng được cho cả hang ngẫu nhiên lẫn bãi mỏ cố định.
// ============================================================
import { TILE } from '../config.js';

const hex = (h) => [(h >> 16) & 255, (h >> 8) & 255, h & 255];
// Bảng màu: đá (tối → sáng), sàn (tối → sáng), nắp vách
export const ROCK = {
  quarry: { rock: [0x2e1a16, 0x4e2c20, 0x74432c, 0x9a5f3c, 0xbd8050], floor: [0x6d5138, 0x7c5d40, 0x8a6a49, 0x977653], top: [0x7a5636, 0x86603c, 0x926a43], grass: [0x4f5a2c, 0x5f6c33, 0x727d3c], road: [0x5d5148, 0x6b5e53, 0x786a5d, 0x85776a], face: 30 },
  mine: { rock: [0x1a100e, 0x35211a, 0x553625, 0x785035, 0x9c7049], floor: [0x46342a, 0x523d30, 0x5e4737, 0x6b523f], dark: 0x0b0706, face: 26 },
  ice: { rock: [0x101a2c, 0x20344e, 0x365474, 0x5a80a0, 0x9cc4d8], floor: [0x3c5268, 0x48627a, 0x56728a, 0x68869c], dark: 0x040810, face: 26, snow: 0xdcf0f8 },
  lava: { rock: [0x140809, 0x2c1416, 0x4a2220, 0x6c342a, 0x944c34], floor: [0x34201f, 0x402725, 0x4c2f2b, 0x593832], dark: 0x080303, face: 26 },
  crystal: { rock: [0x100c1c, 0x221a38, 0x382e56, 0x54487a, 0x7c6ea4], floor: [0x2c2840, 0x36314c, 0x413b59, 0x4e4768], dark: 0x05040c, face: 26 },
};
const LIQUID = {
  water: { c: [0x1c5a68, 0x24727e, 0x349094, 0x5cb4ac], edge: 0xa8dcc8 },
  lava: { c: [0xd8401c, 0xf06a20, 0xff9a34, 0xffd060], edge: 0x3a0e0a },
  ice: { c: [0x6ea8c4, 0x86bcd4, 0xa0d0e2, 0xc4e8f2], edge: 0xeafaff },
};

export function rand(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// Nhiễu mượt 0..1
export function noise(seed) {
  const h = (x, y) => {
    let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1442695041);
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
  };
  const f = (x, y) => {
    const X = Math.floor(x), Y = Math.floor(y);
    const u = (x - X) * (x - X) * (3 - 2 * (x - X)), v = (y - Y) * (y - Y) * (3 - 2 * (y - Y));
    return (h(X, Y) * (1 - u) + h(X + 1, Y) * u) * (1 - v) + (h(X, Y + 1) * (1 - u) + h(X + 1, Y + 1) * u) * v;
  };
  f.at = h;
  return f;
}

// o: { key, W, H (ô), wall(x,y), theme, seed, liquids: [{ kind, cx, cy, rx, ry }] (điểm ảnh), road(px,py) → khoảng cách tới mép đường (<0 là trong đường) }
export function renderRock(s, o) {
  const P = ROCK[o.theme], w = o.W * TILE, h = o.H * TILE;
  if (s.textures.exists(o.key)) s.textures.remove(o.key);
  const tex = s.textures.createCanvas(o.key, w, h);
  const im = tex.context.createImageData(w, h);
  const buf = new Uint32Array(im.data.buffer);
  const pack = ([r, g, b]) => (255 << 24) | (b << 16) | (g << 8) | r;
  const col = (c) => pack(hex(c));
  const mul = (v, k) => (255 << 24) | (((((v >> 16) & 255) * k) | 0) << 16) | (((((v >> 8) & 255) * k) | 0) << 8) | (((v & 255) * k) | 0);
  const R = rand(o.seed), N = noise(o.seed), N2 = noise(o.seed + 77);
  const cell = (x, y) => x < 0 || y < 0 || x >= o.W || y >= o.H || o.wall(x, y);

  // 1. Khối đặc với mép lượn
  const S = new Uint8Array(w * h);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const dx = (N(x / 13, y / 13) - 0.5) * 11, dy = (N2(x / 13, y / 13) - 0.5) * 7;
      S[y * w + x] = cell(Math.floor((x + dx) / TILE), Math.floor((y + dy) / TILE)) ? 1 : 0;
    }
  // 2. Tách mặt vách (nhìn thấy) và nắp vách: đo theo cột từ chân vách lên
  const FACE = P.face;
  const T = new Uint8Array(w * h), depth = new Uint8Array(w * h);
  for (let x = 0; x < w; x++) {
    let y = h - 1;
    while (y >= 0) {
      if (!S[y * w + x]) { y--; continue; }
      let y0 = y;
      while (y0 >= 0 && S[y0 * w + x]) y0--;
      const run = y - y0;
      const fh = y === h - 1 ? 0 : Math.max(0, Math.min(FACE + Math.round((N(x / 9, 5) - 0.5) * 6), run - 7));
      for (let k = 0; k < run; k++) {
        const p = (y - k) * w + x;
        if (k >= fh) T[p] = 1;
        else depth[p] = fh - k; // 1 = sát mép trên
      }
      y = y0;
    }
  }

  // 3. Sàn
  const fl = P.floor.map(col), rd = P.road?.map(col), gr = P.grass?.map(col);
  const q = (v, n) => Math.max(0, Math.min(n - 1, Math.floor(v * n)));
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const p = y * w + x;
      if (S[p]) continue;
      const g = N.at(x, y);
      const v = N(x / 34, y / 26) * 0.55 + N2(x / 9, y / 7) * 0.35 + g * 0.16 - 0.03;
      let c = fl[q(v * 1.15 - 0.08, fl.length)];
      if (P.grass) {
        const m = N(x / 40 + 9, y / 34 + 3) * 0.75 + N2(x / 6, y / 5) * 0.25;
        if (m > 0.69) c = gr[q((m - 0.69) * 5 + g * 0.35, 3)];
      }
      if (o.road) {
        const d = o.road(x, y) + (N(x / 10, y / 10) - 0.5) * 12;
        if (d < 0 || (d < 3 && g < 0.45)) c = rd[q(N2(x / 14, y / 5) * 0.6 + g * 0.35 + (d < -6 ? 0.12 : 0), 4)];
      }
      if (P.snow && N(x / 30 + 4, y / 24) + N2(x / 5, y / 5) * 0.18 > 0.8) c = g < 0.15 ? col(0xb8d8e8) : col(P.snow);
      buf[p] = c;
    }
  // đá dăm & vết nứt trên sàn
  const dot = (x, y, c) => x >= 0 && y >= 0 && x < w && y < h && !S[(y | 0) * w + (x | 0)] && (buf[(y | 0) * w + (x | 0)] = c);
  for (let i = 0; i < (w * h) / 420; i++) {
    const x = Math.floor(R() * w), y = Math.floor(R() * h), k = R();
    if (k < 0.72) {
      const a = 1 + Math.floor(R() * 3);
      for (let j = 0; j < a; j++) dot(x + j, y, col(P.rock[4])), dot(x + j, y + 1, col(P.rock[2])), dot(x + j, y + 2, col(P.rock[0]));
    } else {
      let cx = x, cy = y;
      for (let j = 0; j < 7 + R() * 9; j++) dot(cx, cy, col(P.rock[1])), (cx += R() < 0.7 ? 1 : 0), (cy += Math.floor(R() * 3) - 1);
    }
  }

  // 4. Hồ
  for (const L of o.liquids || []) {
    const Q = LIQUID[L.kind], lc = Q.c.map(col);
    for (let y = Math.max(0, (L.cy - L.ry * 1.5) | 0); y < Math.min(h, L.cy + L.ry * 1.5); y++)
      for (let x = Math.max(0, (L.cx - L.rx * 1.5) | 0); x < Math.min(w, L.cx + L.rx * 1.5); x++) {
        const p = y * w + x;
        if (S[p]) continue;
        const e = ((x - L.cx) / L.rx) ** 2 + ((y - L.cy) / L.ry) ** 2 + (N(x / 11, y / 11) - 0.5) * 0.6;
        const near = 3.2 / Math.min(L.rx, L.ry);
        if (e < 1) {
          const v = L.kind === 'water' ? 0.95 - (1 - e) * 1.3 + (N2(x / 12, y / 4) - 0.5) * 0.35 : N2(x / 12, y / 6) * 0.75 + (1 - e) * 0.25;
          buf[p] = lc[q(v, 4)];
        } else if (e < 1 + near) buf[p] = L.kind === 'lava' ? col(e < 1 + near * 0.5 ? 0xff7a28 : Q.edge) : col(Q.edge);
        else if (e < 1 + near * 3.4) buf[p] = L.kind === 'lava' ? mul(buf[p], 0.55) : mul(buf[p], 0.78);
      }
  }

  // Một cục đá tròn cạnh có khối sáng tối
  const ramp = P.rock.map(col);
  const lump = (cx, cy, r, bias, ok) => {
    const sq = 0.8 + R() * 0.35, ang = (R() - 0.5) * 0.8, ca = Math.cos(ang), sa = Math.sin(ang);
    for (let y = Math.max(0, Math.floor(cy - r)); y <= Math.min(h - 1, cy + r); y++)
      for (let x = Math.max(0, Math.floor(cx - r)); x <= Math.min(w - 1, cx + r); x++) {
        const u = ((x - cx) * ca + (y - cy) * sa) / r, v = (-(x - cx) * sa + (y - cy) * ca) / (r * sq);
        const a = Math.abs(u), b = Math.abs(v);
        const d = Math.max(a, b, (a + b) * 0.74); // bát giác: đá có cạnh, không tròn như bi
        if (d > 1) continue;
        const p = y * w + x;
        if (!ok(p)) continue;
        const l = d > 0.88 ? 0 : v < -0.45 ? 4 : v < 0.1 ? (u < 0.25 ? 3 : 2) : u < -0.1 ? 2 : 1;
        buf[p] = ramp[Math.max(0, Math.min(4, l + (l ? bias : 0)))];
      }
  };
  // 5. Mặt vách: xếp đá từ trên xuống, càng thấp càng tối
  for (let p = 0; p < w * h; p++) if (S[p] && !T[p]) buf[p] = ramp[0];
  for (let y = 0; y < h; y += 6)
    for (let x = ((y / 6) % 2) * 4; x < w; x += 9) {
      const cx = x + (R() - 0.5) * 5, cy = y + (R() - 0.5) * 4, p = Math.min(h - 1, Math.max(0, cy | 0)) * w + Math.min(w - 1, Math.max(0, cx | 0));
      if (!S[p] || T[p]) continue;
      const k = depth[p] / FACE;
      lump(cx, cy, 4.5 + R() * 2.6, k > 0.72 ? -2 : k > 0.3 ? -1 : 0, (z) => S[z] && !T[z]);
    }
  // 6. Nắp vách: hang thì tối dần vào trong, mỏ lộ thiên thì đất + cỏ
  const D = new Uint8Array(w * h).fill(99);
  for (let p = 0; p < w * h; p++) if (!T[p]) D[p] = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = y * w + x; if (D[p]) D[p] = Math.min(D[p], x ? D[p - 1] + 1 : 99, y ? D[p - w] + 1 : 99); }
  for (let y = h - 1; y >= 0; y--) for (let x = w - 1; x >= 0; x--) { const p = y * w + x; if (D[p]) D[p] = Math.min(D[p], x < w - 1 ? D[p + 1] + 1 : 99, y < h - 1 ? D[p + w] + 1 : 99); }
  const dark = P.dark !== undefined ? hex(P.dark) : null, mid = hex(P.rock[1]);
  const tp = P.top?.map(col);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const p = y * w + x;
      if (!T[p]) continue;
      const g = N.at(x, y);
      if (dark) {
        const t = Math.min(1, Math.floor((D[p] + (g - 0.5) * 5) / 5) / 4);
        buf[p] = pack(mid.map((m, i) => (m * 0.62 * (1 - t) + dark[i] * t) | 0));
      } else {
        const m = N(x / 26, y / 22) * 0.7 + N2(x / 6, y / 5) * 0.3 + Math.min(0.12, D[p] / 260);
        buf[p] = m > 0.5 ? gr[q((m - 0.5) * 3 + g * 0.4, 3)] : tp[q(m * 1.4 + g * 0.2 - 0.05, 3)];
      }
    }
  // 7. Gờ đá quanh nắp vách
  const rim = [];
  const cellR = new Map();
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      if (D[y * w + x] !== 3) continue;
      const kx = x >> 3, ky = y >> 3;
      let clash = false;
      for (let a = -1; a <= 1 && !clash; a++) for (let b = -1; b <= 1 && !clash; b++) for (const [i, j] of cellR.get((ky + b) * 4096 + kx + a) || []) if ((i - x) ** 2 + (j - y) ** 2 < 42) { clash = true; break; }
      if (clash) continue;
      const k = ky * 4096 + kx;
      cellR.has(k) ? cellR.get(k).push([x, y]) : cellR.set(k, [[x, y]]);
      rim.push([x, y]);
    }
  for (const [x, y] of rim) lump(x, y, 4.6 + R() * 1.7, 0, (z) => T[z] || S[z]);
  // 8. Viền tối + bóng đổ xuống sàn
  const line = col(P.dark ?? 0x1c0f0d);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const p = y * w + x;
      if (S[p]) {
        if ((x && !S[p - 1]) || (x < w - 1 && !S[p + 1]) || (y && !S[p - w]) || (y < h - 1 && !S[p + w])) buf[p] = line;
        continue;
      }
      let up = 0;
      for (let k = 1; k <= 10; k++) if (y >= k && S[p - k * w]) { up = k; break; }
      if (up) buf[p] = mul(buf[p], up < 4 ? 0.52 : up < 8 ? 0.7 : 0.86);
      else if (x >= 1 && (S[p - 1] || (x >= 3 && S[p - 3]))) buf[p] = mul(buf[p], 0.72);
    }
  tex.context.putImageData(im, 0, 0);
  tex.refresh();
  return s.add.image(0, 0, o.key).setOrigin(0).setDepth(-995);
}

// Xoá ô lẻ, lấp chỗ không đi tới được từ (sx, sy)
export function tidyGrid(wall, W, H, sx, sy) {
  const at = (x, y) => x < 0 || y < 0 || x >= W || y >= H || wall[y][x];
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) if (wall[y][x] && !at(x - 1, y) && !at(x + 1, y) && !at(x, y - 1) && !at(x, y + 1)) wall[y][x] = false;
  const seen = new Set([`${sx},${sy}`]), q = [[sx, sy]];
  while (q.length) {
    const [x, y] = q.pop();
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const k = `${x + a},${y + b}`;
      if (seen.has(k) || at(x + a, y + b)) continue;
      seen.add(k), q.push([x + a, y + b]);
    }
  }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!seen.has(`${x},${y}`)) wall[y][x] = true;
  return wall;
}

// Vật cản: gộp các ô đặc liền nhau theo hàng cho nhẹ
export function gridWalls(s, isWall, W, H) {
  for (let y = 0; y < H; y++) {
    let x0 = null;
    for (let x = 0; x <= W; x++) {
      const w = x < W && isWall(x, y);
      if (w) s.blocked.add(`${x},${y}`);
      if (w && x0 === null) x0 = x;
      if (!w && x0 !== null) {
        s.addWall(x0 * TILE, y * TILE, (x - x0) * TILE, TILE);
        x0 = null;
      }
    }
  }
}
