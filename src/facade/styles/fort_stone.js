// The stone blocks of Fort, 1865 to 1915: basalt and buff stone, an arcade over the pavement, pointed or round arches, timber galleries, a deep cornice.
export const meta = { id: 'fort_stone', name: 'Fort office block', years: [1865, 1915], districts: ['fort'], chimneys: false, tiles: true, sample: { w: [14, 18, 12], h: [17, 19, 16], mat: 'stone', use: ['shop', 'house', 'shop'], d: 16, district: 'fort' } };
const STONE = [0xb39a72, 0xa08c6c, 0x7d7566, 0xc2ab82, 0x8f8470, 0xbfae92, 0x6f695e, 0xc6a679], TRIM = [0xd8c49c, 0xcdb78c, 0xe2d6ba, 0xc9a878];
export function fits(p) { if (p.mat !== 'stone' || p.H < 8 || p.H > 36) return 0; return 1; }
export function roof(p, h) { return p.D < 22 && h.chance(p, 'tile', .4) ? { kind: 'pitched', rise: 3.2 } : 'parapet'; }
function plan(f, h) { const p = f.plot, T = { seed: p.base ?? p.seed }, n = f.W < 2.4 ? 0 : Math.max(1, Math.round(f.W / h.range(T, 'bay', 2.7, 3.4))), hs = h.storeys(f.H - .95, { ground: 4.7, first: 4.2, upper: 3.8 }); return { p, T, n, hs, shop: p.use !== 'house' && f.W > 4, arch: h.pick(T, 'arch', [2, 1, 1, .3, 2]), gallery: h.chance(p, 'gallery', .5) && f.W > 6 }; }
export function layout(f, h) {
  const { p, T, n, hs, shop, arch } = plan(f, h), k = p.color ?? h.pick(T, 'stone', STONE), trim = h.pick(T, 'trim', TRIM), b = f.W / Math.max(1, n), top = hs.length - 1;
  const floors = hs.map((H, i) => ({ h: H, n, win: { w: Math.min(1.45, b * .5), h: H - (i ? 1.45 : 1.3), sill: i ? .55 : .9, arch: i === top && arch === 2 ? 1 : arch, cols: 2, rows: 3, lights: i === 1 && arch !== .3 && b > 2.9 ? 2 : 1, fw: .07, depth: .34 }, trimW: .2, head: arch === .3 ? 'stone' : 'none', headH: .3, band: i ? .28 : 0 }));
  if (shop) floors[0] = { h: hs[0], shops: Array.from({ length: Math.max(1, Math.round(f.W / 4.8)) }, (_, i) => ({ paint: h.pick(p, 'pt' + i, [0x7a1f1c, 0x17364e, 0x1f4a34, 0xc99a1f, 0x3a2418, 0xe9e2d0]), sign: f.name(i), door: h.pick(p, 'd' + i, ['left', 'middle', 'right']), sells: h.pick(p, 's' + i, ['shelves', 'cafe', 'clothes', 'office', 'shelves']), stall: .35, fascia: .72, top: hs[0] - .5, recess: .3 })) };
  else { floors[0].rust = .45; if (f.main && n) { floors[0].doors = [n >> 1]; floors[0].door = { w: 1.5, h: 3.2, fan: .8, arch: 1, kind: 'panel', color: 0x4a2f1c, sill: .3, depth: .45 }; } }
  return { wall: 'stone', color: k, trim, frame: h.pick(T, 'frame', [0x5c3a22, 0x3f5648, 0xe6ddc6, 0x6b4a2e]), dirt: h.range(p, 'dirt', .45, 1), cornice: { top: .35, h: .4 }, floors };
}
export function dress(f, h) {
  const { p, T, n, hs, shop, arch, gallery } = plan(f, h), F = f.L.floors, W = f.W, top = f.H - .95;
  f.band('great', top, { far: true, size: .9 }); f.put('blocks', W / 2, top - .2, { far: true, o: { len: Math.round(W * 5) / 5 - .1, kind: 'modillion', gap: .62, h: .26, w: .2, d: .4 } }); f.band('coping', f.H - .14, { far: true }); for (const q of F) if (q.i) f.band('string', q.y, { far: true });
  if (shop) f.shopfront({ kind: 'old', blinds: .45, signs: .5 }); f.each(o => { if (o.arch >= 1) f.put('architrave', o.x, o.y, { far: o.floor === 1, o: { w: Math.round(o.w * 20) / 20, h: Math.round(o.h * 20) / 20, t: .2, d: .1, arch: 1 } }); f.put('sill', o.x, o.y, { o: { w: Math.round((o.w + .4) * 10) / 10, h: .14, d: .18 } }); if (o.arch < 1 && o.floor) f.put('hood', o.x, o.y + o.h + .2, { o: { w: Math.round((o.w + .6) * 10) / 10, d: .3, kind: h.pick(T, 'hood', ['flat', 'pediment', 'segment']) } }); }, { from: shop ? 1 : 0 });
  if (n && W > 7) for (let i = 0, m = Math.max(1, Math.round(W / 7)); i <= m; i++) f.put('pilaster', i === 0 ? .36 : i === m ? W - .36 : Math.round(i * W / m / (W / n)) * W / n, F[1]?.y + .3 || 4, { far: true, o: { w: .5, h: Math.round((top - .5 - (F[1]?.y ?? 4)) * 5) / 5, d: .16, order: h.pick(T, 'ord', ['doric', 'corinthian']) } });
  if (gallery && F[1]) for (const q of F.slice(1, h.chance(p, 'g2', .5) ? 3 : 2)) f.put('wood_balcony', W / 2, q.y + .1, { far: true, o: { w: Math.min(9, Math.round(W * .5)), d: 1, h: 2.7, roof: q.i === Math.min(F.length - 1, 2) || !h.chance(p, 'g2', .5) ? 1 : 0 } });
  f.each(o => { if (h.hash(p.seed + o.i * 13, o.floor + 7) < .13) f.put('ac_unit', o.x, o.y - .66, { o: { v: o.i % 3 } }); }, { from: 1 });
}
