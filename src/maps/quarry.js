// ============================================================
//  Bãi phế liệu (phía đông trại) — mỏ lộ thiên cũ trong hẻm núi: vách đá, đường ray, tháp tời, hồ nước mỏ,
//  mạch quặng (đồng, sắt, vàng) lộ ra mỗi ngày, bãi xác xe, hang sói, cửa xuống hầm mỏ sâu
// ============================================================
import { TILE, ITEMS } from '../config.js';
import { state, bus, changed, toast, sfx, addItem, count, xp, toolLv, bagHasRoom, useEnergy } from '../state.js';
import { energyCost, bonusChance } from '../skills.js';
import { unlocked, needLevel, earnCoins } from '../hayday.js';
import { mineEntryChoices, MINE_SPAWN } from './mine.js';
import { renderRock, tidyGrid, gridWalls, noise, rand } from './rock.js';
import Combat from '../combat.js';
import { nightFactor } from '../fx.js';

const key = (x, y) => `${x},${y}`;

export const QUARRY = {
  w: 64,
  h: 40,
  fromVillage: { x: 2, y: 14 },
  exit: [{ x: 0, y: 14 }, { x: 0, y: 15 }],
  toVillage: { x: 60, y: 14 },
  cave: { x: 36, y: 5 }, // 3 ô trước cửa hầm mỏ
  caveFront: { x: 38, y: 7 },
  anvil: { x: 7, y: 6 },
  cart: { x: 11, y: 6 },
  // Đường đất nện (không mọc quặng): từ cổng vào tới cửa hầm, sân xưởng
  paths: [[1, 14, 38, 15], [36, 6, 38, 15], [3, 7, 13, 13]],
  lair: [48, 12, 61, 22], // lãnh địa bầy sói
};
// Mỏm đá giữa hẻm [x, y, bán kính ngang, dọc] & hồ nước mỏ (điểm ảnh)
const CRAGS = [[20, 7, 3.4, 2.3], [29, 21, 4.2, 2.4], [9, 21, 3.4, 2.2], [45, 22, 2.8, 3], [51, 8.5, 3.4, 2], [54, 29, 4.2, 2.4], [18, 31, 4.6, 2.4], [43, 33, 2.6, 2]];
const LAKE = { kind: 'water', cx: 33 * TILE, cy: 30.5 * TILE, rx: 80, ry: 44 };
let GRID = null;
function grid() {
  if (GRID) return GRID;
  const { w, h } = QUARRY, N = noise(41);
  const wall = Array.from({ length: h }, () => Array(w).fill(false));
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const n = N(x / 4.5, y / 4.5);
      let top = 3 + Math.round(n * 1.6);
      if (x >= 33 && x <= 41) top = 5; // vách thẳng để đục cửa hầm
      if (x >= 55 && x <= 60) top = 4; // hang sói
      if (x >= 2 && x <= 13) top = 4;
      const left = y >= 13 && y <= 16 ? 0 : 1 + Math.round(n * 2);
      wall[y][x] = y <= top || y >= h - 2 - Math.round(n * 2) || x < left || x >= w - 2 - Math.round(n * 2.4) || CRAGS.some(([cx, cy, rx, ry]) => ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + (n - 0.5) * 0.9 < 1);
    }
  return (GRID = tidyGrid(wall, w, h, 3, 14));
}

// Yêu cầu cuốc chim & độ cứng
const NODES = {
  stone: { name: 'Tảng đá', hp: 2, lv: 1 },
  ore_copper: { name: 'Mạch quặng đồng', hp: 3, lv: 1 },
  ore_iron: { name: 'Mạch quặng sắt', hp: 5, lv: 2 },
  ore_gold: { name: 'Mạch quặng vàng', hp: 7, lv: 3 },
  geode: { name: 'Hộp khoá quân dụng', hp: 3, lv: 1 },
  boulder: { name: 'Tảng đá lớn', hp: 10, lv: 2 },
};
const TIER = ['', 'thường', 'đồng', 'sắt', 'vàng'];

