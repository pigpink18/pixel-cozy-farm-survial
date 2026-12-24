// ============================================================
//  Màn chọn người sống sót trước khi vào làng: 4 tấm tranh, chạm để chọn.
// ============================================================
import Phaser from 'phaser';
import { state } from '../state.js';
import { box, text, textLight } from './theme.js';
import { SURVIVORS, whoOf, HERO_FOOT } from '../heroLook.js';

const PW = 940, PH = 508, CW = 212, STEP = 222;
let draft = null; // giữ lựa chọn khi màn hình bị dựng lại (xoay máy)
export const creatorDraft = () => draft !== null;

export function openCreator(scene, look, okLabel, onOk) {
  const W = scene.scale.width, H = scene.scale.height;
  draft = draft ?? whoOf(look);
  const x0 = Math.round((W - PW) / 2), y0 = Math.round((H - PH) / 2);
  const root = scene.add.container(0, 0).setDepth(20);
  const click = () => !state.muted && scene.sound.play('sfx_click_0', { volume: 0.6 });
  root.add(scene.add.rectangle(0, 0, W, H, 0x120b0a, 0.78).setOrigin(0).setInteractive());
  root.add(box(scene, 'ui_hbar', x0, y0, PW, PH, 8));
  root.add(scene.add.text(W / 2, y0 + 34, 'Bạn là ai giữa thời loạn này?', textLight(22, '#ffd98a')).setOrigin(0.5));

  const button = (x, y, w, h, key, label, fn, size) => {
    const b = box(scene, key, x, y, w, h);
    b.setInteractive(new Phaser.Geom.Rectangle(0, 0, b.width, b.height), Phaser.Geom.Rectangle.Contains);
    b.input.cursor = 'pointer';
    const t = scene.add.text(x + w / 2, y + h / 2 - 2, label, textLight(size)).setOrigin(0.5);
    b.on('pointerover', () => t.setTint(0xfff0b0)).on('pointerout', () => t.clearTint());
    b.on('pointerup', () => (click(), fn()));
    root.add([b, t]);
  };

  const cards = SURVIVORS.map((s, i) => {
    const x = x0 + (PW - STEP * 3 - CW) / 2 + i * STEP, y = y0 + 62, cx = x + CW / 2;
    const bg = scene.add.rectangle(x, y, CW, 366, 0x1c1412).setOrigin(0).setInteractive({ useHandCursor: true });
    const art = scene.add.image(cx, y + 6, `por_${i}`).setOrigin(0.5, 0).setDisplaySize(200, 244);
    const name = scene.add.text(cx, y + 268, s.name, textLight(17)).setOrigin(0.5);
    const glow = scene.add.image(x + 42, y + 330, 'fx_glow').setDisplaySize(110, 110).setTint(0xffa860).setBlendMode(Phaser.BlendModes.ADD).setAlpha(0.35);
    const man = scene.add.sprite(x + 42, y + 356, 'surv_prev', i * 16 + 8).setOrigin(0.5, HERO_FOOT);
    const line = scene.add.text(x + 78, y + 322, s.line, { ...textLight(13, '#d8c4a4'), wordWrap: { width: CW - 84 } }).setOrigin(0, 0.5);
    const sel = box(scene, 'ui_sel', x - 5, y - 5, CW + 10, 376, 3);
    root.add([bg, art, name, glow, man, line, sel]);
    bg.on('pointerup', () => {
      click();
      draft = i;
      mark();
    });
    return { art, name, glow, man, line, sel };
  });
  const mark = () =>
    cards.forEach((c, i) => {
      const on = i === draft;
      c.sel.setVisible(on);
      c.glow.setVisible(on);
      c.name.setColor(on ? '#ffd98a' : '#cdb89a');
      c.line.setAlpha(on ? 1 : 0.7);
      for (const o of [c.art, c.man]) on ? o.clearTint() : o.setTint(0xb4a8a4);
    });
  mark();

  let t = 0;
  const tick = (_, dt) => {
    t += dt;
    cards.forEach((c, i) => c.man.setFrame(i * 16 + (i === draft ? Math.floor(t / 100) % 8 : 8 + (Math.floor(t / 200) % 4))));
  };
  scene.events.on('update', tick);
  const off = () => scene.events.off('update', tick);
  root.once('destroy', off);
  const close = () => {
    off();
    draft = null;
    root.destroy();
  };
  const by = y0 + PH - 68;
  root.add(scene.add.text(x0 + 28, by + 25, 'Bốn người khoẻ như nhau, chỉ khác ngoại hình.', textLight(14, '#cdb89a')).setOrigin(0, 0.5));
  button(x0 + PW - 26 - 196 - 150, by, 138, 50, 'ui_btn_brown', 'Quay lại', close, 17);
  button(x0 + PW - 26 - 196, by, 196, 50, 'ui_btn_green', okLabel, () => {
    const who = draft;
    close();
    onOk({ who });
  }, 20);
}
