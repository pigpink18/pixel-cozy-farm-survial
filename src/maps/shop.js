// Bên trong cửa hàng: quầy bán, chủ tiệm đứng sau quầy, kệ hàng & đồ trang trí theo từng tiệm
import { TILE, ITEMS, NPCS } from '../config.js';
import { roomFrame, wallFloor, windowLight, lampGlow } from './room.js';
import { talk } from '../shops.js';
import { toast } from '../state.js';

const key = (x, y) => `${x},${y}`;

// Vị trí cửa hàng trong làng: ảnh (frame), ô trái (x), hàng dưới cùng (yB), ô đứng trước cửa (door)
export const SHOPS = {
  store: { npc: 'lan', title: 'Tiệm tạp hoá', frame: 'store', x: 15, yB: 10, door: { x: 18, y: 11 } },
  carpenter: { npc: 'tu', title: 'Xưởng mộc', frame: 'carpenter', x: 6, yB: 25, door: { x: 9, y: 26 } },
  ranch: { npc: 'mai', title: 'Trại chăn nuôi', frame: 'ranch', x: 41, yB: 25, door: { x: 44, y: 26 } },
};

export const SHOP_IN = { w: 14, h: 10, door: { x: 7, y: 9 }, enter: { x: 7, y: 8 }, owner: { x: 6, y: 3 } };

// Mỗi tiệm một kiểu: tường, sàn, hàng trên kệ, đồ bày.
// decor: [hình trong atlas furn (hoặc 'atlas:hình'), ô trái, hàng dưới, rộng mấy ô, { top: hàng bày trên mặt, h: cao mặt, label }]
const STYLE = {
  store: {
    wall: 'cream', floor: 'wood', rug: 'rug_red',
    goods: ['seed_carrot', 'seed_tomato', 'seed_potato', 'seed_strawberry', 'carrot', 'tomato', 'pumpkin', 'corn', 'strawberry', 'eggplant', 'potato', 'cabbage'],
    shelves: [1, 9, 11],
    decor: [
      ['shop_table', 1, 5, 3, { top: ['carrot', 'tomato', 'corn', 'eggplant'], h: 22, label: 'Rau củ tươi trong ngày' }],
      ['shop_table', 10, 5, 3, { top: ['bread', 'cookie', 'cheese'], h: 22, label: 'Bánh mì nướng lò củi — đổi rau lấy bánh' }],
      ['crate_open', 1, 8, 1, { top: ['pumpkin'], h: 15 }], ['crate_shut', 2, 8, 1], ['barrel', 3, 8, 1],
      ['basket', 11, 8, 1, { top: ['strawberry'], h: 6 }], ['jug', 12, 8, 1], ['plant_big', 10, 8, 1],
    ],
    walls: [['picture', 56, 14]],
  },
  carpenter: {
    wall: 'wood', floor: 'wood_dark', rug: 'rug_check',
    goods: ['wood', 'stone', 'bar_copper', 'wood', 'ore_copper', 'bar_iron', 'stone', 'wood', 'ore_iron', 'wood', 'stone', 'bar_copper'],
    shelves: [1, 11],
    decor: [
      ['pc_workbench', 10, 5, 3, { label: 'Bàn thợ của Chú Frank — đồ nghề sắc lắm' }],
      ['table_round', 1, 5, 2, { label: 'Hàng mẫu: bàn tròn' }], ['chair_side', 3, 5, 1, { flip: true, label: 'Hàng mẫu: ghế tựa' }],
      ['firewood', 1, 8, 1], ['firewood', 2, 8, 1], ['firewood', 1, 7, 1], ['broom', 4, 8, 1],
      ['crate_shut', 12, 8, 1], ['crate_open', 11, 8, 1, { top: ['wood'], h: 15 }], ['barrel', 12, 7, 1],
    ],
    walls: [['axe_wall', 158, 12], ['shield_wall', 56, 14]],
  },
  ranch: {
    wall: 'brick', floor: 'check', rug: 'rug_green',
    goods: ['egg', 'milk', 'cheese', 'butter', 'egg', 'milk', 'feed', 'cream', 'cheese', 'egg', 'milk', 'butter'],
    shelves: [1, 11],
    decor: [
      ['shop_table', 1, 5, 3, { top: ['egg', 'milk', 'cheese', 'butter'], h: 22, label: 'Trứng sữa mới lấy sáng nay' }],
      ['props:haybale', 11, 5, 1], ['props:haybale', 12, 5, 1], ['props:haybale', 12, 6, 1],
      ['bucket_water', 1, 8, 1], ['bucket', 2, 8, 1], ['barrel', 3, 8, 1],
      ['basket', 10, 8, 1, { top: ['egg'], h: 6 }], ['jug_tall', 11, 8, 1], ['jug', 12, 8, 1],
    ],
    walls: [['wolf_head', 56, 14], ['clock', 156, 10]],
  },
};

