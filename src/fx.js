// ============================================================
//  Hiệu ứng & ánh sáng: bóng đổ, cây đung đưa, bướm / cánh hoa / lá / đom đóm,
//  màu trời theo giờ (bình minh, hoàng hôn, đêm), đèn cửa sổ, nước lấp lánh, bụi chân.
// ============================================================
import Phaser from 'phaser';
import { TILE } from './config.js';
import { state, season } from './state.js';
import { weatherNow, weatherLook, OUTSIDE } from './weather.js';
import WeatherFX, { makeWeatherTextures } from './weatherFx.js';

// ---------- Texture hiệu ứng (gọi trong BootScene) ----------
export function makeFxTextures(scene) {
  makeWeatherTextures(scene);
  const canvas = (key, w, h, draw) => {
    if (scene.textures.exists(key)) return;
    const t = scene.textures.createCanvas(key, w, h);
    draw(t.getContext(), w, h);
    t.refresh();
  };
  // Bóng mềm hình elip
  canvas('fx_shadow', 32, 12, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, 1, w / 2, h / 2, w / 2);
    g.addColorStop(0, 'rgba(30,40,20,0.55)');
    g.addColorStop(0.6, 'rgba(30,40,20,0.35)');
    g.addColorStop(1, 'rgba(30,40,20,0)');
    ctx.save();
    ctx.scale(1, h / w);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, w);
    ctx.restore();
  });
  // Quầng sáng (đèn, đom đóm)
  canvas('fx_glow', 32, 32, (ctx, w) => {
    const g = ctx.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
    g.addColorStop(0, 'rgba(255,230,160,1)');
    g.addColorStop(0.35, 'rgba(255,200,110,0.45)');
    g.addColorStop(1, 'rgba(255,180,80,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, w);
  });
  // Cọ "đục lỗ" ánh sáng trong lớp bóng tối (trắng ở giữa, mờ dần ra rìa)
  canvas('light_brush', 128, 128, (ctx, w) => {
    const g = ctx.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.45, 'rgba(255,255,255,0.85)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, w, w);
  });
  const px = (key, w, h, pts) =>
    canvas(key, w, h, (ctx) => pts.forEach(([x, y, c]) => ((ctx.fillStyle = c), ctx.fillRect(x, y, 1, 1))));
  px('fx_petal', 3, 2, [[0, 0, '#ffc8d6'], [1, 0, '#ffe0e8'], [1, 1, '#f39ab4'], [2, 1, '#ffc8d6']]);
  px('fx_leaf', 3, 3, [[1, 0, '#e8923f'], [0, 1, '#c8642e'], [1, 1, '#f2b24a'], [2, 1, '#e8923f'], [1, 2, '#9a4a2a']]);
  px('fx_spark', 3, 3, [[1, 0, '#ffffff'], [0, 1, '#dff4ff'], [1, 1, '#ffffff'], [2, 1, '#dff4ff'], [1, 2, '#ffffff']]);
  px('fx_eyes', 4, 1, [[0, 0, '#ffffff'], [3, 0, '#ffffff']]); // mắt zombie phát sáng trong đêm
  px('fx_eye', 1, 1, [[0, 0, '#ffffff']]);
  // Vệt chém lưỡi liềm (trắng sáng ở mép ngoài, mờ dần vào trong) — xoay theo hướng vung
  canvas('fx_slash', 48, 48, (ctx, w) => {
    const c = w / 2;
    for (let i = 0; i < 7; i++) {
      ctx.beginPath();
      ctx.lineWidth = 7 - i;
      ctx.strokeStyle = `rgba(255,255,255,${0.12 + i * 0.13})`;
      ctx.arc(c, c, 18 - i * 0.4, -1.25 + i * 0.05, 1.25 - i * 0.05);
      ctx.stroke();
    }
  });
  px('fx_blood', 2, 2, [[0, 0, '#c42a24'], [1, 0, '#8a1414'], [0, 1, '#8a1414'], [1, 1, '#5e0c0e']]);
  px('fx_dust', 2, 2, [[0, 0, '#c9a27a'], [1, 0, '#b48a62'], [0, 1, '#b48a62'], [1, 1, '#9c7452']]);
  // Bướm 2 khung (cánh mở / khép)
  canvas('fx_butterfly', 10, 4, (ctx) => {
    const dot = (x, y, c) => ((ctx.fillStyle = c), ctx.fillRect(x, y, 1, 1));
    [[0, 0], [0, 1], [1, 1], [3, 0], [4, 0], [4, 1], [3, 1]].forEach(([x, y]) => dot(x, y, '#fff6d8'));
    [[2, 1], [2, 2]].forEach(([x, y]) => dot(x, y, '#3d3333'));
    [[0, 2], [4, 2]].forEach(([x, y]) => dot(x, y, '#ffd34d'));
    [[6, 1], [7, 1], [8, 1], [6, 2], [8, 2]].forEach(([x, y]) => dot(x, y, '#fff6d8'));
    [[7, 1], [7, 2]].forEach(([x, y]) => dot(x, y, '#3d3333'));
  });
  scene.textures.get('fx_butterfly').add(0, 0, 0, 0, 5, 4);
  scene.textures.get('fx_butterfly').add(1, 0, 5, 0, 5, 4);
}

