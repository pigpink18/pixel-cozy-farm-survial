// ============================================================
//  Màn tựa: ngôi làng sống sót lúc chạng vạng — trong rào ấm lửa, ngoài rào là zombie và thành phố chết.
//  "Chơi tiếp" vào thẳng ván đang có; "Ván mới" → đoạn mở đầu (src/maps/introMaps.js).
//  Cú chạm đầu tiên ở đây cũng mở khoá âm thanh trên điện thoại.
// ============================================================
import Phaser from 'phaser';
import { state, save, resetGame } from '../state.js';
import { SEASONS } from '../config.js';
import { box, text, textLight } from '../ui/theme.js';
import { titleMusic, stopTitleMusic } from '../audio.js';
import { applyLook, HERO_FOOT } from '../heroLook.js';
import { openCreator, creatorDraft } from '../ui/creator.js';

const CREDITS = `Tranh chân dung: Gaspard (Phi công, Thợ máy, Người chữa thương, Walter, Frank, George) và Justin Nichol (Chiến binh, Jack, Emily), OpenGameArt.org, CC-BY-SA 3.0 / CC-BY 3.0. Martha, Rosa, Timmy, Ben: tranh Diego Velázquez, phạm vi công cộng. Đã cắt khung, chỉnh màu.

Hình nhân vật: ghép từ Universal LPC Spritesheet của các hoạ sĩ Liberated Pixel Cup, CC-BY-SA 3.0 / OGA-BY 3.0 / GPL 3.0. Đã đổi màu, thêm kính bay.

Biểu tượng món đồ: một phần từ bộ 496 pixel art icons của Henrique Lazarini (7Soul1), CC0.

Danh sách đầy đủ từng tệp và tác giả: assets/hero/CREDITS.txt`;
const FRESH = ['start', 'cliff', 'beach'];
const S = 3; // cỡ phóng pixel
const GREEN = 1, BROWN = 2, RED = 3; // màu ván của nút

export default class IntroScene extends Phaser.Scene {
  constructor() {
    super('Intro');
  }

  create() {
    const W = (this.W = this.scale.width), H = (this.H = this.scale.height);
    this.leaving = false;
    this.drawSky();
    this.drawGround();
    this.drawLogo();

    const hasGame = !FRESH.includes(state.intro);
    const bx = W / 2;
    if (hasGame) {
      this.button(bx, 278, 'Chơi tiếp', GREEN, () => this.go());
      this.add.text(bx, 317, `Năm ${state.year} · ${SEASONS[state.season].name} · Ngày ${state.day} · ${state.coins} xu`, textLight(14, '#ffdf94')).setOrigin(0.5);
      this.button(bx - 134, 356, 'Đổi nhân vật', BROWN, () => this.create_(false));
      this.button(bx + 134, 356, 'Ván mới', BROWN, () => this.confirmReset());
    } else this.button(bx, 310, 'Bắt đầu', GREEN, () => this.create_(true));
    this.creditLink();
    if (creatorDraft()) this.create_(!hasGame); // xoay máy giữa lúc đang chọn người

    // Xoay máy: dựng lại cho vừa khung mới
    const re = () => !this.leaving && this.scene.restart();
    this.game.events.on('gameResized', re);
    this.events.once('shutdown', () => this.game.events.off('gameResized', re));
    this.cameras.main.fadeIn(700, 0, 0, 0);
    titleMusic(this);
  }

