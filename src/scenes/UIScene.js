import Phaser from 'phaser';
import { ITEMS, NPCS, ANIMALS, SKILLS, XP_LEVELS, FESTIVALS, MAX_ENERGY, TICK_MS, DAY_END, DAYS_PER_SEASON, CHEST_SLOTS, BAG_START } from '../config.js';
import { isTouchDevice } from '../state.js';
import TouchControls from '../ui/touch.js';
import { hiIcon } from '../ui/icons.js';
import { state, ui, bus, changed, save, toast, sfx, season, clockText, hotbarItems, selected, count, resetGame, waterCap, hearts, addItem, bagSlots, bagHasRoom } from '../state.js';
import { skillLv, skillProgress, maxHp } from '../skills.js';
import { birthdayText } from '../festivals.js';
import { FOOD_MAX, hungerTick, baseLv } from '../survival.js';
import { BOOK, ACHIEVEMENTS, bookDone, achDone, claim, claimable, trackProgress } from '../collection.js';
import { craftRows, furnShopPanel, wallPanel, floorPanel } from '../shops.js';
import { FURN, FURN_CATS, ownedCount, ensureHome } from '../furniture.js';
import AudioDirector from '../audio.js';
import { WEATHER, OUTSIDE, weatherNow } from '../weather.js';
import { QUESTS, questNow, questIdx, questProgress, checkQuest } from '../quests.js';
import { growCrops } from '../crops.js';
import Fishing from '../fishing.js';
import { STORES } from '../config.js';
import { absMin } from '../hayday.js';
import { BUILDINGS } from '../config.js';
import { finishFactories } from '../hayday.js';
import { raidTick } from '../raid.js';
import { farmLevel, farmProgress, onHour, storeFor, storeUsed, storeCap, storable, upgradeStore, costText as hdCost } from '../hayday.js';

import { basePanel, craftPanel } from '../survivalPanels.js';
import { text, textLight, box, plate, buttonKey, C, FONT } from '../ui/theme.js';

const SLOT = 56;
const GAP = 6;

export default class UIScene extends Phaser.Scene {
  constructor() {
    super('UI');
  }

  create() {
    const { width: W, height: H } = this.scale;
    this.W = W;
    this.H = H;
    this.isTouch = isTouchDevice(this.sys.game) || !!state.touchPref; // điện thoại: vào game là luôn có nút, dù lần trước lỡ tắt
    this.uiRects = [];
    this.acc = 0;
    // Scene được dùng lại khi xoay máy: bỏ tham chiếu tới hình đã huỷ (nếu không bảng nhận đồ không tự tắt nữa)
    this.gains = [];
    this.gainTimer = this.hurtV = this.lowV = this.cineC = this.decoC = this.penBar = this.dialogC = this.panelC = this.panelDef = this.hotTrash = this.hotDrag = this.invDrag = null;
    ui.modal = null;
    this.mapId = this.scene.get('World')?.mapId || 'farm';

    // Lớp đêm & thời tiết nằm dưới cùng
    this.night = this.add.rectangle(0, 0, W, H, 0x0b1030, 1).setOrigin(0).setAlpha(0);
    this.weatherG = this.add.graphics();
    this.drops = Array.from({ length: 280 }, () => ({ x: Math.random() * W, y: Math.random() * H, s: Math.random() }));
    this.flash = this.add.rectangle(0, 0, W, H, 0xe4ecff, 1).setOrigin(0).setAlpha(0); // chớp
    this.boltIn = null;

    this.buildStatus();
    this.buildTopButtons();
    this.hotbar = this.add.container(0, 0);
    this.hotbarSig = '';
    this.buildHotbar();

    this.fishing = new Fishing(this);
    this.input.on('pointerdown', () => this.fishing.active && this.fishing.press());
    this.buildTouchControls();

    this.hintText = this.add.text(W / 2, H - SLOT - 44, '', { ...this.tagText(this.isTouch ? 17 : 15, '#ffdf94') }).setOrigin(0.5).setVisible(false);
    this.toastText = this.add.text(W / 2, H - SLOT - 82, '', this.tagText(this.isTouch ? 18 : 17)).setOrigin(0.5, 1).setAlign('center').setAlpha(0).setDepth(400).setWordWrapWidth(W - 120); // luôn nổi trên bảng cửa hàng
    this.keyHelp = this.add.text(W - 8, 54, 'WASD / click: đi  ·  Space: làm, đánh\nShift: né  ·  1–9: chọn đồ  ·  I: túi đồ', textLight(12)).setOrigin(1, 0).setAlign('right');
    this.helpUntil = this.time.now + 25000;
    this.applyTouchMode();
    this.time.delayedCall(25000, () => this.updateHelp());
    // Chạm màn hình thật → bật nút điều khiển (kể cả khi máy tự nhận là máy tính)
    this.input.on('pointerdown', (p) => {
      const touch = p.wasTouch || p.event?.pointerType === 'touch' || p.event?.type?.startsWith('touch');
      if (touch && !this.isTouch && state.touchPref == null) this.applyTouchMode(true);
    });
    // Đổi chế độ giả lập điện thoại / xoay màn hình → nhận diện lại
    const recheck = () => state.touchPref == null && this.applyTouchMode(isTouchDevice(this.sys.game));
    const mq = window.matchMedia?.('(pointer: coarse)');
    mq?.addEventListener?.('change', recheck);
    window.addEventListener('resize', recheck);
    this.events.once('shutdown', () => {
      mq?.removeEventListener?.('change', recheck);
      window.removeEventListener('resize', recheck);
    });

    this.setupKeys();
    this.input.mouse?.disableContextMenu();
    ui.hitTest = (x, y) => !!ui.modal || this.uiRects.some((r) => r.contains(x, y)) || !!this.touch.at(x, y) || this.hotbarRect?.contains(x, y);

    // Chỉ gỡ đúng bộ nghe của giao diện: removeAllListeners sẽ xoá luôn bộ cộng XP kỹ năng (skills.js)
    const offs = [];
    const on = (ev, fn) => (bus.on(ev, fn, this), offs.push(() => bus.off(ev, fn, this)));
    on('changed', this.refresh);
    on('toast', this.showToast);
    on('hint', (h) => this.setHint(h));
    on('sfx', (name, volume, pitch, pan) => this.audio?.sfx(name, volume, pitch, pan));
    on('dialog', this.openDialog);
    on('panel', this.openPanel);
    on('closePanel', () => this.closeModal());
    on('gain', (id, n) => this.showGain(id, n));
    on('levelUp', (lv, list) => {
      sfx('levelup');
      const text = `Dân làng tin tưởng bạn hơn rồi! Uy tín lên cấp ${lv}.` + (list.length ? `\nMở khoá: ${list.join(', ')}` : '');
      if (ui.modal) this.showToast(text, 5000);
      else bus.emit('dialog', { face: 'portrait', name: `Uy tín cấp ${lv}!`, text, choices: [{ label: 'Tuyệt vời!', onClick: null }] });
    });
    on('flyToBag', this.flyToBag);
    // Chữ to giữa màn hình (đợt zombie...)
    on('banner', (text, color = '#ffd27a') => {
      const t = this.add.text(this.W / 2, this.H * 0.3, text, textLight(34, color)).setOrigin(0.5).setDepth(5000).setStroke('#1d1418', 8).setScale(0.6).setAlpha(0);
      this.tweens.add({ targets: t, alpha: 1, scale: 1, duration: 250, ease: 'Back.out' });
      this.tweens.add({ targets: t, alpha: 0, y: t.y - 20, delay: 2600, duration: 600, onComplete: () => t.destroy() });
    });
    on('openStorage', (key) => this.openStorage(key));
    // Đài radio trong nhà: đổi giai điệu
    on('radio', () => {
      const name = this.audio?.nextRadio();
      if (state.muted) return this.showToast('Âm thanh đang tắt — vào Cài đặt (góc phải trên) để bật');
      if (state.musicVol === 0) return this.showToast('Nhạc đang tắt — vào Cài đặt (góc phải trên) để bật');
      this.showToast(name ? `Đài đang phát: ${name} ♪` : 'Đã tắt đài');
    });
    // Xong nhiệm vụ: không vướng bảng nào thì mở thư ngay (thư ghi phần thưởng), đang mở bảng thì chỉ báo ngắn
    on('questDone', (msg) => (ui.modal || ui.transition ? this.showToast(msg, 3000) : this.time.delayedCall(300, () => (ui.modal ? this.showToast(msg, 3000) : this.showMail()))));
    on('fishStart', (where) => this.fishing.start(where));
    on('action', () => this.fishing.active && this.fishing.press());
    on('decoMode', (on) => (on ? this.openDecoBar() : this.closeDecoBar()));
    // Dời chuồng: thanh hướng dẫn + nút Đặt / Huỷ
    on('penMove', (on) => (on ? this.openPenBar() : this.closePenBar()));
    on('penMoveState', (msg) => this.penBarText?.setText(msg));
    // Đoạn phim mở đầu: khung đen trên/dưới, chữ kể chuyện, nút Bỏ qua
    on('cine', (on) => (on ? this.openCine() : this.closeCine()));
    on('clockNow', () => this.updateClock());
    // Bị zombie cắn: viền màn hình loé đỏ
    on('hurtFlash', () => {
      if (!this.hurtV) {
        this.vignetteTex();
        this.hurtV = this.add.image(0, 0, 'ui_hurtv').setOrigin(0).setDisplaySize(this.W, this.H).setDepth(140).setAlpha(0);
      }
      this.tweens.killTweensOf(this.hurtV);
      this.hurtV.setAlpha(0.6);
      this.tweens.add({ targets: this.hurtV, alpha: 0, duration: 520, ease: 'Quad.easeIn' });
    });
    on('cineText', (t, ms) => this.cineSay(t, ms));
    on('decoHeld', (id) => {
      this.decoHeldId = id;
      if (this.decoC) this.buildDecoBar();
    });
    on('mapChanged', (id) => {
      this.mapId = id;
      if (this.decoC) this.closeDecoBar();
      this.updateLeaveBtn();
      this.closeModal();
      this.audio?.tick();
    });
    on('newDay', (notes) => {
      const s = season();
      this.showToast([`${s.name} · Ngày ${state.day} · ${(WEATHER[state.weather] || WEATHER.sun).name}`, ...notes].join('\n'), 5000);
      if (state.mail?.length) this.time.delayedCall(1200, () => this.showMail());
    });
    this.events.once('shutdown', () => offs.forEach((f) => f()));

    this.sound.mute = !!state.muted;
    // Trình duyệt chỉ cho phát âm thanh sau lần chạm/click đầu tiên
    if (this.sound.locked) {
      const tip = this.add.text(W / 2, 140, 'Chạm vào màn hình để bật âm thanh', textLight(17, C.gold)).setOrigin(0.5);
      this.tweens.add({ targets: tip, alpha: 0.4, yoyo: true, repeat: -1, duration: 700 });
      this.sound.once('unlocked', () => {
        tip.destroy();
        this.audio?.tick(true);
      });
    }
    this.audio = new AudioDirector(this);
    this.setupInvDrag();
    this.refresh();
    // Thư chưa đọc khi mở game (vd. thư mở đầu tận thế)
    if (state.mail?.length) this.time.delayedCall(1500, () => !ui.modal && this.showMail());
  }

  // =========================================================
  //  Bảng trạng thái
  // =========================================================
  // Tấm gỗ óc chó nhỏ, cùng bộ với thanh công cụ & các bảng (ui/theme.js plate)
  pillDraw(g, x, y, w, h, a = 0.92) {
    plate(g, x, y, w, h, a);
  }

