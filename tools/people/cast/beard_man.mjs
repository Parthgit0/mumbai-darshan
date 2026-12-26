// A long kurta, a crocheted cap and a beard, as round Mohammed Ali Road.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_man', seed: 28, tall: 1.72, body: { male: 1, age: 45, muscle: 0.45, weight: 0.5, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xc4906c, red: .3, age: .3, stubble: .2, brow: .0056 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, sole: .013, hairline: { recede: .3 },
  wear: (p, k) => { const f = k.sandals(p, { kind: 'cross' }), t = k.trousers(p, { fit: 1.05, wide: .012, crop: .05 }), u = k.kurta(p, { long: p.knee - .06, slit: p.knee + .14 }), c = k.flip(k.collar(p, u, { stand: .026, fall: 0, gap: .12 })); return [f, t, u, c, k.cap(p, { thick: .012, side: .006 }), k.beard(p, { thick: .022 }), k.skullcap(p)]; } };
