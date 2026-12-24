// ============================================================
//  NPC sống động: lịch sinh hoạt theo giờ, nhà riêng, thoại theo mức thân thiết, nhờ việc mỗi ngày
// ============================================================
import { ITEMS, NPCS } from './config.js';
import { state } from './state.js';

// Lịch: [giờ bắt đầu, giờ kết thúc, nơi, x, y, bán kính đi lại]
// nơi: 'village' | 'forest' | 'quarry' | 'farm' | 'shop:<id>' | 'house:<id>'
export const SCHEDULE = {
  lan: [[6, 8, 'house:lan', 7, 6, 1], [8, 18, 'shop:store'], [18, 20, 'village', 28, 22, 3], [20, 22, 'house:lan', 7, 6, 1]],
  tu: [[6, 8, 'house:tu', 3, 6, 1], [8, 18, 'shop:carpenter'], [18, 20, 'quarry', 20, 14, 3], [20, 22, 'house:tu', 3, 6, 1]],
  mai: [[6, 8, 'village', 39, 27, 1], [8, 18, 'shop:ranch'], [18, 20, 'village', 34, 22, 3], [20, 22, 'house:mai', 8, 5, 1]],
  ti: [[6, 9, 'house:ti', 3, 6, 1], [9, 12, 'village', 28, 19, 4], [12, 16, 'forest', 11, 9, 1], [16, 19, 'village', 33, 33, 3], [19, 22, 'house:ti', 3, 6, 1]],
  ba: [[6, 10, 'forest', 34, 23, 0], [10, 17, 'village', 50, 15, 5], [17, 21, 'village', 34, 18, 4], [21, 22, 'house:ti', 8, 6, 1]],
  sau: [[6, 7, 'house:sau', 3, 6, 1], [7, 17, 'quarry', 13, 9, 2], [17, 21, 'village', 36, 21, 3], [21, 22, 'house:sau', 3, 6, 1]],
  nam: [[5, 7, 'house:nam', 3, 6, 1], [7, 12, 'forest', 9, 11, 1], [12, 17, 'village', 48, 41, 1], [17, 20, 'village', 54, 43, 1], [20, 22, 'house:nam', 3, 6, 1]],
  hoa: [[6, 8, 'house:hoa', 8, 6, 1], [8, 11, 'village', 41, 15, 1], [11, 14, 'village', 29, 21, 3], [14, 18, 'village', 45, 15, 1], [18, 22, 'house:hoa', 8, 6, 1]],
  bin: [[7, 9, 'house:hoa', 4, 6, 1], [9, 12, 'village', 32, 22, 4], [12, 15, 'village', 32, 27, 2], [15, 19, 'village', 37, 38, 2], [19, 22, 'house:hoa', 4, 6, 1]],
};

// Giờ mở cửa nhà dân
export const HOUSE_OPEN = [6, 22];

// Slot đang diễn ra của NPC (null = đang ngủ)
export function slotNow(id, t = state.time) {
  const h = t / 60;
  const s = SCHEDULE[id]?.find(([a, b]) => h >= a && h < b);
  return s ? { from: s[0], to: s[1], map: s[2], x: s[3], y: s[4], r: s[5] ?? 0 } : null;
}

