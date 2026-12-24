// Khung phòng dùng chung cho mọi bản đồ trong nhà: nền tối, xà gỗ quanh tường, bóng chân tường,
// khe cửa có ánh sáng ngoài trời, nắng qua cửa sổ, quầng đèn.
import { TILE, ZOOM } from '../config.js';
import { FURN } from '../furniture.js';
import { nightFactor } from '../fx.js';

const key = (x, y) => `${x},${y}`;
const isNight = () => nightFactor() > 0.4;

// Tường bao + va chạm. Trả về nothing; gọi sau khi đã vẽ tường & sàn.
export function roomFrame(s, w, h, door, { worn = false } = {}) {
  const W = w * TILE, H = h * TILE;
  s.add.rectangle(0, 0, W, H, 0x120d0c).setOrigin(0).setDepth(-1000);
  const dk = worn ? 0x2a211e : 0x33211a, md = worn ? 0x4d3f38 : 0x7a452a, hi = worn ? 0x685850 : 0xb0693d, ln = 0x140d0d;
  const g = s.add.graphics().setDepth(-930);
  const r = (c, x, y, ww, hh) => g.fillStyle(c, 1).fillRect(x, y, ww, hh);
  // hai bên
  for (const [x, dir] of [[0, 1], [W - TILE, -1]]) {
    r(dk, x, 0, TILE, H);
    const e = dir > 0 ? x + TILE : x; // mép trong
    r(ln, dir > 0 ? e - 1 : e, 0, 1, H);
    r(md, dir > 0 ? e - 5 : e + 1, 0, 4, H);
    r(hi, dir > 0 ? e - 5 : e + 4, 0, 1, H);
    r(ln, dir > 0 ? e - 6 : e + 5, 0, 1, H);
  }
  // xà dưới (chừa khe cửa)
  const y = H - TILE, dx = door.x * TILE;
  for (const [x0, x1] of [[TILE - 1, dx], [dx + TILE, W - TILE + 1]]) {
    r(dk, x0, y, x1 - x0, TILE);
    r(ln, x0, y, x1 - x0, 1);
    r(hi, x0, y + 1, x1 - x0, 1);
    r(md, x0, y + 2, x1 - x0, 4);
    r(ln, x0, y + 6, x1 - x0, 1);
  }
  // khe cửa: thềm gỗ + ánh sáng ngoài trời hắt vào
  r(0x5a3423, dx, y, TILE, TILE);
  for (let i = 0; i < 4; i++) r(i % 2 ? 0x7a4a30 : 0x8a5638, dx + 1, y + 1 + i * 4, TILE - 2, 3);
  s.add.image(dx + 8, y + 4, 'fx_glow').setDisplaySize(54, 44).setTint(isNight() ? 0x6a86c8 : 0xffe6b0).setBlendMode('ADD').setAlpha(worn ? 0.25 : 0.4).setDepth(-899);
  // bóng đổ dưới chân tường & hai góc
  const sh = s.add.graphics().setDepth(-925);
  [0.3, 0.2, 0.1].forEach((a, i) => sh.fillStyle(0x140a08, a).fillRect(TILE, 2 * TILE + i * 2, W - 2 * TILE, 2));
  for (const x of [TILE, W - TILE - 2]) sh.fillStyle(0x140a08, 0.18).fillRect(x, 2 * TILE, 2, H - 3 * TILE);

  s.addWall(0, 0, W, 2 * TILE);
  s.addWall(0, 0, TILE, H);
  s.addWall(W - TILE, 0, TILE, H);
  s.addWall(0, y, dx, TILE);
  s.addWall(dx + TILE, y, W, TILE);
}

export function wallFloor(s, w, h, wall, floor) {
  return [
    s.add.tileSprite(TILE, 0, (w - 2) * TILE, 2 * TILE, 'furn', `wall_${wall}`).setOrigin(0).setDepth(-950),
    s.add.tileSprite(TILE, 2 * TILE, (w - 2) * TILE, (h - 3) * TILE, 'furn', `floor_${floor}`).setOrigin(0).setDepth(-960),
  ];
}

