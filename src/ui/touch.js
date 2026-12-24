// ============================================================
//  Nút điều khiển trên điện thoại: cần đi bên trái, cụm nút bên phải.
//  Nút to tự đổi chữ + hình theo việc trước mặt (Hái, Chặt, Nói, Vào...), giữ để làm liên tục.
//  Vùng có quái: thêm nút Đánh (tự cầm vũ khí) và Né. Đói / bị thương: nút ăn nhanh.
//  Hình: tools/make_touch.py
// ============================================================
import { state, ui, bus, count } from '../state.js';
import { ITEMS } from '../config.js';
import { FOOD_MAX } from '../survival.js';
import { maxHp } from '../skills.js';
import { pickWeapon } from '../combat.js';
import { FONT } from './theme.js';
import { hiIcon } from './icons.js';

// [mẫu chữ gợi ý, chữ trên nút, hình (atlas touch) hoặc dụng cụ, giữ được để lặp]
const ACTS = [
  [/cần Rìu|cầm Rìu|^Chặt/, 'Chặt', 'tool_axe', true],
  [/cần Cuốc chim|cầm Cuốc chim|^Đập|^Đào/, 'Đập', 'tool_pickaxe', true],
  [/^Cuốc/, 'Cuốc', 'tool_hoe', true],
  [/^Lấp/, 'Lấp', 'tool_hoe'],
  [/^Tưới/, 'Tưới', 'tool_can', true],
  [/^(Múc|Lấy) nước/, 'Lấy nước', 'tool_can'],
  [/^Câu cá/, 'Câu cá', 'tool_rod'],
  [/^(Đánh|Bắn|Ném|Vung)/, null, 'held', true],
  [/^Gieo/, 'Gieo', 'held', true],
  [/^(Đặt|Bón|Ăn|Dùng)/, null, 'held'],
  [/^Thu hoạch/, 'Thu', 'hand', true],
  [/^(Nhặt|Hái|Nhổ|Dọn)/, null, 'hand', true],
  [/^(Thu|Lấy|Nhận|Gỡ)/, null, 'hand'],
  [/^(Nói chuyện|Mua bán)/, 'Nói', 'talk'],
  [/^Vuốt ve/, 'Vuốt ve', 'heart'],
  [/^Cho /, 'Cho ăn', 'heart'],
  [/^(Vào|Lên|Xuống)/, null, 'door'],
  [/^Lục/, 'Lục', 'search'],
  [/^(Mở|Xem)/, null, 'search'],
  [/^Đi ngủ/, 'Ngủ', 'moon'],
];
export function describeAct(act) {
  if (!act?.label) return null;
  const tool = /c[ầâ][nm] (Rìu|Cuốc chim)/.test(act.label) && state.gotTools && state.autoTool !== false; // bấm là tự đổi dụng cụ
  if (!act.ok && !tool) return null;
  for (const [re, name, icon, rep] of ACTS) if (re.test(act.label)) return { name: name || act.label.split(' ')[0], icon, rep };
  return { name: 'Dùng', icon: 'use' };
}

// Món nên dùng ngay: máu thấp → đồ cứu thương, đói → đồ ăn không gây hại
function quickFood() {
  const hurt = state.hp < maxHp() * 0.6, hungry = (state.food ?? FOOD_MAX) < FOOD_MAX * 0.5;
  if (!hurt && !hungry) return null;
  const have = Object.entries(ITEMS).filter(([id]) => count(id) > 0);
  const best = (f) => have.filter(([, it]) => f(it) > 0).sort((a, b) => f(a[1]) - f(b[1]))[0]?.[0]; // dùng món nhỏ trước, để dành món quý
  return (hurt && best((it) => it.heal || 0)) || best((it) => (it.eat && !it.cook && (it.eat.h || 0) >= 0 ? it.eat.e : 0)) || null;
}