// Nhà trong làng: ảnh (vị trí trong VILLAGE.houses), chủ nhà, kiểu tường/sàn, nội thất [id, x, y, lật]
export const HOUSES = {
  lan: {
    title: 'Nhà Bà Martha', house: 0, owners: ['lan'], wall: 'cream', floor: 'wood',
    furn: [['bed_pink', 1, 2], ['table_lamp', 3, 2], ['window_red', 4, 1], ['dresser', 6, 2], ['clock', 6, 0], ['painting_flower', 7, 0], ['bookshelf', 8, 2], ['bookshelf', 9, 2], ['plant_big', 10, 2], ['rug_red', 4, 5], ['table_round', 4, 5], ['f_chair', 3, 5], ['f_chair', 6, 5, true], ['flower_pot', 1, 7], ['armchair_red', 9, 5], ['vase_pink', 10, 5]],
  },
  tu: {
    title: 'Nhà Chú Frank', house: 3, owners: ['tu'], wall: 'wood', floor: 'wood_dark',
    furn: [['bed_basic', 1, 2], ['cabinet', 3, 2], ['desk', 4, 2], ['radio', 6, 2], ['window_blue', 4, 1], ['wardrobe', 7, 2], ['dresser', 9, 2], ['axe_wall', 9, 0], ['painting_mountain', 6, 0], ['rug_long', 3, 6], ['table_long', 3, 5], ['stool_round', 2, 5], ['stool_round', 5, 5], ['shelf_wood', 9, 5], ['plant_low', 1, 7]],
  },
  mai: {
    title: 'Nhà Cô Emily', house: 4, owners: ['mai'], wall: 'green', floor: 'wood',
    furn: [['bed_green', 1, 2], ['f_shelf', 3, 2], ['window_red', 4, 1], ['sofa_green', 4, 2], ['plant_big', 7, 2], ['kitchen_counter', 8, 2], ['sink', 9, 2], ['kitchen_counter', 10, 2], ['painting_farm', 8, 0], ['hanging_plant', 10, 0], ['calendar', 7, 0], ['rug_green', 4, 4], ['coffee_table', 4, 4], ['cactus', 1, 7], ['flower_pot', 10, 6], ['f_plant', 1, 5]],
  },
  ti: {
    title: 'Nhà Anh Jack & Bé Timmy', house: 1, owners: ['ti', 'ba'], wall: 'wood', floor: 'wood',
    furn: [['bed_blue', 1, 2], ['toy_box', 3, 2], ['bed_basic', 4, 2], ['garland', 3, 0], ['window_blue', 6, 1], ['dresser', 8, 2], ['f_candles', 10, 2], ['shield_wall', 10, 0], ['rug_check', 2, 5], ['table_round', 7, 5], ['f_stool', 6, 5], ['armchair_teal', 9, 5], ['plant_low', 1, 7]],
  },
  sau: {
    title: 'Nhà Bác George', house: 5, owners: ['sau'], wall: 'brick', floor: 'stone',
    furn: [['bed_basic', 1, 2], ['floor_lamp', 3, 2], ['fireplace', 4, 2], ['window_plain', 7, 1], ['cabinet', 9, 2], ['bookshelf', 10, 2], ['wolf_head', 9, 0], ['clock', 3, 0], ['rug_long', 4, 4], ['armchair_red', 4, 4], ['armchair_teal', 6, 4], ['table_round', 8, 5], ['stool_round', 10, 5], ['shelf_wood', 1, 6]],
  },
  nam: {
    title: 'Nhà Ông Walter', house: 6, owners: ['nam'], wall: 'wood', floor: 'wood_dark',
    furn: [['bed_blue', 1, 2], ['cabinet', 3, 2], ['aquarium', 4, 2], ['window_blue', 6, 1], ['table_lamp', 8, 2], ['bookshelf', 9, 2], ['bookshelf', 10, 2], ['painting_mountain', 4, 0], ['shield_wall', 8, 0], ['rug_blue', 3, 5], ['table_basic', 4, 5], ['stool_round', 3, 5], ['armchair_teal', 9, 5], ['plant_big', 1, 7]],
  },
  hoa: {
    title: 'Quán & nhà Chị Rosa', house: 7, owners: ['hoa', 'bin'], wall: 'cream', floor: 'wood',
    furn: [['bed_pink', 1, 2], ['toy_box', 3, 2], ['window_red', 4, 1], ['kitchen_counter', 5, 2], ['stove', 6, 2], ['kitchen_counter', 8, 2], ['sink', 9, 2], ['fridge', 10, 2], ['wall_shelf', 8, 0], ['painting_flower', 3, 0], ['table_long', 3, 5], ['f_chair', 2, 5], ['f_chair', 5, 5, true], ['table_basic', 8, 5], ['stool_round', 7, 5], ['stool_round', 10, 5], ['flower_pot', 1, 7]],
  },
};
export const NPC_HOUSE_IN = { w: 12, h: 9, door: { x: 6, y: 8 }, enter: { x: 6, y: 7 } };