// Mở hốc đá: [vật phẩm, số lượng tối thiểu, tối đa, tỉ lệ]
export const GEODE_LOOT = {
  geode: [['ore_copper', 3, 6, 30], ['ore_iron', 2, 4, 22], ['gem_purple', 1, 1, 15], ['gem_green', 1, 1, 12], ['stone', 5, 8, 11], ['ore_gold', 1, 2, 10]],
  geode_ice: [['ore_iron', 3, 5, 25], ['gem_green', 1, 1, 22], ['ore_gold', 2, 3, 20], ['gem_yellow', 1, 1, 18], ['gem_purple', 1, 2, 15]],
  geode_fire: [['ore_gold', 3, 5, 35], ['gem_red', 1, 1, 25], ['gem_yellow', 1, 1, 20], ['bar_gold', 1, 1, 10], ['gem_green', 1, 2, 10]],
};
export const GEODE_PRICE = 25;

const inRect = (x, y, [x0, y0, x1, y1], pad = 0) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad;

export function buildQuarry(s) {
  const Q = QUARRY, T = TILE;
  const wall = grid();
  const isWall = (x, y) => x < 0 || y < 0 || x >= Q.w || y >= Q.h || wall[y][x];
  const r = rand(99);
  const img = (px, py, f, d = py, tex = 'mine') => s.add.image(Math.round(px), Math.round(py), tex, f).setOrigin(0.5, 1).setDepth(d);
  const flat = (x, y, f) => s.add.image(x * T, y * T, 'mine', f).setOrigin(0).setDepth(-980);
  // khoảng cách tới đường đất nện (âm = trong đường)
  const road = (px, py) => {
    let best = 99;
    for (const [x0, y0, x1, y1] of Q.paths) {
      const dx = Math.max(x0 * T - px, px - (x1 + 1) * T), dy = Math.max(y0 * T - py, py - (y1 + 1) * T);
      best = Math.min(best, dx > 0 && dy > 0 ? Math.hypot(dx, dy) : Math.max(dx, dy));
    }
    return best;
  };
  renderRock(s, { key: 'quarry_bg', W: Q.w, H: Q.h, wall: isWall, theme: 'quarry', seed: 41, liquids: [LAKE], road });
  gridWalls(s, isWall, Q.w, Q.h);
  for (const e of Q.exit) s.exits.set(key(e.x, e.y), { map: 'village', spawn: Q.toVillage });

  // Vật chắn đường: x, y = ô trái-dưới; w = số ô
  const solid = (x, y, w = 1) => {
    s.addWall(x * T + 1, y * T + 4, w * T - 2, 11, false);
    for (let i = 0; i < w; i++) s.blocked.add(key(x + i, y));
  };
  const free = (x, y, w = 1) => {
    for (let i = 0; i < w; i++) if (isWall(x + i, y) || s.blocked.has(key(x + i, y)) || Q.paths.some((p) => inRect(x + i, y, p))) return false;
    return true;
  };
  const put = (f, x, y, w = 1, tex = 'mine') => {
    if (!free(x, y, w)) return null;
    const o = img(x * T + (w * T) / 2, (y + 1) * T, f, (y + 1) * T, tex);
    s.fx.shadow(o.x, o.y - 1, Math.min(o.width, w * T + 4));
    solid(x, y, w);
    return o;
  };

  // Hồ nước mỏ: chặn lối đi, lấp lánh
  for (let y = 0; y < Q.h; y++)
    for (let x = 0; x < Q.w; x++) if (((x * T + 8 - LAKE.cx) / LAKE.rx) ** 2 + ((y * T + 8 - LAKE.cy) / LAKE.ry) ** 2 < 1.02 && !isWall(x, y)) s.addWall(x * T, y * T, T, T);
  for (let i = 0; i < 12; i++) {
    const a = r() * 6.28, d = Math.sqrt(r()) * 0.75;
    const g = s.add.rectangle(Math.round(LAKE.cx + Math.cos(a) * d * LAKE.rx), Math.round(LAKE.cy + Math.sin(a) * d * LAKE.ry), 4 + Math.floor(r() * 5), 1, 0xd8fff0).setAlpha(0).setDepth(-985);
    s.tweens.add({ targets: g, alpha: 0.7, x: g.x + 4, duration: 1100 + r() * 900, delay: r() * 2500, yoyo: true, repeat: -1, repeatDelay: 600 + r() * 1500 });
  }

  // Đường ray: cổng → cua → cửa hầm, và nhánh chở than phía đông
  for (let x = 0; x < 36; x++) flat(x, 15, 'rail_h');
  flat(36, 14, 'rail_c');
  for (let y = 6; y < 14; y++) flat(37, y, 'rail_v');
  for (let x = 40; x < 48; x++) flat(x, 13, 'rail_h');

  // Cửa hầm mỏ
  const c = Q.cave, gx = 37 * T + 8;
  const portal = img(gx, (c.y + 1) * T + 2, 'portal', (c.y + 1) * T);
  s.fx.light(portal.x, portal.y - 30, 34);
  s.add.image(gx, portal.y - 6, 'fx_glow').setDisplaySize(52, 34).setTint(0xffb050).setBlendMode('ADD').setAlpha(0.35).setDepth(portal.depth + 1);
  s.add.text(gx, portal.y - 56, 'Hầm mỏ sâu', { fontFamily: 'VT323, AshenGlyphs, monospace', fontSize: '40px', color: '#fdd179', stroke: '#3d3333', strokeThickness: 8 }).setScale(s.txtK).setOrigin(0.5).setDepth(9000);
  for (let x = c.x; x < c.x + 3; x++) s.statics.set(key(x, c.y), () => caveAction(s));

  // Tháp tời + kho bên cửa hầm
  put('headframe', 41, 10, 4);
  put('cart_coal', 45, 13, 2);
  put('stopper', 47, 13);
  put('coal', 40, 7, 2), put('crate_coal', 42, 7), put('crate', 43, 7), put('crate', 34, 7), put('coal', 32, 7, 2);
  put('cart', 33, 12, 2), put('grind', 31, 12, 2);
  for (const [x, y] of [[5, 13], [16, 13], [27, 13], [34, 13], [40, 11]]) {
    if (isWall(x, y) || s.blocked.has(key(x, y))) continue;
    const l = img(x * T + 8, (y + 1) * T, 'lamp_post');
    s.fx.light(l.x + 4, l.y - 22, 38);
    solid(x, y);
  }

  // Sân xưởng: lò luyện, bàn phá khoá, xe thu mua
  s.add.sprite(4 * T + 8, 7 * T, 'mine', 'smelter0').setOrigin(0.5, 1).setDepth(7 * T).play('smelter');
  solid(3, 6, 3);
  s.fx.light(4 * T + 8, 7 * T - 16, 40);
  const smoke = () => {
    const o = s.add.image(4 * T + 8, 3 * T + 4, 'fx_dust').setDepth(9000).setTint(0x6a625c).setAlpha(0.5).setScale(1.2);
    s.tweens.add({ targets: o, y: o.y - 34, x: o.x + 10 + Math.random() * 8, scale: 3.2, alpha: 0, duration: 2600, onComplete: () => o.destroy() });
  };
  if (s.textures.exists('fx_dust')) s.time.addEvent({ delay: 520, loop: true, callback: smoke });
  for (let x = 3; x < 6; x++) s.statics.set(key(x, 6), () => ({ act: false, label: 'Lò luyện — mang quặng về bàn chế tạo để nấu thành thỏi' }));

  const a = Q.anvil;
  img(a.x * T + 16, (a.y + 1) * T, 'anvil');
  s.fx.shadow(a.x * T + 16, (a.y + 1) * T - 1, 30);
  solid(a.x, a.y, 2);
  for (const x of [a.x, a.x + 1]) s.statics.set(key(x, a.y), () => ({ label: 'Bàn phá khoá', run: () => bus.emit('panel', geodePanel) }));
  sign(s, a.x + 2, a.y, 'Phá hộp khoá');

  const ct = Q.cart;
  img(ct.x * T + 16, (ct.y + 1) * T, 'cart_ore');
  s.fx.shadow(ct.x * T + 16, (ct.y + 1) * T - 1, 30);
  solid(ct.x, ct.y, 2);
  for (const x of [ct.x, ct.x + 1]) s.statics.set(key(x, ct.y), () => ({ label: 'Xe thu mua quặng & phế liệu', run: () => bus.emit('panel', mineralPanel) }));
  put('crate', 14, 6), put('crate_coal', 14, 7);

  // Khu xác xe & thùng phuy (phía nam)
  for (const [x, y, f, w] of [[23, 26, 'bus', 4], [38, 25, 'car_orange', 3], [4, 28, 'truck', 4], [48, 35, 'bus', 4], [8, 34, 'van_green', 3], [25, 34, 'scrap_blue', 3], [29, 9, 'van_blue', 3], [14, 18, 'scrap_red', 3], [12, 25, 'flip_orange', 3], [38, 36, 'carv_yellow', 3]]) {
    const o = put(f, x, y, w, 'pa');
    if (o && o.height > 30) for (let i = 0; i < w; i++) s.blocked.add(key(x + i, y - 1));
  }
  const small = ['barrel_rust_red_1', 'barrel_rust_blue_2', 'tire_1', 'pallet_1', 'refrigerator', 'washing_machine', 'trash_bag_1', 'barrel_rust_red_2', 'tire_2_grass_bleak_yellow', 'shopping_cart'];
  for (const [i, [x, y]] of [[27, 26], [22, 27], [15, 25], [8, 28], [11, 35], [37, 26], [41, 25], [13, 19], [3, 20], [28, 35], [24, 35], [17, 18], [52, 36], [47, 36], [32, 10], [12, 34]].entries()) put(small[i % small.length], x, y, 1, 'pa');

  // Đá nhọn & cỏ dưới chân vách, đá vụn
  for (let i = 0, n = 0; i < 700 && n < 30; i++) {
    const x = 2 + Math.floor(r() * (Q.w - 4)), y = 5 + Math.floor(r() * (Q.h - 8));
    if (!free(x, y) || road(x * T + 8, y * T + 8) < 20 || !(isWall(x - 1, y) || isWall(x + 1, y) || isWall(x, y + 1))) continue;
    if (inRect(x, y, [32, 4, 47, 14]) || inRect(x, y, [1, 4, 15, 14])) continue;
    n++;
    put(['cliff_mid', 'cliff_tall', 'cliff_mid', 'rock2'][Math.floor(r() * 4)], x, y).setFlipX(r() < 0.5);
  }

  // Hang sói: xương vương vãi trước cửa hang
  const dx = 57 * T + 8, dy = 5 * T + 3;
  img(dx, dy, 'den', dy - 2);
  for (const [f, x, y] of [['ribs', 54, 9], ['skull', 58, 8], ['bone', 56, 7.5], ['bone', 60, 11], ['skull', 52, 15], ['ribs', 59, 16], ['bone', 55, 18], ['bone', 50, 13]]) if (!isWall(x, Math.floor(y))) s.add.image(x * T + 8, y * T + 8, 'mine', f).setDepth(-970);
  for (let i = 0; i < 5; i++) s.add.image((51 + r() * 9) * T, (8 + r() * 11) * T, 'surv', `blood${i % 2}`).setDepth(-972).setAlpha(0.55);
  sign(s, 46, 15, 'Coi chừng thú dữ!');

  // Đá & quặng (mọc lại mỗi ngày)
  s.quarrySprites = new Map();
  spawnNodes(s);
  for (const k of Object.keys(state.quarry.nodes)) renderNode(s, k);
  if (!state.quarryVisited) {
    state.quarryVisited = true;
    toast('Bãi phế liệu — mỏ lộ thiên cũ. Mạch quặng lộ ra mỗi sáng, coi chừng bầy sói phía đông!');
  }
  spawnBeasts(s, isWall);
}