  // Chữ nổi trên bản đồ có nền gỗ sẫm (gợi ý, thông báo) — đọc được trên mọi nền
  tagText(size, color = '#ffeccb') {
    return { fontFamily: FONT, fontSize: `${Math.round(size * 1.4)}px`, color, backgroundColor: '#33231fee', padding: { left: 14, right: 14, top: 6, bottom: 7 } };
  }

  setHint(h) {
    this.hint = h;
    this.hintText.setText(h || '').setVisible(!!h);
  }

  hudText(size, color = '#ffffff') {
    return { fontFamily: FONT, fontSize: `${Math.round(size * 1.4)}px`, color, stroke: '#0d0a0b', strokeThickness: 3, padding: { top: 2, bottom: 2 } };
  }

  buildStatus() {
    const X = 8, Y = 8, W = 176, H = 26;
    const g = this.add.graphics();
    // Máu & No: viên thuốc có icon + thanh bo tròn + số
    const bar = (y, icon, color, hi) => {
      this.pillDraw(g, X, y, W, H);
      this.add.image(X + 15, y + H / 2, icon).setScale(1.6);
      const bg = this.add.graphics();
      const t = this.add.text(X + W - 11, y + H / 2, '', this.hudText(13)).setOrigin(1, 0.5);
      return { g: bg, t, x: X + 30, y: y + H / 2 - 4, w: W - 76, color, hi };
    };
    this.hpBar = bar(Y, 'ic_heart', 0xe0443a, 0xff8f80);
    this.foodBar = bar(Y + H + 6, 'ic_food', 0xe8933a, 0xffc27a);
    this.uiRects.push(new Phaser.Geom.Rectangle(X, Y, W, 2 * H + 6));
    // Xu + Uy tín: 2 viên nhỏ, rộng theo chữ
    this.chipG = this.add.graphics();
    this.coinIcon = this.add.image(X + 15, Y + 2 * (H + 6) + H / 2, 'ui_coin').setScale(1.5);
    this.coinText = this.add.text(X + 28, this.coinIcon.y, '', this.hudText(14, '#ffd86b')).setOrigin(0, 0.5);
    this.lvBadge = this.add.text(0, this.coinIcon.y, '', this.hudText(12, '#cfd6e0')).setOrigin(0, 0.5);
    this.chipRect = new Phaser.Geom.Rectangle(X, Y + 2 * (H + 6), W, H);
    this.uiRects.push(this.chipRect);
    // Nhiệm vụ: viên có chấm vàng "!", bấm xem gợi ý
    const QY = Y + 3 * (H + 6) + 2;
    this.questG = this.add.graphics();
    this.add.circle(X + 14, QY + 14, 9, 0xffc93c).setStrokeStyle(1.5, 0x0d0a0b, 0.6);
    this.add.text(X + 14, QY + 14, '!', this.hudText(13, '#3a2a10')).setOrigin(0.5).setStroke('#ffc93c', 0);
    this.questTitle = this.add.text(X + 29, QY + 14, '', this.hudText(13)).setOrigin(0, 0.5);
    this.questSub = this.add.text(0, QY + 14, '', this.hudText(13, '#ffd86b')).setOrigin(0, 0.5);
    this.questY = QY;
    this.questRect = new Phaser.Geom.Rectangle(X, QY, 200, 28);
    this.uiRects.push(this.questRect);
    this.questZone = this.add.zone(X, QY, 200, 28).setOrigin(0).setInteractive({ useHandCursor: true }).on('pointerdown', () => !ui.modal && this.showQuest());

    // Đồng hồ giữa: icon trời · giờ · ngày; dưới là đếm ngược tới đêm
    const MX = this.W / 2, CW = 190;
    this.pillDraw(g, MX - CW / 2, Y, CW, 30);
    this.uiRects.push(new Phaser.Geom.Rectangle(MX - CW / 2, Y, CW, 30));
    this.skyIcon = this.add.image(MX - CW / 2 + 18, Y + 15, 'ic_sun').setScale(1.7);
    this.clockText = this.add.text(MX - CW / 2 + 32, Y + 15, '', this.hudText(17)).setOrigin(0, 0.5);
    this.dateText = this.add.text(0, Y + 15, '', this.hudText(12, '#cfd6e0')).setOrigin(0, 0.5);
    this.nightG = this.add.graphics();
    this.nightIcon = this.add.image(0, Y + 47, 'ic_skull').setScale(1.3);
    this.nightText = this.add.text(MX + 8, Y + 47, '', this.hudText(12, '#cfd6e0')).setOrigin(0.5);
    this.nightPulse = this.tweens.add({ targets: [this.nightIcon, this.nightText], alpha: 0.5, yoyo: true, repeat: -1, duration: 600, paused: true });
  }

  setBar(b, v, low) {
    const k = Phaser.Math.Clamp(v, 0, 1);
    const danger = low && k < 0.3;
    b.g.clear();
    b.g.fillStyle(0x1f1513, 1).fillRect(b.x - 2, b.y - 1, b.w + 4, 10);
    if (k > 0) {
      const w = Math.max(4, Math.round((b.w * k) / 2) * 2);
      b.g.fillStyle(danger ? 0xff3b30 : b.color, 1).fillRect(b.x, b.y + 1, w, 6);
      b.g.fillStyle(b.hi, 1).fillRect(b.x, b.y + 1, w, 2);
    }
    // vạch chia 4 phần: liếc là biết còn bao nhiêu
    b.g.fillStyle(0x1f1513, 0.55);
    for (let i = 1; i < 4; i++) b.g.fillRect(b.x + Math.round((b.w * i) / 4), b.y + 1, 2, 6);
  }

  // Vẽ lại các viên rộng theo chữ (xu, nhiệm vụ)
  layoutChips() {
    const X = 8, H = 26, y = this.chipRect.y;
    const g = this.chipG.clear();
    const cw = this.coinText.width + 42;
    this.pillDraw(g, X, y, cw, H);
    this.lvBadge.setX(X + cw + 16);
    const lw = this.lvBadge.width + 30;
    this.pillDraw(g, X + cw + 6, y, lw, H);
    this.chipRect.width = cw + 6 + lw;
    // Nhiệm vụ: cắt bớt tên dài cho vừa
    const full = this.questTitle.text;
    let t = full;
    while (this.questTitle.width > 200 && t.length > 4) this.questTitle.setText((t = t.slice(0, -1)) + '…');
    this.questSub.setX(this.questTitle.x + this.questTitle.width + 8);
    const qw = this.questSub.x + this.questSub.width + 12 - X;
    this.pillDraw(this.questG.clear(), X, this.questY, qw, 28);
    this.questRect.width = qw;
    this.questZone.setSize(qw, 28);
    this.questZone.input.hitArea.setSize(qw, 28);
  }

  updateClock() {
    const t = state.time;
    const night = t >= 1200 || t < 360;
    this.clockText.setText(clockText().slice(0, 5));
    this.dateText.setX(this.clockText.x + this.clockText.width + 12);
    this.skyIcon.setTexture(night && (state.weather === 'sun' || !WEATHER[state.weather]) ? 'ic_moon' : (WEATHER[state.weather] || WEATHER.sun).icon);
    let msg, col;
    if (night) (msg = 'Đêm · zombie đang tới'), (col = '#ff6b5a');
    else {
      const r = 1200 - t;
      msg = `Trời tối sau ${Math.floor(r / 60)}g${String(r % 60).padStart(2, '0')}`;
      col = r <= 120 ? '#ffae6b' : '#cfd6e0';
    }
    this.nightText.setText(msg).setColor(col);
    const MX = this.W / 2, w = this.nightText.width + 40;
    this.nightText.setX(MX + 10);
    this.nightIcon.setX(MX + 10 - this.nightText.width / 2 - 12).setTint(night ? 0xff8a7a : 0xffffff);
    this.pillDraw(this.nightG.clear(), MX - w / 2 + 2, this.nightIcon.y - 11, w, 22);
    const warn = night || 1200 - t <= 120;
    if (warn && this.nightPulse.paused) this.nightPulse.resume();
    if (!warn && !this.nightPulse.paused) {
      this.nightPulse.pause();
      this.nightIcon.setAlpha(1), this.nightText.setAlpha(1);
    }
  }

  // Kéo thả trong túi đồ: bóng món đồ theo ngón tay, thả vào thùng rác thì hỏi bỏ
  setupInvDrag() {
    this.input.on('pointermove', (p) => {
      const h = this.hotDrag;
      if (h && p.isDown && !ui.modal) {
        if (!h.ghost && Phaser.Math.Distance.Between(p.x, p.y, h.sx, h.sy) > 14) {
          if (h.it.tool) {
            this.hotDrag = null;
            return this.showToast('Công cụ không bỏ được');
          }
          h.ghost = this.fitIcon(p.x, p.y, h.it.tex, h.it.frame, 44).setDepth(400).setAlpha(0.9);
          this.showHotTrash(true);
        }
        if (h.ghost) {
          h.ghost.setPosition(p.x, p.y);
          this.hotTrash?.setScale(this.hotTrashRect.contains(p.x, p.y) ? 1.12 : 1);
        }
        return;
      }
      const d = this.invDrag;
      if (!d || ui.modal !== 'inv' || !p.isDown) return;
      if (!d.ghost && Phaser.Math.Distance.Between(p.x, p.y, d.sx, d.sy) > 12) {
        const it = ITEMS[d.id];
        d.ghost = this.fitIcon(p.x, p.y, it.tex, it.frame, 44).setDepth(400).setAlpha(0.9);
      }
      if (d.ghost) {
        d.ghost.setPosition(p.x, p.y);
        this.trashBox?.setTint?.(this.trashRect?.contains(p.x, p.y) ? 0xff9a8a : 0xffffff);
      }
    });
    this.input.on('pointerup', (p) => {
      const h = this.hotDrag;
      this.hotDrag = null;
      if (h?.ghost) {
        h.ghost.destroy();
        const drop = this.hotTrashRect?.contains(p.x, p.y);
        this.showHotTrash(false);
        if (drop) this.askDiscard(h.it.item, true);
        return;
      }
      const d = this.invDrag;
      this.invDrag = null;
      if (!d?.ghost) return;
      d.ghost.destroy();
      this.invDropAt = this.time.now;
      this.trashBox?.setTint?.(0xffffff);
      if (ui.modal === 'inv' && this.trashRect?.contains(p.x, p.y)) this.askDiscard(d.id);
    });
  }

  // Thùng rác tạm hiện phía trên thanh công cụ khi kéo đồ từ thanh công cụ
  showHotTrash(on) {
    this.hotTrash?.destroy();
    this.hotTrash = null;
    this.hotTrashRect = null;
    if (!on) return;
    const x = this.W / 2, y = this.hotbarRect.y - 70;
    const c = (this.hotTrash = this.add.container(x, y).setDepth(390));
    const g = this.add.graphics();
    g.fillStyle(0x7c2a26, 0.85).fillRoundedRect(-90, -30, 180, 60, 16);
    g.lineStyle(2, 0xffffff, 0.5).strokeRoundedRect(-90, -30, 180, 60, 16);
    c.add([g, this.add.image(-58, 0, 'surv', 'trashcan').setScale(2), this.add.text(10, 0, 'Thả vào đây\nđể bỏ', { ...textLight(15), align: 'center', lineSpacing: -4 }).setOrigin(0.5)]);
    this.hotTrashRect = new Phaser.Geom.Rectangle(x - 100, y - 40, 200, 80);
    this.tweens.add({ targets: c, y: y - 4, yoyo: true, repeat: -1, duration: 500 });
  }