// Thoại theo mức thân thiết (số tim 0–1, 2–3, 4–5)
export const LINES = {
  lan: {
    1: ['Cháu mới về làng hả? Có cần hạt giống gì cứ ghé bà.', 'Đất làng mình tốt lắm, chịu khó tưới là cây lên xanh mướt.', 'Bà mở tiệm từ hồi còn con gái đó cháu.'],
    3: ['Hôm qua bà thấy ruộng nhà cháu xanh lắm, giỏi ghê!', 'Bí ngô mùa thu nấu canh là ngon nhất, nhớ trồng nha.', 'Cháu ăn uống đầy đủ chưa? Đừng làm quá sức nghen.'],
    5: ['Có cháu về làng, bà thấy vui hẳn ra.', 'Bà coi cháu như cháu ruột vậy đó. Mệt thì ghé bà nấu cơm cho.', 'Mai mốt bà già rồi, chắc phải nhờ cháu trông tiệm giùm quá!'],
  },
  tu: {
    1: ['Gỗ, đá cần bao nhiêu chú cũng có.', 'Chuồng trại muốn bền thì phải chọn gỗ tốt.', 'Nhà cháu hơi chật đó, muốn nới rộng thì nói chú.'],
    3: ['Chiều chiều chú hay lên Bãi phế liệu lựa sắt về làm đồ.', 'Cái cuốc chim mà nâng cấp lên sắt thì đập đá ngọt lắm.', 'Chú đang đóng một bộ bàn ghế mới, rảnh ghé coi.'],
    5: ['Chú làm mộc cả đời, giờ mới gặp người chịu khó như cháu.', 'Có món nội thất nào cháu thích, chú bớt giá cho!', 'Hồi trẻ chú cũng mơ có trang trại như của cháu vậy đó.'],
  },
  mai: {
    1: ['Con vật cũng cần được yêu thương.', 'Nhớ cho ăn cỏ khô mỗi ngày nha.', 'Sáng sớm cô hay ghé ngang nông trại cháu coi tụi gà.'],
    3: ['Vuốt ve tụi nó thường xuyên thì trứng sữa ra đều lắm.', 'Gà nhà cháu mập ghê, chắc được cưng lắm hả?', 'Cô đang tính nuôi thêm vịt, cháu thấy sao?'],
    5: ['Tụi bò nhà cô nhận ra giọng cháu luôn đó!', 'Cháu là người nuôi thú giỏi nhất làng rồi.', 'Có gì không biết về chăn nuôi cứ hỏi cô, cô chỉ hết cho.'],
  },
  ti: {
    1: ['Anh chị chơi với em hông?', 'Em thích đi bắt chuồn chuồn!', 'Hôm nay trời đẹp ghê!'],
    3: ['Buổi trưa em hay ra hồ trong rừng ngắm cá đó!', 'Anh Jack hứa dạy em câu cá mà hoài chưa dạy...', 'Anh chị có thấy con bướm vàng nào hông?'],
    5: ['Anh chị là bạn thân nhất của em luôn!', 'Lớn lên em cũng sẽ có nông trại to như của anh chị!', 'Em để dành viên bi đẹp nhất tặng anh chị nè.'],
  },
  ba: {
    1: ['Làng mình yên bình ha.', 'Sáng nào tui cũng ra hồ trong rừng câu cá.', 'Có rảnh ghé bảng nhiệm vụ coi nha.'],
    3: ['Nghe nói nấm cục bán được giá lắm.', 'Cá chép hồ phía nam to lắm, thử câu coi.', 'Thằng Tí em tui nghịch quá trời, có gặp thì trông giùm nha.'],
    5: ['Ông bạn đúng là dân làng chính hiệu rồi!', 'Bữa nào rảnh mình đi câu chung nha, tui chỉ chỗ cá to.', 'Có ông bạn rồi làng mình vui hẳn.'],
  },
  sau: {
    1: ['Bãi phế liệu này bác lục mấy năm rồi.', 'Hộp khoá đừng có bán, đem phá ra nhiều khi có ngọc đó.', 'Mạch quặng lộ ra mỗi sáng, nhưng coi chừng bầy sói phía đông bãi nghe.'],
    3: ['Hầm mỏ càng xuống càng lạnh như băng, rồi tới hang dung nham nóng hừng hực.', 'Muốn đập quặng vàng phải có cuốc chim sắt nghe chưa.', 'Hồng ngọc nằm trong hộp khoá nung đỏ, quý lắm.'],
    5: ['Cái nghề lục phế liệu này bác truyền lại cho cháu đó!', 'Hồi xưa bác từng thấy cả hang tinh thể phát sáng dưới đáy mỏ...', 'Cháu cứng cỏi lắm, bác tin cháu xuống tận đáy hầm được.'],
  },
};

