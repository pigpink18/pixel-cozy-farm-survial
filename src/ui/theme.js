// ============================================================
//  Giao diện kiểu Stardew: khung gỗ + nền giấy, nút gỗ, ô đồ chìm
//  Vẽ pixel art 16x16 bằng code rồi phóng to x3 bằng NineSlice cho nét.
// ============================================================

export const FONT = 'VT323, AshenGlyphs, monospace'; // AshenGlyphs: ký tự pixel VT323 không có (♥ ▶ ✓ →...)
export const UI_SCALE = 3;

// Bảng màu (lấy từ Farmer Pack)
export const C = {
  outline: '#3d3333',
  woodLight: '#de9f47',
  wood: '#a57855',
  woodDark: '#734c44',
  paper: '#fee1b8',
  paperDark: '#f2b888',
  gold: '#fdd179',
  grey: '#87857c',
  greyLight: '#bcad9f',
  ink: '#3d3333',
  muted: '#7a5859',
  title: '#a8562e',
  blue: '#40527a',
  green: '#44702d',
  red: '#b55945',
};

// Chữ trên nền giấy (tối) và chữ nổi trên bản đồ (sáng, có viền)
const LIGHT_TO_INK = {
  '#ffffff': C.ink, '#ffd34d': C.title, '#cfcfe0': C.muted, '#bfe3ff': C.blue, '#ffe9a8': C.ink,
  '#9be07a': C.green, '#ffb070': C.red, '#9be0ff': C.blue, '#aaaaaa': C.grey, '#e8e8e8': C.muted,
};
export const text = (size, color = '#ffffff') => ({
  fontFamily: FONT,
  fontSize: `${Math.round(size * 1.4)}px`,
  color: LIGHT_TO_INK[color] || color,
  padding: { top: 2, bottom: 2 },
});
export const textLight = (size, color = C.paper) => ({
  fontFamily: FONT,
  fontSize: `${Math.round(size * 1.4)}px`,
  color,
  stroke: C.outline,
  strokeThickness: 5,
  padding: { top: 2, bottom: 2 },
});

// ---------- Vẽ texture ----------
function paint(scene, key, size, colorAt) {
  if (scene.textures.exists(key)) return;
  const tex = scene.textures.createCanvas(key, size, size);
  const ctx = tex.getContext();
  for (let x = 0; x < size; x++)
    for (let y = 0; y < size; y++) {
      const c = colorAt(x, y, size - 1);
      if (!c) continue;
      ctx.fillStyle = c;
      ctx.fillRect(x, y, 1, 1);
    }
  tex.refresh();
}

// Gỗ óc chó & đồng: dùng chung cho mọi khung, nút, HUD
export const W = { line: '#1f1513', deep: '#33231f', dark: '#46312a', mid: '#6d4a3a', hi: '#a5765a', brass: '#c9943c', brassL: '#f4cf7c', brassD: '#8a5c26', paperShade: '#e6bf90' };
// Vát góc r bậc (góc tròn kiểu pixel)
const cut = (x, y, m, r) => Math.min(x, m - x) + Math.min(y, m - y) < r;
const corner = (x, y, m) => (x === 0 || x === m) && (y === 0 || y === m); // bo góc 1px