  askDiscard(id, fromHotbar = false) {
    const it = ITEMS[id];
    const n = count(id);
    if (!it || !n) return;
    const done = (k) => {
      addItem(id, -k, true);
      if (state.sel === `item:${id}` && !count(id)) state.sel = 'none';
      sfx('cancel', 0.4);
      this.invInfo = `Đã bỏ ${k} ${it.name}`;
      changed();
      if (fromHotbar) this.showToast(`Đã bỏ ${k} ${it.name}`);
      else this.openInventory('inv');
    };
    bus.emit('dialog', {
      face: 'portrait',
      name: 'Bỏ đồ',
      text: `Bỏ ${it.name} đi? Đồ đã bỏ sẽ mất luôn.${it.sell ? `\n(Mẹo: món này bán được ${it.sell} xu/cái ở sạp ven đường)` : ''}`,
      choices: [
        ...(n > 1 ? [{ label: 'Bỏ 1', onClick: () => done(1) }] : []),
        { label: n > 1 ? `Bỏ hết (${n})` : 'Bỏ', onClick: () => done(n) },
        { label: 'Thôi', onClick: () => !fromHotbar && this.openInventory('inv') },
      ],
    });
  }

  showQuest() {
    const q = questNow();
    if (!q) return this.showToast('Đã xong mọi nhiệm vụ hiện có — chờ bản cập nhật sau nhé!');
    const n = NPCS[q.from];
    bus.emit('dialog', {
      face: `face_${q.from}`,
      name: `Nhiệm vụ ${questIdx() + 1}/${QUESTS.length} — ${n?.name || ''} nhờ`,
      text: `${q.title} (${questProgress(q)}/${q.goal})\n${q.hint}`,
      choices: [
        // Nhiệm vụ xây / chế: mở thẳng bảng Căn cứ (chỉ khi đang ở nông trại)
        ...(q.panel ? [{ label: q.panel === 'craft' ? 'Mở Bàn chế tạo' : 'Mở bảng Căn cứ', onClick: () => {
          if (this.mapId !== 'farm') return this.showToast('Về nông trại rồi bấm lại nhé — Bàn chế tạo ở cạnh nhà');
          bus.emit('panel', q.panel === 'craft' ? craftPanel : basePanel);
        } }] : []),
        { label: 'Đã hiểu', onClick: null },
      ],
    });
  }

  buildTopButtons() {
    // 2 nút tròn mờ có icon: Túi đồ (ba lô) + Cài đặt (bánh răng)
    const R = 21, cy = 8 + R, r = this.W - 8;
    const roundBtn = (x, icon, onClick) => {
      const c = this.add.container(x, cy);
      const bg = box(this, 'ui_wood', -R, -R, 2 * R, 2 * R);
      const ic = this.add.image(0, 0, icon).setScale(1.8);
      bg.setInteractive({ useHandCursor: true });
      bg.on('pointerover', () => bg.setTint(0xffd9a0)).on('pointerout', () => (bg.clearTint(), c.setScale(1)));
      bg.on('pointerdown', () => c.setScale(0.92)).on('pointerup', () => (c.setScale(1), onClick()));
      c.add([bg, ic]);
      this.uiRects.push(new Phaser.Geom.Rectangle(x - R, cy - R, 2 * R, 2 * R));
      return c;
    };
    this.menuBtn = roundBtn(r - R, 'ic_gear', () => this.toggleMenu());
    this.bagBtn = roundBtn(r - 3 * R - 12, 'ic_bag', () => (this.toggleMenu(false), this.openInventory()));
    // Điện thoại: ghi rõ tên nút
    this.touchLabels = [[this.menuBtn, 'Cài đặt'], [this.bagBtn, 'Túi đồ']].map(([b, t]) => this.add.text(b.x, cy + R - 3, t, this.hudText(11)).setOrigin(0.5, 0).setDepth(2));

    // Bảng cài đặt: cùng khung giấy với các bảng khác, có thanh chỉnh riêng nhạc / tiếng động
    const MW = 250, IH = 34, pad = 24;
    const m = (this.menuC = this.add.container(0, 0).setDepth(320).setVisible(false));
    const rows = [];
    const item = (onClick) => {
      const c = this.button(0, 0, '', onClick, MW, 0x6b4a4a, IH);
      rows.push(c);
      return c;
    };
    const slider = (label, get, set) => {
      const c = this.add.container(0, 0);
      const g = this.add.graphics();
      const N = 10, bx = -30, bw = 104;
      const draw = () => {
        g.clear().fillStyle(0x33231f, 1).fillRect(bx - 2, -8, bw + 4, 16);
        const n = Math.round(get() * N);
        for (let i = 0; i < N; i++) g.fillStyle(i < n ? 0xd99a3c : 0x6d4a3a, 1).fillRect(bx + 2 + i * 10, -5, 8, 10);
      };
      const step = (d) => (set(Phaser.Math.Clamp(Math.round(get() * N + d) / N, 0, 1)), draw(), this.audio?.applyMusicVol(120), this.audio?.tick(), sfx('click', 0.6), save());
      c.add([this.add.text(-MW / 2 + 2, 0, label, text(14)).setOrigin(0, 0.5), g, this.button(bx - 20, 0, '−', () => step(-1), 30, 0x46607a, 30), this.button(bx + bw + 22, 0, '+', () => step(1), 30, 0x46607a, 30)]);
      draw();
      rows.push(c);
    };
    if (state.musicOff) (state.musicVol = 0), delete state.musicOff; // save cũ: "Nhạc: tắt"
    this.sound.volume = 0.8;
    slider('Nhạc', () => state.musicVol ?? 0.7, (v) => (state.musicVol = v));
    slider('Tiếng', () => state.sfxVol ?? 0.8, (v) => (state.sfxVol = v));
    const soundLabel = () => `Âm thanh: ${state.muted ? 'tắt' : 'bật'}`;
    this.muteBtn = item(() => {
      state.muted = !state.muted;
      this.sound.mute = state.muted;
      this.muteBtn.label.setText(soundLabel());
      this.audio?.tick();
      save();
    });
    this.muteBtn.label.setText(soundLabel());
    this.touchBtn = item(() => {
      state.touchPref = !this.isTouch;
      this.applyTouchMode(state.touchPref);
      save();
    });
    // Tự đổi dụng cụ khi tới gần cây / đá
    const autoLabel = () => `Tự đổi dụng cụ: ${state.autoTool === false ? 'tắt' : 'bật'}`;
    const autoBtn = item(() => {
      state.autoTool = state.autoTool === false;
      autoBtn.label.setText(autoLabel());
      save();
    });
    autoBtn.label.setText(autoLabel());
    if (this.scale.fullscreen.available)
      item(() => {
        if (this.scale.isFullscreen) return this.scale.stopFullscreen();
        this.scale.startFullscreen();
        screen.orientation?.lock?.('landscape').catch(() => {});
      }).label.setText('Toàn màn hình');
    item(() => (save(), window.location.reload())).label.setText('Về màn tựa');
    const mh = rows.length * (IH + 6) - 6 + 2 * pad;
    const mx = r - MW - 2 * pad, my = cy + R + 6;
    m.add(box(this, 'ui_frame', mx, my, MW + 2 * pad, mh));
    m.add(rows);
    rows.forEach((c, i) => c.setPosition(mx + pad + MW / 2, my + pad + IH / 2 + i * (IH + 6)));
    this.menuRect = new Phaser.Geom.Rectangle(mx, my, MW + 2 * pad, mh);
    // Chạm ra ngoài thì đóng bảng
    this.input.on('pointerdown', (p) => {
      if (this.menuC.visible && !this.menuRect.contains(p.x, p.y) && !(p.x > r - 2 * R && p.y < cy + R)) this.toggleMenu(false);
    });

    // Nút "Ra ngoài": chỉ hiện khi ở trong nhà / cửa hàng (cửa ra có thể bị thanh công cụ che)
    const lw = 150, lx = this.W - 8 - lw, ly = 96;
    this.leaveRect = new Phaser.Geom.Rectangle(lx, ly - 20, lw, 40);
    this.leaveBtn = this.button(lx + lw / 2, ly, 'Ra ngoài ↓', () => bus.emit('leaveRoom'), lw, 0xb5603a, 40);
    // Nút "Trang trí": chỉ trong nhà
    this.decoRectBtn = new Phaser.Geom.Rectangle(lx, ly + 28, lw, 40);
    this.decoBtn = this.button(lx + lw / 2, ly + 48, 'Trang trí ✎', () => bus.emit('decoStart'), lw, 0x5a8f3c, 40);
    this.updateLeaveBtn();
  }

  openCine() {
    if (this.cineC) return;
    this.cineHidden = this.children.list.filter((o) => o.visible && o !== this.toastText && o !== this.night);
    for (const o of this.cineHidden) o.setVisible(false);
    const c = (this.cineC = this.add.container(0, 0).setDepth(150)); // dưới hộp thoại (200) để nút Tiếp không bị che
    const top = this.add.rectangle(0, 0, this.W, 56, 0x000000).setOrigin(0);
    const bot = this.add.rectangle(0, this.H - 64, this.W, 64, 0x000000).setOrigin(0);
    c.add([top, bot]);
    this.tweens.add({ targets: top, y: { from: -56, to: 0 }, duration: 600, ease: 'Sine.easeOut' });
    this.tweens.add({ targets: bot, y: { from: this.H, to: this.H - 64 }, duration: 600, ease: 'Sine.easeOut' });
    this.cineCap = this.add.text(this.W / 2, this.H - 32, '', { fontFamily: FONT, fontSize: '30px', color: '#fff3d6', align: 'center' }).setOrigin(0.5).setAlpha(0);
    // lùi vào trong: góc màn iPhone bo tròn che mất chữ
    const skip = this.add.text(this.W - 56, 28, 'Bỏ qua ▶▶', { fontFamily: FONT, fontSize: '24px', color: '#c8c0b0' }).setOrigin(1, 0.5).setInteractive({ useHandCursor: true });
    skip.on('pointerup', () => bus.emit('cineSkip'));
    c.add([this.cineCap, skip]);
    this.cineRect = new Phaser.Geom.Rectangle(this.W - 210, 0, 210, 56);
    this.uiRects.push(this.cineRect);
  }

  cineSay(text, ms = 2600) {
    const t = this.cineCap;
    if (!t) return;
    this.tweens.killTweensOf(t);
    t.setText(text).setAlpha(0);
    this.tweens.add({ targets: t, alpha: 1, duration: 450 });
    if (ms) this.tweens.add({ targets: t, alpha: 0, delay: ms, duration: 450 });
  }

  closeCine() {
    this.cineC?.destroy();
    this.cineC = null;
    this.cineCap = null;
    for (const o of this.cineHidden || []) if (o.active) o.setVisible(true);
    this.cineHidden = null;
    this.uiRects = this.uiRects.filter((r) => r !== this.cineRect);
  }

