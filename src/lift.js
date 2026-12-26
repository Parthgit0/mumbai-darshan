// Hills. The whole game thinks in a flat world: streets, traffic, people, light and shadow all lie at y = 0. Where a part of the city has a height map (public/data/<part>/lift.json), only the picture is lifted:
// every point moves up on the screen by the height of the ground under it, less the height of the ground under the camera. Buildings stand level, because the map holds a flat pad for each of them.
import * as THREE from 'three';
const C = THREE.ShaderChunk; let H = null;
/** Height of the ground, metres. 0 everywhere in a flat part. */
export function lift(x, z) { if (!H) return 0; const { d, w, h, x0, z0, s } = H, u = Math.min(w - 1.001, Math.max(0, (x - x0) / s - .5)), v = Math.min(h - 1.001, Math.max(0, (z - z0) / s - .5)), i = u | 0, j = v | 0, a = u - i, b = v - j, o = j * w + i; return (d[o] * (1 - a) + d[o + 1] * a) * (1 - b) + (d[o + w] * (1 - a) + d[o + w + 1] * a) * b; }
export const hilly = () => !!H;
/** For shaders written by hand: LIFT.head goes before main(), LIFT.up(p) is added to the height of world point p. LIFT.u: the uniforms. */
export const LIFT = { head: '', up: () => '0.', u: {} };
export async function raise(url) {
  const r = await fetch(url).catch(() => null); if (!r?.ok || !/json/.test(r.headers.get('content-type') || 'json')) return false; const j = await r.json(), raw = atob(j.d), n = j.w * j.h, d = new Float32Array(n); let a = 0; for (let i = 0; i < n; i++) { /* each row is written as steps from the point before */ if (i % j.w === 0) a = 0; let q = raw.charCodeAt(i * 2) | raw.charCodeAt(i * 2 + 1) << 8; if (q > 32767) q -= 65536; a += q; d[i] = a * j.k; } H = { ...j, d };
  const half = new Uint16Array(n); for (let i = 0; i < n; i++) half[i] = THREE.DataUtils.toHalfFloat(d[i]); const t = new THREE.DataTexture(half, j.w, j.h, THREE.RedFormat, THREE.HalfFloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.needsUpdate = true; const box = new THREE.Vector4(j.x0, j.z0, 1 / (j.w * j.s), 1 / (j.h * j.s));
  LIFT.u = { tLift: { value: t }, uLift: { value: box } }; LIFT.head = '#define LIFTED\nuniform highp sampler2D tLift; uniform vec4 uLift; float liftAt(vec2 p) { return textureLod(tLift, (p - uLift.xy) * uLift.zw, 0.).r; }\n'; LIFT.up = p => `(liftAt(${p}.xz) - liftAt(cameraPosition.xz))`;
  for (const k in THREE.ShaderLib) { const u = THREE.ShaderLib[k].uniforms; u.tLift = { value: t }; u.uLift = { value: box }; }
  C.project_vertex += '\n#ifdef LIFTED\nif (projectionMatrix[2][3] < -.5) { vec3 lw = cameraPosition + mvPosition.xyz * mat3(viewMatrix); gl_Position += projectionMatrix * viewMatrix * vec4(0., liftAt(lw.xz) - liftAt(cameraPosition.xz), 0., 0.); }\n#endif\n'; /* the sun's own camera sees the flat world */
  for (const k in THREE.ShaderLib) { const L = THREE.ShaderLib[k]; if (/#include <project_vertex>/.test(L.vertexShader)) L.vertexShader = LIFT.head + L.vertexShader; }
  // what is in view: the shapes know nothing of the hill
  const F = THREE.Frustum.prototype, was = F.intersectsSphere, S = new THREE.Sphere(); F.intersectsSphere = function (s) { if (!H.on) return was.call(this, s); S.center.copy(s.center); S.center.y += lift(s.center.x, s.center.z) - H.eye; S.radius = s.radius + Math.min(30, s.radius * .3) + 2; return was.call(this, S); }; return true;
}
/** Around drawing: tells the view test where the camera stands. */
export function eye(cam) { if (H) { H.on = !!cam; if (cam) H.eye = lift(cam.position.x, cam.position.z); } }
/** Cuts long triangles so that they can follow the ground. */
export function drape(g, most = 13) { const T0 = performance.now(); const r = cutUp(g, most); if (window.DR && performance.now() - T0 > 60) console.log("DR", Math.round(performance.now() - T0), "ms", g.attributes.position.count, "->", r.attributes.position.count, "r", Math.round(g.boundingSphere?.radius || 0), Object.keys(g.attributes).join()); return r; }
function cutUp(g, most) {
  const src = g.index ? g.toNonIndexed() : g, A = Object.entries(src.attributes).map(([n, a]) => ({ n, z: a.itemSize, a: a.array, norm: a.normalized, T: a.array.constructor, o: [] })), P = src.attributes.position; if (!P || A.some(q => !q.a)) return g; const len = (p, q) => Math.hypot(p.pos[0] - q.pos[0], p.pos[2] - q.pos[2]), px = A.findIndex(q => q.n === 'position'), read = i => { const v = A.map(q => Array.from(q.a.subarray(i * q.z, i * q.z + q.z))); return { v, pos: v[px] }; }, mid = (p, q) => { const v = p.v.map((x, k) => x.map((c, i) => (c + q.v[k][i]) / 2)); return { v, pos: v[px] }; }; let cut = 0;
  const put = (a, b, c, deep) => { const ab = len(a, b), bc = len(b, c), ca = len(c, a), m = Math.max(ab, bc, ca); if (m <= most || deep > 16) { for (const t of [a, b, c]) t.v.forEach((x, k) => { for (const y of x) A[k].o.push(y); }); return; } cut++; if (m === ab) { const q = mid(a, b); put(a, q, c, deep + 1); put(q, b, c, deep + 1); } else if (m === bc) { const q = mid(b, c); put(a, b, q, deep + 1); put(a, q, c, deep + 1); } else { const q = mid(c, a); put(a, b, q, deep + 1); put(q, b, c, deep + 1); } };
  for (let i = 0; i < P.count; i += 3) put(read(i), read(i + 1), read(i + 2), 0); if (!cut) return g; const out = new THREE.BufferGeometry(); for (const q of A) out.setAttribute(q.n, new THREE.BufferAttribute(new q.T(q.o), q.z, q.norm)); return out;
}