const S = 3;
export default class TouchControls {
  constructor(scene) {
    const { W, H } = scene;
    this.s = scene;
    this.R = 60;
    this.joy = { x: 108, y: H - 162, id: null };
    this.layer = scene.add.container(0, 0);
    this.baseImg = scene.add.image(this.joy.x, this.joy.y, 'touch', 'base').setScale(S);
    this.thumb = scene.add.image(this.joy.x, this.joy.y, 'touch', 'thumb').setScale(S);
    this.layer.add([this.baseImg, this.thumb]);
    const ax = W - 88, ay = H - 158;
    this.btns = {
      act: this.button('act', ax, ay, 54, 'Làm'),
      atk: this.button('atk', ax - 22, ay - 108, 42, 'Đánh'),
      dodge: this.button('dodge', ax - 104, ay - 48, 36, 'Né'),
      eat: this.button('eat', ax - 108, ay + 36, 36, 'Ăn'),
    };
    this.btns.dodge.icon.setTexture('touch', 'dodge_i').setScale(2);
    this.hold = null;
    this.tips();
    scene.input.on('pointerdown', (p) => this.down(p));
    scene.input.on('pointermove', (p) => p.id === this.joy.id && this.move(p));
    scene.input.on('pointerup', (p) => this.up(p));
    scene.input.on('pointerupoutside', (p) => this.up(p));
  }

  button(name, x, y, r, label) {
    const s = this.s;
    const bg = s.add.image(0, 4, 'touch', name).setScale(S);
    const icon = s.add.image(0, r > 50 ? -10 : -6, 'touch', 'use').setScale(r > 50 ? 3 : 2);
    const t = s.add.text(0, r > 50 ? 29 : 20, label, { fontFamily: FONT, fontSize: r > 50 ? '24px' : '20px', color: '#fff6e4', stroke: '#1f1513', strokeThickness: 5, padding: { x: 3, y: 2 } }).setOrigin(0.5);
    const c = s.add.container(x, y, [bg, icon, t]);
    this.layer.add(c);
    return { name, x, y, r, c, bg, icon, t };
  }

  press(b, on) {
    b.bg.setFrame(on ? `${b.name}_on` : b.name);
    b.icon.y = (b.r > 50 ? -10 : -6) + (on ? 5 : 0);
    b.t.y = (b.r > 50 ? 29 : 20) + (on ? 5 : 0);
  }

  // Ngón tay chạm trúng nút / cần đi?
  at(x, y) {
    if (!this.layer.visible) return null;
    let best = null, bd = 1e9;
    for (const b of Object.values(this.btns)) {
      const d = Math.hypot(x - b.x, y - b.y) - b.r;
      if (b.c.visible && d < 12 && d < bd) (bd = d), (best = b);
    }
    return best || (Math.hypot(x - this.joy.x, y - this.joy.y) < this.R + 42 ? this.joy : null);
  }

  down(p) {
    if (ui.modal && ui.modal !== 'fish') return;
    const b = this.at(p.x, p.y);
    if (!b) return;
    if (b === this.joy) {
      if (ui.modal || this.joy.id !== null) return;
      this.joy.id = p.id;
      return this.move(p);
    }
    if (this.hold) this.press(this.hold.b, false);
    this.hold = { b, id: p.id, next: this.s.time.now + 420 };
    this.press(b, true);
    if (b.name === 'act') bus.emit('action', false), this.learn('act');
    else if (b.name === 'atk') bus.emit('attack');
    else if (b.name === 'dodge') bus.emit('dodge');
    else if (this.food) bus.emit('quickEat', this.food);
  }

  move(p) {
    let dx = p.x - this.joy.x, dy = p.y - this.joy.y;
    const len = Math.hypot(dx, dy), R = this.R;
    if (len > R) (dx *= R / len), (dy *= R / len);
    this.thumb.setPosition(this.joy.x + dx * 0.75, this.joy.y + dy * 0.75);
    ui.joy = len < 12 ? { x: 0, y: 0 } : { x: dx / R, y: dy / R };
    if (len > 30) this.learn('move');
  }

  up(p) {
    if (p.id === this.joy.id) this.release();
    if (this.hold?.id === p.id) this.press(this.hold.b, false), (this.hold = null);
  }

  release() {
    this.joy.id = null;
    ui.joy = { x: 0, y: 0 };
    this.thumb.setPosition(this.joy.x, this.joy.y);
  }