  openPenBar() {
    this.closePenBar();
    const W = this.W, y = this.H - 128;
    const c = (this.penBar = this.add.container(0, 0).setDepth(330));
    const g = this.add.graphics().fillStyle(0x0d0a0b, 0.72).fillRoundedRect(W / 2 - 250, y - 34, 500, 104, 18);
    const t1 = this.add.text(W / 2, y - 18, 'Chạm hoặc kéo tới chỗ muốn đặt chuồng', this.hudText(16)).setOrigin(0.5);
    this.penBarText = this.add.text(W / 2, y + 4, '', this.hudText(15, '#f2bd3c')).setOrigin(0.5);
    const ok = this.button(W / 2 - 80, y + 44, 'Đặt ở đây', () => bus.emit('penMoveOk'), 140, 0x5a8f3c, 36);
    const no = this.button(W / 2 + 80, y + 44, 'Huỷ', () => bus.emit('penMoveCancel'), 140, 0xb5603a, 36);
    c.add([g, t1, this.penBarText, ok, no]);
    this.penBarRect = new Phaser.Geom.Rectangle(W / 2 - 250, y - 34, 500, 104);
    this.uiRects.push(this.penBarRect);
  }

  closePenBar() {
    this.penBar?.destroy();
    this.penBar = null;
    this.penBarText = null;
    this.uiRects = this.uiRects.filter((r) => r !== this.penBarRect);
  }

  toggleMenu(open = !this.menuC?.visible) {
    if (!this.menuC) return;
    this.menuC.setVisible(open);
    this.uiRects = this.uiRects.filter((r) => r !== this.menuRect);
    if (open) this.uiRects.push(this.menuRect);
    this.updateHelp();
  }

  updateHelp() {
    this.keyHelp?.setVisible(this.time.now < this.helpUntil && !this.menuC?.visible && !this.leaveBtn?.visible && !this.isTouch && !ui.deco && !ui.cine);
  }

  updateLeaveBtn() {
    if (!this.leaveBtn) return;
    const on = ['home', 'shop', 'npchome', 'ruin', 'pen'].includes(this.mapId) && !ui.deco;
    const home = this.mapId === 'home' && !ui.deco;
    this.leaveBtn.setVisible(on);
    this.decoBtn.setVisible(home);
    this.uiRects = this.uiRects.filter((r) => r !== this.leaveRect && r !== this.decoRectBtn);
    if (on) this.uiRects.push(this.leaveRect);
    if (home) this.uiRects.push(this.decoRectBtn);
    this.updateHelp();
  }

  // =========================================================
  //  Chế độ trang trí nhà: ẩn HUD, hiện thanh đồ đạc ở dưới
  // =========================================================
  openDecoBar() {
    ensureHome();
    this.decoCat = this.decoCat || 'all';
    this.decoPage = 0;
    this.decoHidden = this.children.list.filter((o) => o.visible && o !== this.toastText && o !== this.night);
    for (const o of this.decoHidden) o.setVisible(false);
    this.decoBarRect = new Phaser.Geom.Rectangle(0, this.H - 150, this.W, 150);
    this.uiRects.push(this.decoBarRect);
    this.buildDecoBar();
  }

  closeDecoBar() {
    this.decoC?.destroy();
    this.decoC = null;
    for (const o of this.decoHidden || []) if (o.active) o.setVisible(true);
    this.decoHidden = null;
    this.uiRects = this.uiRects.filter((r) => r !== this.decoBarRect);
    this.applyTouchMode(this.isTouch);
    this.updateLeaveBtn();
    this.refresh();
  }

  buildDecoBar() {
    this.decoC?.destroy();
    const W = this.W, H = this.H, y0 = H - 150;
    const c = (this.decoC = this.add.container(0, 0).setDepth(300));
    c.add(box(this, 'ui_frame', 0, y0, W, 150));
    const held = this.decoHeldId;
    c.add(
      this.add
        .text(W / 2, y0 - 8, held ? `Đang cầm: ${FURN[held].name} — bấm chỗ trống để đặt · Xoay · Cất vào kho · Esc: huỷ` : 'Bấm vào đồ trong nhà để nhấc lên & dời chỗ · Chọn món ở dưới để đặt thêm', textLight(15, C.gold))
        .setOrigin(0.5, 1)
    );
    // Hàng nút
    const catName = FURN_CATS.find(([k]) => k === this.decoCat)[1];
    const btns = [
      [`Nhóm: ${catName} ▶`, 170, () => {
        const i = FURN_CATS.findIndex(([k]) => k === this.decoCat);
        this.decoCat = FURN_CATS[(i + 1) % FURN_CATS.length][0];
        this.decoPage = 0;
        this.buildDecoBar();
      }, 0x46607a],
      ['Xoay ⟲', 90, () => bus.emit('decoFlip'), 0x8a6a2f, !held],
      ['Cất vào kho', 120, () => bus.emit('decoStore'), 0x8a6a2f, !held],
      ['Tường', 80, () => this.openPanel(wallPanel), 0x5b4a7a],
      ['Sàn', 70, () => this.openPanel(floorPanel), 0x5b4a7a],
      ['Mua đồ', 100, () => this.openPanel(furnShopPanel(this.decoCat)), 0xb5603a],
      ['Xong ✓', 100, () => bus.emit('decoEnd'), 0x5a8f3c],
    ];
    const total = btns.reduce((a, b) => a + b[1], 0) + (btns.length - 1) * 8;
    let x = (W - total) / 2;
    for (const [label, w, fn, color, disabled] of btns) {
      c.add(this.button(x + w / 2, y0 + 30, label, fn, w, color, 38, !!disabled));
      x += w + 8;
    }
    // Dải đồ trong kho
    const ids = Object.keys(FURN).filter((id) => ownedCount(id) > 0 && (this.decoCat === 'all' || FURN[id].cat === this.decoCat));
    const SZ = 54, GAP = 6, per = Math.floor((W - 120) / (SZ + GAP));
    const pages = Math.max(1, Math.ceil(ids.length / per));
    this.decoPage = Math.min(this.decoPage, pages - 1);
    const show = ids.slice(this.decoPage * per, this.decoPage * per + per);
    const sy = y0 + 100;
    if (!ids.length)
      c.add(this.add.text(W / 2, sy, `Kho chưa có đồ ${this.decoCat === 'all' ? '' : `nhóm "${catName}" `}— bấm "Mua đồ" để sắm thêm`, textLight(16)).setOrigin(0.5));
    let sx = (W - show.length * (SZ + GAP) + GAP) / 2;
    for (const id of show) {
      const f = FURN[id];
      const slot = box(this, 'ui_slot', sx, sy - SZ / 2, SZ, SZ, 2);
      c.add(slot);
      if (id === held) c.add(this.add.rectangle(sx + SZ / 2, sy, SZ - 4, SZ - 4).setStrokeStyle(3, 0xfdd179));
      c.add(this.fitIcon(sx + SZ / 2, sy - 2, f.tex || 'furn', f.frame, 40));
      c.add(this.add.text(sx + SZ - 5, sy + SZ / 2 - 3, `${ownedCount(id)}`, textLight(13)).setOrigin(1, 1));
      const hit = this.add.rectangle(sx + SZ / 2, sy, SZ, SZ, 0, 0).setInteractive({ useHandCursor: true });
      hit.on('pointerup', () => bus.emit('decoHold', id));
      hit.on('pointerover', () => this.hintText.setText(f.name));
      c.add(hit);
      sx += SZ + GAP;
    }
    if (pages > 1) {
      c.add(this.button(34, sy, '◀', () => ((this.decoPage = (this.decoPage + pages - 1) % pages), this.buildDecoBar()), 44, 0x46607a, 44));
      c.add(this.button(W - 34, sy, '▶', () => ((this.decoPage = (this.decoPage + 1) % pages), this.buildDecoBar()), 44, 0x46607a, 44));
    }
  }

