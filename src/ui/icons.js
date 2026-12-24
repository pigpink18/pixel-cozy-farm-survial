// Icon nét 48x48 cho giao diện (atlas 'items24', tools/make_items48.py): món nào có bản nét thì dùng, không thì giữ hình cũ
const SEED = { 0: 'seed_carrot', 2: 'seed_cabbage', 4: 'seed_strawberry', 6: 'seed_potato' }; // khung hạt trong crop_items
export function hiIcon(scene, tex, frame) {
  const name = tex === 'icons' ? frame : tex === 'crop_items' ? SEED[frame] : tex;
  return name && scene.textures.get('items24').has(name) ? ['items24', name] : [tex, frame];
}
