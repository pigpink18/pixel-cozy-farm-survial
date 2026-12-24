// ============================================================
//  Bốn người sống sót để chọn. Người đang chơi nằm ở texture 'hero' (hoạt ảnh) và 'portrait' (hộp thoại).
//  Hình: tools/make_survivors.py. Tác giả tranh và hình đi lại: public/assets/hero/CREDITS.txt.
// ============================================================
import Phaser from 'phaser';
import { state } from './state.js';

const DIR = 'assets/hero/';
export const HERO_FRAME = 128;
export const HERO_FOOT = 102.7 / HERO_FRAME; // hàng bàn chân trong khung
export const NPC_FOOT = 86.7 / 96; // dân làng: khung 96, vẽ thu nửa như nhân vật chính
export const SURVIVORS = [
  { name: 'Phi công', line: 'Máy bay rơi giữa vùng chết, người thì chưa.' },
  { name: 'Chiến binh', line: 'Đã giữ hàng rào qua bao đêm dài.' },
  { name: 'Thợ máy', line: 'Thứ gì hỏng cũng vá lại được.' },
  { name: 'Người chữa thương', line: 'Còn băng gạc là còn người sống.' },
];

// Save cũ lưu kiểu tạo hình { sex, hair… }: quy về người gần nhất
export function whoOf(look) {
  if (Number.isInteger(look?.who) && SURVIVORS[look.who]) return look.who;
  return look?.sex === 'f' ? 1 : 0;
}

export function loadLookAssets(load) {
  const w = whoOf(state.look);
  load.image(`surv_${w}`, `${DIR}surv_${w}.png`);
  load.image('por_s', DIR + 'por_s.png');
  load.spritesheet('surv_prev', DIR + 'surv_prev.png', { frameWidth: HERO_FRAME, frameHeight: HERO_FRAME });
  SURVIVORS.forEach((_, i) => load.image(`por_${i}`, `${DIR}por_${i}.jpg`));
}

// Vẽ vào texture canvas; đã có thì vẽ đè tại chỗ để hoạt ảnh đang chạy dùng được ngay
function publish(scene, key, w, h, frame, draw) {
  const old = scene.textures.exists(key) ? scene.textures.get(key) : null;
  const canvas = old ? old.getSourceImage() : document.createElement('canvas');
  if (!old) Object.assign(canvas, { width: w, height: h });
  const c = canvas.getContext('2d');
  c.clearRect(0, 0, w, h);
  draw(c);
  if (old) return old.source[0].update();
  if (frame) scene.textures.addSpriteSheet(key, canvas, { frameWidth: frame, frameHeight: frame });
  else scene.textures.addCanvas(key, canvas);
  scene.textures.get(key).setFilter(Phaser.Textures.FilterMode.LINEAR);
}

// Đổi người chơi; hình chưa tải thì tải rồi mới đổi. done(ok)
export function applyLook(scene, look, done = () => {}) {
  const w = whoOf(look), key = `surv_${w}`;
  const put = () => {
    const im = scene.textures.get(key).getSourceImage();
    publish(scene, 'hero', im.width, im.height, HERO_FRAME, (c) => c.drawImage(im, 0, 0));
    publish(scene, 'portrait', 96, 96, 0, (c) => c.drawImage(scene.textures.get('por_s').getSourceImage(), w * 96, 0, 96, 96, 0, 0, 96, 96));
    scene.textures.remove(key); // đã chép sang 'hero', bỏ bản gốc cho nhẹ máy
    done(true);
  };
  if (scene.textures.exists(key)) return put();
  scene.load.image(key, `${DIR}${key}.png`);
  scene.load.once('complete', () => (scene.textures.exists(key) ? put() : done(false)));
  scene.load.start();
}