// Ô gạch nới viền 1px: chép mép ra ngoài để camera đứng ở toạ độ lẻ không lộ sọc đen giữa các ô
export function extrudeTiles(scene, key, T = 16) {
  const out = `${key}_ex`;
  if (scene.textures.exists(out)) return out;
  const src = scene.textures.get(key).getSourceImage();
  const nx = Math.floor(src.width / T), ny = Math.floor(src.height / T);
  const tex = scene.textures.createCanvas(out, nx * (T + 2), ny * (T + 2));
  const ctx = tex.getContext();
  ctx.imageSmoothingEnabled = false;
  for (let i = 0; i < nx; i++)
    for (let j = 0; j < ny; j++) {
      const sx = i * T, sy = j * T, dx = i * (T + 2) + 1, dy = j * (T + 2) + 1;
      ctx.drawImage(src, sx, sy, T, 1, dx, dy - 1, T, 1);
      ctx.drawImage(src, sx, sy + T - 1, T, 1, dx, dy + T, T, 1);
      ctx.drawImage(src, sx, sy, 1, T, dx - 1, dy, 1, T);
      ctx.drawImage(src, sx + T - 1, sy, 1, T, dx + T, dy, 1, T);
      ctx.drawImage(src, sx, sy, T, T, dx, dy, T, T);
    }
  tex.refresh();
  return out;
}

// Bảng màu trời theo giờ: [phút, r, g, b] (1 = giữ nguyên màu)
const SKY = [
  [6 * 60, 1.06, 0.92, 0.78], // bình minh vàng nhạt
  [8 * 60, 1.0, 1.0, 1.0],
  [16 * 60, 1.0, 1.0, 1.0],
  [17.5 * 60, 1.1, 0.92, 0.74], // nắng chiều vàng
  [19 * 60, 0.98, 0.72, 0.72], // hoàng hôn cam hồng
  [20.5 * 60, 0.72, 0.66, 0.9], // chạng vạng tím (bóng tối do lớp tối lo, xem darkness)
  [22 * 60, 0.62, 0.68, 0.95], // đêm xanh lạnh
  [26 * 60, 0.6, 0.66, 0.92],
];
function skyAt(t) {
  for (let i = 1; i < SKY.length; i++) {
    if (t <= SKY[i][0]) {
      const [t0, ...a] = SKY[i - 1];
      const [t1, ...b] = SKY[i];
      const k = (t - t0) / (t1 - t0);
      return a.map((v, j) => v + (b[j] - v) * k);
    }
  }
  return SKY[SKY.length - 1].slice(1);
}
export const nightFactor = (t = state.time) => Phaser.Math.Clamp((t - 18.5 * 60) / 120, 0, 1);

