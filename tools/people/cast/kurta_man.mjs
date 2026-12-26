// A white kurta and pyjama.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_man', seed: 24, tall: 1.7, body: { male: 1, age: 38, muscle: 0.45, weight: 0.5, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xc4906c, red: .3, age: .2, stubble: .2, brow: .0056 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, sole: .013, hairline: { recede: .2 }, over: skins({ moustache: 0x15110e }),
  wear: (p, k) => { const f = k.sandals(p, { kind: 'cross' }), t = k.trousers(p, { fit: 1.1, wide: .014, long: 1.05 }), u = k.kurta(p, { long: p.knee + .06 }), c = k.flip(k.collar(p, u, { stand: .026, fall: 0, gap: .12 })); return [f, t, u, c, k.cap(p, { thick: .016, side: .007, part: -.03, recede: .3 })]; } };
