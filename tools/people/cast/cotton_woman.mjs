// A printed cotton sari for every day, a long plait.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_woman', seed: 52, tall: 1.55, body: { male: 0, age: 29, muscle: .4, weight: 0.42, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xcb9672, red: .3, age: .05, lash: .0032, lips: 0xa05048, brow: .0042 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, sole: .013, hairline: { recede: 0 }, over: skins({ bindi: 0x7a1020, bangles: [.62, .16, .2] }),
  wear: (p, k) => { const b = k.top(p, { slot: 'top', sleeve: .72, hemAt: .32, fit: .6, layer: 0, nk: -.03, bunch: .4 }), f = k.sandals(p, { kind: 'flip' }); return [f, b, ...k.sari(p, { edge: 'temple', all: { kind: 'flower', size: .062, k: 1.32 }, end: p.hip - .2 }), k.sleek(p), k.plait(p, { len: .44 })]; } };
