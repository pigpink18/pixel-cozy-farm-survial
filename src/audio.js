// ============================================================
//  Đạo diễn âm thanh: nhạc nền theo nơi / giờ / thời tiết / lúc đánh nhau,
//  tiếng môi trường (gió, mưa, suối, chim, lửa trại) và tiếng hiệu ứng có biến thể.
//  Nhạc & tiếng do máy tự tạo bằng code (chill, không u ám) — xem tools/make_music.py, tools/make_music_world.py, tools/make_sfx.py
// ============================================================
import Phaser from 'phaser';
import { state, season } from './state.js';
import { weatherNow } from './weather.js';
import { festivalActive } from './festivals.js';
import { LOOPS, LOOP_START } from './musicLoops.js';

const BASE = 'assets/audio/';
export const MUSIC_VOL = 0.4; // nhân với thanh "Nhạc" trong Cài đặt (mặc định 0.7)
const SFX_VOL = 0.95; // tiếng hiệu ứng chung (file đã cân độ to theo loại trong make_sfx.py)
const MAX_SFX = 10; // tối đa số tiếng hiệu ứng kêu cùng lúc

// Danh sách nhạc cho từng bối cảnh (phát lần lượt, nối tiếp nhau)
const PLAYLISTS = {
  farm: ['porch_morning', 'dusty_garden', 'slow_harvest'],
  farm_summer: ['cicada_noon', 'dusty_garden', 'slow_harvest'],
  farm_autumn: ['falling_leaves', 'slow_harvest', 'porch_morning'],
  farm_winter: ['quiet_snow', 'slow_harvest'],
  rain: ['rain_on_tin', 'radio_rainy'],
  night: ['ember_night', 'starlit_rows'],
  camp: ['campfire_talk', 'old_village'],
  forest: ['wild_path'],
  forest_free: ['sunny_clearing'],
  town: ['empty_streets'],
  town_free: ['open_road'],
  shop: ['shop_bell'],
  quarry: ['copper_canyon'],
  cave_earth: ['deep_hum'], // hầm trú ẩn trong rừng
  cave_mine: ['lantern_shaft'],
  cave_ice: ['frost_hollow'],
  cave_lava: ['ember_depths'],
  cave_crystal: ['crystal_choir'],
  // Đánh nhau: zombie thường / bầy thú / gấu / thủ trại ban đêm (đều lặp liền mạch)
  fight: ['scrap_fight'],
  fight_hunt: ['pack_hunt'],
  fight_bear: ['bear_den'],
  fight_raid: ['last_fence'],
  fest: ['festival_lights'],
};
const isFight = (id) => !!id && id.startsWith('fight');
const FIGHT_RANK = { fight: 0, fight_hunt: 1, fight_bear: 2, fight_raid: 3 };
const KEEP_MUSIC = 4; // giữ tối đa mấy bài đã giải nén trong bộ nhớ (mỗi bài stereo ~30 MB, điện thoại dễ hết RAM)
export const RADIO = [
  ['radio_sunday', 'Chủ nhật nắng'],
  ['radio_rainy', 'Ngày mưa'],
  ['festival_lights', 'Vui vẻ'],
  ['open_road', 'Đường xa'],
];