function sign(s, x, y, text) {
  s.add.image(x * TILE + 8, (y + 1) * TILE, 'flora', 'sign').setOrigin(0.5, 1).setDepth((y + 1) * TILE);
  s.add.text(x * TILE + 8, y * TILE - 2, text, { fontFamily: 'VT323, AshenGlyphs, monospace', fontSize: '32px', color: '#fee1b8', stroke: '#3d3333', strokeThickness: 7 }).setScale(s.txtK).setOrigin(0.5, 1).setDepth(9000);
}

// Thú nhiễm bệnh: ban ngày chuột ở bãi xe, bầy sói phía đông; ban đêm thêm dơi bay ra từ hầm và sói đi hoang.
// Con nào đã hạ thì tới sáng mai mới có lại (state.quarry.hunt).
function spawnBeasts(s, isWall) {
  s.combat = new Combat(s, null);
  const night = nightFactor() > 0.4;
  const list = [['rat', 24, 28], ['wolf', 56, 14], ['rat', 12, 27], ['wolf', 53, 17], ['wolf', 58, 18]];
  if (night) list.push(['bat', 38, 9], ['bat', 34, 10], ['bat', 42, 15], ['wolf', 30, 26], ['wolf', 22, 20], ['rat', 28, 11]);
  if (toolLv('pickaxe') >= 3) list.push(['bear', 57, 24]);
  const p = s.spawnAt || Q0;
  for (const [type, x, y] of list.slice(state.quarry.hunt || 0)) {
    for (let i = 0; i < 40; i++) {
      const tx = x + Math.round((Math.random() - 0.5) * (4 + i / 2)), ty = y + Math.round((Math.random() - 0.5) * (4 + i / 2));
      if (isWall(tx, ty) || s.blocked.has(key(tx, ty)) || Math.hypot(tx - p.x, ty - p.y) < 9) continue;
      s.combat.spawnZombie(type, tx, ty);
      break;
    }
  }
}
const Q0 = { x: 2, y: 14 };

