// Bombay Deco, 1930 to 1950: four or five storeys of flats in cream and pastel, balconies with speed lines, sunshades, a stepped stair tower.
export const meta = { id: 'bombay_deco', name: 'Bombay Deco flats', years: [1930, 1950], districts: ['oval', 'colaba'], chimneys: false, whole: true, sample: { w: [16, 18, 14], h: [18, 17, 19], mat: 'stucco', use: ['house', 'shop', 'house'], d: 14, district: 'oval' } };
const PAINT = [0xecdfc0, 0xe9d29a, 0xe5bfa2, 0xc3d3bd, 0xbfd0d6, 0xefe9da, 0xe8c9a8, 0xd9dcc8, 0xf0dcae], TRIM = [0xa8573c, 0x4f7a6a, 0xb98a3c, 0xfaf4e4, 0x8a4a44, 0x4d6b80, 0xfaf4e4, 0xc7763f];
export function fits(p) { if (p.mat !== 'stucco' || p.H < 11 || p.H > 32 || p.W < 9) return 0; return p.district === 'oval' ? 1 : p.district === 'colaba' ? (p.W > 12 ? .62 : .25) : .18; }
export const roof = () => 'parapet';
function plan(f, h) { const p = f.plot, n = Math.max(1, Math.round(f.W / 3.3)), shop = p.use !== 'house' && f.W > 4, hs = h.storeys(f.H - 1.05, { ground: shop ? 4 : 3.5, first: 3.35, upper: 3.35 }), t = f.main && n >= 4 ? (h.chance(p, 'side', .3) ? 1 : n >> 1) : -1; return { p, n, shop, hs, t, round: h.chance(p, 'round', .7), open: h.chance(p, 'open', .35) ? 1 : 0 }; }
export function layout(f, h) {
  const { p, n, shop, hs, t } = plan(f, h), color = p.color ?? h.pick(p, 'paint', PAINT), trim = h.pick(p, 'trim', TRIM), frame = h.pick(p, 'frame', [0xf2efe4, 0x6a4a30, 0x47604f, 0xf2efe4]), W = f.W / n;
  const floors = hs.map((H, i) => ({ h: H, n, win: { w: Math.min(2.1, W * .62), h: 1.55, sill: .85, cols: 1, rows: 2, lights: 3, fw: .06, depth: .2 }, band: 0, sills: true, blanks: t >= 0 && i ? [t] : [] }));
  if (shop) floors[0] = { h: hs[0], shops: Array.from({ length: Math.max(1, Math.round(f.W / 4.6)) }, (_, i) => ({ paint: h.pick(p, 'pt' + i, [0x9a1f1c, 0x14415f, 0xd9a21b, 0x1f5a3c, 0x5a1d4a, 0xf0ede2]), sign: f.name(i), door: 'middle', sells: h.pick(p, 's' + i, ['shelves', 'clothes', 'cafe', 'shelves', 'shut']), stall: .2, fascia: .8, top: hs[0] - .3 })) };
  else { floors[0].color = h.tone(color, .86); if (f.main) { floors[0].doors = [t >= 0 ? t : 0]; floors[0].door = { w: 1.5, h: 2.6, fan: .45, kind: 'glazed', color: 0x5a3a24, sill: .3, depth: .5 }; } }
  return { wall: 'stucco', color, trim, frame, dirt: h.range(p, 'dirt', .35, .95), floors };
}
export function dress(f, h) {
  const { p, n, shop, hs, t, round, open } = plan(f, h), L = f.L, F = L.floors, W = f.W, b = W / n;
  f.band([[0, 0], [.16, 0], [.16, .12], [.1, .12], [.1, .3], [.16, .3], [.16, .42], [0, .42]], f.H - .62, { far: true }); f.band('coping', f.H - .12, { far: true }); if (shop) f.shopfront({ kind: 'plain', blinds: .5, signs: .5 });
  const wings = n >= 4 ? [[0, 1], [n - 2, n - 1]].filter(([a, c]) => t < a || t > c) : n >= 2 ? [[0, 1]] : [[0, 0]];
  for (const q of F) { if (!q.i) continue; f.band([[0, 0], [.42, .02], [.42, .1], [0, .14]], q.y + .85 + 1.55 + .12, { far: true }); for (const [a, c] of wings) if (h.rnd(p, 'wing' + a) < .85) { const w = b * (c - a + 1) - .3; f.put('slab_balcony', b * (a + c + 1) / 2, q.y + .06, { far: true, o: { w: Math.round(w * 5) / 5, d: 1, h: .92, r: round ? .5 : .08, open, lines: open ? 1 : 3 } }); } }
  if (t >= 0) f.put('deco_fin', b * (t + .5), F[1].y - .2, { far: true, stay: true, o: { w: Math.min(2.6, Math.round(b * 7.5) / 10), h: Math.round((f.H - F[1].y) * 5) / 5, fins: h.chance(p, 'fin', .5) ? 3 : 5, d: .45, top: 2.2 } });
  f.each(o => { const r = h.hash(p.seed + o.i * 17, o.floor + 3); if (r < .2) f.put('ac_unit', o.x + (o.i % 2 ? .3 : -.3), o.y - .78, { o: { v: Math.floor(r * 15) } }); }, { from: 1 });
}