  drawSky() {
    const { W } = this;
    // Trời hoàng hôn đầy khói, trăng đỏ, thành phố chết — một tấm vẽ sẵn (tools/make_title.py)
    this.ox = Math.round((W - 420 * S) / 2); // canh giữa, màn hẹp thì cắt đều hai bên
    this.add.image(this.ox, 0, 'title_sky').setOrigin(0).setScale(S);
    const moon = this.add.image(this.ox + 346 * S, 66 * S, 'fx_glow').setDisplaySize(330, 330).setTint(0xffa070).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.35);
    this.tweens.add({ targets: moon, alpha: 0.22, duration: 3800, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
  }

  drawGround() {
    const { W, H } = this;
    const Y = 348; // chân trời
    const cx = W / 2;
    // Rừng chết ở chân trời
    for (let x = -20, i = 0; x < W + 60; x += 128, i++) this.add.image(x + ((i * 37) % 23), Y + 12 + ((i * 13) % 8), 'pc_trees', [2, 5, 6, 3][i % 4] % 4 + (i % 3 ? 4 : 0)).setOrigin(0.5, 1).setScale(1.7).setTint(0x2c1c30);
    this.add.image(this.ox, Y, 'title_ground').setOrigin(0).setScale(S);
    // Bầy zombie ngoài hàng rào: bóng tối, mắt đỏ, đi chậm
    const horde = [['walker', 0.06, 1, 60000], ['runner', 0.34, 1, 44000], ['walker3', 0.52, -1, 56000], ['brute', 0.7, -1, 80000], ['soldier', 0.93, -1, 64000]];
    for (const [type, x, d, dur] of horde) {
      const z = this.add.sprite(W * x, Y + 26, `zom_${type}`).setOrigin(0.5, 1).setScale(3).setTint(0x6a4c5c).play(`zom_${type}_${d > 0 ? 'right' : 'left'}`);
      z.anims.timeScale = 0.5;
      const eyes = this.add.image(0, 0, 'fx_eyes').setScale(S).setTint(0xff4a30);
      const M = this.cache.json.get('zom_meta')[type], top = M.eye * 3; // vị trí mắt theo hình
      this.events.on('update', () => z.active && eyes.setPosition(z.x + d * M.eyeX * 3, z.y - top));
      const walk = () => {
        z.x = d > 0 ? -60 : W + 60;
        this.tweens.add({ targets: z, x: d > 0 ? W + 60 : -60, duration: dur, onComplete: walk });
      };
      this.tweens.add({ targets: z, x: d > 0 ? W + 60 : -60, duration: dur * (d > 0 ? 1 - x : x), onComplete: walk });
    }
    // Sương thấp che chân bầy zombie
    const fog = this.add.tileSprite(0, Y - 34, W, 96, 'wx_fog').setOrigin(0).setTint(0xb07868).setAlpha(0.34);
    this.tweens.add({ targets: fog, tilePositionX: 256, duration: 40000, repeat: -1 });

    // Hàng rào cọc nhọn cả làng dựng, chỗ vá bằng bao cát và ván
    const fy = Y + 62;
    for (let x = -10; x < W + 48; x += 45) this.add.image(x, fy + ((x * 7) % 3) * S, 'village', 'palisade').setOrigin(0, 1).setScale(S).setTint(0xb89088);
    for (const k of [0.36, 0.66]) this.add.image(W * k, fy + 12, 'surv', 'sandbags').setOrigin(0.5, 1).setScale(S).setTint(0xc8a89a);
    // Đuốc cây
    for (const x of [cx - 232, cx + 232, W - 34]) this.torch(x, fy + 34);

    // Trong trại: nhà vá tôn sáng đèn, khói bếp, dây phơi, luống rau, nồi canh chung
    const hx = Math.max(140, W * 0.15), hy = H - 62;
    this.add.image(hx, hy, 'village', 'home').setOrigin(0.5, 1).setScale(S).setTint(0xf0cdb8);
    for (const [dx, dy, r] of [[-57, 80, 140], [0, 176, 90]]) {
      const g = this.add.image(hx + dx, hy - dy, 'fx_glow').setDisplaySize(r, r).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.7);
      this.tweens.add({ targets: g, alpha: 0.5, duration: 1300 + r * 3, yoyo: true, repeat: -1 });
    }
    this.time.addEvent({
      delay: 520, loop: true,
      callback: () => {
        const p = this.add.image(hx - 93, hy - 296, 'fx_shadow').setTintFill(0xb8a4a0).setDisplaySize(20, 16).setAlpha(0.45);
        this.tweens.add({ targets: p, x: p.x + Phaser.Math.Between(30, 80), y: p.y - 120, displayWidth: 64, displayHeight: 48, alpha: 0, duration: 4200, onComplete: () => p.destroy() });
      },
    });
    this.add.image(cx + (W > 1040 ? 24 : -14), H - 10, 'title_crops').setOrigin(0.5, 1).setScale(S).setTint(0xf4d4bc);
    if (W > 1040) this.add.image(hx + 206, H - 26, 'village', 'raincatch').setOrigin(0.5, 1).setScale(S).setTint(0xe8c4b0);

    // Người canh trại ngồi bên lửa, quay mặt ra phía bầy zombie
    const px = W - Math.max(150, W * 0.17), py = H - 34;
    const fire = this.add.sprite(px, py, 'surv', 'campfire0').setOrigin(0.5, 1).setScale(S);
    let f = 0;
    this.time.addEvent({ delay: 160, loop: true, callback: () => fire.setFrame(`campfire${(f = 1 - f)}`) });
    const fg = this.add.image(px, py - 24, 'fx_glow').setDisplaySize(380, 260).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.6);
    this.tweens.add({ targets: fg, alpha: 0.42, duration: 420, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' });
    this.add.sprite(px - 84, py + 6, 'hero').setOrigin(0.5, HERO_FOOT).setScale(S / 2).setTint(0xffd8b8).play('hero2_idle_side');
    this.add.image(px + 88, py + 4, 'village', 'cookpot').setOrigin(0.5, 1).setScale(S).setTint(0xf0c8b0);
    // Tàn lửa bay lên + tro rơi khắp nơi
    for (let i = 0; i < 20; i++) {
      const p = this.add.rectangle(0, 0, 3, 3, i % 3 ? 0xffa04a : 0xffe08a).setAlpha(0);
      const rise = () => {
        p.setPosition(px + Phaser.Math.Between(-16, 16), py - 30).setAlpha(0.9);
        this.tweens.add({ targets: p, x: p.x + Phaser.Math.Between(-70, 90), y: p.y - Phaser.Math.Between(120, 330), alpha: 0, duration: Phaser.Math.Between(2200, 4800), onComplete: rise });
      };
      this.time.delayedCall(i * 210, rise);
    }
    for (let i = 0; i < 46; i++) {
      const z = Math.random();
      const p = this.add.rectangle(0, 0, z > 0.6 ? 4 : 3, z > 0.6 ? 4 : 3, i % 5 ? 0xc8bab0 : 0x8a7a78).setAlpha(0.25 + z * 0.4);
      const fall = (y) => {
        p.setPosition(Phaser.Math.Between(-60, W), y);
        this.tweens.add({ targets: p, x: p.x + Phaser.Math.Between(40, 150), y: H + 10, duration: ((H + 10 - y) / (26 + z * 34)) * 1000, onComplete: () => fall(-10) });
      };
      fall(Phaser.Math.Between(-10, H));
    }
  }

  torch(x, y) {
    const t = this.add.sprite(x, y, 'village', 'torch0').setOrigin(0.5, 1).setScale(S);
    let k = Math.floor(Math.random() * 4);
    this.time.addEvent({ delay: 125, loop: true, callback: () => t.setFrame(`torch${(k = (k + 1) % 4)}`) });
    const g = this.add.image(x, y - 92, 'fx_glow').setDisplaySize(190, 190).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.6);
    this.tweens.add({ targets: g, alpha: 0.42, duration: 300 + Math.random() * 200, yoyo: true, repeat: -1 });
  }

