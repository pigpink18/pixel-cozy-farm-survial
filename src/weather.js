// ============================================================
//  Thời tiết: nắng, nhiều mây, gió, sương mù, mưa, tuyết.
//  Mỗi ngày một kiểu (rollWeather), nhưng độ mạnh đổi dần theo giờ (weatherNow):
//  sương dày lúc sáng rồi tan, mưa lúc nặng lúc nhẹ, gió từng cơn.
//  Xem thử một kiểu: mở game với ?weather=fog (sun|cloud|wind|fog|rain|snow)
// ============================================================
import { state, season } from './state.js';

export const WEATHER = {
  sun: { name: 'Nắng', icon: 'ic_sun' },
  cloud: { name: 'Nhiều mây', icon: 'ic_cloud' },
  wind: { name: 'Gió lớn', icon: 'ic_wind' },
  fog: { name: 'Sương mù', icon: 'ic_fog', note: 'Sương mù dày: zombie khó nhìn thấy bạn hơn.' },
  rain: { name: 'Mưa', icon: 'ic_rain', note: 'Trời mưa: khỏi phải tưới cây hôm nay.' },
  snow: { name: 'Tuyết', icon: 'ic_snow' },
};

// Tỉ lệ theo mùa (tổng = 100)
const ODDS = {
  spring: { sun: 36, cloud: 17, wind: 12, fog: 14, rain: 21 },
  summer: { sun: 50, cloud: 14, wind: 10, fog: 4, rain: 22 },
  autumn: { sun: 30, cloud: 18, wind: 19, fog: 16, rain: 17 },
  winter: { sun: 28, cloud: 17, wind: 9, fog: 11, snow: 35 },
};

const forced = (() => {
  const m = typeof location !== 'undefined' && /[?&]weather=(\w+)/.exec(location.search);
  return m && WEATHER[m[1]] ? m[1] : null;
})();

export function rollWeather(sid) {
  if (forced) return forced;
  let r = Math.random() * 100;
  for (const [k, w] of Object.entries(ODDS[sid] || ODDS.spring)) if ((r -= w) < 0) return k;
  return 'sun';
}
// Gọi khi vào bản đồ: áp dụng ?weather=
export function applyForcedWeather() {
  if (forced) state.weather = forced;
}

// Bản đồ ngoài trời (thấy mưa, sương, bóng mây)
export const OUTSIDE = new Set(['farm', 'village', 'forest', 'town', 'quarry', 'base', 'cliff', 'beach']);

const clamp = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
const hash = (n) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};
const smooth = (seed, x) => {
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  return hash(seed + i) * (1 - u) + hash(seed + i + 1) * u;
};

// Trạng thái ngay lúc này. Cùng ngày + cùng giờ luôn ra cùng kết quả nên không cần lưu thêm gì.
export function weatherNow() {
  const type = WEATHER[state.weather] ? state.weather : 'sun';
  const h = (state.time || 0) / 60;
  const seed = ((state.year || 1) * 112 + state.season * 28 + state.day) * 37;
  const day = clamp((h - 5.8) / 1.2) * clamp((18.6 - h) / 1.4); // có mặt trời
  const L = { type, k: 1, day, storm: false, sun: 0, cloud: 0, fog: 0, rain: 0, snow: 0, wind: 0.5 };
  if (type === 'sun') {
    L.sun = day;
    L.cloud = 0.22;
  } else if (type === 'cloud') {
    L.k = 0.7 + 0.3 * smooth(seed, h * 0.7);
    L.cloud = L.k;
    L.wind = 0.8;
  } else if (type === 'wind') {
    L.k = 0.65 + 0.35 * smooth(seed, h * 0.8);
    L.cloud = 0.45;
    L.sun = day * 0.35;
    L.wind = 1.3 + 0.9 * L.k;
  } else if (type === 'fog') {
    // dày nhất sáng sớm, mỏng dần tới trưa, kéo về lại khi trời tối
    L.k = h < 12 ? 1 - 0.55 * clamp((h - 7.5) / 4.5) : 0.45 + 0.4 * clamp((h - 16.5) / 3);
    L.fog = L.k;
    L.wind = 0.2;
  } else if (type === 'rain') {
    const intro = state.intro === 'cliff';
    L.storm = intro || hash(seed) < (season().id === 'summer' ? 0.55 : 0.3);
    L.k = intro ? 1 : clamp(0.25 + 0.65 * smooth(seed, h * 0.9) + (L.storm ? 0.15 : 0));
    L.rain = L.k;
    L.fog = 0.2 * L.k;
    L.wind = 0.6 + (L.storm ? 1 : 0.5) * L.k;
  } else {
    L.k = 0.45 + 0.55 * smooth(seed, h * 0.7);
    L.snow = L.k;
    L.wind = 0.5 + 0.5 * L.k;
  }
  return L;
}

// Màu trời thêm vào theo thời tiết: nhân màu + độ rực
const LOOK = {
  sun: [1.02, 1.01, 0.96, 0.06],
  cloud: [0.87, 0.9, 0.95, -0.12],
  wind: [0.99, 1, 0.98, -0.02],
  fog: [0.95, 0.98, 1, -0.2],
  rain: [0.78, 0.85, 0.95, -0.14],
  snow: [0.95, 0.98, 1.04, -0.06],
};
export function weatherLook(L, night = 0) {
  const [r, g, b, s] = LOOK[L.type];
  const a = (L.type === 'sun' ? L.day : 0.55 + 0.45 * L.k) * (1 - 0.6 * night);
  return [1 + (r - 1) * a, 1 + (g - 1) * a, 1 + (b - 1) * a, s * a];
}

// Sương che tầm nhìn của zombie (dày nhất: còn 60%)
export const sightK = () => (state.weather === 'fog' ? 1 - 0.4 * weatherNow().fog : 1);