  // Lần đầu chơi: chữ chỉ dẫn cạnh nút, làm thử một lần là biến mất
  tips() {
    const tip = (x, y, msg, ox) => {
      const t = this.s.add.text(x, y, msg, this.s.tagText(14, '#ffdf94')).setOrigin(ox, 1);
      this.layer.add(t);
      this.s.tweens.add({ targets: t, y: y - 6, duration: 600, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
      return t;
    };
    this.tip = {};
    if (!state.touchTips?.move) this.tip.move = tip(16, this.joy.y - 76, 'Kéo để đi', 0);
    if (!state.touchTips?.act) this.tip.act = tip(this.s.W - 12, this.btns.act.y - 72, 'Lại gần đồ vật\nrồi bấm nút này', 1);
  }
  learn(k) {
    if (!this.tip[k]) return;
    state.touchTips = { ...(state.touchTips || {}), [k]: true };
    this.tip[k].destroy();
    delete this.tip[k];
  }

  setIcon(b, icon) {
    const sc = b.r > 50 ? 3 : 2;
    if (b.sig === icon) return;
    b.sig = icon;
    const [t, f] = icon.split('|');
    const [tex, frame] = hiIcon(this.s, t, /^\d+$/.test(f) ? +f : f || undefined); // khung số (hạt giống) phải trả lại dạng số
    b.icon.setTexture(tex, frame);
    b.icon.setScale(tex === 'items24' ? (sc > 2 ? 1 : 0.75) : (sc * 16) / Math.max(16, b.icon.width));
  }

  update(time) {
    const s = this.s, on = s.isTouch && !ui.deco && !ui.cine;
    this.layer.setVisible(on);
    if ((ui.modal || !on) && this.joy.id !== null) this.release();
    if (this.hold && (!on || (ui.modal && ui.modal !== 'fish'))) this.press(this.hold.b, false), (this.hold = null);
    if (!on) return;
    const { act, atk, dodge, eat } = this.btns;
    const cur = s.slots?.find((x) => x.it.key === state.sel)?.it;
    const held = cur ? `${cur.tex}|${cur.frame ?? ''}` : 'touch|use';
    // Nút to: đổi theo việc trước mặt; không có việc gì thì mờ đi
    const fish = ui.modal === 'fish';
    const d = fish ? { name: 'Kéo', icon: 'tool_rod' } : describeAct(ui.act);
    const sig = d ? d.name : 'Làm';
    if (act.t.text !== sig) {
      act.t.setText(sig);
      if (d && !this.hold) s.tweens.add({ targets: act.c, scale: { from: 1.1, to: 1 }, duration: 160 }); // nảy nhẹ khi có việc mới
    }
    this.setIcon(act, !d || d.icon === 'held' ? held : d.icon.startsWith('tool_') ? d.icon : `touch|${d.icon}`);
    act.c.setAlpha(d ? 1 : 0.8);
    if (act.dim !== !d) (act.dim = !d), act.bg.setTint(d ? 0xffffff : 0x9a8c80), act.icon.setAlpha(d ? 1 : 0.55), act.t.setAlpha(d ? 1 : 0.6);
    // Đánh + Né: chỉ ở nơi có quái
    const w = s.scene.get('World');
    const fight = !!w?.combat && !fish;
    const wp = fight ? pickWeapon() : null;
    atk.c.setVisible(!!wp);
    dodge.c.setVisible(fight);
    if (wp) this.setIcon(atk, `${wp.tex}|${wp.frame ?? ''}`);
    // Ăn / băng bó nhanh
    if (time > (this.foodAt || 0)) (this.foodAt = time + 400), (this.food = fish ? null : quickFood());
    eat.c.setVisible(!!this.food);
    if (this.food) {
      const it = ITEMS[this.food];
      this.setIcon(eat, `${it.tex}|${it.frame ?? ''}`);
      const label = it.heal ? 'Băng bó' : this.food === 'water' || this.food === 'milk' ? 'Uống' : 'Ăn';
      if (eat.t.text !== label) eat.t.setText(label);
    }
    if (this.tip.act) this.tip.act.setVisible(!atk.c.visible);
    // Giữ nút: chặt / cuốc / tưới / đánh liên tục
    if (this.hold && time > this.hold.next && !ui.modal) {
      this.hold.next = time + 260;
      if (this.hold.b === atk) bus.emit('attack');
      else if (this.hold.b === act && d?.rep) bus.emit('action', true);
    }
  }
}