  // =========================================================
  //  Thanh công cụ
  // =========================================================
  buildHotbar() {
    const items = hotbarItems();
    this.hotbarSig = items.map((i) => i.key + (i.lv || '')).join('|');
    this.hotbar.removeAll(true);
    this.slots = [];
    const totalW = items.length * SLOT + (items.length - 1) * GAP;
    const x0 = (this.W - totalW) / 2;
    const y = this.H - SLOT - 12;
    this.hotbarRect = new Phaser.Geom.Rectangle(x0 - 8, y - 8, totalW + 16, SLOT + 16);
    this.hotbar.add(box(this, 'ui_hbar', this.hotbarRect.x - 4, this.hotbarRect.y - 4, this.hotbarRect.width + 8, this.hotbarRect.height + 8, 8));
    items.forEach((it, i) => {
      const x = x0 + i * (SLOT + GAP);
      const bg = box(this, 'ui_hslot', x, y, SLOT, SLOT, 2).setInteractive({ useHandCursor: true });
      bg.on('pointerdown', (p) => {
        this.selectSlot(i);
        // giữ & kéo lên để bỏ đồ (thùng rác hiện ra phía trên thanh công cụ)
        this.hotDrag = { it, sx: p.x, sy: p.y };
      });
      // ô đang chọn: viền than hồng + ánh lửa trong lòng ô
      const glow = this.add.image(x + SLOT / 2, y + SLOT / 2, 'fx_glow').setDisplaySize(SLOT + 6, SLOT + 6).setTint(0xff9a4a).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.55).setVisible(false);
      const sel = box(this, 'ui_hsel', x - 3, y - 3, SLOT + 6, SLOT + 6, 2).setVisible(false);
      const icon = this.fitIcon(x + SLOT / 2, y + SLOT / 2, it.tex, it.frame, 44);
      const num = this.add.text(x + 5, y + 1, this.isTouch || i > 9 ? '' : `${(i + 1) % 10}`, textLight(11, '#c8b49a'));
      const cnt = this.add.text(x + SLOT - 4, y + SLOT, '', textLight(13)).setOrigin(1, 1);
      this.hotbar.add([bg, glow, sel, icon, num, cnt]);
      const slot = { it, bg, sel, glow, cnt };
      if (it.tool) {
        slot.lvText = this.add.text(x + SLOT - 4, y + 1, it.lv > 1 ? `Lv${it.lv}` : '', textLight(11, '#ffd34d')).setOrigin(1, 0);
        this.hotbar.add(slot.lvText);
      }
      if (it.tool === 'can') {
        slot.waterBg = this.add.rectangle(x + 6, y + SLOT - 7, SLOT - 12, 4, 0x000000, 0.6).setOrigin(0, 0.5);
        slot.water = this.add.rectangle(x + 6, y + SLOT - 7, SLOT - 12, 4, 0x6fa6c8).setOrigin(0, 0.5);
        this.hotbar.add([slot.waterBg, slot.water]);
      }
      this.slots.push(slot);
    });
  }

  selectSlot(i) {
    const s = this.slots[i];
    if (!s) return;
    state.sel = s.it.key;
    sfx('click', 0.25);
    changed();
    // Tên món vừa chọn hiện chốc lát (khi không có gợi ý việc nào khác)
    if (!this.hint) {
      this.hintText.setText(s.it.name).setVisible(true);
      this.nameEv?.remove();
      this.nameEv = this.time.delayedCall(1300, () => this.setHint(this.hint));
    }
  }

  // =========================================================
  //  Cần điều khiển ảo + nút hành động (điện thoại)
  // =========================================================
  // Bật/tắt nút điều khiển cảm ứng (on = undefined: giữ nguyên chế độ hiện tại)
  applyTouchMode(on = this.isTouch) {
    const changedMode = on !== this.isTouch;
    this.isTouch = on;
    this.touchLabels?.forEach((o) => o.setVisible(on));
    this.updateHelp();
    this.touchBtn?.label.setText(on ? 'Nút ĐK: bật' : 'Nút ĐK: tắt');
    if (!on) this.touch?.release();
    if (changedMode && this.slots) {
      this.buildHotbar();
      this.refresh();
    }
  }

  buildTouchControls() {
    this.touch = new TouchControls(this);
  }

  // =========================================================
  //  Cập nhật
  // =========================================================
  refresh() {
    trackProgress();
    const s = season();
    this.dateText.setText(`${s.name} · Ngày ${state.day}`);
    this.updateClock();
    this.coinText.setText(`${state.coins}`);
    this.lvBadge.setText(`Uy tín ${farmLevel()}`);
    this.setBar(this.hpBar, state.hp / maxHp(), true);
    this.hpBar.t.setText(`${state.hp}`);
    const food = Math.round(state.food ?? FOOD_MAX);
    this.setBar(this.foodBar, food / FOOD_MAX, true);
    this.foodBar.t.setText(`${food}`);
    checkQuest();
    const q = questNow();
    this.questTitle.setText(q ? q.title : 'Đã xong mọi nhiệm vụ');
    this.questSub.setText(q ? `${questProgress(q)}/${q.goal}` : '');
    this.layoutChips();

    if (this.decoC) this.buildDecoBar();
    selected();
    if (hotbarItems().map((i) => i.key + (i.lv || '')).join('|') !== this.hotbarSig) this.buildHotbar();
    for (const sl of this.slots) {
      const on = sl.it.key === state.sel;
      sl.sel.setVisible(on);
      sl.glow.setVisible(on);
      if (sl.it.item) sl.cnt.setText(count(sl.it.item));
      if (sl.water) sl.water.width = (SLOT - 12) * Math.min(1, state.water / waterCap());
      if (sl.lvText) sl.lvText.setText(sl.it.lv > 1 ? `Lv${sl.it.lv}` : '');
    }
    if (ui.modal === 'panel' && this.panelDef) this.renderPanel();
    if (ui.modal === 'inv') this.renderInventory();
    if (ui.modal === 'storage') this.renderStorage();
  }

  showToast(msg, duration = 2000) {
    this.tweens.killTweensOf(this.toastText);
    // Đang mở hộp thoại / bảng: hiện ở phía trên (dưới thanh thông tin) để không đè lên nội dung
    if (ui.modal) this.toastText.setOrigin(0.5, 0).setPosition(this.W / 2, 4);
    else if (ui.deco) this.toastText.setOrigin(0.5, 0).setPosition(this.W / 2, 8); // trang trí: trên cùng, không đè thanh đồ
    else this.toastText.setOrigin(0.5, 1).setPosition(this.W / 2, this.H - SLOT - 82);
    this.toastText.setText(msg).setAlpha(1);
    this.tweens.add({ targets: this.toastText, alpha: 0, delay: Math.max(duration, msg.length * 45), duration: 500 });
  }

  // =========================================================
  //  Thời gian, đêm, thời tiết
  // =========================================================
  update(time, delta) {
    if (!ui.modal && !ui.transition && !ui.deco) {
      this.acc += delta;
      while (this.acc >= TICK_MS) {
        this.acc -= TICK_MS;
        state.time += 10;
        hungerTick();
        if (baseLv('medic') >= 2 && ui.place === 'farm' && state.hp < maxHp()) state.hp += 1;
        const grew = growCrops();
        if (grew.length) bus.emit('cropsGrew', grew);
        // Nhà máy Chú Frank xây xong
        for (const name of finishFactories()) {
          sfx('fanfare', 0.5);
          toast(`Chú Frank đã dựng xong ${name}! Chạm vào để sản xuất.`);
          bus.emit('buildingDone');
          save();
        }
        // Chuồng trại xây xong
        for (const [id, done] of Object.entries(state.buildDone || {})) {
          if (state.buildings[id] !== 'building') delete state.buildDone[id];
          else if (absMin() >= done) {
            state.buildings[id] = 'built';
            delete state.buildDone[id];
            sfx('success', 0.5);
            toast(`${BUILDINGS[id].name} đã xây xong! Ghé trại Cô Emily mua vật nuôi nhé.`);
            bus.emit('buildingDone', id);
            save();
          }
        }
        try {
          raidTick();
        } catch (e) {
          console.error('raidTick lỗi:', e);
        }
        if (state.time % 60 === 0) {
          onHour();
          save();
        }
        // Cập nhật bảng đang mở (đồng hồ nhà máy, đơn hàng chờ)
        if (ui.modal === 'panel' && this.panelDef) this.renderPanel();
        if (state.time === 19 * 60) toast('Trời sập tối — 20:00 zombie sẽ kéo tới nông trại! Sửa cổng, đặt bẫy, mồi, đuốc.');
        if (state.time === 25 * 60) toast('Đã 1 giờ sáng! Về ngủ ngay kẻo ngất xỉu!');
        if (state.time >= DAY_END) {
          this.acc = 0;
          bus.emit('passout');
          break;
        }
        this.updateClock();
      }
    }
    // Trời tối dần từ 17h
    const t = state.time;
    const a = t < 17 * 60 ? 0 : t < 19 * 60 ? ((t - 17 * 60) / 120) * 0.25 : t < 21 * 60 ? 0.25 + ((t - 19 * 60) / 120) * 0.25 : 0.55;
    this.night.setAlpha(this.registry.get('skyFx') ? 0 : a); // có màu trời (WebGL) thì không cần lớp tối
    this.drawWeather(delta);
    this.touch.update(time);
    this.lowHpFx(time);
    this.fishing?.update(delta);
  }

  // Sắp chết: viền đỏ đập theo nhịp tim + tiếng tim
  lowHpFx(time) {
    const k = state.hp / maxHp();
    const on = k > 0 && k < 0.3 && !ui.transition && !ui.cine;
    if (on && !this.lowV && this.vignetteTex()) this.lowV = this.add.image(0, 0, 'ui_hurtv').setOrigin(0).setDisplaySize(this.W, this.H).setDepth(1);
    this.lowV?.setVisible(on);
    if (!on) return;
    const beat = Math.max(0, Math.sin(time / 170)) ** 3;
    this.lowV.setAlpha(0.22 + 0.25 * beat);
    if (time > (this.nextBeat || 0) && !ui.modal) (this.nextBeat = time + 1070), sfx('heart', 0.5);
  }

  vignetteTex() {
    if (this.textures.exists('ui_hurtv')) return true;
    const t = this.textures.createCanvas('ui_hurtv', 256, 144), ctx = t.getContext();
    const g = ctx.createRadialGradient(128, 72, 74, 128, 72, 150);
    g.addColorStop(0, 'rgba(160,0,0,0)');
    g.addColorStop(1, 'rgba(170,10,10,0.95)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 144);
    t.refresh();
    return true;
  }

  // Mưa / tuyết rơi trước ống kính: hạt gần to, nhanh, rõ; hạt xa nhỏ, chậm, mờ. Nghiêng theo gió.
  drawWeather(delta) {
    const g = this.weatherG.clear();
    const L = weatherNow();
    if (L.storm) this.lightning(delta, L);
    if ((!L.rain && !L.snow) || ui.transition || !OUTSIDE.has(this.mapId)) return;
    const k = Math.min(delta, 50) / 16;
    const gust = this.scene.get('World')?.fx?.gust ?? L.wind;
    const n = Math.round(this.drops.length * (this.isTouch ? 0.65 : 1) * (L.snow ? 0.6 : 1) * (0.3 + 0.7 * L.k));
    for (let i = 0; i < n; i++) {
      const d = this.drops[i];
      const z = d.s; // 0 xa … 1 gần
      if (L.snow) {
        const r = z < 0.45 ? 2 : z < 0.85 ? 3 : 5;
        d.y += (0.7 + 1.3 * z) * k;
        d.x += (gust * (0.6 + 1.6 * z) + Math.sin(d.y / 34 + i) * 0.5) * k;
        g.fillStyle(0xffffff, 0.45 + 0.45 * z).fillRect(d.x, d.y, r, r);
      } else {
        const vy = 11 + 12 * z, vx = gust * (1.4 + 2.4 * z), len = 1 + 0.6 * z;
        d.y += vy * k;
        d.x += vx * k;
        g.lineStyle(z > 0.6 ? 2 : 1, 0xcfe6fb, 0.24 + 0.34 * z).lineBetween(d.x, d.y, d.x + vx * len, d.y + vy * len);
      }
      if (d.y > this.H) (d.y = -30 * Math.random() - 10), (d.x = Math.random() * (this.W + 80) - 80);
      if (d.x > this.W + 10) d.x -= this.W + 40;
    }
  }

  // Mưa giông: chớp nhẹ hai nhịp (không chói), sấm tới sau vài giây. Trong nhà chỉ nghe sấm vọng.
  lightning(delta, L) {
    if (ui.transition || this.mapId === 'mine') return;
    this.boltIn = (this.boltIn ?? 5000 + Math.random() * 9000) - delta;
    if (this.boltIn > 0 || L.rain < 0.5) return;
    this.boltIn = 16000 + Math.random() * 26000;
    const out = OUTSIDE.has(this.mapId);
    if (out) {
      this.flash.setAlpha(0);
      this.tweens.chain({ targets: this.flash, tweens: [
        { alpha: 0.2, duration: 70 }, { alpha: 0.05, duration: 160 }, { alpha: 0.26, duration: 80 }, { alpha: 0, duration: 650, ease: 'Quad.easeOut' },
      ] });
    }
    this.time.delayedCall(700 + Math.random() * 1900, () => sfx('thunder', out ? 0.7 : 0.3));
  }

  // =========================================================
  //  Âm thanh
  // =========================================================
  // =========================================================
  //  Phím tắt
  // =========================================================
  setupKeys() {
    const kb = this.input.keyboard;
    ['ONE', 'TWO', 'THREE', 'FOUR', 'FIVE', 'SIX', 'SEVEN', 'EIGHT', 'NINE', 'ZERO'].forEach((n, i) =>
      kb.on(`keydown-${n}`, () => !ui.modal && this.selectSlot(i))
    );
    kb.on('keydown-I', () => (ui.modal === 'inv' ? this.closeModal() : !ui.modal && this.openInventory()));
    kb.on('keydown-ESC', () => (ui.modal ? this.closeModal() : ui.deco && bus.emit('decoEsc')));
    kb.on('keydown-SPACE', () => this.fishing.active && this.fishing.press());
    kb.on('keydown-E', () => this.fishing.active && this.fishing.press());
  }

  // =========================================================
  //  Khung chung
  // =========================================================
  button(x, y, label, onClick, w = 80, color = 0x5a8f3c, h = 40, disabled = false) {
    const b = this.add.container(x, y);
    const bg = box(this, buttonKey(color, disabled), -w / 2, -h / 2, w, h);
    const t = this.add.text(0, -1, label, textLight(14, disabled ? '#d5d6db' : C.paper)).setOrigin(0.5);
    if (!disabled) {
      bg.setInteractive({ useHandCursor: true });
      bg.on('pointerover', () => bg.setTint(0xfff0d0)).on('pointerout', () => bg.clearTint()).on('pointerup', () => onClick());
      bg.on('pointerdown', () => ((t.y = 1), bg.setTint(0xd8c0a8))).on('pointerout', () => (t.y = -1));
    }
    b.add([bg, t]);
    b.label = t;
    return b;
  }

  // Đặt icon vừa khung size×size
  fitIcon(x, y, tex, frame, size = 44) {
    const img = this.add.image(x, y, ...hiIcon(this, tex, frame));
    // icon nét 48px: ô đủ chỗ thì hiện đúng 1:1
    img.setScale(img.texture.key === 'items24' ? (size >= 38 ? 1 : size / 48) : Math.min(size / img.width, size / img.height, 3));
    return img;
  }

  // Mở khung mới: đặt ngay. Đóng: đợi hết frame để cú chạm không lọt xuống bản đồ
  setModal(m) {
    const tok = (this.modalTok = (this.modalTok || 0) + 1);
    if (m) {
      ui.modal = m;
      if (this.toastText?.alpha > 0) this.toastText.setOrigin(0.5, 0).setPosition(this.W / 2, 4); // thông báo đang hiện: dời lên mép trên, không che bảng
    }
    else this.time.delayedCall(0, () => tok === this.modalTok && (ui.modal = null));
  }

  closeModal() {
    this.dialogC?.destroy();
    this.dialogC = null;
    this.panelC?.destroy();
    this.panelC = null;
    this.panelDef = null;
    if (ui.modal) this.setModal(null);
  }

  modalBg(c) {
    const shade = this.add.rectangle(0, 0, this.W, this.H, 0x120b0a, 0.62).setOrigin(0).setInteractive();
    c.add(shade);
  }

  // Thư buổi sáng: đọc lần lượt
  showMail() {
    if (ui.cine || ['start', 'cliff', 'beach', 'tour'].includes(state.intro)) return; // đang đoạn mở đầu: để thư lại sau
    const m = state.mail.shift();
    if (!m) return;
    save();
    const n = NPCS[m.from];
    this.openDialog({
      face: n ? `face_${m.from}` : 'portrait',
      name: `Thư từ ${n ? n.name : 'làng'}`,
      text: m.text,
      choices: [{ label: state.mail.length ? 'Thư tiếp' : 'Đóng', onClick: state.mail.length ? () => this.showMail() : null }],
    });
  }

  // =========================================================
  //  Hộp thoại
  // =========================================================
  openDialog({ face, name, text: msg, choices }) {
    this.closeModal();
    this.setModal('dialog');
    const c = (this.dialogC = this.add.container(0, 0).setDepth(200));
    this.modalBg(c);
    const w = Math.min(880, this.W - 80), x = (this.W - w) / 2;
    const body = this.add.text(x + 150, 0, msg, { ...text(17), lineSpacing: 2, wordWrap: { width: w - 184 } });
    const h = Math.max(186, body.height + 96), y = this.H - h - 18;
    body.setY(y + 32);
    c.add(box(this, 'ui_frame', x, y, w, h));
    c.add(box(this, 'ui_slot', x + 28, y + 30, 104, 104, 2));
    c.add(this.fitIcon(x + 80, y + 82, face, undefined, 90));
    // Bảng tên gắn trên mép khung
    const nm = this.add.text(x + 166, y + 3, name, { ...textLight(17, C.gold), strokeThickness: 0 }).setOrigin(0, 0.5);
    c.add([box(this, 'ui_wood', x + 146, y - 17, nm.width + 40, 40), nm, body]);
    // Chữ hiện dần kèm giọng "lí nhí"; chạm nền để hiện hết
    const full = body.text, wrapped = body.getWrappedText(full).join('\n');
    let shown = 0;
    const type = this.time.addEvent({ delay: 18, loop: true, callback: () => {
      if (!body.active) return type.remove();
      shown = Math.min(wrapped.length, shown + 2);
      body.setText(wrapped.slice(0, shown));
      if (shown % 6 === 0) sfx('talk', 0.35);
      if (shown >= wrapped.length) type.remove();
    } });
    body.setText('');
    c.list[0].on('pointerup', () => (shown = wrapped.length - 1));
    let bx = x + w - 28;
    [...choices].reverse().forEach((ch) => {
      const bw = Math.max(110, ch.label.length * 9 + 24);
      bx -= bw;
      c.add(
        this.button(bx + bw / 2, y + h - 42, ch.label, () => {
          sfx(ch.onClick ? 'click' : 'cancel', 0.3);
          this.closeModal();
          if (ch.onClick) this.time.delayedCall(10, ch.onClick);
        }, bw, ch.onClick ? 0x5a8f3c : 0x6b4a4a)
      );
      bx -= 10;
    });
  }

  // =========================================================
  //  Danh sách (cửa hàng, nhiệm vụ, tặng quà)
  // =========================================================
  openPanel(def) {
    if (this.panelDef !== def) sfx('open', 0.5);
    this.closeModal();
    this.panelDef = def;
    this.panelPage = 0;
    this.setModal('panel');
    this.renderPanel();
    this.popIn(this.panelC);
  }

  renderPanel() {
    const def = this.panelDef;
    if (!def) return;
    try {
      this.drawPanel(def);
    } catch (e) {
      // Lỗi dữ liệu (save cũ…) → đóng bảng thay vì để cả màn hình bị khoá
      console.error('Panel lỗi:', def.title, e);
      this.closeModal();
      this.showToast(`Không mở được ${def.title || 'bảng'}, thử lại nhé.`);
    }
  }

  drawPanel(def) {
    const all = def.rows();
    this.panelC?.destroy();
    const rowH = def.rowH || 60;
    const per = Math.floor((this.H - 160) / rowH);
    const pages = Math.max(1, Math.ceil(all.length / per));
    this.panelPage = Math.min(this.panelPage || 0, pages - 1);
    const rows = all.slice(this.panelPage * per, this.panelPage * per + per);
    const w = 740, h = 86 + Math.min(all.length, per) * rowH + 66;
    const x = (this.W - w) / 2, y = Math.max(10, (this.H - h) / 2);
    const c = (this.panelC = this.add.container(0, 0).setDepth(200));
    this.modalBg(c);
    c.add(box(this, 'ui_frame', x, y, w, h));
    if (def.face) c.add(this.fitIcon(x + 48, y + 44, def.face, undefined, 46));
    c.add(this.add.text(x + (def.face ? 80 : 30), y + 26, def.title, text(22, '#ffd34d')));
    this.coinTag(c, x + w - 30, y + 44);
    this.addRows(c, rows, x + 8, y + 76, w - 16, rowH);
    c.add(this.button(x + w / 2, y + h - 40, 'Đóng', () => this.closeModal(), 140, 0x6b4a4a));
    this.addPager(c, x + 12, y + h - 40, w - 24, this.panelPage, pages, (pg) => {
      this.panelPage = pg;
      this.renderPanel();
    });
  }

  // Số tiền có biểu tượng đồng xu (căn phải tại x, giữa theo y)
  coinTag(c, x, y) {
    const t = this.add.text(x, y, `${state.coins} xu`, text(18, '#ffd34d')).setOrigin(1, 0.5);
    c.add([t, this.add.image(x - t.width - 16, y, 'ui_coin').setScale(2)]);
  }

  // Nút chuyển trang ◀ 1/2 ▶
  addPager(c, x, y, w, page, pages, go) {
    if (pages <= 1) return;
    c.add(this.button(x + 70, y, '◀ Trước', () => go(Math.max(0, page - 1)), 110, 0x46607a, 40, page === 0));
    c.add(this.button(x + w - 70, y, 'Sau ▶', () => go(Math.min(pages - 1, page + 1)), 110, 0x46607a, 40, page === pages - 1));
    c.add(this.add.text(x + w / 2 + 120, y, `${page + 1}/${pages}`, text(15, '#cfcfe0')).setOrigin(0.5));
  }

  addRows(c, rows, x, y, w, rowH) {
    rows.forEach((r, i) => {
      const ry = y + i * rowH;
      c.add(box(this, 'ui_row', x + 16, ry, w - 32, rowH - 6, 2));
      const tx = r.icon ? x + 76 : x + 28;
      if (r.icon) c.add(this.fitIcon(x + 44, ry + (rowH - 6) / 2, r.icon.tex, r.icon.frame, 42));
      c.add(this.add.text(tx, ry + 6, r.name, text(17)));
      const d = this.add.text(tx, ry + 28, r.desc || '', { ...text(13, '#cfcfe0'), lineSpacing: -2, wordWrap: { width: w - (tx - x) - 24 - r.buttons.length * 90 } });
      // Mô tả dài: thu chữ lại cho nằm gọn trong thẻ thay vì tràn ra ngoài
      for (let fs = 17; d.height > rowH - 32 && fs >= 14; fs--) d.setFontSize(fs).setLineSpacing(-5);
      c.add(d);
      let bx = x + w - 24;
      [...r.buttons].reverse().forEach((b) => {
        bx -= 84;
        c.add(this.button(bx + 42, ry + (rowH - 6) / 2, b.label, b.onClick, 80, 0x5a8f3c, 38, b.disabled));
        bx -= 6;
      });
    });
  }

  // =========================================================
  //  Túi đồ + chế tạo
  // =========================================================
  openInventory(tab = 'inv') {
    this.closeModal();
    sfx('open', 0.5);
    this.setModal('inv');
    this.menuTab = tab;
    this.invInfo = 'Chạm vào món đồ để xem thông tin (món dùng được sẽ được chọn luôn)';
    this.renderInventory();
    this.popIn(this.panelC);
  }

  // Menu nhiều tab: Túi đồ · Kỹ năng · Quan hệ · Lịch
  renderInventory() {
    this.panelC?.destroy();
    const w = 780, h = this.H - 20;
    const x = (this.W - w) / 2, y = 10;
    const c = (this.panelC = this.add.container(0, 0).setDepth(200));
    this.modalBg(c);
    c.add(box(this, 'ui_frame', x, y, w, h));
    const nClaim = claimable();
    const tabs = [['inv', 'Túi đồ'], ['skills', 'Kỹ năng'], ['social', 'Quan hệ'], ['cal', 'Lịch'], ['book', nClaim ? `Sưu tập (${nClaim})` : 'Sưu tập']];
    tabs.forEach(([id, label], i) => {
      const on = this.menuTab === id;
      c.add(this.button(x + 82 + i * 118, y + 40, label, () => ((this.menuTab = id), sfx('click', 0.25), this.renderInventory()), 114, on ? 0xb07a2f : id === 'book' && nClaim ? 0x3f7a3a : 0x45455a, 38));
    });
    this.coinTag(c, x + w - 30, y + 32);
    const body = { x: x + 10, y: y + 70, w: w - 20, h: h - 70 - 66 };
    ({ inv: () => this.tabInventory(c, body), skills: () => this.tabSkills(c, body), social: () => this.tabSocial(c, body), cal: () => this.tabCalendar(c, body), book: () => this.tabBook(c, body) })[this.menuTab]();
    c.add(this.button(x + w / 2, y + h - 40, 'Đóng', () => this.closeModal(), 140, 0x6b4a4a));
  }

  tabInventory(c, { x, y, w, h }) {
    const ids = Object.keys(state.inv).filter((id) => count(id) > 0 && ITEMS[id]);
    c.add(this.add.text(x + w - 20, y - 14, `Túi: ${bagSlots()}/${state.bagSize || BAG_START} ô`, text(14, bagSlots() >= (state.bagSize || BAG_START) ? '#ffb070' : '#cfcfe0')).setOrigin(1, 0.5));
    const cols = 12, cell = 56, slotsN = Math.min(cols * 4, Math.max(ids.length, state.bagSize || BAG_START)), gridRows = Math.ceil(slotsN / cols);
    const gx = x + (w - cols * cell) / 2, gy = y;
    for (let i = ids.length; i < slotsN; i++) c.add(box(this, 'ui_slot', gx + (i % cols) * cell + 2, gy + Math.floor(i / cols) * cell + 2, cell - 4, cell - 4, 2).setAlpha(0.55));
    ids.slice(0, cols * 4).forEach((id, i) => {
      const cx = gx + (i % cols) * cell, cy = gy + Math.floor(i / cols) * cell;
      const it = ITEMS[id];
      const usable = it.seed || it.place || it.home || it.eat || it.weapon || it.heal;
      const on = state.sel === `item:${id}`;
      const bg = box(this, 'ui_slot', cx + 2, cy + 2, cell - 4, cell - 4, 2).setInteractive({ useHandCursor: true });
      // Giữ & kéo ô đồ vào thùng rác để bỏ
      bg.on('pointerdown', (p) => (this.invDrag = { id, sx: p.x, sy: p.y, ghost: null }));
      bg.on('pointerup', () => {
        if (this.invDrag?.ghost || this.time.now - (this.invDropAt || 0) < 80) return; // vừa kéo thả, không tính là bấm chọn
        if (usable) state.sel = `item:${id}`;
        const use = it.weapon ? 'vũ khí — bấm nút Đánh (máy tính: Space)' : it.heal ? `chữa +${it.heal} máu` : it.eat ? `ăn: +${it.eat.e} no${it.eat.h ? `, +${it.eat.h} máu` : ''}` : it.seed ? 'gieo vào đất đã cuốc' : it.place ? 'đặt trên nông trại' : it.home ? 'đặt trong nhà' : '';
        this.invInfo = `${it.name} × ${count(id)}` + (it.sell ? ` · bán ${it.sell} xu` : '') + (use ? ` · ${use}${usable ? ' (đã chọn)' : ''}` : '');
        changed();
      });
      c.add([bg, this.fitIcon(cx + cell / 2, cy + cell / 2, it.tex, it.frame, 38), this.add.text(cx + cell - 5, cy + cell - 1, count(id), textLight(12)).setOrigin(1, 1)]);
      if (on) c.add(box(this, 'ui_sel', cx - 1, cy - 1, cell + 2, cell + 2, 3));
    });
    const iy = gy + gridRows * cell + 6;
    c.add(this.add.text(x + w / 2, iy, this.invInfo, { ...text(14, '#ffe9a8'), wordWrap: { width: w - 40 }, align: 'center' }).setOrigin(0.5, 0));
    // Thùng rác: kéo đồ không dùng nữa thả vào đây
    const tx = x + 18, ty = y + h + 8; // góc trái dưới, cạnh nút Đóng
    this.trashBox = box(this, 'ui_row', tx, ty, 196, 34, 2);
    c.add([this.trashBox, this.add.image(tx + 18, ty + 17, 'surv', 'trashcan').setScale(1.5), this.add.text(tx + 34, ty + 17, 'Kéo đồ vào đây để bỏ', text(12, '#3d3333')).setOrigin(0, 0.5)]);
    this.trashRect = new Phaser.Geom.Rectangle(tx - 10, ty - 10, 216, 54);
    // Chế tạo (phân trang theo chỗ trống còn lại)
    const all = craftRows();
    const top = iy + 30;
    const per = Math.max(1, Math.floor((y + h - top - 30) / 58));
    const pages = Math.ceil(all.length / per);
    this.craftPage = Math.min(this.craftPage || 0, pages - 1);
    c.add(this.add.text(x + 24, top, 'Chế tạo', text(19, '#ffd34d')));
    this.addRows(c, all.slice(this.craftPage * per, this.craftPage * per + per), x, top + 32, w, 58);
    if (pages > 1) {
      c.add(this.button(x + w - 130, top + 12, '◀', () => ((this.craftPage = Math.max(0, this.craftPage - 1)), this.renderInventory()), 50, 0x46607a, 32, this.craftPage === 0));
      c.add(this.add.text(x + w - 88, top + 12, `${this.craftPage + 1}/${pages}`, text(14, '#cfcfe0')).setOrigin(0.5));
      c.add(this.button(x + w - 46, top + 12, '▶', () => ((this.craftPage = Math.min(pages - 1, this.craftPage + 1)), this.renderInventory()), 50, 0x46607a, 32, this.craftPage === pages - 1));
    }
  }

  tabSkills(c, { x, y, w }) {
    const icons = { farming: 'tool_hoe', mining: 'tool_pickaxe', foraging: 'tool_axe', fishing: 'tool_rod', combat: 'tool_sword' };
    Object.entries(SKILLS).forEach(([k, sk], i) => {
      const ry = y + i * 74;
      const lv = skillLv(k);
      c.add(box(this, 'ui_row', x + 18, ry, w - 36, 70, 2));
      c.add(this.fitIcon(x + 50, ry + 35, icons[k], undefined, 40));
      c.add(this.add.text(x + 84, ry + 3, `${sk.name} — cấp ${lv}`, text(18)));
      c.add(this.add.rectangle(x + 84, ry + 36, 320, 12, 0x33231f).setOrigin(0, 0.5));
      c.add(this.add.rectangle(x + 86, ry + 36, 316 * skillProgress(k), 8, 0x7fae4a).setOrigin(0, 0.5));
      c.add(this.add.text(x + 414, ry + 36, lv >= 10 ? 'TỐI ĐA' : `${state.skills[k] || 0}/${XP_LEVELS[lv + 1]} XP`, text(12, '#cfcfe0')).setOrigin(0, 0.5));
      c.add(this.add.text(x + 84, ry + 43, sk.perk, text(12, '#ffe9a8')));
    });
  }

  tabSocial(c, { x, y, w, h }) {
    const ids = Object.keys(NPCS);
    const perCol = Math.ceil(ids.length / 2);
    const rowH = Math.min(66, Math.floor((h - (state.animals.length ? 30 : 0)) / perCol));
    const cw = (w - 36) / 2;
    ids.forEach((id, i) => {
      const n = NPCS[id];
      const rx = x + 18 + Math.floor(i / perCol) * cw, ry = y + (i % perCol) * rowH;
      const st = (state.npcs[id] = state.npcs[id] || { pts: 0, talked: false, gifted: false, events: [] });
      c.add(box(this, 'ui_row', rx + 2, ry, cw - 4, rowH - 4, 2));
      c.add(this.fitIcon(rx + 28, ry + (rowH - 4) / 2, `face_${id}`, undefined, rowH - 14));
      const nt = this.add.text(rx + 58, ry + 1, n.name, text(16));
      c.add([nt, this.add.text(nt.x + nt.width + 8, ry + 2, hearts(st.pts), { ...text(15), color: '#c4402f' })]);
      c.add(this.add.text(rx + cw - 12, ry + 4, `${st.talked ? '✓' : '○'} nói  ${st.gifted ? '✓' : '○'} quà`, text(12, st.talked ? '#9be07a' : '#cfcfe0')).setOrigin(1, 0));
      const loves = n.loves.map((l) => ITEMS[l]?.name).filter(Boolean).join(', ');
      c.add(this.add.text(rx + 58, ry + 20, `Sinh nhật: ${birthdayText(id)}\nThích: ${loves}`, { ...text(12, '#cfcfe0'), lineSpacing: -4 }));
    });
    if (state.animals.length)
      c.add(this.add.text(x + 24, y + perCol * rowH + 4, `Vật nuôi: ${state.animals.map((a) => `${ANIMALS[a.type].name} ${a.name} ${hearts(a.pts)}`).join(' · ')}`, { ...text(13, '#ffe9a8'), wordWrap: { width: w - 48 } }));
  }

  // Sưu tập: lưới món theo nhóm (chưa có = bóng đen) + Thành tựu
  tabBook(c, { x, y, w, h }) {
    const sub = (this.bookSub = this.bookSub || 'book');
    [['book', 'Bộ sưu tập'], ['ach', 'Thành tựu']].forEach(([id, label], i) =>
      c.add(this.button(x + w / 2 - 75 + i * 150, y + 6, label, () => ((this.bookSub = id), this.renderInventory()), 140, sub === id ? 0x46607a : 0x3a3a4a, 30)));
    const top = y + 30;
    if (sub === 'book') {
      const rowH = Math.floor((h - 30) / BOOK.length);
      BOOK.forEach((b, i) => {
        const ry = top + i * rowH;
        const ids = b.items();
        const got = ids.filter((id) => state.seen?.[id]).length;
        c.add(this.add.text(x + 24, ry + rowH / 2, `${b.name}\n${got}/${ids.length}`, text(14, got === ids.length ? '#9be07a' : '#ffe9a8')).setOrigin(0, 0.5));
        const cell = Math.min(34, rowH - 8);
        ids.slice(0, 15).forEach((id, j) => {
          const it = ITEMS[id];
          const cx = x + 140 + j * (cell + 3), cy = ry + rowH / 2;
          c.add(box(this, 'ui_slot', cx - cell / 2, cy - cell / 2, cell, cell, 2));
          const ic = this.fitIcon(cx, cy, it.tex, it.frame, cell - 8);
          if (!state.seen?.[id]) ic.setTint(0x000000).setAlpha(0.45);
          else ic.setInteractive().on('pointerup', () => toast(`${it.name}${it.sell ? ` · bán ${it.sell} xu` : ''}`));
          c.add(ic);
        });
        const k = `book_${b.id}`;
        const done = bookDone(b), claimed = state.claimed?.[k];
        c.add(this.button(x + w - 80, ry + rowH / 2, claimed ? 'Đã nhận' : `+${b.reward} xu`, () => (claim(k, b.reward), this.renderInventory()), 110, done && !claimed ? 0x3f7a3a : 0x3a3a4a, 30, !done || claimed));
      });
    } else {
      const cols = 2, perCol = Math.ceil(ACHIEVEMENTS.length / cols);
      const rowH = Math.floor((h - 34) / perCol), cw = (w - 36) / cols;
      ACHIEVEMENTS.forEach((a, i) => {
        const rx = x + 18 + Math.floor(i / perCol) * cw, ry = top + 4 + (i % perCol) * rowH;
        const v = Math.min(a.goal, a.val()), done = achDone(a), claimed = state.claimed?.[a.id];
        c.add(box(this, 'ui_row', rx + 2, ry, cw - 4, rowH - 4, 2));
        c.add(this.add.text(rx + 12, ry + 3, `${done ? '✓' : '○'} ${a.name}`, text(15, done ? '#ffd34d' : '#ffffff')));
        c.add(this.add.text(rx + 12, ry + 22, a.desc, text(12, '#cfcfe0')));
        c.add(this.add.rectangle(rx + 12, ry + rowH - 14, 170, 7, 0x000000, 0.6).setOrigin(0, 0.5));
        c.add(this.add.rectangle(rx + 12, ry + rowH - 14, 170 * (v / a.goal), 7, done ? 0xffd34d : 0x7ad34f).setOrigin(0, 0.5));
        c.add(this.add.text(rx + 188, ry + rowH - 14, `${v}/${a.goal}`, text(11, '#cfcfe0')).setOrigin(0, 0.5));
        c.add(this.button(rx + cw - 62, ry + (rowH - 4) / 2, claimed ? 'Đã nhận' : `+${a.reward} xu`, () => (claim(a.id, a.reward), this.renderInventory()), 100, done && !claimed ? 0x3f7a3a : 0x3a3a4a, 28, !done || claimed));
      });
    }
  }

  tabCalendar(c, { x, y, w }) {
    const s = season();
    c.add(this.add.text(x + w / 2, y, `Mùa ${s.name} — Năm ${state.year}`, text(20, '#ffd34d')).setOrigin(0.5, 0));
    const cw = 100, ch = 150, gx = x + (w - 7 * cw) / 2, gy = y + 34;
    for (let d = 1; d <= DAYS_PER_SEASON; d++) {
      const i = d - 1;
      const cx = gx + (i % 7) * cw, cy = gy + Math.floor(i / 7) * ch;
      const today = d === state.day;
      c.add(box(this, 'ui_row', cx + 3, cy + 3, cw - 6, ch - 6, 2));
      if (today) c.add(box(this, 'ui_sel', cx + 1, cy + 1, cw - 2, ch - 2, 3));
      c.add(this.add.text(cx + 10, cy + 8, `${d}`, text(18, today ? '#ffd34d' : '#ffffff')));
      const marks = [];
      const f = FESTIVALS.find((x2) => x2.season === state.season && x2.day === d);
      if (f) marks.push(f.name);
      for (const [, n] of Object.entries(NPCS)) if (n.birthday?.season === state.season && n.birthday.day === d) marks.push(`Sinh nhật ${n.name}`);
      if (marks.length) c.add(this.add.text(cx + 10, cy + 38, marks.join('\n'), { ...text(13, f ? '#ffb070' : '#9be0ff'), wordWrap: { width: cw - 18 } }));
    }
  }

  // =========================================================
  //  Thông báo nhận đồ (góc trái, kiểu Stardew)
  // =========================================================
  // Nông sản bay từ ruộng vào nút Túi đồ
  flyToBag({ x, y, tex, frame, scale }) {
    const b = this.bagBtn;
    if (!b) return;
    const icon = this.add.image(x, y, tex, frame).setScale(scale).setDepth(160); // cùng hình với món vừa nhặt trên bản đồ
    const mx = (x + b.x) / 2 + 60, my = Math.min(y, b.y) - 40; // đi theo đường cong
    const curve = new Phaser.Curves.QuadraticBezier(new Phaser.Math.Vector2(x, y), new Phaser.Math.Vector2(mx, my), new Phaser.Math.Vector2(b.x, b.y));
    const t = { v: 0 };
    this.tweens.add({
      targets: t, v: 1, duration: 620, ease: 'Sine.easeIn',
      onUpdate: () => {
        const p = curve.getPoint(t.v);
        icon.setPosition(p.x, p.y).setScale(scale * (1 - 0.55 * t.v));
      },
      onComplete: () => {
        icon.destroy();
        this.tweens.killTweensOf(b);
        b.setScale(1);
        this.tweens.add({ targets: b, scale: { from: 1.15, to: 1 }, duration: 220, ease: 'Back.easeOut' });
      },
    });
  }

  // Mở bảng: hiện lên mượt (chỉ lúc mở, không phải mỗi lần vẽ lại)
  popIn(c) {
    if (!c) return;
    c.setAlpha(0).setY(14);
    this.tweens.add({ targets: c, alpha: 1, y: 0, duration: 150, ease: 'Quad.easeOut' });
  }

  showGain(id, n) {
    const it = ITEMS[id];
    if (!it) return;
    this.gains = this.gains || [];
    // Chỉ cộng dồn vào bảng còn đang hiện (bảng đang mờ dần / đã xoá thì tạo bảng mới)
    let g = this.gains.find((x) => x.id === id && !x.fading && x.c.active);
    if (g) {
      g.n += n;
      g.label.setText(`+${g.n} ${it.name}`);
      g.until = this.time.now + 2600;
      g.c.setAlpha(1);
      this.tweens.add({ targets: g.c, scale: { from: 1.08, to: 1 }, duration: 160 });
    } else {
      const c = this.add.container(16, 0).setDepth(150);
      c.add(box(this, 'ui_row', 0, 0, 220, 34, 2));
      c.add(this.fitIcon(19, 17, it.tex, it.frame, 24));
      const label = this.add.text(38, 17, `+${n} ${it.name}`, text(14)).setOrigin(0, 0.5);
      c.add(label);
      c.x = -230;
      this.tweens.add({ targets: c, x: 16, duration: 220, ease: 'Back.easeOut' });
      g = { id, n, c, label, until: this.time.now + 2600 };
      this.gains.unshift(g);
    }
    this.layoutGains();
    if (!this.gainTimer)
      this.gainTimer = this.time.addEvent({
        delay: 200,
        loop: true,
        callback: () => {
          const now = this.time.now;
          for (const x of this.gains) {
            if (now > x.until && !x.fading) {
              x.fading = true;
              this.tweens.add({ targets: x.c, alpha: 0, x: -230, duration: 300, onComplete: () => x.c.destroy() });
            }
          }
          const before = this.gains.length;
          this.gains = this.gains.filter((x) => !x.fading || x.c.active);
          if (before !== this.gains.length) this.layoutGains();
        },
      });
  }

  layoutGains() {
    this.gains.slice(0, 4).forEach((g, i) => (g.c.setVisible(true), this.tweens.add({ targets: g.c, y: 146 + i * 38, duration: 150 })));
    this.gains.slice(4).forEach((g) => g.c.setVisible(false));
  }

  // =========================================================
  //  Rương chứa đồ: chạm để chuyển đồ giữa rương ⇄ túi
  // =========================================================
  // Đồ chứa: rương ('map:x,y') hoặc Kho thóc / Nhà kho ('silo' | 'barn')
  getStore(key = this.storageKey) {
    return STORES[key] ? state.stores[key].items : state.storage[key];
  }

  openStorage(key) {
    this.closeModal();
    if (!STORES[key] && !state.storage[key]) state.storage[key] = {};
    this.storageKey = key;
    this.setModal('storage');
    sfx('open', 0.5);
    this.renderStorage();
    this.popIn(this.panelC);
  }

  renderStorage() {
    this.panelC?.destroy();
    const store = this.getStore() || {};
    const isStore = !!STORES[this.storageKey];
    const w = 780, h = this.H - 20, x = (this.W - w) / 2, y = 10;
    const c = (this.panelC = this.add.container(0, 0).setDepth(200));
    this.modalBg(c);
    c.add(box(this, 'ui_frame', x, y, w, h));
    c.add(this.add.text(x + 24, y + 16, isStore ? `${STORES[this.storageKey].name} — cấp ${state.stores[this.storageKey].lv}` : 'Rương chứa đồ', text(22, '#ffd34d')));
    if (!isStore) c.add(this.add.text(x + w - 24, y + 22, 'Chạm vào món đồ để chuyển qua lại', text(13, '#cfcfe0')).setOrigin(1, 0));
    const cols = 12, cell = 54, gx = x + (w - cols * cell) / 2;
    const grid = (top, ids, slots, owner) => {
      for (let i = 0; i < slots; i++) {
        const cx = gx + (i % cols) * cell, cy = top + Math.floor(i / cols) * cell;
        const bg = box(this, 'ui_slot', cx + 2, cy + 2, cell - 4, cell - 4, 2);
        c.add(bg);
        const id = ids[i];
        if (!id) continue;
        const it = ITEMS[id];
        const n = owner === 'chest' ? store[id] : count(id);
        bg.setInteractive({ useHandCursor: true }).on('pointerup', () => this.moveItem(id, owner));
        c.add([this.fitIcon(cx + cell / 2, cy + cell / 2, it.tex, it.frame, 34), this.add.text(cx + cell - 5, cy + cell - 1, n, textLight(11)).setOrigin(1, 1)]);
      }
    };
    const chestIds = Object.keys(store).filter((id) => store[id] > 0 && ITEMS[id]);
    const bagIds = Object.keys(state.inv).filter((id) => count(id) > 0 && ITEMS[id]);
    const bagSize = state.bagSize || BAG_START;
    c.add(this.add.text(x + 24, y + 50, isStore ? `Đang chứa ${storeUsed(this.storageKey)}/${storeCap(this.storageKey)} món · ${STORES[this.storageKey].desc}` : `Trong rương (${chestIds.length}/${CHEST_SLOTS} ô)`, text(16, '#ffd34d')));
    grid(y + 76, chestIds, CHEST_SLOTS, 'chest');
    const by = y + 76 + 3 * cell + 12;
    c.add(this.add.text(x + 24, by, `Túi đồ (${bagIds.length}/${bagSize} ô)`, text(16, '#ffd34d')));
    grid(by + 26, bagIds, bagSize, 'bag');
    const fy = y + h - 38;
    c.add(this.button(x + w / 2 - 230, fy, isStore ? 'Cất hết vào kho' : 'Cất hết nông sản', () => this.depositProduce(), 200));
    if (isStore) {
      const up = STORES[this.storageKey].upgrade[state.stores[this.storageKey].lv];
      c.add(this.add.text(x + w - 24, y + 50, up ? `Nâng cấp: ${hdCost(up)}` : 'Cấp tối đa', text(12, '#cfcfe0')).setOrigin(1, 0).setWordWrapWidth(330).setAlign('right'));
      if (up) c.add(this.button(x + w - 90, y + 26, 'Nâng cấp', () => upgradeStore(this.storageKey), 120, 0x46607a, 32));
    }
    c.add(this.button(x + w / 2, fy, 'Lấy hết', () => {
      for (const id of Object.keys(store)) if (bagHasRoom(id)) this.moveItem(id, 'chest', true);
      changed();
    }, 150, 0x46607a));
    c.add(this.button(x + w / 2 + 210, fy, 'Đóng', () => this.closeModal(), 150, 0x6b4a4a));
  }

  // Chuyển cả chồng đồ giữa rương và túi
  moveItem(id, from, quiet = false) {
    const store = this.getStore();
    const sk = this.storageKey;
    if (STORES[sk] && from === 'bag') {
      // Kho thóc / Nhà kho: đúng loại hàng, giới hạn theo tổng số món
      if (!storable(id) || storeFor(id) !== sk) return quiet || toast(storable(id) ? `Món này cất ở ${STORES[storeFor(id)].name}` : 'Món này không cất vào kho được');
      const room = storeCap(sk) - storeUsed(sk);
      const n = Math.min(room, count(id));
      if (n <= 0) return quiet || toast(`${STORES[sk].name} đã đầy — hãy nâng cấp`);
      store[id] = (store[id] || 0) + n;
      addItem(id, -n, true);
      if (!count(id) && state.sel === `item:${id}`) state.sel = 'none';
      if (!quiet) (sfx('click', 0.25), changed());
      return;
    }
    if (from === 'chest') {
      if (!bagHasRoom(id)) return quiet || toast('Túi đồ đầy!');
      addItem(id, store[id], true);
      delete store[id];
    } else {
      if (!store[id] && Object.keys(store).length >= CHEST_SLOTS) return quiet || toast('Rương đã đầy!');
      store[id] = (store[id] || 0) + count(id);
      delete state.inv[id];
      if (state.sel === `item:${id}`) state.sel = 'none';
    }
    if (!quiet) {
      sfx('click', 0.25);
      changed();
    }
  }

  depositProduce() {
    let n = 0;
    for (const id of Object.keys(state.inv)) {
      const it = ITEMS[id];
      if (count(id) <= 0) continue;
      if (STORES[this.storageKey]) {
        if (storable(id) && storeFor(id) === this.storageKey && storeUsed(this.storageKey) < storeCap(this.storageKey)) (this.moveItem(id, 'bag', true), n++);
        continue;
      }
      if (!it || it.seed || it.place || it.home || it.homePlace || !(it.sell > 0 || ['wood', 'stone', 'hay'].includes(id))) continue;
      const store = this.getStore();
      if (!store[id] && Object.keys(store).length >= CHEST_SLOTS) break;
      this.moveItem(id, 'bag', true);
      n++;
    }
    sfx(n ? 'success' : 'cancel', 0.35);
    toast(n ? `Đã cất ${n} loại đồ vào rương` : 'Không có nông sản nào để cất');
    changed();
  }
}
