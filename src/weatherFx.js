// ============================================================
//  Hình thời tiết trong thế giới game: bóng mây trôi, màn sương, tia nắng,
//  vệt gió + lá bay, giọt mưa bắn trên đất, gợn nước, vũng nước.
//  (Hạt mưa / tuyết rơi và chớp vẽ ở UIScene vì phủ cả màn hình.)
// ============================================================
import Phaser from 'phaser';
import { TILE } from './config.js';
import { season } from './state.js';

const rnd = Phaser.Math.FloatBetween;

export function makeWeatherTextures(scene) {
  const canvas = (key, w, h, draw) => {
    if (scene.textures.exists(key)) return null;
    const t = scene.textures.createCanvas(key, w, h);
    draw(t.getContext(), w, h);
    t.refresh();
    return t;
  };
  // Nhiễu mềm lặp liền mạch theo hai chiều
  const noise = (seed) => {
    const v = (i, j, n) => {
      const s = Math.sin(((i + n) % n) * 12.9898 + ((j + n) % n) * 78.233 + n * 3.7 + seed) * 43758.5453;
      return s - Math.floor(s);
    };
    const one = (x, y, n) => {
      const fx = x * n, fy = y * n, i = Math.floor(fx), j = Math.floor(fy);
      const u = (fx - i) ** 2 * (3 - 2 * (fx - i)), w = (fy - j) ** 2 * (3 - 2 * (fy - j));
      return (v(i, j, n) * (1 - u) + v(i + 1, j, n) * u) * (1 - w) + (v(i, j + 1, n) * (1 - u) + v(i + 1, j + 1, n) * u) * w;
    };
    return (x, y) => one(x, y, 3) * 0.5 + one(x, y, 6) * 0.3 + one(x, y, 13) * 0.2;
  };
  const fill = (ctx, w, h, [r, g, b], alpha) => {
    const im = ctx.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const i = (y * w + x) * 4;
        im.data[i] = r, im.data[i + 1] = g, im.data[i + 2] = b;
        im.data[i + 3] = 255 * Phaser.Math.Clamp(alpha(x / w, y / h), 0, 1);
      }
    ctx.putImageData(im, 0, 0);
  };
  const st = (a, b, v) => {
    const t = Phaser.Math.Clamp((v - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  };
  canvas('wx_fog', 256, 256, (ctx, w, h) => {
    const n = noise(1.3);
    fill(ctx, w, h, [226, 234, 236], (x, y) => st(0.3, 0.75, n(x, y)));
  });
  // Bóng mây: khối loang mép mềm
  for (let i = 0; i < 2; i++)
    canvas(`wx_cloud${i}`, 256, 160, (ctx, w, h) => {
      const n = noise(7.1 + i * 5);
      fill(ctx, w, h, [18, 26, 48], (x, y) => {
        const d = Math.hypot((x - 0.5) * 2, (y - 0.5) * 2);
        return st(0.42, 0.62, n(x, y) + 0.32 - d * 0.55) * st(1, 0.75, d);
      });
    });
  // Tia nắng xiên từ góc trên trái
  canvas('wx_rays', 256, 160, (ctx, w, h) => {
    for (const [x, bw, a] of [[-10, 26, 0.5], [38, 12, 0.35], [70, 34, 0.55], [128, 16, 0.35], [164, 26, 0.4]])
      for (let s = 0; s < 5; s++) {
        const g = ctx.createLinearGradient(x, 0, x + 70, h);
        g.addColorStop(0, `rgba(255,232,176,${a / 5})`);
        g.addColorStop(1, 'rgba(255,232,176,0)');
        ctx.fillStyle = g;
        const e = s * 2.5;
        ctx.beginPath();
        ctx.moveTo(x - e, 0), ctx.lineTo(x + bw + e, 0), ctx.lineTo(x + bw * 1.7 + 80 + e, h), ctx.lineTo(x + 80 - e, h);
        ctx.fill();
      }
  });
  // Vệt gió: nét mảnh cong, mờ hai đầu
  canvas('wx_gust', 64, 12, (ctx, w) => {
    for (let x = 0; x < w; x++) {
      const t = x / w;
      ctx.fillStyle = `rgba(255,255,255,${(Math.sin(Math.PI * t) ** 1.5).toFixed(3)})`;
      ctx.fillRect(x, Math.round(6 + Math.sin(t * 5.2) * 3.2), 1, 1);
    }
  });
  const sheet = (key, fw, fh, frames, color) => {
    const t = canvas(key, fw * frames.length, fh, (ctx) => {
      ctx.fillStyle = color;
      frames.forEach((pts, f) => pts.forEach(([x, y]) => ctx.fillRect(f * fw + x, y, 1, 1)));
    });
    if (t) frames.forEach((_, f) => t.add(f, 0, f * fw, 0, fw, fh));
  };
  // Giọt mưa bắn: chạm đất → bung → rơi
  sheet('wx_splash', 7, 5, [[[3, 3], [3, 4]], [[2, 3], [4, 3], [3, 4]], [[1, 2], [5, 2], [2, 4], [4, 4]], [[0, 3], [6, 3]]], '#dcecfa');
  sheet('wx_ring', 11, 5, [
    [[4, 2], [5, 2], [6, 2]],
    [[3, 2], [7, 2], [4, 1], [5, 1], [6, 1], [4, 3], [5, 3], [6, 3]],
    [[1, 2], [9, 2], [2, 1], [3, 1], [7, 1], [8, 1], [4, 0], [5, 0], [6, 0], [2, 3], [3, 3], [7, 3], [8, 3], [4, 4], [5, 4], [6, 4]],
    [[0, 2], [10, 2], [4, 0], [6, 0], [4, 4], [6, 4]],
  ], '#dcecfa');
  // Vũng nước: 2 cỡ, lòng xanh xám, mép dưới sáng phản chiếu trời
  [[18, 8], [12, 6]].forEach(([w, h], i) =>
    canvas(`wx_puddle${i}`, w, h, (ctx) => {
      const inside = (x, y) => ((x + 0.5 - w / 2) / (w / 2)) ** 2 + ((y + 0.5 - h / 2) / (h / 2)) ** 2 + 0.16 * Math.sin(x * 1.7 + y * 2.3) <= 0.95;
      for (let y = 0; y < h; y++)
        for (let x = 0; x < w; x++) {
          if (!inside(x, y)) continue;
          ctx.fillStyle = !inside(x, y - 1) ? '#54687c' : !inside(x, y + 1) ? '#a9c3d4' : '#7892a8';
          ctx.fillRect(x, y, 1, 1);
        }
      ctx.fillStyle = '#d3e4ee';
      ctx.fillRect(Math.round(w * 0.3), Math.round(h * 0.4), Math.round(w * 0.25), 1);
    })
  );
}

export default class WeatherFX {
  constructor(scene, fx) {
    this.s = scene;
    this.fx = fx;
    this.type = null;
    this.items = [];
  }

  clear() {
    for (const o of this.items) o.destroy();
    this.items = [];
    this.clouds = this.gusts = this.leaves = this.rays = this.drops = this.puddles = null;
    this.fogRT = null;
  }

  img(key, depth, frame) {
    const i = this.s.add.image(0, 0, key, frame).setDepth(depth).setAlpha(0);
    this.items.push(i);
    return i;
  }

  build(L) {
    this.clear();
    this.type = L.type;
    if (this.s.dirtImg?.active) L.type === 'rain' ? this.s.dirtImg.setTint(0xc2b2ac) : this.s.dirtImg.clearTint(); // đất ướt sẫm lại
    for (const p of this.s.paveImgs || []) L.type === 'rain' ? p.setTint(0xb4b8c4) : p.clearTint();
    const v = this.s.cameras.main.worldView;
    if (L.cloud > 0)
      this.clouds = Array.from({ length: L.type === 'sun' ? 2 : 5 }, (_, i) => {
        const o = this.img(`wx_cloud${i % 2}`, 9200).setScale(rnd(0.9, 1.5)).setFlipX(i % 3 === 0);
        // chia đều theo chiều ngang để không dồn cục
        o.setPosition(v.x - 150 + ((i + rnd(0, 0.6)) * (v.width + 300)) / (L.type === 'sun' ? 2 : 5), rnd(v.y - 60, v.bottom + 60));
        o.sp = rnd(0.8, 1.2);
        return o;
      });
    if (L.type === 'sun' || L.type === 'wind') this.rays = [0, 1].map(() => this.img('wx_rays', 9340).setOrigin(0).setBlendMode(Phaser.BlendModes.ADD));
    if (L.type === 'wind') {
      this.gusts = Array.from({ length: 7 }, () => Object.assign(this.img('wx_gust', 9310), { life: rnd(-2, 0) }));
      const sid = season().id;
      const key = sid === 'spring' ? 'fx_petal' : 'fx_leaf';
      this.leaves = Array.from({ length: 22 }, () => {
        const o = this.img(key, 9305).setAlpha(1).setPosition(rnd(v.x, v.right), rnd(v.y, v.bottom));
        if (sid === 'summer') o.setTintFill([0x7fae4a, 0x5f8f3c, 0x9cc060][Math.floor(rnd(0, 2.99))]);
        if (sid === 'winter') o.setTintFill(0xf2f8ff);
        return Object.assign(o, { t: rnd(0, 9), sp: rnd(0.7, 1.4) });
      });
    }
    if (L.type === 'rain') {
      this.drops = Array.from({ length: 64 }, () => Object.assign(this.img('wx_splash', -500, 0), { t: rnd(-0.6, 0) }));
      this.makePuddles();
    }
  }

  // Vũng nước đọng trên đường (chỗ hai ô đường liền nhau)
  makePuddles() {
    const T = this.s.terrain;
    this.puddles = [];
    if (!T) return;
    const hard = (x, y) => [T.path, T.plaza, T.road].some((set) => set.has(`${x},${y}`));
    for (const set of [T.path, T.plaza, T.road])
      for (const k of set) {
        const [x, y] = k.split(',').map(Number);
        const h = (x * 73 + y * 151 + x * y * 7) % 100;
        if (h >= 11 || !hard(x + 1, y) || (!hard(x, y + 1) && !hard(x, y - 1))) continue;
        this.puddles.push(this.img(`wx_puddle${h % 2}`, -870).setPosition((x + 1) * TILE + (h % 5) - 2, y * TILE + 8).setFlipX(h % 3 === 0));
      }
  }

  update(time, dt, L, gust) {
    if (!this.fx.outdoor) return;
    if (L.type !== this.type) this.build(L);
    const v = this.s.cameras.main.worldView;
    const W = L.wind;
    if (this.clouds) {
      const a = (L.type === 'sun' ? 0.2 : L.type === 'cloud' ? 0.42 * L.cloud : 0.3) * L.day;
      for (const c of this.clouds) {
        const hw = c.displayWidth / 2, hh = c.displayHeight / 2;
        c.x += (6 + 16 * W) * c.sp * dt;
        c.y += 2.5 * W * dt;
        if (c.x - hw > v.right + 60) (c.x = v.x - hw - rnd(5, 50)), (c.y = rnd(v.y, v.bottom));
        else if (c.x + hw < v.x - 60) (c.x = v.right + hw + 5), (c.y = rnd(v.y, v.bottom));
        if (c.y - hh > v.bottom + 40) c.y = v.y - hh - 5;
        else if (c.y + hh < v.y - 40) c.y = v.bottom + hh + 5;
        c.setAlpha(a);
      }
    }
    if (this.rays) {
      // nắng xiên rõ nhất buổi sáng và xế chiều, giữa trưa nhạt
      const h = this.fx.hour();
      const low = Math.min(1, Math.abs(h - 12.5) / 4);
      this.rays.forEach((r, i) => {
        r.setFlipX(h > 12.5); // sáng nắng từ trái, chiều nắng từ phải
        const w = v.width * (i ? 1.35 : 1.05);
        r.setPosition(h > 12.5 ? v.right + 4 - w : v.x - 4, v.y - 4).setDisplaySize(w, v.height * 1.05);
        r.setAlpha(L.sun * (0.1 + 0.2 * low) * (0.72 + 0.28 * Math.sin(time / (i ? 2300 : 3100) + i * 2)));
      });
    }
    if (this.gusts)
      for (const g of this.gusts) {
        g.life += dt * 0.75;
        if (g.life > 1) {
          g.life = rnd(-1.2, 0);
          g.setPosition(rnd(v.x - 60, v.right - 40), rnd(v.y, v.bottom)).setScale(rnd(0.8, 1.5), rnd(0.7, 1.1));
        }
        g.x += 150 * dt * gust;
        g.setAlpha(g.life > 0 ? Math.sin(Math.PI * g.life) * 0.5 * Math.min(1, gust) : 0);
      }
    if (this.leaves)
      for (const o of this.leaves) {
        o.t += dt * o.sp;
        o.x += (30 + 62 * gust) * o.sp * dt;
        o.y += (12 + Math.sin(o.t * 3.1) * 34) * dt;
        o.angle = o.t * 260;
        if (o.x > v.right + 12) (o.x = v.x - 8), (o.y = rnd(v.y - 20, v.bottom));
        else if (o.x < v.x - 14) o.x = v.right + 8;
        if (o.y > v.bottom + 12) o.y = v.y - 8;
        else if (o.y < v.y - 14) o.y = v.bottom + 8;
      }
    if (this.drops) {
      const water = this.s.terrain?.water;
      const n = Math.round(this.drops.length * (0.25 + 0.75 * L.rain));
      this.drops.forEach((d, i) => {
        d.t += dt * 1000;
        if (d.t < 0) return;
        if (d.t >= 300 || !d.on) {
          // giọt mới: chỗ ngẫu nhiên trong khung nhìn
          d.on = i < n;
          d.t = -rnd(0, 260);
          d.setAlpha(0);
          if (!d.on) return;
          let x = rnd(v.x, v.right), y = rnd(v.y, v.bottom);
          let ring = water?.has(`${Math.floor(x / TILE)},${Math.floor(y / TILE)}`);
          if (!ring && i % 6 === 0 && this.puddles.length) {
            const p = this.puddles[Math.floor(rnd(0, this.puddles.length - 0.01))];
            if (v.contains(p.x, p.y)) (x = p.x + rnd(-3, 3)), (y = p.y), (ring = true);
          }
          d.setTexture(ring ? 'wx_ring' : 'wx_splash', 0).setPosition(x, y).setDepth(ring ? -835 : -500);
          return;
        }
        d.setFrame(Math.floor(d.t / 75)).setAlpha(0.75);
      });
      for (const p of this.puddles) p.setAlpha(0.5 + 0.35 * L.rain);
    }
    this.fog(L, v, dt, W);
  }

  // Màn sương: nền mỏng + hai lớp loang trôi ngược tốc độ, thưa quanh người chơi để vẫn thấy đường
  fog(L, v, dt, W) {
    if (L.fog <= 0.02) return void this.fogRT?.setVisible(false);
    const s = this.s, cam = s.cameras.main;
    if (!this.fogRT) {
      const w = Math.ceil(cam.width / cam.zoom) + 8, h = Math.ceil(cam.height / cam.zoom) + 8;
      this.fogRT = s.add.renderTexture(0, 0, w, h).setOrigin(0).setDepth(9320);
      this.fogT = [0, 1].map(() => s.make.tileSprite({ x: 0, y: 0, width: w, height: h, key: 'wx_fog', add: false }).setOrigin(0));
      this.fogT[1].setTileScale(1.7, 1.2);
      this.fogBrush = s.make.image({ key: 'light_brush', add: false }).setOrigin(0.5);
      this.items.push(this.fogRT, ...this.fogT, this.fogBrush);
      this.drift = 0;
    }
    this.drift += dt * (5 + 14 * W);
    const ox = Math.floor(v.x) - 4, oy = Math.floor(v.y) - 4;
    const rt = this.fogRT.setVisible(true).setPosition(ox, oy);
    rt.clear();
    rt.fill(0xd6e0e4, 0.26 * L.fog);
    const [a, b] = this.fogT;
    a.setTilePosition(ox - this.drift, oy).setAlpha(0.62 * L.fog);
    b.setTilePosition((ox + 90 - this.drift * 0.45) / 1.7, (oy + this.drift * 0.12) / 1.2).setAlpha(0.5 * L.fog);
    rt.draw(a);
    rt.draw(b);
    const p = s.player;
    if (p) {
      this.fogBrush.setPosition(p.x - ox, p.y - 8 - oy).setScale(1.7).setAlpha(0.62);
      rt.erase(this.fogBrush);
    }
  }
}
