// A dabbawala: white shirt and pyjama, white cap.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_man', seed: 36, tall: 1.66, body: { male: 1, age: 40, muscle: 0.55, weight: 0.4, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xc4906c, red: .3, age: .4, stubble: .3, brow: .0056 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, sole: .013, hairline: { recede: .3 }, over: skins({ moustache: 0x15110e }),
  wear: (p, k) => { const f = k.sandals(p, { kind: 'cross' }), t = k.trousers(p, { fit: 1.1, wide: .012 }), u = k.kurta(p, { long: p.crotch - .13, slit: p.hip - .02, sleeve: 1.55 }), c = k.flip(k.collar(p, u, { stand: .024, fall: 0, gap: .14 })); return [f, t, u, c, k.cap(p, { thick: .012, side: .006, recede: .3 }), k.topi(p)]; } };