// Ô trống để mọc quặng
function freeTile(s, x, y) {
  const Q = QUARRY;
  if (x < 2 || x > Q.w - 3 || y < 5 || y > Q.h - 3) return false;
  if (Q.paths.some((p) => inRect(x, y, p))) return false;
  if (inRect(x, y, [Q.cave.x - 1, Q.cave.y - 3, Q.cave.x + 3, Q.cave.y + 2])) return false;
  if (inRect(x, y, [39, 12, 48, 14])) return false; // nhánh ray chở than
  return !s.blocked.has(key(x, y));
}

// Quặng mọc thành mạch dọc chân vách: giữa mạch là quặng, rìa là đá
function spawnNodes(s) {
  const dayKey = `${state.year}-${state.season}-${state.day}`;
  state.quarry = state.quarry || { day: null, nodes: {} };
  if (state.quarry.day === dayKey && state.quarry.v === 3) return;
  state.quarry.day = dayKey;
  state.quarry.v = 3; // v3: bản đồ mỏ lộ thiên
  state.quarry.hunt = 0;
  const nodes = (state.quarry.nodes = {});
  const wall = grid();
  const taken = new Set();
  const can = (x, y) => freeTile(s, x, y) && !taken.has(key(x, y));
  const add = (x, y, type) => ((nodes[key(x, y)] = { type, hp: NODES[type].hp }), taken.add(key(x, y)));
  const hugs = (x, y) => [[0, -1], [1, 0], [-1, 0], [0, 1]].some(([a, b]) => wall[y + b]?.[x + a]);
  let n = 0;
  const veins = [];
  for (let tries = 0; veins.length < 19 && tries < 2500; tries++) {
    const x = 2 + Math.floor(Math.random() * (QUARRY.w - 4)), y = 5 + Math.floor(Math.random() * (QUARRY.h - 8));
    if (!can(x, y) || !hugs(x, y) || veins.some(([a, b]) => Math.hypot(a - x, b - y) < 6)) continue;
    veins.push([x, y]);
  }
  // Chia quặng: 5 mạch vàng ở xa nhất về phía đông (đất của sói), còn lại sắt / đồng xen kẽ
  veins.sort((a, b) => b[0] - a[0]);
  veins.forEach((v, i) => (v[2] = i < 5 ? 'ore_gold' : i % 5 < 2 ? 'ore_iron' : 'ore_copper'));
  for (const [vx, vy, ore] of veins) {
    const spots = [];
    for (let dy = -2; dy <= 2; dy++) for (let dx = -3; dx <= 3; dx++) if (can(vx + dx, vy + dy)) spots.push([vx + dx, vy + dy, Math.hypot(dx * 0.8, dy * 1.2) + Math.random() * 0.9]);
    spots.sort((a, b) => a[2] - b[2]);
    const size = 5 + Math.floor(Math.random() * 3), cores = ore === 'ore_gold' ? 1 + (Math.random() < 0.4 ? 1 : 0) : ore === 'ore_iron' ? 2 : 3;
    spots.slice(0, size).forEach(([x, y], i) => {
      const t = i < cores ? ore : Math.random() < 0.1 ? 'geode' : 'stone';
      add(x, y, t);
      n++;
    });
  }
  // Tảng lớn & đá lẻ
  for (let i = 0, tries = 0; i < 8 && tries < 1500; tries++) {
    const x = 2 + Math.floor(Math.random() * (QUARRY.w - 5)), y = 5 + Math.floor(Math.random() * (QUARRY.h - 9));
    const four = [[0, 0], [1, 0], [0, 1], [1, 1]];
    if (!four.every(([a, b]) => can(x + a, y + b))) continue;
    add(x, y, 'boulder');
    for (const [a, b] of four) taken.add(key(x + a, y + b));
    i++;
  }
  for (let tries = 0; n < 122 && tries < 3000; tries++) {
    const x = 2 + Math.floor(Math.random() * (QUARRY.w - 4)), y = 5 + Math.floor(Math.random() * (QUARRY.h - 8));
    if (!can(x, y) || Math.random() > (hugs(x, y) ? 0.9 : 0.2)) continue;
    add(x, y, Math.random() < 0.3 ? 'geode' : 'stone');
    n++;
  }
  changed();
}