export default class WorldFX {
  constructor(scene) {
    this.s = scene;
    this.outdoor = OUTSIDE.has(scene.mapId);
    this.wx = weatherNow(); // thời tiết lúc này (cập nhật mỗi khung hình)
    this.weather = new WeatherFX(scene, this);
    this.gust = 0.5; // sức gió có tính cơn, dùng chung cho cỏ / cây / lá / mưa
    this.gustT = Math.random() * 20;
    this.swayers = [];
    this.shades = [];
    this.shadeA = this.shadeAlpha();
    this.casters = []; // vật cao có bóng nắng đổ dài
    this.follow = []; // bóng đi theo sprite di chuyển
    this.lights = [];
    this.parts = [];
    this.nextDust = 0;
    this.sources = []; // nguồn sáng đục thủng bóng tối: { x, y, r, flicker }
    this.darkness = 0;
    const cam = scene.cameras.main;
    // Màu trời bằng ColorMatrix (WebGL); nếu không có thì UIScene dùng lớp phủ tối như cũ
    this.cm = cam.postFX?.addColorMatrix?.() || null;
    scene.registry.set('skyFx', !!this.cm);
    // Viền tối quanh màn hình — không khí u ám, mắt dồn vào giữa
    if (this.outdoor) cam.postFX?.addVignette?.(0.5, 0.5, ['forest', 'town', 'base'].includes(scene.mapId) ? 0.78 : 0.95, 0.26);
  }

  // Đang ở vùng zombie chưa giải phóng?
  wild() {
    const m = this.s.mapId;
    if (m === 'quarry' || m === 'cliff' || m === 'beach') return true;
    return ['forest', 'town', 'base'].includes(m) && (state.zones?.[m]?.infection ?? 100) > 0;
  }

  // Nguồn sáng thêm (lửa, thùng phuy cháy...) — chỉ đục bóng tối, quầng sáng tự vẽ riêng
  addSource(x, y, r, flicker = false) {
    this.sources.push({ x, y, r, flicker });
  }

  // ---------- Bóng tối ban đêm: chỉ sáng quanh lửa, đèn, cửa sổ và quanh người chơi ----------
  darknessLevel() {
    const s = this.s;
    if (!this.outdoor) return 0;
    if (s.forceDark != null) return s.forceDark; // đoạn mở đầu: độ tối cố định
    const zone = s.mapId === 'forest' || s.mapId === 'town' || s.mapId === 'base';
    let d = nightFactor() * (zone ? 0.92 : 0.76);
    // trước bình minh (sau nửa đêm hoặc trước 6h) vẫn tối
    const h = state.time / 60;
    if (h < 6) d = Math.max(d, (zone ? 0.92 : 0.76) * Phaser.Math.Clamp((6 - h) / 1, 0, 1));
    d = Math.max(d, 0.2 * this.wx.rain);
    if (zone && (state.zones?.[s.mapId]?.infection ?? 100) > 0) d = Math.max(d, 0.12); // vùng nhiễm: âm u cả ngày
    return d;
  }

  updateDark(time) {
    const s = this.s;
    const d = (this.darkness = this.darknessLevel());
    if (d <= 0.01) {
      this.darkRT?.setVisible(false);
      return;
    }
    const cam = s.cameras.main;
    const v = cam.worldView;
    if (!this.darkRT) {
      const w = Math.ceil(cam.width / cam.zoom) + 8, h = Math.ceil(cam.height / cam.zoom) + 8;
      this.darkRT = s.add.renderTexture(0, 0, w, h).setOrigin(0).setDepth(9350);
      this.brush = s.make.image({ key: 'light_brush', add: false }).setOrigin(0.5);
    }
    const rt = this.darkRT.setVisible(true);
    const ox = Math.floor(v.x) - 4, oy = Math.floor(v.y) - 4;
    rt.setPosition(ox, oy);
    rt.clear();
    rt.fill(this.wild() ? 0x060a1c : 0x0b1440, d); // làng và nông trại: đêm xanh dịu
    const hole = (x, y, r) => {
      if (x + r < ox || y + r < oy || x - r > ox + rt.width || y - r > oy + rt.height) return;
      this.brush.setPosition(x - ox, y - oy).setScale((r * 2) / 128);
      rt.erase(this.brush);
    };
    // Người chơi luôn có chút ánh đèn quanh mình
    const p = s.player;
    hole(p.x, p.y - 8, 52 + Math.sin(time / 200) * 1.5);
    for (const l of this.sources) {
      const f = l.flicker ? 1 + Math.sin(time / 90 + l.x) * 0.05 + Math.sin(time / 37 + l.y) * 0.03 : 1;
      hole(l.x, l.y, l.r * f);
    }
  }