// Tiếng hiệu ứng: số biến thể, âm lượng, khoảng cao độ ngẫu nhiên
export const SFX_DEF = {
  click: { n: 2, v: 0.6, r: [0.97, 1.05] },
  open: { n: 1, v: 0.5 },
  close: { n: 1, v: 0.45 },
  cancel: { n: 1, v: 0.6 },
  success: { n: 2, v: 0.7 },
  coin: { n: 3, v: 0.6, r: [0.95, 1.08] },
  harvest: { n: 2, v: 0.7, r: [0.95, 1.08] },
  plant: { n: 1, v: 0.7, r: [0.9, 1.15] },
  grass: { n: 2, v: 0.7, r: [0.9, 1.15] },
  hoe: { n: 2, v: 0.8, r: [0.9, 1.1] },
  chop: { n: 2, v: 0.8, r: [0.9, 1.1] },
  pick: { n: 2, v: 0.8, r: [0.9, 1.12] },
  water: { n: 2, v: 0.7, r: [0.95, 1.1] },
  splash: { n: 2, v: 0.7, r: [0.9, 1.1] },
  talk: { n: 4, v: 0.5, r: [0.95, 1.1] },
  hurt: { n: 2, v: 0.9 },
  swing: { n: 3, v: 0.6, r: [0.9, 1.15] },
  monster: { n: 3, v: 0.7, r: [0.9, 1.1] },
  zdie: { n: 2, v: 0.8, r: [0.92, 1.05] },
  boom: { n: 1, v: 0.9, r: [0.85, 0.95] },
  thunder: { n: 2, v: 0.9, r: [0.9, 1.08] },
  shot: { n: 1, v: 0.75, r: [0.95, 1.08] },
  shotgun: { n: 1, v: 0.9, r: [0.9, 1.0] },
  rifle: { n: 1, v: 0.85, r: [0.8, 0.88], file: 'shot' },
  empty: { n: 1, v: 0.7, r: [0.95, 1.05] },
  groan: { n: 4, v: 0.7, r: [0.9, 1.1] },
  alert: { n: 1, v: 0.6 },
  ladder: { n: 1, v: 0.6 },
  door: { n: 1, v: 0.5, r: [0.95, 1.05] },
  heal: { n: 1, v: 0.7 },
  eat: { n: 1, v: 0.7, r: [0.9, 1.1] },
  bird: { n: 1, v: 0.18, r: [0.85, 1.3] },
  dog: { n: 1, v: 0.5, r: [0.9, 1.1] },
  fire: { n: 2, v: 0.2, r: [0.8, 1.2] },
  levelup: { n: 1, v: 0.7, jingle: true },
  fanfare: { n: 1, v: 0.7, jingle: true },
  secret: { n: 1, v: 0.7, jingle: true },
  gameover: { n: 1, v: 0.7, jingle: true },
  animal: { n: 1, v: 0.6, r: [0.95, 1.05] },
  search: { n: 1, v: 0.7, r: [0.9, 1.1] },
  // bước chân theo mặt đất, né, nhịp tim khi sắp chết
  step_grass: { n: 3, v: 0.5, r: [0.92, 1.1] },
  step_dirt: { n: 3, v: 0.5, r: [0.92, 1.1] },
  step_wood: { n: 3, v: 0.5, r: [0.94, 1.08] },
  step_stone: { n: 3, v: 0.5, r: [0.94, 1.08] },
  dodge: { n: 2, v: 0.8, r: [0.95, 1.08] },
  heart: { n: 1, v: 0.9 },
  // giao chiến zombie (tools/make_sfx.py)
  zsnarl: { n: 3, v: 0.8, r: [0.92, 1.08] },
  growl: { n: 3, v: 0.8, r: [0.92, 1.08] },
  howl: { n: 1, v: 0.7, r: [0.92, 1.06] },
  squeak: { n: 3, v: 0.6, r: [0.9, 1.15] },
  flap: { n: 1, v: 0.6, r: [0.9, 1.15] },
  zbite: { n: 2, v: 0.9, r: [0.95, 1.05] },
  zhit: { n: 3, v: 0.8, r: [0.9, 1.12] },
  zmoan: { n: 4, v: 0.7, r: [0.9, 1.08] },
  slash: { n: 3, v: 0.7, r: [0.95, 1.1] },
  impact: { n: 2, v: 0.9, r: [0.9, 1.1] },
};
const AMB = ['wind', 'rain', 'river', 'crickets'];
const OUTDOOR = new Set(['farm', 'village', 'forest', 'town', 'quarry', 'base']);
const INDOOR = new Set(['home', 'shop', 'npchome', 'ruin', 'pen']);

export function loadSfx(load) {
  for (const [k, d] of Object.entries(SFX_DEF)) {
    if (d.file) continue;
    for (let i = 0; i < d.n; i++) load.audio(`sfx_${k}_${i}`, `${BASE}sfx/${k}_${i}.wav`);
  }
}

export const musicOn = () => !state.muted && (state.musicVol ?? 0.7) > 0;