const cells = (k, o) => {
  const [x, y] = k.split(',').map(Number);
  return o.type === 'boulder' ? [[x, y], [x + 1, y], [x, y + 1], [x + 1, y + 1]] : [[x, y]];
};

function renderNode(s, k) {
  s.quarrySprites.get(k)?.forEach((o) => o.destroy());
  s.quarrySprites.delete(k);
  const o = state.quarry.nodes[k];
  const [x, y] = k.split(',').map(Number);
  if (!o) return;
  const objs = [];
  const big = o.type === 'boulder', v = (x * 3 + y * 5) % 2;
  const frame = big ? 'boulder' : o.type === 'stone' ? `rock${(x * 7 + y * 3) % 3}` : `${o.type}${v}`;
  const img = o.type === 'geode' ? s.add.image(x * TILE + 8, (y + 1) * TILE - 1, 'q_geode') : s.add.image(x * TILE + (big ? 16 : 8), (y + (big ? 2 : 1)) * TILE, 'mine', frame);
  img.setOrigin(0.5, 1).setDepth((y + (big ? 2 : 1)) * TILE - 1);
  objs.push(s.add.ellipse(img.x + 1, img.y - 1, img.width + 2, big ? 9 : 6, 0x1c0f0d, 0.32).setDepth(-960));
  if (o.type.startsWith('ore_') && v) glint(s, img, objs);
  if ((x + y) % 2) img.setFlipX(true);
  objs.unshift(img);
  const w = o.type === 'boulder' ? 2 : 1;
  objs.push(s.addWall(x * TILE + 2, y * TILE + (w === 2 ? 6 : 4), w * TILE - 4, w * TILE - (w === 2 ? 8 : 5), false));
  s.quarrySprites.set(k, objs);
  for (const [cx, cy] of cells(k, o)) {
    s.blocked.add(key(cx, cy));
    s.statics.set(key(cx, cy), (sel) => nodeAction(s, k, sel));
  }
}

