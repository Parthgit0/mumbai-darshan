// A young man in a T-shirt and jeans.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_young', seed: 59, tall: 1.72, body: { male: 1, age: 23, muscle: 0.5, weight: 0.38, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xc4906c, red: .3, age: 0, stubble: .25, brow: .0056 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, hairline: { recede: 0 },
  wear: (p, k) => { const f = k.shoes(p, { kind: 'trainer' }), t = k.trousers(p, { fit: .6, jeans: 1, fab: 'denim', bunch: .8 }), h = k.top(p, { slot: 'top', sleeve: .7, hemAt: .03, fit: 1.05, print: (u, v) => { const r = Math.hypot(u, v); return r < .8 && r > .62 || (Math.abs(v) < .12 && r < .62) ? [.95, .93, .88] : null; } }); return [f, t, h, k.cap(p, { thick: .03, side: .008, quiff: .014, curl: .008 })]; } };