Object.assign(LINES, {
  nam: {
    1: ['Câu cá là phải kiên nhẫn con à.', 'Hồ trong rừng sâu hơn ao làng, cá cũng to hơn.', 'Ông đánh cá ở đây từ hồi làng còn chưa có chợ.'],
    3: ['Mùa thu cá chép béo nhất, nhớ đi câu nghe.', 'Cá trê thích ăn đêm, ra hồ sau 18 giờ thử coi.', 'Câu được cá ngon thì đem bán cho ông, ông trả giá cao.'],
    5: ['Con câu giỏi hơn ông hồi trẻ rồi đó!', 'Ông chỉ con chỗ này: góc hồ phía tây có cá chép vàng.', 'Cần câu của ông, mai mốt ông để lại cho con.'],
  },
  hoa: {
    1: ['Quán chị nấu bằng rau củ của làng mình đó.', 'Ăn no mới có sức làm việc nha em.', 'Buổi trưa chị hay ra quảng trường hóng gió.'],
    3: ['Rau nhà em tươi ghê, nấu canh ngọt lắm.', 'Bé Ben nhà chị hay chạy qua nông trại em chơi, có phiền không?', 'Chị đang nghĩ món mới từ dâu tây đó.'],
    5: ['Em là khách quen số một của quán chị rồi!', 'Muốn học nấu món gì chị chỉ cho, khỏi tốn tiền.', 'Có em, chợ làng vui hơn hẳn.'],
  },
  bin: {
    1: ['Chị Timmy... à không, anh Timmy chơi đuổi bắt với em nè!', 'Mẹ em nấu ăn ngon nhất làng!', 'Em đếm được 12 con cá trong ao làng đó!'],
    3: ['Buổi trưa em hay chạy qua nông trại coi gà con!', 'Em hái hoa tặng anh chị nè... à quên, em lỡ cầm về rồi.', 'Giếng làng có đồng xu ai bỏ dưới đáy kìa!'],
    5: ['Anh chị là siêu anh hùng của làng!', 'Lớn lên em sẽ mở quán bán bánh dâu!', 'Em vẽ tặng anh chị một bức tranh nông trại nè.'],
  },
});