// Quặng lâu lâu loé sáng cho dễ thấy
export function glint(s, img, objs) {
  const g = s.add.image(img.x - 3 + Math.random() * 7, img.y - 8 - Math.random() * 5, 'fx_spark').setDepth(img.depth + 1).setTint(0xfff6d0).setScale(0).setAlpha(0.9);
  s.tweens.add({ targets: g, scale: 1, angle: 90, duration: 260, yoyo: true, repeat: -1, delay: Math.random() * 3000, repeatDelay: 2200 + Math.random() * 2500 });
  objs.push(g);
}

function clearNode(s, k, o) {
  for (const [cx, cy] of cells(k, o)) {
    s.blocked.delete(key(cx, cy));
    s.statics.delete(key(cx, cy));
  }
  delete state.quarry.nodes[k];
  renderNode(s, k);
}

function nodeAction(s, k, sel) {
  const o = state.quarry.nodes[k];
  if (!o) return null;
  const n = NODES[o.type];
  if (sel.id !== 'pickaxe') return { act: false, label: `${n.name} — cần Cuốc chim` };
  if (toolLv('pickaxe') < n.lv) return { act: false, label: `${n.name} — cần Cuốc chim ${TIER[n.lv]} (nâng cấp ở Xưởng mộc)` };
  return {
    label: `Đập ${n.name}`,
    run: () => {
      if (!useEnergy(energyCost('pickaxe'))) return;
      s.playAction('pickaxe');
      sfx('pick');
      o.hp -= toolLv('pickaxe');
      const [x, y] = k.split(',').map(Number);
      const spr = s.quarrySprites.get(k)?.[0];
      if (spr) s.tweens.add({ targets: spr, x: spr.x + 1.5, duration: 50, yoyo: true, repeat: 2 });
      s.puff(x + (o.type === 'boulder' ? 0.5 : 0), y + (o.type === 'boulder' ? 0.5 : 0), 0xc4b9ad);
      if (o.hp > 0) return changed();
      clearNode(s, k, o);
      const drops = [];
      if (o.type === 'boulder') {
        drops.push(['stone', 6 + Math.floor(Math.random() * 5)]);
        if (Math.random() < 0.35) drops.push(['geode', 1]);
        if (Math.random() < 0.3) drops.push(['ore_iron', 1 + Math.floor(Math.random() * 2)]);
        xp('mining', 6);
      } else {
        const id = o.type;
        drops.push([id, id === 'stone' ? 1 + (Math.random() < 0.4 ? 1 : 0) : 1]);
        if (id !== 'geode' && bonusChance('mining')) drops[0][1]++;
        xp('mining', id === 'stone' ? 1 : id === 'geode' ? 2 : 3);
      }
      for (const [id, q] of drops) {
        if (!bagHasRoom(id)) {
          toast('Túi đồ đầy — không nhặt được thêm!');
          break;
        }
        addItem(id, q);
        s.floatIcon(x * TILE + 8, y * TILE, ITEMS[id].tex, ITEMS[id].frame);
      }
      changed();
    },
  };
}