// Bài lặp: phát đúng một vòng rồi nối liền vào đầu vòng, không hụt tiếng (src/musicLoops.js)
export function playMusic(snd, name) {
  if (!LOOPS[name]) return snd.play({ volume: 0 }); // phải ghi rõ volume: Phaser đặt lại về 1 khi play()
  snd.addMarker({ name: 'loop', start: LOOP_START, duration: LOOPS[name], config: { loop: true, volume: 0 } });
  return snd.play('loop');
}

// Nhạc màn tựa: tải ngầm, chờ cú chạm đầu tiên mở khoá âm thanh; xoay máy (dựng lại màn) vẫn phát tiếp
const TITLE = 'ashen_dawn';
export function titleMusic(scene) {
  const key = `mus_${TITLE}`;
  const start = () => {
    if (!scene.scene.isActive() || scene.leaving || !musicOn() || scene.sound.get(key)) return;
    const snd = scene.sound.add(key, { volume: 0 });
    playMusic(snd, TITLE);
    scene.tweens.add({ targets: snd, volume: { from: 0, to: MUSIC_VOL * (state.musicVol ?? 0.7) }, duration: 2500 });
  };
  const cur = scene.sound.get(key);
  if (cur) return cur.setVolume(MUSIC_VOL * (state.musicVol ?? 0.7));
  const ready = () => (scene.sound.locked ? scene.sound.once('unlocked', start) : start());
  if (scene.cache.audio.exists(key)) return ready();
  scene.load.once(`filecomplete-audio-${key}`, ready);
  scene.load.audio(key, `${BASE}music/${TITLE}.m4a`);
  scene.load.start();
}
export function stopTitleMusic(scene, ms) {
  const snd = scene.sound.get(`mus_${TITLE}`);
  if (snd) scene.tweens.add({ targets: snd, volume: 0, duration: ms });
  scene.events.once('shutdown', () => scene.sound.removeByKey(`mus_${TITLE}`));
}

export default class AudioDirector {
  constructor(ui) {
    this.ui = ui;
    this.sound = ui.sound;
    this.cur = null; // { list, idx, snd, key }
    this.listId = null;
    this.radio = -1; // đài trong nhà: -1 = tắt
    this.amb = {};
    this.ambVol = {};
    this.lastPlay = {};
    this.nextBird = 0;
    this.nextFire = 0;
    this.duckUntil = 0;
    this.started = false;
    // Nén nhẹ toàn bộ đầu ra: nhiều tiếng cùng lúc (súng + zombie + nhạc) không vỡ, tiếng nhỏ vẫn nghe rõ
    const snd = this.sound;
    if (snd.context && snd.masterVolumeNode && !snd._comp) {
      const c = (snd._comp = snd.context.createDynamicsCompressor());
      c.threshold.value = -18, c.ratio.value = 3.5, c.attack.value = 0.004, c.release.value = 0.18;
      snd.masterVolumeNode.disconnect();
      snd.masterVolumeNode.connect(c).connect(snd.context.destination);
    }
    ui.time.addEvent({ delay: 400, loop: true, callback: () => this.tick() });
    ui.events.once('shutdown', () => this.stopAll());
  }

  // Đổi âm lượng mượt; an toàn cả khi tiếng đã bị huỷ giữa chừng
  fade(snd, to, ms, done) {
    if (!snd) return;
    if (snd._fade) snd._fade.remove();
    const o = { v: snd.currentConfig?.volume ?? snd.volume }; // snd.volume báo 1 ngay sau play() vì loa chưa kịp nhận giá trị mới
    snd._fade = this.ui.tweens.add({
      targets: o, v: to, duration: ms,
      onUpdate: () => snd.manager && !snd.pendingRemove && (snd.volume = o.v),
      onComplete: () => {
        snd._fade = null;
        if (done && snd.manager) done();
      },
    });
  }
  fadeOut(snd, ms) {
    this.fade(snd, 0, ms, () => snd.destroy());
  }

  get world() {
    return this.ui.scene.get('World');
  }