// ---------- Tận thế: thoại mới (ghi đè) ----------
Object.assign(LINES, {
  lan: {
    1: ['Hạt giống giờ quý hơn vàng đó cháu.', 'Trồng được gì thì trồng, đồ hộp rồi cũng hết.', 'Đêm qua lại nghe tiếng gầm ngoài hàng rào...'],
    3: ['Ruộng nhà cháu là nồi cơm của cả trại đó.', 'Bà giữ mấy gói hạt giống từ trước khi dịch bùng phát.', 'Đừng ra ngoài lúc trời tối, tụi nó đông hơn nhiều.'],
    5: ['Có cháu, cả trại có hy vọng sống tiếp.', 'Bà già rồi, mai mốt cháu giữ kho hạt giống giùm bà.', 'Cháu nhớ ăn uống đầy đủ, đói là không chạy nổi đâu.'],
  },
  tu: {
    1: ['Sắt vụn, linh kiện — gặp là nhặt về cho chú.', 'Bàn chế tạo ở nông trại cháu đó, nâng cấp dần lên.', 'Hàng rào yếu thì đêm nào zombie cũng mò vào.'],
    3: ['Chip quân sự chỉ có ở khu quân sự thôi, nguy hiểm lắm.', 'Gậy đóng đinh đánh zombie tốt, mà súng thì vẫn hơn.', 'Chú đang sửa cái radio, nếu chạy được thì gọi cứu viện.'],
    5: ['Cháu là người giỏi nhất trại này rồi.', 'Thiếu vật liệu gì cứ nói, chú chế cho.', 'Có ngày mình sẽ dọn sạch cả vùng này, chú tin vậy.'],
  },
  mai: {
    1: ['Gà bò là nguồn sống của trại, chăm kỹ nha.', 'Tiếng zombie làm tụi bò sợ, không chịu cho sữa.', 'Cô có mấy bé chó mèo cần chủ, nuôi đi cho vui nhà.'],
    3: ['Trứng sữa của cháu đổi được đạn ở chỗ Anh Jack đó.', 'Có hàng rào chắc thì tụi vật nuôi mới yên.', 'Cô nhớ hồi xưa, làng mình yên bình lắm...'],
    5: ['Cháu là chỗ dựa của cả trại.', 'Cô sẽ dạy cháu mọi thứ về chăn nuôi.', 'Khi nào hết dịch, mình mở lại chợ phiên nha.'],
  },
  ti: {
    1: ['Anh chị có thấy zombie chưa? Em sợ lắm...', 'Anh Jack không cho em ra cổng nam.', 'Em đếm được 3 con zombie ngoài hàng rào hôm qua!'],
    3: ['Lớn lên em cũng sẽ cầm súng bảo vệ trại!', 'Em nhặt được viên pin này, tặng anh chị nè.', 'Anh chị dẹp xong thị trấn thì cho em đi theo nha.'],
    5: ['Anh chị là anh hùng của em!', 'Em vẽ hình anh chị đánh zombie dán ở lều đó.', 'Có anh chị ở đây em không sợ nữa.'],
  },
  ba: {
    1: ['Tui gác cổng. Có đồ thì ghé đổi, tui có đạn.', 'Cổng nam ra thị trấn — đông zombie lắm, cẩn thận.', 'Phá ổ zombie đi, tụi nó đẻ ra từ đó đó.'],
    3: ['Đồ hộp, rau củ đổi đạn được hết.', 'Zombie khổng lồ trâu lắm, dùng súng săn mới ăn thua.', 'Ban đêm tụi nó nhìn xa hơn, chạy cũng nhanh hơn.'],
    5: ['Ông bạn là chiến binh số một của trại!', 'Có ông bạn rồi tui gác cổng yên tâm hẳn.', 'Bữa nào mình đi càn khu quân sự chung nha.'],
  },
  sau: {
    1: ['Bãi phế liệu giờ là mỏ vàng của dân sống sót.', 'Sắt thép vẫn cần để xây tường.', 'Dưới hầm quân sự có zombie lính, cẩn thận.'],
    3: ['Quặng sắt nấu chảy ra, làm rào chắc lắm.', 'Bác thấy xe quân sự bỏ lại ở phía đông...', 'Hộp khoá quân dụng nhiều khi có cả đá quý đó.'],
    5: ['Cháu cứng cỏi lắm, bác tin cháu.', 'Bác sẽ đi cùng cháu tới khu quân sự.', 'Nghề lục phế liệu bác truyền cho cháu hết rồi.'],
  },
  nam: {
    1: ['Cá là nguồn thịt sạch duy nhất còn lại.', 'Hồ trong rừng giờ có zombie lảng vảng, coi chừng.', 'Ông bán cá đổi đạn, giá cao đó.'],
    3: ['Câu cá lúc trời sáng thôi, tối tụi nó ra đông.', 'Rừng hoang có cái ổ zombie, phá đi là yên.', 'Cá nướng xiên ăn chắc bụng lắm.'],
    5: ['Con là người ông tin nhất.', 'Ông chỉ con chỗ cá vàng ở góc hồ phía tây.', 'Khi nào yên bình, ông con mình đi câu cả ngày.'],
  },
  hoa: {
    1: ['Bếp của chị nuôi cả trại, có rau thì đem qua.', 'Ăn no mới có sức đánh zombie nha em.', 'Đồ hộp ăn mãi cũng ngán, rau tươi quý lắm.'],
    3: ['Rau nhà em tươi ghê, cả trại khen đó.', 'Bé Ben cứ đòi theo em ra ngoài, em đừng cho nha.', 'Món bắp cải cuộn hồi sức tốt lắm.'],
    5: ['Em là ân nhân của mẹ con chị.', 'Chị nấu riêng cho em, khỏi tính tiền.', 'Hết dịch, chị mở lại quán cho cả làng.'],
  },
  bin: {
    1: ['Mẹ dặn em không được ra khỏi hàng rào...', 'Mẹ em nấu ăn ngon nhất trại!', 'Em nghe tiếng gầm gừ ngoài kia hoài à.'],
    3: ['Buổi trưa em hay chạy qua nông trại coi gà con!', 'Em giấu một hộp kẹo dưới lều, cho anh chị nè.', 'Anh chị có súng hả? Ngầu quá!'],
    5: ['Anh chị là siêu anh hùng!', 'Lớn lên em sẽ làm bác sĩ chữa cho mọi người.', 'Em vẽ tặng anh chị bức tranh trại mình nè.'],
  },
});