export function makeUiTextures(scene) {
  // Khung lớn: gỗ óc chó + nẹp đồng ở 4 góc, lòng giấy có bóng đổ sát mép
  paint(scene, 'ui_frame', 24, (x, y, m) => {
    if (cut(x, y, m, 2)) return null;
    const d = Math.min(x, y, m - x, m - y);
    const cx = Math.min(x, m - x), cy = Math.min(y, m - y);
    if (d === 0 || cut(x, y, m, 3)) return W.line;
    if (cx < 7 && cy < 7 && d < 4) {
      if (cx === 3 && cy === 3) return W.line; // đinh ốc
      return d === 1 ? W.brassL : d === 2 ? W.brass : W.brassD;
    }
    if (d === 1) return y === 1 || x === 1 ? W.hi : W.mid;
    if (d === 2) return W.mid;
    if (d === 3) return W.dark;
    if (d === 4) return W.line;
    if (y === 5 || x === 5) return W.paperShade;
    return C.paper;
  });
  // Gỗ óc chó đặc (thanh công cụ, nút tròn, bảng tên)
  paint(scene, 'ui_wood', 16, (x, y, m) => {
    if (cut(x, y, m, 1)) return null;
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return W.line;
    if (d === 1) return y === 1 ? W.hi : y === m - 1 ? W.deep : W.mid;
    return y % 5 === 0 && (x * 7 + y) % 11 > 2 ? W.deep : W.dark;
  });
  // Ô đồ chìm
  paint(scene, 'ui_slot', 16, (x, y, m) => {
    if (cut(x, y, m, 1)) return null;
    if (x === 0 || y === 0 || x === m || y === m) return W.deep;
    if (y === 1) return '#b98a5e';
    if (x === 1) return '#cfa274';
    if (y === m - 1) return '#f8dcae';
    return '#e8c190';
  });
  // Thanh đồ: khay thép cũ, ô chìm tối cho món đồ nổi lên
  paint(scene, 'ui_hbar', 24, (x, y, m) => {
    if (cut(x, y, m, 2)) return null;
    const d = Math.min(x, y, m - x, m - y), cx = Math.min(x, m - x), cy = Math.min(y, m - y);
    if (d === 0 || cut(x, y, m, 3)) return '#100c0c';
    if (cx >= 2 && cx <= 3 && cy >= 2 && cy <= 3) return cx === 2 && y < m / 2 ? '#d8b078' : '#7a5230'; // đinh tán
    if (d === 1) return y === 1 ? '#8a7866' : x === 1 ? '#6a5a4e' : '#30272a';
    if (d < 5) return cx < 6 && cy < 6 ? '#54443c' : '#463a38';
    return d === 5 ? '#1c1618' : '#2a2224';
  });
  paint(scene, 'ui_hslot', 16, (x, y, m) => {
    if (cut(x, y, m, 1)) return null;
    if (x === 0 || y === 0 || x === m || y === m) return y === m ? '#6e5c4e' : '#0e0a0b';
    if (y === 1 || x === 1) return '#18121a';
    return y > m - 3 ? '#453a3c' : y > m / 2 ? '#3a3034' : '#322a2e';
  });
  paint(scene, 'ui_hsel', 16, (x, y, m) => {
    if (cut(x, y, m, 1)) return null;
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return '#1a0c08';
    if (d === 1) return y < m / 2 ? '#ffe09a' : '#f0a848';
    return d === 2 ? '#c8642c' : null;
  });
  // Viền chọn vàng
  paint(scene, 'ui_sel', 16, (x, y, m) => {
    if (cut(x, y, m, 1)) return null;
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return W.line;
    if (d === 1) return '#fff0b0';
    if (d === 2) return '#f2b23c';
    return null;
  });
  // Nút: mặt phẳng, mép sáng trên, chân dày phía dưới
  const btn = (key, face, light, shadow) =>
    paint(scene, key, 16, (x, y, m) => {
      if (cut(x, y, m, 1)) return null;
      const d = Math.min(x, y, m - x, m - y);
      if (d === 0) return W.line;
      if (y === 1) return light;
      if (y >= m - 2) return shadow;
      return face;
    });
  btn('ui_btn', '#d99a3c', '#ffd98a', '#a5652a'); // vàng: đang chọn / nổi bật
  btn('ui_btn_green', '#6c9a40', '#a9cc68', '#44702d'); // xanh: đồng ý / mua / làm
  btn('ui_btn_brown', '#94694c', '#c0946c', '#664434'); // nâu: đóng / tab chưa chọn
  btn('ui_btn_off', '#b8a48c', '#cdbca4', '#93806c');
  btn('ui_btn_red', '#c4604c', '#eb9a80', '#8c3a30');
  btn('ui_btn_blue', '#5f7da0', '#96b0cc', '#3d5474');
  // Đồng xu tròn 12x12 (viền tối, mặt vàng, vệt sáng, ký hiệu ở giữa)
  if (!scene.textures.exists('ui_coin')) {
    const m = [
      '....oooo....',
      '..oo####oo..',
      '.o#wwyyyy#o.',
      '.o#wyyyyyy#o',
      'o#wyyddyyy#o',
      'o#yyydyyyy#o',
      'o#yyydyyyy#o',
      'o#yyddddyy#o',
      '.o#yyyyyy#o.',
      '.o##yyyy##o.',
      '..oo####oo..',
      '....oooo....',
    ];
    const col = { o: C.outline, '#': '#c98a2e', y: C.gold, w: '#fff4c8', d: '#c98a2e' };
    paint(scene, 'ui_coin', 12, (x, y) => col[m[y][x]] || null);
  }
  makeHudTextures(scene);
  // Dòng trong danh sách: thẻ giấy sẫm có mép sáng
  paint(scene, 'ui_row', 16, (x, y, m) => {
    if (cut(x, y, m, 1)) return null;
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return '#b98a5e';
    if (y === 1) return '#fbdcae';
    return '#f3cb9c';
  });
}

