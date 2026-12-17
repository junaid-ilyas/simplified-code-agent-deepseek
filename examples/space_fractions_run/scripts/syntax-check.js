'use strict';

// Lightweight syntax check: runs `node --check` on every JS file in src/ and
// tests/ without executing the files. Run with: npm run syntax
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else if (entry.name.endsWith('.js')) out.push(full);
  }
  return out;
}

const roots = [path.join(__dirname, '..', 'src'), path.join(__dirname, '..', 'tests')];
let failed = 0;
for (const root of roots) {
  for (const file of walk(root)) {
    const result = spawnSync(process.execPath, ['--check', file], { encoding: 'utf8' });
    if (result.status === 0) {
      console.log(`OK   ${path.relative(process.cwd(), file)}`);
    } else {
      failed += 1;
      console.error(`FAIL ${path.relative(process.cwd(), file)}`);
      console.error(result.stderr || result.stdout);
    }
  }
}
if (failed > 0) {
  console.error(`${failed} file(s) failed syntax check`);
  process.exit(1);
}
console.log('Syntax check passed');