// Câu theo nơi đang đứng
export const PLACE_LINES = {
  forest: ['Trong rừng mát quá ha.', 'Suỵt... nhỏ tiếng kẻo cá chạy!'],
  quarry: ['Bụi đá nhiều quá, nhớ che mũi nha.', 'Chiều nào cũng có đá mới lộ ra.'],
  farm: ['Nông trại cháu là pháo đài của trại đó.', 'Rau xanh thế này, cả trại khỏi đói rồi.'],
  house: ['Vào chơi đi, đừng ngại!', 'Nhà hơi bừa, thông cảm nha.', 'Ngồi chơi uống miếng nước nè.'],
  village: [],
};

// Món NPC hay nhờ mang tới
export const WANTS = {
  lan: ['carrot', 'tomato', 'potato', 'egg', 'strawberry', 'pumpkin'],
  tu: ['wood', 'stone', 'ore_copper', 'bar_copper', 'potato'],
  mai: ['hay', 'carrot', 'milk', 'egg', 'beans'],
  ti: ['flower', 'strawberry', 'egg', 'honey', 'beans'],
  ba: ['fish_chep', 'truffle', 'pumpkin', 'tomato'],
  sau: ['ore_iron', 'geode', 'gem_purple', 'stone', 'bar_iron'],
  nam: ['fish_ro', 'fish_chep', 'fish_loc', 'fish_bong', 'honey'],
  hoa: ['tomato', 'carrot', 'egg', 'milk', 'strawberry', 'beans'],
  bin: ['flower', 'strawberry', 'egg', 'honey'],
};

export const tier = (pts) => (pts >= 40 ? 5 : pts >= 20 ? 3 : 1);
const dayKey = () => `${state.year}-${state.season}-${state.day}`;

// Lời nhờ hôm nay (tạo ngẫu nhiên lúc nói chuyện lần đầu trong ngày)
export function requestToday(id, create = false) {
  state.requests = state.requests || {};
  const r = state.requests[id];
  if (r && r.day === dayKey()) return r.done ? null : r;
  if (!create) return null;
  if (Math.random() > 0.45) {
    state.requests[id] = { day: dayKey(), done: true }; // hôm nay không nhờ gì
    return null;
  }
  const pool = (WANTS[id] || []).filter((x) => ITEMS[x]);
  if (!pool.length) return null;
  const item = pool[Math.floor(Math.random() * pool.length)];
  const v = Math.max(5, ITEMS[item].sell || 5);
  const qty = Math.max(1, Math.min(10, Math.round(60 / v)));
  const reward = Math.round((v * qty * 1.8 + 30) / 5) * 5;
  return (state.requests[id] = { day: dayKey(), item, qty, reward });
}

export const greeting = () => {
  const h = state.time / 60;
  return h < 11 ? 'Sáng rồi, còn sống là mừng!' : h < 14 ? 'Trưa rồi, ăn gì chưa?' : h < 18 ? 'Chiều rồi, đừng ra ngoài muộn.' : 'Tối rồi, ở trong hàng rào đi!';
};

export const npcName = (id) => NPCS[id]?.name || id;