const BORDER = { ui_frame: 8 };

// NineSlice phóng to x3 (giữ pixel nét)
export function box(scene, key, x, y, w, h, border = 4) {
  const s = UI_SCALE;
  border = BORDER[key] || border;
  return scene.add.nineslice(x, y, key, undefined, Math.max(w / s, border * 2 + 1), Math.max(h / s, border * 2 + 1), border, border, border, border).setOrigin(0).setScale(s);
}

// Màu của nút → loại nút (ý nghĩa cố định: xanh = làm, vàng = đang chọn, nâu = đóng/lùi, đỏ = xoá)
const BTN = {
  0x5a8f3c: 'ui_btn_green', 0x3f7a3a: 'ui_btn_green',
  0xb5603a: 'ui_btn', 0xb07a2f: 'ui_btn', 0x8a6a2f: 'ui_btn',
  0x6b4a4a: 'ui_btn_brown', 0x45455a: 'ui_btn_brown', 0x3a3a4a: 'ui_btn_brown',
  0x8a3b3b: 'ui_btn_red', 0x46607a: 'ui_btn_blue', 0x5b4a7a: 'ui_btn_blue', 0x2e2729: 'ui_wood',
};
export const buttonKey = (color, disabled) => (disabled ? 'ui_btn_off' : BTN[color] || 'ui_btn');

// Tấm gỗ nhỏ của HUD vẽ bằng Graphics (rộng theo chữ, vẽ lại được): bậc pixel 2px
export function plate(g, x, y, w, h, a = 0.9) {
  x = Math.round(x), y = Math.round(y), w = Math.round(w), h = Math.round(h);
  g.fillStyle(0x1f1513, a).fillRect(x + 2, y, w - 4, h).fillRect(x, y + 2, 2, h - 4).fillRect(x + w - 2, y + 2, 2, h - 4);
  g.fillStyle(0x46312a, a).fillRect(x + 2, y + 2, w - 4, h - 4);
  g.fillStyle(0xa5765a, a * 0.8).fillRect(x + 4, y + 2, w - 8, 2);
  g.fillStyle(0x33231f, a).fillRect(x + 2, y + h - 4, w - 4, 2);
}

// ============================================================
//  HUD "tro tàn": tấm sắt cháy xém có đinh tán, giấy ghim, icon pixel
// ============================================================
export const ASH = { ink: '#141012', plate: '#2e2729', plateD: '#231d1f', edge: '#4a3f40', hi: '#7a6d68', rivet: '#9a8f86', rust: '#7a4128', ember: '#f08a4b', emberL: '#ffd27a', paper: '#d8c79f', paperD: '#a8956b', blood: '#c0392b' };

// Hình tự viền: fill(x,y) → màu | null; ô trống sát ô có màu → viền tối
function iconTex(scene, key, size, fill, line = ASH.ink) {
  if (scene.textures.exists(key)) return;
  const g = [];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) g[y * size + x] = fill(x, y) || null;
  paint(scene, key, size, (x, y) => {
    const c = g[y * size + x];
    if (c) return c;
    const near = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => {
      const nx = x + dx, ny = y + dy;
      return nx >= 0 && ny >= 0 && nx < size && ny < size && g[ny * size + nx];
    });
    return near ? line : null;
  });
}

