// The stair tower of a Bombay Deco house: stepped, with upright fins, rising over the roof. y = 0 is its foot, h its height.
export const meta = { id: 'deco_fin', name: 'Deco stair tower', size: { w: 2.4, h: 15, d: .5, fins: 3, top: 2.4 } };
export function build(k, detail, { w, h, d, fins, top }) {
  const T = h + top, trim = [], wall = [k.box(w, h + top * .45, d, 0xffffff, 0, (h + top * .45) / 2, d / 2), k.box(w * .72, top * .3, d * 1.1, 0xffffff, 0, h + top * .6, d * .45), k.box(w * .42, top * .25, d * 1.2, 0xffffff, 0, h + top * .87, d * .42)];
  for (let i = 0; i < fins; i++) { const x = (i - (fins - 1) / 2) * w * .24; trim.push(k.box(.13, T - .5 - Math.abs(x) * 1.2, .16, 0xffffff, x, (T - .5 - Math.abs(x) * 1.2) / 2 + .5, d + .07)); } for (const y of [.45, .62]) trim.push(k.box(w + .1, .07, d + .08, 0xffffff, 0, h + top * y - .05, d / 2));
  const glass = [], n = Math.max(1, Math.floor(h / 3.4)); if (!detail) for (let i = 0; i < n; i++) for (const s of [-1, 1]) glass.push(k.box(w * .12, 1.7, .03, 0x20292e, s * w * .37, 1.2 + i * 3.4 + .9, d + .005)); return { wall, trim, matte: glass };
}