// Toạ độ y của đồ treo tường: hình cao thì kéo lên cho nằm gọn trên tường
export const wallY = (img, y) => Math.max(Math.min(y * TILE + 8, 31 - img.height / 2), img.height / 2);

// Nắng xiên từ cửa sổ xuống sàn (ban ngày); ban đêm kính tối đi
export function windowLight(s, img) {
  if (isNight()) return img.setTint(0x7f8cc0), [];
  const x = img.x - 9, y = 2 * TILE;
  const g = s.add.graphics().setDepth(-901).setBlendMode('ADD');
  [[0, 0.12], [20, 0.08], [34, 0.04]].forEach(([o, a], i, all) => {
    const o2 = all[i + 1]?.[0] ?? 46;
    g.fillStyle(0xffdf9a, a).fillPoints([{ x: x + o * 0.35, y: y + o }, { x: x + 18 + o * 0.35, y: y + o }, { x: x + 18 + o2 * 0.35, y: y + o2 }, { x: x + o2 * 0.35, y: y + o2 }], true);
  });
  return [g];
}

export function lampGlow(s, x, y, size = 70, a = 0.3) {
  const g = s.add.image(x, y, 'fx_glow').setDisplaySize(size, size * 0.8).setBlendMode('ADD').setAlpha(a * (isNight() ? 1.5 : 1)).setDepth(9000);
  s.tweens.add({ targets: g, alpha: g.alpha * 0.8, duration: 900 + Math.random() * 500, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
  return g;
}

// Ánh sáng đi kèm một món nội thất (đèn, nến, lò sưởi, cửa sổ)
export function furnLight(s, id, img) {
  const f = FURN[id];
  if (f.light) return [lampGlow(s, img.x, f.fw > 1 ? img.y - 18 : img.y - img.height + 6, f.fw > 1 ? 110 : 66, f.fw > 1 ? 0.34 : 0.26)];
  if (id.startsWith('window')) return windowLight(s, img);
  return [];
}

// Đặt một món nội thất cố định (nhà dân làng)
export function putFurn(s, [id, x, y, flip], label) {
  const f = FURN[id];
  if (!f) return null;
  const img = s.add.image(x * TILE + f.fw * 8, 0, f.tex || 'furn', f.frame).setFlipX(!!flip);
  if (f.kind === 'wall') {
    img.setPosition(img.x, wallY(img, y)).setDepth(-900);
  } else {
    img.setOrigin(0.5, 1).setY((y + f.fh) * TILE).setDepth(f.kind === 'rug' ? -935 : (y + f.fh) * TILE - 1);
    if (f.kind === 'floor') {
      s.fx.shadow(img.x, img.y - 1, Math.min(img.width, f.fw * TILE + 4), -905);
      s.addWall(x * TILE + 1, y * TILE + 3, f.fw * TILE - 2, f.fh * TILE - 4, false);
      for (let dx = 0; dx < f.fw; dx++) for (let dy = 0; dy < f.fh; dy++) {
        s.blocked.add(key(x + dx, y + dy));
        if (label) s.statics.set(key(x + dx, y + dy), () => ({ act: false, label: label(f) }));
      }
    }
  }
  furnLight(s, id, img);
  return img;
}

// Camera trong phòng: giữa theo chiều ngang, cuộn dọc theo nhân vật; chừa chỗ cho đồng hồ (trên) và thanh công cụ (dưới)
export function roomCamera(s) {
  const vw = s.scale.width / ZOOM;
  s.cameras.main.setBounds(s.worldW / 2 - vw / 2, -26, vw, s.worldH + 26 + 14).startFollow(s.player, true, 0.15, 0.15, 0, 20);
}
