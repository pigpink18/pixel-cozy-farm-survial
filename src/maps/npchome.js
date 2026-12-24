// Nhà của NPC trong làng: tường/sàn & nội thất riêng từng nhà, chủ nhà có mặt theo lịch sinh hoạt
import { roomFrame, wallFloor, putFurn } from './room.js';
import { toast } from '../state.js';
import { HOUSES, NPC_HOUSE_IN, slotNow } from '../npcs.js';

const key = (x, y) => `${x},${y}`;

export function buildNpcHome(s, id) {
  const Hs = HOUSES[id] || HOUSES.lan;
  const H = NPC_HOUSE_IN;
  wallFloor(s, H.w, H.h, Hs.wall, Hs.floor);
  roomFrame(s, H.w, H.h, H.door);
  s.exits.set(key(H.door.x, H.door.y), { map: 'village', spawn: s.houseBack || { x: 30, y: 22 } });

  for (const it of Hs.furn) putFurn(s, it, (f) => `${f.name} của ${Hs.title.replace('Nhà ', '')}`);
  const home = Hs.owners.filter((o) => slotNow(o)?.map === `house:${id}`);
  s.time.delayedCall(400, () => toast(home.length ? `${Hs.title} — vào chơi nhé!` : `${Hs.title} — chủ nhà đi vắng rồi.`));
}
