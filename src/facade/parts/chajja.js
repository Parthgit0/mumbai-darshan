// The concrete sunshade over a Mumbai window: a thin sloping slab. y = 0 is its underside at the wall.
export const meta = { id: 'chajja', name: 'Sunshade', size: { w: 2, d: .55 } };
export const build = (k, detail, { w, d }) => ({ trim: [k.put(k.box(w, .07, d, 0xffffff), { at: [0, .05, d / 2], rot: [.16, 0, 0] }), ...(detail ? [] : [k.box(w, .1, .05, 0xf2f2f2, 0, .06, .03)])] });