function caveAction(s) {
  if (!unlocked('deepcave')) return { act: false, label: `Hầm mỏ sâu — mở ở uy tín cấp ${needLevel('deepcave')}` };
  return {
    label: 'Xuống hầm mỏ',
    run: () =>
      bus.emit('dialog', {
        face: 'portrait',
        name: 'Hầm mỏ sâu',
        text: state.deepDeepest
          ? `Tầng sâu nhất đã tới: ${state.deepDeepest}. Tầng 1–5 hầm mỏ cũ, 6–10 hang băng, 11–20 hang dung nham, từ 21 hang tinh thể. Thang máy dừng mỗi 5 tầng:`
          : 'Gió lạnh lùa ra từ lòng núi, xen tiếng đập cánh... Dưới này nhiều quặng quý và đá quý, nhưng dơi, sói, gấu nhiễm bệnh đã làm tổ. Mang theo vũ khí và đồ ăn nhé!',
        choices: [...mineEntryChoices(s, 'deep'), { label: 'Thôi', onClick: null }],
      }),
  };
}

// ---------- Bàn đập hốc đá ----------
function crack(id) {
  if (!count(id)) return toast(`Hết ${ITEMS[id].name}`);
  if (state.coins < GEODE_PRICE) return toast('Không đủ xu!');
  const table = GEODE_LOOT[id];
  let r = Math.random() * table.reduce((a, t) => a + t[3], 0);
  const [out, lo, hi] = table.find((t) => (r -= t[3]) < 0) || table[0];
  const n = lo + Math.floor(Math.random() * (hi - lo + 1));
  if (!bagHasRoom(out)) return toast('Túi đồ đầy!');
  state.coins -= GEODE_PRICE;
  addItem(id, -1);
  addItem(out, n);
  xp('mining', 2);
  sfx(out.startsWith('gem') || out === 'bar_gold' ? 'success' : 'pick', 0.5);
  toast(`Cạch! ${ITEMS[id].name} mở ra: ${n} ${ITEMS[out].name}${out.startsWith('gem') ? '!' : ''}`);
  changed();
}