  // ---------- Tiếng hiệu ứng ----------
  sfx(name, volume = 0.5, pitch = 1, pan = 0) {
    const d = SFX_DEF[name];
    if (!d || state.muted) return;
    const now = this.ui.time.now;
    // cùng một tiếng không kêu dồn dập (tiếng giao diện/xu nghỉ lâu hơn)
    const gap = { click: 90, coin: 140, success: 260, grass: 120, talk: 70, groan: 900, monster: 250, bird: 0, zmoan: 700, zsnarl: 260, growl: 400, howl: 6000, squeak: 220, flap: 300, zhit: 70, impact: 50, slash: 50 }[name] ?? 80;
    if (now - (this.lastPlay[name] || 0) < gap) return;
    if (name === 'door' || d.jingle) pan = 0;
    const busy = this.sound.getAllPlaying().filter((x) => x.key.startsWith('sfx_')).length;
    if (busy >= MAX_SFX && !d.jingle && name !== 'hurt') return; // quá nhiều tiếng cùng lúc → bỏ bớt
    this.lastPlay[name] = now;
    const key = `sfx_${d.file || name}_${Math.floor(Math.random() * d.n)}`;
    if (!this.ui.cache.audio.exists(key)) return;
    const rate = (d.r ? Phaser.Math.FloatBetween(d.r[0], d.r[1]) : 1) * pitch; // pitch: giọng trầm/bổng theo loại zombie
    this.sound.play(key, { volume: Math.min(1, volume * 2 * d.v * SFX_VOL * (state.sfxVol ?? 0.8)), rate, pan });
    if (d.jingle) this.duck(name === 'gameover' ? 3500 : 2200);
  }

  // Nhạc nhỏ lại khi có đoạn nhạc thưởng (lên cấp, giải phóng vùng...)
  duck(ms) {
    this.duckUntil = this.ui.time.now + ms;
    this.applyMusicVol(0.5);
  }

  // ---------- Đài trong nhà ----------
  nextRadio() {
    this.radio = this.radio + 1 >= RADIO.length ? -1 : this.radio + 1;
    this.tick(true);
    return this.radio < 0 ? null : RADIO[this.radio][1];
  }

  // ---------- Chọn nhạc ----------
  pickList() {
    const w = this.world;
    const map = w?.mapId || 'farm';
    if (map === 'home' && this.radio >= 0) return `radio${this.radio}`;
    if (map !== 'home') this.radio = -1;
    const c = w?.combat;
    if (c && w.time && c.chaseAt && w.time.now - c.chaseAt < 5000) return this.fightList(c);
    const h = (state.time || 0) / 60;
    const night = h >= 19.5 || h < 5;
    if (map === 'mine') return `cave_${w.mineTheme || 'earth'}`;
    if (map === 'quarry') return 'quarry';
    if (map === 'ruin') return (state.zones?.town?.infection ?? 100) <= 0 ? 'town_free' : 'town';
    if (map === 'base') return (state.zones?.base?.infection ?? 100) <= 0 ? 'town_free' : 'town';
    if (map === 'forest' || map === 'town') return (state.zones?.[map]?.infection ?? 100) <= 0 ? `${map}_free` : map;
    if (map === 'village' || map === 'shop' || map === 'npchome') {
      if (festivalActive()) return 'fest';
      if (map === 'shop') return 'shop';
      if (map === 'village' && night) return 'night';
      return map === 'village' && state.weather === 'rain' ? 'rain' : 'camp';
    }
    if (night) return 'night';
    if (state.weather === 'rain') return 'rain';
    const list = `farm_${season().id}`;
    return PLAYLISTS[list] ? list : 'farm';
  }

  // Nhạc đánh nhau theo kẻ địch gần nhất; đang đánh thì chỉ đổi lên bài "nặng" hơn, không nhảy qua nhảy lại
  fightList(c) {
    const p = this.world.player;
    let id = 'fight';
    for (const m of c.monsters) {
      if (!m.zombie || !m.sprite?.active || !p) continue;
      if (Math.hypot(m.sprite.x - p.x, m.sprite.y - p.y) > 240) continue;
      const k = m.raid ? 'fight_raid' : m.type === 'bear' ? 'fight_bear' : m.cfg.beast ? 'fight_hunt' : 'fight';
      if (FIGHT_RANK[k] > FIGHT_RANK[id]) id = k;
    }
    return isFight(this.listId) && FIGHT_RANK[this.listId] >= FIGHT_RANK[id] ? this.listId : id;
  }

