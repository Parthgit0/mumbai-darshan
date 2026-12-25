// Works out the shapes of the vehicles once and packs them small: node tools/ride/bake.mjs [coupe taxi tourer]  -> public/data/ride/<name>.bin
import fs from 'node:fs'; import zlib from 'node:zlib'; import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
fs.mkdirSync('public/data/ride', { recursive: true });
for (const id of process.argv.slice(2).length ? process.argv.slice(2) : ['coupe', 'taxi', 'tourer']) {
  const M = await import(`./${id}.js`), bin = [], parts = {}; let at = 0; const put = a => { const b = Buffer.from(a.buffer, a.byteOffset, a.byteLength), pad = (4 - b.length % 4) % 4; bin.push(b, Buffer.alloc(pad)); const o = at; at += b.length + pad; return o; };
  for (const [name, g0] of [['body', M.body()], ['wheel', M.wheel()]]) {
    for (const k of Object.keys(g0.attributes)) if (!['position', 'normal', 'col', 'mat'].includes(k)) g0.deleteAttribute(k);
    g0.computeBoundingBox(); const g = mergeVertices(g0, 2e-5), { min, max } = g.boundingBox || (g.computeBoundingBox(), g.boundingBox), n = g.attributes.position.count, P = g.attributes.position.array, N = g.attributes.normal.array, C = g.attributes.col.array, R = g.attributes.mat.array, lo = min.toArray(), hi = max.toArray(), p = new Uint16Array(n * 4), q = new Int16Array(n * 4), c = new Uint8Array(n * 4), m = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) { p[i * 4 + k] = Math.round((P[i * 3 + k] - lo[k]) / (hi[k] - lo[k]) * 65535); q[i * 4 + k] = Math.round(Math.max(-1, Math.min(1, N[i * 3 + k])) * 32767); c[i * 4 + k] = Math.round(Math.sqrt(Math.max(0, C[i * 3 + k])) * 255); } m[i * 4] = Math.round(Math.min(1, R[i * 3]) * 255); m[i * 4 + 1] = Math.round(R[i * 3 + 1] * 20); }
    parts[name] = { n, lo, hi, p: put(p), q: put(q), c: put(c), m: put(m), i: put(new Uint32Array(g.index.array)), t: g.index.count }; console.log(id, name, n, 'corners', g.index.count / 3, 'triangles');
  }
  const h = Buffer.from(JSON.stringify({ spec: M.spec, parts, seam: M.seam || M.spec.seam || '', dress: M.dressing || M.spec.dress || '' })), L = Buffer.alloc(4), pad = Buffer.alloc((4 - h.length % 4) % 4, 32); L.writeUInt32LE(h.length + pad.length); const z = zlib.gzipSync(Buffer.concat([L, h, pad, ...bin]), { level: 9 }); fs.writeFileSync(`public/data/ride/${id}.bin`, z); console.log(' ', id, (z.length / 1024).toFixed(0), 'KB');
}
