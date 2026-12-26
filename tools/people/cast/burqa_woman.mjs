// A loose black gown and a headscarf.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_woman', seed: 18, tall: 1.6, body: { male: 0, age: 33, muscle: .4, weight: 0.5, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xcb9672, red: .3, age: .05, lash: .0032, lips: 0xa05048, brow: .0042 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, hairline: { recede: 0 },
  wear: (p, k) => { const f = k.shoes(p, { kind: 'shoe' }), a = k.top(p, { slot: 'jacket', long: p.ankle + .0, fit: 1.4, flare: .09, wave: .014, sleeve: 1.97, cuff: .02, arm2: .024, arm3: .026, waist: .035 }); return [f, a, k.hijab(p, { slot: 'acc' }), k.bag(p, { slot: 'acc2', side: 1, cross: false, size: [.28, .2, .1], drop: .06 })]; } };