  listTracks(id) {
    if (id.startsWith('radio')) return [RADIO[+id.slice(5)][0]];
    return PLAYLISTS[id] || PLAYLISTS.farm;
  }

  targetVol() {
    const map = this.world?.mapId;
    let v = MUSIC_VOL * (state.musicVol ?? 0.7);
    if (INDOOR.has(map) && this.radio < 0) v *= 0.7;
    if (isFight(this.listId)) v *= 1.1;
    if (this.ui.time.now < this.duckUntil) v *= 0.3;
    return musicOn() ? v : 0;
  }

  applyMusicVol(fadeMs = 600) {
    this.fade(this.cur?.snd, this.targetVol(), fadeMs);
  }

  // Tải nhạc khi cần (không bắt người chơi chờ lúc mở game)
  ensure(key, url, cb) {
    if (this.ui.cache.audio.exists(key)) return cb();
    const load = this.ui.load;
    load.once(`filecomplete-audio-${key}`, cb);
    if (!this.loading?.has(key)) {
      (this.loading ||= new Set()).add(key);
      load.audio(key, url);
      if (!load.isLoading()) load.start();
    }
  }

  switchTo(listId) {
    this.listId = listId;
    const tracks = this.listTracks(listId);
    // Bắt đầu ở bài ngẫu nhiên cho đỡ nhàm
    const idx = Math.floor(Math.random() * tracks.length);
    this.playTrack(listId, idx, isFight(listId) ? 500 : 1800);
  }

  playTrack(listId, idx, fade) {
    const tracks = this.listTracks(listId);
    const name = tracks[idx % tracks.length];
    const key = `mus_${name}`;
    this.ensure(key, `${BASE}music/${name}.m4a`, () => {
      if (this.listId !== listId) return; // đã đổi bối cảnh trong lúc tải
      if (this.cur?.key === key && this.cur.snd?.isPlaying) return;
      const old = this.cur?.snd;
      if (old) this.fadeOut(old, fade);
      const snd = this.sound.add(key, { volume: 0 });
      snd.once('complete', () => {
        if (this.cur?.snd !== snd) return;
        snd._fade?.remove();
        snd.destroy();
        this.cur = null;
        // nghỉ một chút rồi sang bài kế
        // hết bài thì nghỉ 20–45 giây (chỉ còn tiếng môi trường) rồi mới sang bài kế — đỡ mệt tai
        const rest = Phaser.Math.Between(20000, 45000);
        this.restUntil = this.ui.time.now + rest;
        this.ui.time.delayedCall(rest, () => this.listId === listId && !this.cur && this.playTrack(listId, idx + 1, 2500));
      });
      playMusic(snd, name);
      this.cur = { listId, idx, key, snd };
      this.trimMusic(key);
      this.fade(snd, this.targetVol(), fade);
    });
  }

  // Bỏ bớt bài cũ khỏi bộ nhớ (trình duyệt vẫn giữ file nén, lần sau mở lại nhanh)
  trimMusic(key) {
    const q = (this.recent = (this.recent || []).filter((k) => k !== key));
    q.push(key);
    const title = 'mus_ashen_dawn';
    if (!q.includes(title) && this.ui.cache.audio.exists(title)) q.unshift(title);
    for (let i = 0; q.length > KEEP_MUSIC && i < q.length; ) {
      if (this.sound.getAll(q[i]).length) i++; // còn đang nhỏ dần thì để lần sau
      else {
        this.ui.cache.audio.remove(q[i]);
        this.loading?.delete(q[i]);
        q.splice(i, 1);
      }
    }
  }