  // ---------- Bóng đổ ----------
  shadow(x, y, w, depth = -600) {
    const sh = this.s.add.image(x, y, 'fx_shadow').setDisplaySize(w, Math.max(4, w * 0.36)).setDepth(depth).setAlpha(this.shadeA);
    if (this.outdoor) this.shades.push(sh);
    return sh;
  }

  // Vật (cây, nhà, người…) đổ bóng nắng theo đúng hình dáng; dy = chân vật so với img.y
  cast(img, dy = 0) {
    if (this.outdoor && this.s.mapId !== 'cliff' && this.s.mapId !== 'beach') this.casters.push({ img, dy });
  }

  // Bóng nắng: mọi hình nghiêng gom vào một lớp rồi mới làm mờ → chỗ bóng chồng nhau không bị đậm gấp đôi.
  // Sáng sớm và chiều muộn bóng dài, trưa ngắn.
  updateCast() {
    if (!this.casters.length) return;
    const s = this.s, L = this.wx, h = this.hour();
    const a = s.forceDark != null ? 0 : L.sun * 0.6 + (L.type === 'cloud' || L.type === 'snow' ? 0.1 * L.day : 0);
    if (a < 0.02) return void this.castRT?.setVisible(false);
    const cam = s.cameras.main, v = cam.worldView, M = 90;
    if (!this.castRT) {
      this.castRT = s.add.renderTexture(0, 0, Math.ceil(cam.width / cam.zoom) + 8, Math.ceil(cam.height / cam.zoom) + 8).setOrigin(0).setDepth(-590);
      this.castImg = s.make.image({ key: 'fx_shadow', add: false }).setTintFill(0xffffff);
      this.castBox = s.make.container({ add: false }).add(this.castImg);
    }
    const low = Math.min(1, Math.abs(h - 12.5) / 5.5);
    const k = 0.7 + 0.75 * low ** 1.4, q = 0.34 - 0.1 * low; // độ xô ngang, độ dẹt
    // ma trận [[1, -k], [0, q]] = xoay · co giãn · xoay (Phaser không có phép xô nghiêng)
    const E = (1 + q) / 2, F = (1 - q) / 2, G = -k / 2, Hh = k / 2;
    const Q = Math.hypot(E, Hh), R = Math.hypot(F, G), a1 = Math.atan2(G, F), a2 = Math.atan2(Hh, E);
    const phi = (a2 - a1) / 2, th = (a2 + a1) / 2;
    const rt = this.castRT.setVisible(true).setAlpha(a).setTint(0x140c4c);
    const ox = Math.floor(v.x) - 4, oy = Math.floor(v.y) - 4;
    rt.setPosition(ox, oy).clear();
    const box = this.castBox.setRotation(th).setScale(Q + R, Q - R), im = this.castImg;
    let dead = false;
    rt.beginDraw();
    for (const c of this.casters) {
      const i = c.img;
      if (!i.active) {
        dead = true;
        continue;
      }
      const base = i.y + c.dy;
      if (!i.visible || i.x > v.right + M || i.x < v.x - 260 || base < v.y - 20 || base > v.bottom + M) continue;
      im.setTexture(i.texture.key, i.frame.name).setOrigin(i.originX, i.originY).setFlipX(i.flipX).setScale(i.scaleX, i.scaleY).setRotation(phi);
      box.setPosition(i.x + k * c.dy - ox, base - q * c.dy - oy);
      rt.batchDraw(box);
    }
    rt.endDraw();
    if (dead) this.casters = this.casters.filter((c) => c.img.active);
  }

  // Nắng gắt bóng đậm; mây, sương, mưa thì bóng nhạt
  shadeAlpha() {
    if (!this.outdoor) return 0.85;
    const L = this.wx;
    return L.type === 'sun' ? 0.85 + 0.15 * L.sun : L.type === 'wind' ? 0.8 : 0.5;
  }

  hour() {
    return state.time / 60;
  }

