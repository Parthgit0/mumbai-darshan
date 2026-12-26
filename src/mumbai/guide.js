// Finds the way: one field of distances for each place, which the auto ride, the map and the direction boards all read.
import { project, clamp, angleTo } from '../data.js';
const Q = {}, TOP = 6;
export class Guide {
  constructor(streets, sights) { this.s = streets; this.sites = sights.map((q, i) => { const [x, z] = project(q[1], q[2]), [sx, sz] = q[5] ? project(...q[5]) : [x, z]; return { i, name: q[0], x, z, r: q[3], text: q[4], hi: q[6], ...this.field(sx, sz) }; }); }
  /** How far every corner of the map is from a point, along streets, in the direction they run. */
  field(x, z) {
    const S = this.s, g = S.nearest(x, z, 9, TOP) || S.nearest(x, z, 160, 5) || S.nearest(x, z, 500, TOP), D = new Float64Array(S.adj.length).fill(1e9), heap = [], seed = (n, d) => { if (d < D[n]) { D[n] = d; heap.push([d, n]); } }; seed(S.a[g.e], g.s); if (!S.one[g.e]) seed(S.b[g.e], S.len[g.e] - g.s);
    while (heap.length) { let k = 0; for (let i = 1; i < heap.length; i++) if (heap[i][0] < heap[k][0]) k = i; const [d, n] = heap[k]; heap[k] = heap[heap.length - 1]; heap.pop(); if (d > D[n]) continue; for (const e of S.adj[n]) { if (S.rank[e] > TOP) continue; const c = S.len[e] * (S.rank[e] > 5 ? 1.5 : 1); if (S.b[e] === n) seed(S.a[e], d + c); if (S.a[e] === n && !S.one[e]) seed(S.b[e], d + c); } }
    return { D, e: g.e, at: g.s, tx: g.x, tz: g.z };
  }
  /** The street to take from corner n towards T, having come along street `from`: [street, direction]. */
  next(T, n, from) { const S = this.s; let b = null, bd = 1e8; for (const e of S.adj[n]) { if (S.rank[e] > TOP) continue; for (const dir of [1, -1]) { if ((dir > 0 ? S.a[e] : S.b[e]) !== n || dir < 0 && S.one[e]) continue; const back = e === from ? 90 : 0; let d = S.len[e] + T.D[dir > 0 ? S.b[e] : S.a[e]]; if (e === T.e) d = Math.min(d, dir > 0 ? T.at : S.len[e] - T.at); if (d + back < bd) { bd = d + back; b = [e, dir]; } } } return b; }
  /** A line to ride from x, z to T: [[x, z, metres so far], ...] keeping left, corners rounded. */
  route(T, x, z, yaw) {
    const S = this.s, g = S.nearest(x, z, 200, TOP); if (!g) return null; let dir = 1; if (!S.one[g.e]) { const f = d => (d > 0 ? S.len[g.e] - g.s + T.D[S.b[g.e]] : g.s + T.D[S.a[g.e]]) + (g.e === T.e && (T.at - g.s) * d > 0 ? Math.abs(T.at - g.s) - 1e5 : 0) + ((Math.sin(yaw) * g.dx - Math.cos(yaw) * g.dz) * d < 0 ? 70 : 0); dir = f(1) <= f(-1) ? 1 : -1; }
    const P = [], lay = (e, d, a, b) => { const n = Math.max(1, Math.round(Math.abs(b - a) / 2.5)); for (let i = 0; i <= n; i++) { const s = a + (b - a) * i / n, o = S.at(e, clamp(s, 0, S.len[e]), Q), k = S.parking ? S.parking.lane(e, s, d) : S.w[e] / 4; P.push([o.x + o.dz * d * k, o.z - o.dx * d * k]); } }; let e = g.e, s = g.s;
    for (let hop = 0; hop < 160; hop++) { if (e === T.e && (T.at - s) * dir >= 0) { lay(e, dir, s, T.at); break; } lay(e, dir, s, dir > 0 ? S.len[e] : 0); const q = this.next(T, dir > 0 ? S.b[e] : S.a[e], e); if (!q) return null; [e, dir] = q; s = dir > 0 ? 0 : S.len[e]; }
    // even steps of two metres, then a soft average, so that corners become curves
    const E = [P[0]]; for (let i = 1; i < P.length; i++) { let [ax, az] = E[E.length - 1], dx = P[i][0] - ax, dz = P[i][1] - az, L = Math.hypot(dx, dz); while (L >= 2) { ax += dx / L * 2; az += dz / L * 2; E.push([ax, az]); dx = P[i][0] - ax; dz = P[i][1] - az; L = Math.hypot(dx, dz); } } let A = E; for (let k = 0; k < 3; k++) A = A.map((p, i) => { if (!i || i === A.length - 1) return p; const a = A[Math.max(0, i - 1)], b = A[Math.min(A.length - 1, i + 1)], c = A[Math.max(0, i - 2)], d = A[Math.min(A.length - 1, i + 2)]; return [(a[0] + b[0] + c[0] + d[0] + p[0]) / 5, (a[1] + b[1] + c[1] + d[1] + p[1]) / 5]; });
    let m = 0; return A.map((p, i) => { if (i) m += Math.hypot(p[0] - A[i - 1][0], p[1] - A[i - 1][1]); return [p[0], p[1], m]; });
  }
  /** Any point on the map as a place to go. */
  place(x, z) { return { i: -1, name: 'the marked spot', x, z, r: 20, ...this.field(x, z) }; }
}