  // ---------- Tiếng môi trường ----------
  ambTargets() {
    const w = this.world;
    const map = w?.mapId;
    const out = OUTDOOR.has(map);
    const h = (state.time || 0) / 60;
    const night = h >= 19.5 || h < 5;
    const L = weatherNow();
    const rain = L.rain > 0 && map !== 'mine';
    const zone = map === 'forest' || map === 'town' || map === 'base';
    const t = { wind: 0, rain: 0, river: 0, crickets: 0 };
    if (out && night && !rain && season().id !== 'winter') t.crickets = zone ? 0.05 : 0.12; // đêm quê có dế; vùng zombie thì im ắng đáng ngờ
    if (out) {
      t.wind = zone ? 0.1 : night ? 0.07 : 0.03;
      if (L.type === 'wind') t.wind = 0.12 + 0.12 * L.k; // gió lớn: ù ù từng cơn
      else if (L.type === 'snow' || L.type === 'cloud') t.wind = Math.max(t.wind, 0.08);
      else if (L.type === 'fog') t.wind *= 0.4; // sương: im ắng
      else if (L.storm) t.wind = Math.max(t.wind, 0.12);
    } else if (L.type === 'wind' && INDOOR.has(map)) t.wind = 0.04;
    if (rain) t.rain = out ? 0.08 + 0.16 * L.rain : INDOOR.has(map) ? 0.04 + 0.04 * L.rain : 0;
    if (out && w?.waterTiles?.size && w.player) {
      const px = w.player.x / 16, py = w.player.y / 16;
      let best = 99;
      for (const k of w.waterTiles) {
        const i = k.indexOf(',');
        const d = Math.hypot(+k.slice(0, i) - px, +k.slice(i + 1) - py);
        if (d < best) best = d;
      }
      t.river = 0.14 * Phaser.Math.Clamp(1 - (best - 1) / 6, 0, 1);
    }
    return t;
  }

  tickAmbient() {
    const t = this.ambTargets();
    for (const k of AMB) {
      const want = state.muted ? 0 : t[k] * ((state.sfxVol ?? 0.8) / 0.8);
      if (want > 0 && !this.amb[k] && !this.amb[`_${k}`]) {
        this.amb[`_${k}`] = true;
        this.ensure(`amb_${k}`, `${BASE}amb/${k}.wav`, () => {
          const snd = this.sound.add(`amb_${k}`, { loop: true, volume: 0 });
          snd.play({ loop: true, volume: 0 });
          this.amb[k] = snd;
        });
      }
      const snd = this.amb[k];
      if (snd && !snd._fade && Math.abs(snd.volume - want) > 0.01) this.fade(snd, want, 900);
    }
    // Chim hót ban ngày, lửa trại tí tách
    const w = this.world;
    const map = w?.mapId;
    const now = this.ui.time.now;
    const h = (state.time || 0) / 60;
    const calm = map === 'farm' || map === 'village' || (map === 'forest' && (state.zones?.forest?.infection ?? 100) <= 0);
    if (calm && h >= 5.5 && h < 18 && ['sun', 'cloud', 'wind'].includes(state.weather) && now > this.nextBird && season().id !== 'winter') {
      this.nextBird = now + Phaser.Math.Between(14000, 32000); // chim hót thưa, nhỏ
      const n = Phaser.Math.Between(1, 2);
      for (let i = 0; i < n; i++) this.ui.time.delayedCall(i * Phaser.Math.Between(260, 420), () => this.sfx('bird', 0.35));
    }
    if (map === 'village' && w?.player && now > this.nextFire) {
      this.nextFire = now + Phaser.Math.Between(500, 1300);
      const d = Phaser.Math.Distance.Between(w.player.x, w.player.y, 20 * 16 + 8, 15 * 16 + 8);
      if (d < 110) this.sfx('fire', 0.5 * (1 - d / 110) + 0.05);
    }
  }

  // ---------- Vòng lặp ----------
  tick(force = false) {
    if (this.sound.locked) return;
    this.started = true;
    const id = this.pickList();
    // Đánh nhau xong: chờ một chút mới đổi lại nhạc để khỏi giật cục
    if (force || id !== this.listId) {
      if (musicOn()) this.switchTo(id);
      else this.listId = null;
    } else if (!this.cur && musicOn() && this.listId && this.ui.time.now >= (this.restUntil || 0)) this.playTrack(this.listId, 0, 1500);
    if (!musicOn() && this.cur) {
      const old = this.cur.snd;
      this.cur = null;
      this.listId = null;
      this.fadeOut(old, 500);
    }
    if (this.cur && !this.cur.snd._fade) {
      const v = this.targetVol();
      if (Math.abs(this.cur.snd.volume - v) > 0.01) this.applyMusicVol(800);
    }
    this.tickAmbient();
  }

  stopAll() {
    this.cur?.snd?.destroy();
    for (const k of AMB) this.amb[k]?.destroy();
  }
}