  drawLogo() {
    const cx = this.W / 2;
    const logo = this.add.image(cx, 104, 'title_logo').setScale(S);
    const glow = this.add.image(cx - logo.displayWidth * 0.24, 122, 'fx_glow').setDisplaySize(logo.displayWidth * 0.62, 150).setTint(0xff7a3a).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.3);
    this.tweens.add({ targets: glow, alpha: 0.14, duration: 1500, yoyo: true, repeat: -1, ease: 'Sine.easeInOut' }); // chữ ASHEN còn âm ỉ
    this.add.image(cx, 188, 'title_ribbon').setScale(S);
    this.add.text(cx, 186, 'Vườn Tàn Tro', { ...textLight(20, '#ffeccb') }).setOrigin(0.5);
    this.add.text(cx, 226, 'Ban ngày trồng trọt, dựng làng · Ban đêm giữ rào, sống sót', textLight(14, '#f5cfa4')).setOrigin(0.5);
  }

  button(x, y, label, color, onClick) {
    const w = 252, h = 57; // ván gỗ 84x19 phóng 3 lần
    const b = this.add.container(x, y);
    const bg = this.add.image(0, 0, color === GREEN ? 'btn_green' : color === RED ? 'btn_red' : 'btn_brown').setDisplaySize(w, h).setInteractive({ useHandCursor: true });
    const t = this.add.text(0, -2, label, textLight(20)).setOrigin(0.5);
    bg.on('pointerover', () => b.setScale(1.05)).on('pointerout', () => b.setScale(1)).on('pointerdown', () => b.setScale(0.96));
    bg.on('pointerup', () => {
      b.setScale(1);
      if (!state.muted) this.sound.play('sfx_click_0', { volume: 0.6 });
      onClick();
    });
    b.add([bg, t]);
    return b;
  }

  // Ghi công tác giả hình ảnh (giấy phép CC-BY-SA / OGA-BY yêu cầu)
  creditLink() {
    const { W, H } = this;
    const t = this.add.text(W - 14, 12, 'Ghi công', textLight(14, '#e8c8a4')).setOrigin(1, 0).setPadding(12, 8, 12, 8).setInteractive({ useHandCursor: true });
    t.on('pointerup', () => {
      const c = this.add.container(0, 0).setDepth(20);
      c.add(this.add.rectangle(0, 0, W, H, 0x120b0a, 0.78).setOrigin(0).setInteractive());
      c.add(box(this, 'ui_hbar', W / 2 - 400, H / 2 - 220, 800, 440, 8));
      c.add(this.add.text(W / 2, H / 2 - 186, 'Ghi công', textLight(22, '#ffd98a')).setOrigin(0.5));
      c.add(this.add.text(W / 2 - 366, H / 2 - 158, CREDITS, { ...textLight(14, '#ead9bc'), lineSpacing: 5, wordWrap: { width: 732 } }));
      c.add(this.button(W / 2, H / 2 + 178, 'Đóng', BROWN, () => c.destroy()));
    });
  }

  // Màn chọn nhân vật; fresh = ván mới → xong thì vào đoạn mở đầu
  create_(fresh) {
    openCreator(this, state.look, fresh ? 'Vào làng' : 'Xong', (look) => {
      applyLook(this, look, (ok) => {
        if (ok) state.look = look; // mất mạng giữa chừng: giữ người cũ
        save();
        if (fresh) this.go();
      });
    });
  }

  confirmReset() {
    const { W, H } = this;
    const c = this.add.container(0, 0).setDepth(10);
    c.add(this.add.rectangle(0, 0, W, H, 0x120b0a, 0.7).setOrigin(0).setInteractive());
    c.add(box(this, 'ui_frame', W / 2 - 260, H / 2 - 105, 520, 210));
    c.add(this.add.text(W / 2, H / 2 - 42, 'Bắt đầu lại từ đầu?\nNông trại hiện tại sẽ bị xoá vĩnh viễn.', { ...text(18), align: 'center', lineSpacing: 4 }).setOrigin(0.5));
    c.add(this.button(W / 2 - 122, H / 2 + 50, 'Xoá, chơi mới', RED, () => resetGame()));
    c.add(this.button(W / 2 + 122, H / 2 + 50, 'Giữ lại', GREEN, () => c.destroy()));
  }

  go() {
    if (this.leaving) return;
    this.leaving = true;
    let data = { map: 'farm' };
    if (state.intro === 'tour') data = { map: 'village', tour: true };
    else if (FRESH.includes(state.intro)) {
      state.intro = 'cliff';
      state.time = 23 * 60; // nửa đêm mưa
      state.weather = 'rain';
      save();
      data = { map: 'cliff' };
    }
    this.cameras.main.fadeOut(600, 0, 0, 0);
    stopTitleMusic(this, 550);
    this.cameras.main.once('camerafadeoutcomplete', () => this.scene.start('World', data));
  }
}
