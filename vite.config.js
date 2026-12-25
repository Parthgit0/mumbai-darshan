import { defineConfig } from 'vite';
import { createHash } from 'node:crypto'; import { cpSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import { dirname } from 'node:path'; import { fileURLToPath } from 'node:url';
import { zip } from './tools/zip.mjs';
const catalogue = fileURLToPath(new URL('./src/mumbai/models.js', import.meta.url)), FILES = JSON.parse(readFileSync('tools/data.json', 'utf8')), hash = createHash('sha256').update(readFileSync('tools/zip.mjs'));
for (const f of FILES) hash.update(f).update(readFileSync('public/data/' + f)); const NAME = 'data-' + hash.digest('hex').slice(0, 10); // a new name whenever anything in it changes, because browsers keep files
const swap = { name: 'fresh-data', apply: 'build', renderChunk: c => c.includes('./data/') ? { code: c.replaceAll('./data/', `./${NAME}/`), map: null } : null };
export default defineConfig(({ command }) => ({
  base: './', publicDir: command === 'build' ? false : 'public', server: { port: 5230, strictPort: true }, build: { chunkSizeWarningLimit: 3000 }, optimizeDeps: { entries: ['index.html'] }, worker: { plugins: () => [swap] },
  plugins: [swap, { name: 'mumbai-models', enforce: 'pre', resolveId(id) { return /models\/index\.js$/.test(id) && !/landmarks/.test(id) ? catalogue : null; } },
    { name: 'files', apply: 'build', generateBundle() { writeFileSync('work/used.json', JSON.stringify([...this.getModuleIds()])); }, async closeBundle() { for (const f of FILES) { mkdirSync(dirname(`dist/${NAME}/${f}`), { recursive: true }); cpSync('public/data/' + f, `dist/${NAME}/${f}`); } const [a, b] = await zip('dist/' + NAME); console.log(`data ${(a / 1e6).toFixed(1)} MB, zipped ${(b / 1e6).toFixed(1)} MB`); if (existsSync('public/marine')) cpSync('public/marine', 'dist/marine', { recursive: true }); if (existsSync('public/share.jpg')) cpSync('public/share.jpg', 'dist/share.jpg'); cpSync('LICENSE', 'dist/LICENSE.txt'); } }],
}));
