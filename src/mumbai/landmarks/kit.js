// What the hand-made buildings of Mumbai share: walls with rows of arched windows on a real footprint, domes, turrets, stone lace.
const TAU = Math.PI * 2;
/** Turns things built facing +z at the origin so that they stand at [x, z] looking along [nx, nz]. */
export const face = (k, g, x, z, nx, nz, y = 0) => k.put([g].flat(9), { at: [x, y, z], rot: [0, Math.atan2(nx, nz), 0] });
export const area = R => R.reduce((a, [x, z], i) => { const [u, w] = R[(i + 1) % R.length]; return a + x * w - u * z; }, 0) / 2;
/** Edges of a ring with their length and outward direction. */
export const edges = R => { const s = Math.sign(area(R)); return R.map((a, i) => { const b = R[(i + 1) % R.length], dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz); return { a, b, L, tx: dx / L, tz: dz / L, nx: dz / L * s, nz: -dx / L * s, i }; }); };
/** One window: glass, a moulded frame, a sill, a hood. Facing +z, foot of the opening at y = 0. */
export function win(k, far, { w, h, arch = 'round', trim = 0xd8c8a0, t = .28, d = .22, lights = 2, dark = 0x1d2529, hood = 0 }) {
  const o = { window: [k.put(k.plate(k.archPts(w, h, arch, far ? 3 : 8), .04, dark), { at: [0, 0, .03] })], stone: [] }; if (far) return o; const grow = k.archPts(w + t * 2, h + t, arch, 8); o.stone.push(k.put(k.plate(grow, d, trim, [k.archPts(w, h, arch, 8).map(([x, y]) => [x, y + .01])]), { at: [0, 0, d / 2] }), k.box(w + t * 2 + .3, .16, d + .16, trim, 0, -.08, d / 2)); if (hood) o.stone.push(k.box(w + t * 2 + .4, .12, d + .3, trim, 0, h + t + .1, d / 2)); if (lights > 1) for (let i = 1; i < lights; i++) o.stone.push(k.box(.12, h - (arch === 'flat' ? 0 : w * .42), .1, trim, (i / lights - .5) * w, (h - (arch === 'flat' ? 0 : w * .42)) / 2, .08)); return o;
}
/** Adds the parts of b to a. */
export const add = (a, b) => { for (const s in b) (a[s] ??= []).push(...[b[s]].flat(9)); return a; };
/** Walls on a footprint: ring, floors [{ h, win: {...}, bay, y? }], colour, cornice. skip(edge) leaves an edge bare. */
export function block(k, far, ring, { floors, hex, slot = 'stone', trim, y = 0, bands = 1, crown = .7, top = 1.1, skip, inset = .8, roofHex = 0x8b8172 }) {
  const H = floors.reduce((a, f) => a + f.h, 0), out = { stone: [], window: [], plain: [] }; out[slot].push(k.prism(ring, y, y + H, hex));
  for (const e of edges(ring)) { const { L, a, tx, tz, nx, nz } = e; let v = y; const mid = [a[0] + tx * L / 2, a[1] + tz * L / 2], strip = (yy, h, d) => out.stone.push(...face(k, k.box(L + d, h, d * 2, trim, 0, h / 2, 0), mid[0], mid[1], nx, nz, yy));
    floors.forEach((f, i) => { if (bands && i) strip(v - .15, .3, .16); if (f.win && L > 2.6 && !skip?.(e, i)) { const n = Math.max(1, Math.round((L - inset) / f.bay)), b = (L - inset) / n; const u = win(k, far, { trim, ...f.win, w: Math.min(f.win.w, b * .72) }); for (let j = 0; j < n; j++) { const q = inset / 2 + b * (j + .5), x = a[0] + tx * q, z = a[1] + tz * q; for (const s in u) for (const g of u[s]) out[s].push(...face(k, g.clone(), x, z, nx, nz, v + (f.sill ?? .8))); } } v += f.h; });
    if (crown) { strip(y + H - .5, .25, crown * .5); strip(y + H - .25, .35, crown); } if (top) out.stone.push(...face(k, k.box(L, top, .35, trim, 0, top / 2, -.1), mid[0], mid[1], nx, nz, y + H)); }
  out.plain.push(k.prism(ring.map(p => p), y + H, y + H + .12, roofHex)); return out;
}
/** A dome: plan radius r, height h; ribs; a finial on top. kind: 'round' | 'onion' | 'low'. */
export function dome(k, far, r, h, hex, { kind = 'round', ribs = 8, rib = 0xe4dcc4, gold = 1, seg = 24, slot = 'plain' } = {}) {
  const P = { round: [[1, 0], [1, .12], [.96, .32], [.84, .56], [.62, .78], [.34, .93], [.04, 1]], onion: [[.86, 0], [.98, .1], [1.05, .24], [1, .4], [.84, .56], [.58, .7], [.3, .82], [.1, .92], [.02, 1]], low: [[1, 0], [.97, .2], [.84, .48], [.6, .74], [.3, .93], [.02, 1]] }[kind].map(([a, b]) => [a * r, b * h]), n = far ? 12 : seg, o = { [slot]: [k.lathe(P, hex, n)], stone: [], gold: [] };
  if (!far && ribs) for (let i = 0; i < ribs; i++) { const a = i / ribs * TAU; o.stone.push(k.tube(P.map(([R, y]) => [Math.cos(a) * R * 1.01, y, Math.sin(a) * R * 1.01]), r * .028, rib, 18, 5)); } if (gold) o.gold.push(k.lathe([[r * .05, h * .97], [r * .09, h * 1.05], [r * .03, h * 1.1], [r * .06, h * 1.15], [.01, h * 1.32]], 0xc9a13a, 8)); return o;
}
/** Eight-sided turret with rings, an open lantern on columns and a little dome. */
export function turret(k, far, r, h, hex, trim, { open = r * 3, cap = 0xcbb078, n = 8, rings = 3 } = {}) {
  const o = { stone: [k.cyl(r, r * 1.06, h, hex, n, 0, h / 2)], plain: [] }; for (let i = 1; i <= rings; i++) o.stone.push(k.cyl(r * 1.22, r * 1.05, r * .35, trim, n, 0, h * i / rings - r * .2)); o.stone.push(k.cyl(r * 1.45, r * 1.05, r * .5, trim, n, 0, h + r * .2)); for (let i = 0; i < (far ? 4 : 8); i++) { const a = (i + .5) / (far ? 4 : 8) * TAU; o.stone.push(k.cyl(r * .13, r * .15, open, hex, 6, Math.cos(a) * r * .95, h + r * .4 + open / 2, Math.sin(a) * r * .95)); } o.stone.push(k.cyl(r * 1.35, r * 1.35, r * .22, trim, n, 0, h + r * .5 + open)); const d = dome(k, far, r * 1.08, r * 1.5, cap, { kind: 'round', ribs: 0, seg: 12 }); for (const s in d) d[s] = k.put(d[s], { at: [0, h + r * .6 + open, 0] }); return add(o, d);
}
/** Moves a set of parts. */
export const move = (k, o, m) => { for (const s in o) o[s] = k.put([o[s]].flat(9), m); return o; };
/** A sheet of pierced stone: w by h, cells c. Facing +z. */
export function jali(k, w, h, hex, c = .5) { const o = [], n = Math.round(w / c), m = Math.round(h / c); for (let i = 0; i <= n; i++) o.push(k.box(.09, h, .08, hex, (i / n - .5) * w, h / 2)); for (let j = 0; j <= m; j++) o.push(k.box(w, .09, .08, hex, 0, j / m * h)); return o; }
export const crenels = (k, L, h, hex, w = .7) => { const n = Math.max(1, Math.round(L / (w * 1.7))), o = [k.box(L, h * .45, .4, hex, 0, h * .22)]; for (let i = 0; i < n; i++) o.push(k.plate([[-w / 2, 0], [w / 2, 0], [w / 2, h * .3], [0, h * .62], [-w / 2, h * .3]], .34, hex).translate(((i + .5) / n - .5) * L, h * .42, 0)); return o; };
