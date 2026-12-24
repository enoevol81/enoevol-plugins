// Rebuild the compact review overlay after editing critic-overlay.js:
//   npx -y esbuild --version   (once, to fetch it)   then   node _dev/scripts/build_overlay.mjs
// The first line records the source hash, so the tests catch a stale build.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const dir = new URL('../../design-steward/scripts/', import.meta.url);
const source = readFileSync(new URL('critic-overlay.js', dir), 'utf8');
const code = execFileSync('npx', ['-y', 'esbuild@0.25.0', '--minify', '--charset=utf8'],
  { input: source, encoding: 'utf8', shell: process.platform === 'win32' });
const hash = createHash('sha256').update(source).digest('hex');
const out = new URL('critic-overlay.min.js', dir);
writeFileSync(out, `/* Compact build of critic-overlay.js, sha256 ${hash} */\n${code}`);
console.log(`${fileURLToPath(out)}: ${source.length} -> ${code.length} characters`);