function makeHudTextures(scene) {
  const rnd = (x, y) => ((x * 73856093) ^ (y * 19349663)) % 7;
  // Tấm sắt: viền đen, mép sáng trên-trái, gỉ sét mép dưới, 4 đinh tán ở góc
  paint(scene, 'hud_plate', 16, (x, y, m) => {
    if (corner(x, y, m)) return null;
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return ASH.ink;
    if ((x === 2 || x === m - 2) && (y === 2 || y === m - 2)) return ASH.rivet;
    if (d === 1) return x === 1 || y === 1 ? ASH.hi : ASH.plateD;
    if (d === 2 && y >= m - 2 && rnd(x, y) < 3) return ASH.rust;
    if (d === 2) return ASH.edge;
    return rnd(x, y) === 0 ? ASH.plateD : ASH.plate;
  });
  // Nút sắt (bấm được): như tấm sắt nhưng mép dưới dày hơn
  paint(scene, 'hud_btn', 16, (x, y, m) => {
    if (corner(x, y, m)) return null;
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return ASH.ink;
    if (y >= m - 2) return ASH.plateD;
    if (y === 1) return ASH.hi;
    if ((x === 2 || x === m - 2) && y === 3) return ASH.rivet;
    return ASH.edge;
  });
  // Giấy nhàu (ghi chú nhiệm vụ): mép ố vàng
  paint(scene, 'hud_note', 16, (x, y, m) => {
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return ASH.ink;
    if (d === 1) return ASH.paperD;
    if (d === 2 && rnd(x, y) < 2) return '#c4b288';
    return ASH.paper;
  });
  // Ô chân dung: nền tối, viền than hồng
  paint(scene, 'hud_well', 16, (x, y, m) => {
    const d = Math.min(x, y, m - x, m - y);
    if (d === 0) return ASH.ink;
    if (d === 1) return y > m / 2 ? ASH.ember : ASH.rust;
    return '#1d1719';
  });

  const inC = (x, y, cx, cy, r) => (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r;
  // Tim (máu)
  iconTex(scene, 'ic_heart', 12, (x, y) => {
    const u = (x + 0.5 - 6) / 5.2, v = -(y + 0.5 - 5.2) / 4.8;
    if ((u * u + v * v - 1) ** 3 - u * u * v ** 3 > 0) return null;
    return (x === 3 && y >= 3 && y <= 4) || (x === 4 && y === 3) ? '#ff9f8a' : ASH.blood;
  });
  // Đùi gà (no)
  iconTex(scene, 'ic_food', 12, (x, y) => {
    if (inC(x, y, 7, 4.5, 3.6)) return (x <= 6 && y <= 3) ? '#e09a5a' : '#b5653a';
    if (x + y >= 10 && x + y <= 11 && x >= 2 && x <= 5) return '#efe6c8';
    if ((x === 1 || x === 2) && (y === 9 || y === 10) && !(x === 2 && y === 9)) return '#efe6c8';
    return null;
  });
  // Mặt trời / trăng / mưa / tuyết
  iconTex(scene, 'ic_sun', 12, (x, y) => {
    if (inC(x, y, 6, 6, 2.8)) return x + y < 10 ? ASH.emberL : '#f0b040';
    const r = [[6, 0], [6, 11], [0, 6], [11, 6], [2, 2], [9, 2], [2, 9], [9, 9]];
    return r.some(([a, b]) => a === x && b === y) ? '#f0b040' : null;
  });
  iconTex(scene, 'ic_moon', 12, (x, y) => (inC(x, y, 6, 6, 4.5) && !inC(x, y, 8.2, 4.6, 3.8) ? '#e8e2c0' : null));
  iconTex(scene, 'ic_rain', 12, (x, y) => {
    if (inC(x, y, 4, 5, 2.3) || inC(x, y, 7, 3.8, 2.7) || inC(x, y, 9, 5.5, 1.8) || (y >= 5 && y <= 6 && x >= 3 && x <= 9)) return y < 4 ? '#e3e6ea' : '#a9afb6';
    return [[3, 9], [6, 10], [9, 9], [4, 11]].some(([a, b]) => a === x && b === y) ? '#6fa8dc' : null;
  });
  iconTex(scene, 'ic_snow', 12, (x, y) => {
    const dx = x - 5.5, dy = y - 5.5;
    if (Math.max(Math.abs(dx), Math.abs(dy)) > 5) return null;
    return Math.abs(dx) < 1 || Math.abs(dy) < 1 || Math.abs(Math.abs(dx) - Math.abs(dy)) < 0.6 ? '#eef6ff' : null;
  });
  iconTex(scene, 'ic_cloud', 12, (x, y) => {
    if (inC(x, y, 3.6, 6.6, 2.4) || inC(x, y, 6.6, 5, 3.1) || inC(x, y, 9.3, 6.9, 2.1) || (y >= 7 && y <= 8 && x >= 3 && x <= 9)) return y < 5 ? '#f0f2f5' : y < 7 ? '#cfd5db' : '#a3abb4';
    return null;
  });
  // Gió: ba vệt cuộn đuôi
  iconTex(scene, 'ic_wind', 12, (x, y) => {
    const on = (y === 4 && x <= 7) || (x === 8 && (y === 3 || y === 2)) || (x === 7 && y === 1) || (x === 6 && y === 2) ||
      (y === 6 && x >= 1 && x <= 9) || (x === 10 && (y === 5 || y === 4)) || (x === 9 && y === 3) ||
      (y === 8 && x >= 2 && x <= 6) || (x === 7 && (y === 9 || y === 10)) || (x === 6 && y === 11) || (x === 5 && y === 10);
    return on ? (y <= 4 ? '#eef6ff' : '#b9d3e4') : null;
  });
  // Sương: các dải ngang so le
  iconTex(scene, 'ic_fog', 12, (x, y) => {
    const row = { 2: [3, 9], 4: [1, 7], 5: [9, 11], 6: [0, 0], 7: [2, 10], 9: [0, 6], 10: [8, 10] }[y];
    return row && x >= row[0] && x <= row[1] ? (y < 5 ? '#eef1f3' : y < 8 ? '#cdd6da' : '#a5b2b9') : null;
  });
  // Đầu lâu (cảnh báo đêm)
  iconTex(scene, 'ic_skull', 12, (x, y) => {
    const head = inC(x, y, 6, 4.8, 4.2) || (y >= 7 && y <= 10 && x >= 3 && x <= 8);
    if (!head) return null;
    if ((x === 3 || x === 4 || x === 7 || x === 8) && (y === 4 || y === 5)) return ASH.ink;
    if ((x === 5 || x === 6) && y === 7) return ASH.ink;
    if ((x === 4 || x === 7) && y === 10) return ASH.ink;
    return '#e8e2c0';
  });
  // Đinh ghim
  iconTex(scene, 'ic_pin', 8, (x, y) => (inC(x, y, 4, 3, 2.4) ? (x < 4 && y < 3 ? '#ff8a7a' : ASH.blood) : x === 4 && y >= 5 && y <= 7 ? '#c4c9cf' : null));
  // Ba lô (túi đồ)
  iconTex(scene, 'ic_bag', 16, (x, y) => {
    if (y >= 1 && y <= 3 && (x === 6 || x === 9 || ((x === 7 || x === 8) && y === 1))) return '#434d2a';
    if (x < 3 || x > 12 || y < 4 || y > 14) return null;
    if ((x === 7 || x === 8) && y === 8) return '#fdd179';
    if (y <= 7) return y === 4 ? '#b8c47e' : '#94a364';
    if (x >= 5 && x <= 10 && y >= 10 && y <= 13) return y === 10 ? '#55613a' : '#434d2a';
    return x === 12 ? '#55613a' : '#6b7a45';
  });
  // Bánh răng (cài đặt)
  iconTex(scene, 'ic_gear', 16, (x, y) => {
    const dx = x + 0.5 - 8, dy = y + 0.5 - 8, r = Math.hypot(dx, dy), a = Math.atan2(dy, dx);
    if (r < 2.3) return null;
    if (r <= 5 || (r <= 7 && Math.cos(8 * a) > 0.1)) return dx + dy > 2 ? '#6f747a' : '#b8bdc3';
    return null;
  });
}
