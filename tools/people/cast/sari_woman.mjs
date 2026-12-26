// A silk sari with a gold border.
import { skins, GOLD } from '../desi.mjs';
export default { as: 'ped_woman', seed: 21, tall: 1.58, body: { male: 0, age: 34, muscle: .4, weight: 0.55, race: { caucasian: .72, african: .28 } }, skin: { tone: 0xcb9672, red: .3, age: .08, lash: .0032, lips: 0xa05048, brow: .0042 }, hairC: 0x14100d, eyes: 0x2a190e, roots: 1, sole: .013, hairline: { recede: 0 }, over: skins({ bindi: 0x9c1420, bangles: GOLD }),
  wear: (p, k) => { const b = k.top(p, { slot: 'top', sleeve: .62, hemAt: .32, fit: .55, layer: 0, nk: -.035, bunch: .4 }), f = k.sandals(p, { kind: 'flip', c: 0x6a4a28 }); return [f, b, ...k.sari(p, { edge: 'zari', all: { kind: 'butti', size: .075, c: GOLD } }), ...k.bun(p, { thick: .015, side: .01, at: .02, size: .04, burn: .028 })]; } };