  updateWind(dt) {
    const w = this.wx.wind;
    this.gustT += dt * (0.7 + 0.5 * w); // cộng dồn pha để đổi sức gió không bị giật
    const t = this.gustT;
    this.gust = w * (0.72 + 0.28 * Math.sin(t * 0.53) + 0.16 * Math.sin(t * 1.31 + 1));
    // cây trong khung nhìn: nghiêng theo gió + lắc
    const v = this.s.cameras.main.worldView;
    const lean = Math.max(0, this.gust - 0.8) * 1.1, amp = 0.35 + 0.7 * this.gust;
    let dead = false;
    const pl = this.s.player, fade = 1 - Math.exp(-dt * 10);
    for (const o of this.swayers) {
      const i = o.img;
      if (!i.active) {
        dead = true;
        continue;
      }
      if (i.x < v.x - 60 || i.x > v.right + 60 || i.y < v.y - 20 || i.y > v.bottom + 110) continue;
      // người chơi đứng khuất sau tán lá → tán mờ đi để còn thấy mình
      if (pl && i.displayHeight > 40) {
        const feet = pl.y + 12, hid = feet < i.y - 3 && feet > i.y - i.displayHeight + 6 && Math.abs(pl.x - i.x) < i.displayWidth * 0.5 + 3;
        const to = hid ? 0.45 : 1;
        if (i.alpha !== to) i.alpha = Math.abs(i.alpha - to) < 0.02 ? to : i.alpha + (to - i.alpha) * fade;
      }
      i.angle = (lean + amp * Math.sin(t * 1.25 - i.x * 0.02 + o.ph)) * o.amount;
    }
    if (dead) this.swayers = this.swayers.filter((o) => o.img.active);
  }

  followShadow(sprite, w, dy = 0) {
    const sh = this.shadow(sprite.x, sprite.y + dy, w);
    this.follow.push({ sprite, sh, dy });
    this.cast(sprite, dy);
    return sh;
  }

  // ---------- Cây đung đưa ----------
  sway(img, amount = 1) {
    this.swayers.push({ img, amount, ph: Math.random() * 1.4 }); // góc nghiêng tính trong updateWind()
  }

  stopSway(img) {
    this.swayers = this.swayers.filter((o) => o.img !== img);
  }

  // ---------- Đèn cửa sổ (sáng dần khi trời tối) ----------
  light(x, y, size = 40) {
    // Hai lớp: quầng rộng ấm + lõi sáng, để vẫn nổi rõ khi trời tối
    const gs = [];
    for (const [k, tint] of [[1.6, 0xff8420], [0.7, 0xffa030]]) {
      const g = this.s.add.image(x, y, 'fx_glow').setDisplaySize(size * k, size * k).setTint(tint).setBlendMode(Phaser.BlendModes.ADD).setDepth(9400).setAlpha(0);
      this.lights.push(g);
      gs.push(g);
    }
    const src = { x, y, r: size * 1.25, flicker: size >= 80 };
    this.sources.push(src);
    // Gỡ đèn (vd. nhổ đuốc)
    return {
      destroy: () => {
        for (const g of gs) {
          g.destroy();
          const j = this.lights.indexOf(g);
          if (j >= 0) this.lights.splice(j, 1);
        }
        const i = this.sources.indexOf(src);
        if (i >= 0) this.sources.splice(i, 1);
      },
    };
  }

  // Ô kính cửa sổ sáng vàng khi trong nhà thắp đèn
  pane(x, y) {
    const g = this.s.add.rectangle(x, y, 10, 9, 0xa85a14).setBlendMode(Phaser.BlendModes.ADD).setDepth(9399).setAlpha(0);
    this.lights.push(g);
  }

  // ---------- Nước lấp lánh ----------
  sparkleWater(x0, y0, x1, y1) {
    const n = Math.max(2, Math.round(((x1 - x0 + 1) * (y1 - y0 + 1)) / 6));
    for (let i = 0; i < n; i++) {
      const sp = this.s.add.image(0, 0, 'fx_spark').setDepth(-840).setAlpha(0);
      const blink = () => {
        sp.setPosition(Phaser.Math.Between(x0 * TILE + 3, (x1 + 1) * TILE - 3), Phaser.Math.Between(y0 * TILE + 3, (y1 + 1) * TILE - 3));
        this.s.tweens.add({ targets: sp, alpha: { from: 0, to: 0.9 }, duration: 380, yoyo: true, delay: Phaser.Math.Between(300, 3500), onComplete: blink });
      };
      blink();
    }
  }