export const geodePanel = {
  title: 'Bàn phá khoá',
  rows() {
    return Object.keys(GEODE_LOOT).map((id) => ({
      icon: { tex: ITEMS[id].tex, frame: ITEMS[id].frame },
      name: `${ITEMS[id].name} — đang có ${count(id)}`,
      desc: `${GEODE_PRICE} xu/lần · ra: ${GEODE_LOOT[id].slice(0, 3).map(([o]) => ITEMS[o].name).join(', ')}…`,
      buttons: [
        { label: 'Đập 1', disabled: !count(id) || state.coins < GEODE_PRICE, onClick: () => crack(id) },
        {
          label: 'Đập hết',
          disabled: count(id) < 2 || state.coins < GEODE_PRICE * 2,
          onClick: () => {
            for (let i = count(id); i > 0 && state.coins >= GEODE_PRICE; i--) crack(id);
          },
        },
      ],
    }));
  },
};

// ---------- Xe goòng: bán khoáng sản ----------
const MINERALS = () => Object.keys(ITEMS).filter((id) => /^(ore_|gem_|bar_|geode)/.test(id) || id === 'stone');
export const mineralPanel = {
  title: 'Xe thu mua quặng',
  rows() {
    const ids = MINERALS().filter((id) => count(id) > 0);
    if (!ids.length) return [{ name: 'Chưa có quặng nào trong túi', desc: 'Đập đá, mạch quặng và hộp khoá rồi quay lại bán nhé', buttons: [] }];
    return ids.map((id) => ({
      icon: { tex: ITEMS[id].tex, frame: ITEMS[id].frame },
      name: `${ITEMS[id].name} × ${count(id)}`,
      desc: `${ITEMS[id].sell} xu/cái · bán hết được ${ITEMS[id].sell * count(id)} xu (+uy tín)`,
      buttons: [
        { label: 'Bán 1', onClick: () => (addItem(id, -1), earnCoins(ITEMS[id].sell), sfx('coin', 0.4), changed()) },
        {
          label: 'Bán hết',
          onClick: () => {
            const n = count(id);
            addItem(id, -n);
            earnCoins(ITEMS[id].sell * n);
            sfx('coin');
            toast(`Đã bán ${n} ${ITEMS[id].name} được ${ITEMS[id].sell * n} xu`);
            changed();
          },
        },
      ],
    }));
  },
};

export { MINE_SPAWN };