export function buildShop(s, id) {
  const S = SHOPS[id] || SHOPS.store;
  const L = STYLE[id] || STYLE.store;
  const H = SHOP_IN;
  wallFloor(s, H.w, H.h, L.wall, L.floor);
  roomFrame(s, H.w, H.h, H.door);
  s.exits.set(key(H.door.x, H.door.y), { map: 'village', spawn: S.door });
  s.add.image(H.door.x * TILE + 8, 9 * TILE, 'furn', L.rug).setOrigin(0.5, 1).setDepth(-940);

  // Cửa sổ hai bên quầy, tranh / đồ treo, biển tên tiệm bằng gỗ
  for (const x of [5, 8]) {
    const w = s.add.image(x * TILE, 16, 'furn', 'window_plain').setDepth(-920);
    windowLight(s, w);
  }
  for (const [f, x, y] of L.walls) s.add.image(x, y, 'furn', f).setDepth(-919);
  const label = s.add.text(6.5 * TILE, 8, S.title, { fontFamily: 'VT323, AshenGlyphs, monospace', fontSize: '44px', color: '#ffe0a0' }).setScale(s.txtK).setOrigin(0.5).setDepth(-908);
  const bw = Math.ceil(label.displayWidth) + 12, bx = Math.round(label.x - bw / 2);
  const g = s.add.graphics().setDepth(-910);
  g.fillStyle(0x140d0d, 1).fillRect(bx, 1, bw, 14).fillStyle(0x84492d, 1).fillRect(bx + 1, 2, bw - 2, 12).fillStyle(0xb0693d, 1).fillRect(bx + 1, 2, bw - 2, 1).fillStyle(0x5a3022, 1).fillRect(bx + 1, 13, bw - 2, 1);

  // Hàng bày: icon thu nhỏ đặt lên kệ / mặt bàn
  const good = (gid, x, y, depth, size) => {
    const it = ITEMS[gid];
    if (!it) return;
    const img = s.add.image(x, y, it.tex, it.frame).setOrigin(0.5, 1).setDepth(depth);
    img.setScale(Math.min(1, size / Math.max(img.width, img.height)));
  };
  const solid = (x, yB, w) => {
    s.addWall(x * TILE + 1, yB * TILE + 3, w * TILE - 2, TILE - 5);
    for (let i = 0; i < w; i++) s.blocked.add(key(x + i, yB));
  };

  // Kệ hàng áp tường sau
  L.shelves.forEach((sx, si) => {
    const by = 3 * TILE;
    s.add.image(sx * TILE + 16, by, 'furn', 'shelf_wood').setOrigin(0.5, 1).setDepth(by - 1);
    s.fx.shadow(sx * TILE + 16, by - 1, 34, -905);
    solid(sx, 2, 2);
    for (let row = 0; row < 3; row++) for (let k = 0; k < 2; k++) good(L.goods[(si * 5 + row * 2 + k) % L.goods.length], sx * TILE + 10 + k * 12, by - 24 + row * 10, by, 10);
  });

  // Đồ bày trong tiệm
  for (const [name, x, yB, w, o = {}] of L.decor) {
    const [tex, frame] = name.startsWith('props:') ? ['props', name.slice(6)] : name.startsWith('pc_') ? [name] : ['furn', name];
    const by = (yB + 1) * TILE;
    const img = s.add.image(x * TILE + w * 8, by - 1, tex, frame).setOrigin(0.5, 1).setDepth(by).setFlipX(!!o.flip);
    s.fx.shadow(img.x, by - 2, Math.min(img.width + 2, w * TILE + 4), -905);
    solid(x, yB, w);
    const top = o.top || [], step = (w * TILE - 8) / Math.max(1, top.length);
    top.forEach((gid, i) => good(gid, w === 1 ? img.x : x * TILE + 4 + step * (i + 0.5), by - o.h + (w > 1 ? 6 : 0), by + 1, w > 1 ? 13 : 12));
    if (o.label) for (let i = 0; i < w; i++) s.statics.set(key(x + i, yB), () => ({ act: false, label: o.label }));
  }

  // Đèn ấm
  lampGlow(s, 3 * TILE, 3 * TILE, 110, 0.16);
  lampGlow(s, 11 * TILE, 3 * TILE, 110, 0.16);
  lampGlow(s, 6.5 * TILE, 5 * TILE, 150, 0.14);

  // Quầy bán + chủ tiệm đứng phía sau (chân bị quầy che bớt)
  const cx = 5 * TILE, cy = 3 * TILE + 10;
  s.add.image(cx, cy + 24, 'furn', 'shop_counter').setOrigin(0, 1).setDepth(cy + 24);
  s.add.image(cx + 40, cy + 7, 'furn', 'candle').setOrigin(0.5, 1).setDepth(cy + 25);
  s.fx.shadow(cx + 24, cy + 23, 52, -905);
  s.addWall(cx, cy + 4, 48, 16); // quầy chiếm hàng 3–4, hàng 5 trước quầy để đứng mua
  // Phía sau quầy là chỗ của chủ tiệm: người chơi không vào được (tránh bị kẹt)
  s.addWall(4 * TILE, 2 * TILE, 5 * TILE, 2 * TILE);
  const ask = () => ({ label: `Mua bán với ${NPCS[S.npc].name}`, run: () => talk(S.npc) });
  for (let x = 5; x <= 7; x++) {
    s.statics.set(key(x, 4), ask);
    for (const y of [2, 3]) s.redirects.set(key(x, y), { tx: x, ty: 4 });
  }
  const owner = s.spawnNPC(S.npc, { x: H.owner.x, y: H.owner.y, r: 0, from: 0, to: 24 });
  owner.counter = { tx: H.owner.x, ty: 4 };
  s.time.delayedCall(400, () => toast(`${S.title} — chào mừng! Bấm vào quầy để mua bán với ${NPCS[S.npc].name}.`));
}