  // Vệt nắng nằm ngang trôi trên mặt nước, hiện rồi tan
  glints(tiles) {
    const n = Math.min(70, Math.round(tiles.length / 1.6));
    for (let i = 0; i < n; i++) {
      const g = this.s.add.rectangle(0, 0, 4, 1, 0xd8f6ee).setDepth(-846).setAlpha(0);
      const go = () => {
        const [x, y] = Phaser.Utils.Array.GetRandom(tiles);
        g.setPosition(x * TILE + Phaser.Math.Between(0, 15), y * TILE + Phaser.Math.Between(0, 15)).setSize(Phaser.Math.Between(3, 9), 1);
        this.s.tweens.add({ targets: g, alpha: { from: 0, to: 0.65 }, x: g.x + 5, duration: Phaser.Math.Between(700, 1300), yoyo: true, delay: Phaser.Math.Between(0, 2200), onComplete: go });
      };
      go();
    }
  }

  sparkleTiles(tiles) {
    const n = Math.max(2, Math.round(tiles.length / 6));
    for (let i = 0; i < n; i++) {
      const sp = this.s.add.image(0, 0, 'fx_spark').setDepth(-840).setAlpha(0);
      const blink = () => {
        const [x, y] = tiles[Phaser.Math.Between(0, tiles.length - 1)];
        sp.setPosition(x * TILE + Phaser.Math.Between(3, 13), y * TILE + Phaser.Math.Between(3, 13));
        this.s.tweens.add({ targets: sp, alpha: { from: 0, to: 0.9 }, duration: 380, yoyo: true, delay: Phaser.Math.Between(300, 3500), onComplete: blink });
      };
      blink();
    }
  }

  // ---------- Bướm, cánh hoa, lá, đom đóm ----------
  spawnAmbient() {
    const sid = season().id;
    const s = this.s;
    const rnd = (a, b) => Phaser.Math.FloatBetween(a, b);
    if (sid !== 'winter') {
      for (let i = 0; i < 6; i++)
        this.parts.push({ kind: 'butterfly', img: s.add.image(0, 0, 'fx_butterfly', 0).setDepth(8700), t: rnd(0, 10), sp: rnd(0.6, 1.2), tint: [0xffffff, 0xffe28a, 0xb8e0ff, 0xffc0d8][i % 4] });
      for (let i = 0; i < 14; i++)
        this.parts.push({ kind: 'firefly', img: s.add.image(0, 0, 'fx_glow').setDisplaySize(12, 12).setTint(0xd8ff80).setBlendMode(Phaser.BlendModes.ADD).setDepth(9450), t: rnd(0, 10), sp: rnd(0.5, 1) });
    }
    if (sid === 'spring' || sid === 'autumn')
      for (let i = 0; i < 16; i++)
        this.parts.push({ kind: 'fall', img: s.add.image(0, 0, sid === 'spring' ? 'fx_petal' : 'fx_leaf').setDepth(9300), t: rnd(0, 10), sp: rnd(0.6, 1.3) });
    // vị trí ban đầu ngẫu nhiên trong khung nhìn
    const v = s.cameras.main.worldView;
    for (const p of this.parts) {
      p.x = rnd(v.x, v.right);
      p.y = rnd(v.y, v.bottom);
      p.tint && p.img.setTint(p.tint);
    }
  }