/** Shows or rides the way to a place. auto: it steers, pedals and brakes by itself. */
export class Trip {
  constructor(guide, traffic) { this.g = guide; this.t = traffic; this.T = null; this.auto = false; this.tour = false; this.rest = 0; }
  go(T, bike, { auto = false, tour = false } = {}) { this.T = T; this.auto = auto; this.tour = tour; this.rest = 0; this.plan(bike); return !!this.P; }
  plan(bike) { this.P = this.g.route(this.T, bike.pos.x, bike.pos.z, bike.yaw); this.i = 0; this.was = null; this.way = this.wait = 0; this.stuck = 0; this.off = 0; this.pull = 0; if (!this.P) this.T = null; }
  stop() { this.T = this.P = null; this.auto = this.tour = false; this.rest = 0; }
  /** The nearest place on the tour that has not been seen this time round. */
  onward(bike, seen) { let b = null, bd = 1e9; for (const T of this.g.sites) { if (seen.has(T.i)) continue; const g = this.g.s.nearest(bike.pos.x, bike.pos.z, 200, 6), d = g ? g.e === T.e && (T.at > g.s || !this.g.s.one[g.e]) ? Math.abs(T.at - g.s) : Math.min(this.g.s.one[g.e] ? 1e9 : g.s + T.D[this.g.s.a[g.e]], this.g.s.len[g.e] - g.s + T.D[this.g.s.b[g.e]]) : 0; if (d < bd) { bd = d; b = T; } } return b; }
  get left() { return this.P ? Math.max(0, this.P[this.P.length - 1][2] - this.P[this.i][2]) : 0; }
  /** The next bend worth telling: { side: -1 left, 0 straight on, 1 right, m: metres to it }. */
  turn() { const P = this.P; if (!P) return null; const h = i => { const a = P[Math.max(0, Math.min(P.length - 2, i))], b = P[Math.max(1, Math.min(P.length - 1, i + 1))]; return Math.atan2(b[0] - a[0], -(b[1] - a[1])); }; for (let i = this.i + 1; i < Math.min(P.length - 6, this.i + 90); i++) { const d = angleTo(h(i), h(i + 5)); if (Math.abs(d) > .7) return { side: Math.sign(d), m: P[i + 2][2] - P[this.i][2] }; } return { side: 0, m: this.left }; }
  update(dt, bike, I) {
    const P = this.P; if (!P) return ''; const { x, z } = bike.pos; let b = this.i, bd = 1e9; for (let i = Math.max(0, this.i - 4); i < Math.min(P.length, this.i + 22); i++) { const d = Math.hypot(P[i][0] - x, P[i][1] - z) + Math.max(0, i - this.i) * .1; if (d < bd) { bd = d; b = i; } } this.i = b; if (this.left < 7 && bd < 22) return 'there'; if (bd > (this.auto ? 16 : 26)) { this.off += dt; if (this.off > 1.2) this.plan(bike); return ''; } this.off = 0; if (!this.auto) return '';
    // look ahead along the line, further when faster, and lean that way
    const v = Math.max(0, bike.v), K = bike.k || {}, motor = !!bike.move, car = K.kind === 'car', side0 = (K.half?.[1] ?? .35) - .35, ahead = (car ? 6 : 4.5) + v * .62, aim = Math.min(P.length - 1, b + Math.round(ahead / 2)), a = P[aim], n = P[Math.min(P.length - 1, aim + 1)], k = P[Math.max(0, aim - 1)], hx = n[0] - k[0], hz = n[1] - k[1], hl = Math.hypot(hx, hz) || 1, tx = a[0] - hz / hl * this.pull, tz = a[1] + hx / hl * this.pull, err = angleTo(bike.yaw, Math.atan2(tx - x, -(tz - z))); I.steer = clamp(err * (motor ? 3.4 : 2.6), -1, 1);
    if (Math.abs(err) > .7) bike.yaw += clamp(err, -1.2, 1.2) * dt * 1.3; // turned well away from the line: bring the bars round by hand
    let want = motor ? this.pace || 13 : 7.2; for (let i = b + 1; i < Math.min(P.length - 4, b + (motor ? 20 : 14)); i++) { const p = P[i], q = P[i + 2], r = P[i + 4], c = Math.abs(angleTo(Math.atan2(q[0] - p[0], -(q[1] - p[1])), Math.atan2(r[0] - q[0], -(r[1] - q[1])))); want = Math.min(want, Math.max(car ? 3.4 : 2.8, (motor ? this.pace ? this.pace + .2 : 11 + (i - b) * .22 : 7.4) - c * (motor ? 13 : 9))); } if (Math.abs(err) > .6) want = Math.min(want, 2.4); want = Math.min(want, 1.8 + this.left * .32);
    // somebody in front: keep behind; if they stand there, go round on the freer side; if all is jammed, squeeze through at walking pace
    const fx = Math.sin(bike.yaw), fz = -Math.cos(bike.yaw); let held = false, side = 0; for (const c of this.t.v) { const T = this.t.types[c.t], dx = c.x - x, dz = c.z - z, f = dx * fx + dz * fz, r = dz * fx - dx * fz, s = Math.abs(r); if (f > -1 && f < 9 + v * 1.4 + T.L / 2 && s < T.w + .75 + side0) { const room = f - T.L / 2 - 2 - (car ? 1.6 : 0); if (!this.ghost) want = Math.min(want, Math.max(0, room * .8)); if (room < 3.5) { held = true; side = r > 0 ? -1 : 1; } } }
    this.wait = held && v < 1.2 ? (this.wait || 0) + dt : Math.max(0, (this.wait || 0) - dt * .4); const pass = this.wait > 1.4; if (pass && !this.way) this.way = side || 1; if (!pass && this.wait < .2) this.way = 0; this.pull += ((this.way ? (2.3 + side0) * this.way : 0) - this.pull) * Math.min(1, dt * 1.1); if (pass) want = Math.max(want, 2.4);
    /* stuck is measured over the ground: wheels can turn against a car's side for ever */ if (!this.was || Math.hypot(this.was[0] - x, this.was[1] - z) > 1.6) { this.was = [x, z]; this.stuck = 0; } else this.stuck += dt; if (this.stuck > 3.2) { this.was = null; this.wait = this.way = 0; this.ghost = 2.6; this.stuck = 0; this.squeezes = (this.squeezes || 0) + 1; } this.ghost = Math.max(0, (this.ghost || 0) - dt); if (bike.rides) bike.rides.slim = !!this.ghost; if (this.ghost) { want = 3; this.pull *= 1 - Math.min(1, dt * 3); }
    I.go = v < want; I.brake = v > want + .9; I.sprint = motor && this.pace > 14; /* pace: for films */ if (this.ghost && v < 1.2) bike.v = v + dt * 2; return '';
  }
}