  update(time, delta) {
    const s = this.s;
    const dt = delta / 1000;
    for (const f of this.follow) {
      if (!f.sprite.active) {
        f.sh.destroy();
        continue;
      }
      f.sh.setPosition(f.sprite.x, f.sprite.y + f.dy).setVisible(f.sprite.visible);
    }
    this.follow = this.follow.filter((f) => f.sprite.active);

    this.wx = weatherNow();
    if (this.outdoor) {
      this.updateWind(dt);
      const a = this.shadeAlpha();
      if (Math.abs(a - this.shadeA) > 0.03) {
        this.shadeA = a;
        this.shades = this.shades.filter((sh) => sh.active);
        for (const sh of this.shades) sh.setAlpha(a);
      }
    }

    // Màu trời
    const t = state.time;
    const night = nightFactor(t);
    if (this.cm) {
      const [r, g, b] = s.mapId === 'mine' ? [0.78, 0.74, 0.86] : ['home', 'shop', 'npchome', 'ruin'].includes(s.mapId) ? [1, 0.97, 0.92] : skyAt(t);
      this.cm.reset();
      // Nông trại & làng: ấm, tươi (cozy). Vùng còn nhiễm: bạc màu, lạnh — bước ra khỏi nhà là thấy nguy hiểm
      const wild = this.wild();
      const k = !this.outdoor ? [1, 1, 1] : wild ? [0.95, 0.96, 0.9] : [1.12, 1.04, 0.94];
      const wl = this.outdoor && s.forceDark == null ? weatherLook(this.wx, night) : [1, 1, 1, 0]; // đoạn mở đầu giữ màu riêng
      this.cm.set([r * k[0] * wl[0], 0, 0, 0, 0, 0, g * k[1] * wl[1], 0, 0, 0, 0, 0, b * k[2] * wl[2], 0, 0, 0, 0, 0, 1, 0]);
      if (this.outdoor) this.cm.saturate((wild ? -0.26 : -0.02) + wl[3], true);
    }
    for (const l of this.lights) l.setAlpha(Math.min(1, night * 1.2) * 0.6 * (0.92 + Math.sin(time / 300 + l.x) * 0.08));

    this.updateCast();
    this.updateDark(time);
    this.weather.update(time, dt, this.wx, this.gust);

    // Hạt bay
    const v = s.cameras.main.worldView;
    const wrap = (p) => {
      if (p.x < v.x - 20) p.x = v.right + 10;
      if (p.x > v.right + 20) p.x = v.x - 10;
      if (p.y < v.y - 20) p.y = v.bottom + 10;
      if (p.y > v.bottom + 20) p.y = v.y - 10;
    };
    const day = t >= 7 * 60 && t < 18 * 60 && (state.weather === 'sun' || state.weather === 'cloud');
    for (const p of this.parts) {
      p.t += dt * p.sp;
      if (p.kind === 'butterfly') {
        p.img.setVisible(day);
        p.x += Math.cos(p.t * 0.7) * 14 * dt;
        p.y += Math.sin(p.t * 1.9) * 10 * dt - 2 * dt;
        p.img.setFrame(Math.floor(time / 120 + p.t * 10) % 2);
      } else if (p.kind === 'firefly') {
        p.img.setVisible(night > 0.4);
        p.x += Math.cos(p.t * 0.9) * 8 * dt;
        p.y += Math.sin(p.t * 1.3) * 6 * dt;
        p.img.setAlpha(night * (0.6 + 0.4 * Math.sin(p.t * 3)));
      } else {
        p.x += (4 + 26 * this.gust + Math.sin(p.t * 2) * 10) * dt * p.sp;
        p.y += 16 * dt * p.sp;
        p.img.setAngle(p.t * 90);
      }
      wrap(p);
      p.img.setPosition(p.x, p.y);
    }

    // Bụi chân khi đi trên đường đất
    const pl = s.player;
    if (pl.body.speed > 10 && time > this.nextDust && s.terrain) {
      this.nextDust = time + 230;
      if (s.terrain.path.has(`${Math.floor(pl.x / TILE)},${Math.floor((pl.body.bottom - 1) / TILE)}`)) {
        const d = s.add.image(pl.x + Phaser.Math.Between(-3, 3), pl.body.bottom, 'fx_dust').setDepth(pl.depth - 1).setAlpha(0.8);
        s.tweens.add({ targets: d, y: d.y - 4, x: d.x + Phaser.Math.Between(-4, 4), alpha: 0, scale: 1.8, duration: 420, onComplete: () => d.destroy() });
      }
    }
  }
}
