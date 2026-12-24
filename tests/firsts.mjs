// One start for each number of black squares, checked with the browser's program.
import fs from 'node:fs';
import { check, judge } from '../site/js/fold.js';

const { firsts } = JSON.parse(fs.readFileSync(new URL('../data/firsts.json', import.meta.url)));
const rows = firsts.filter((r) => r.black);
let failures = 0, tests = 0;
const test = (name, ok) => { tests++; if (!ok) { failures++; console.log('FAILED', name); } };

for (const r of rows) {
  const facts = check(r, r.certificate);
  test(`${r.count}`, facts.black === r.count && Object.keys(facts).every((k) => JSON.stringify(facts[k]) === JSON.stringify(r.facts[k])));
}

// In the starts built for the page every square counts. All small ones are tried, and three of the others.
const built = rows.filter((r) => r.kind === 'ours');
const some = built.filter((r) => r.count > 40).sort(() => Math.random() - 0.5).slice(0, 3);
for (const r of [...built.filter((r) => r.count <= 40), ...some]) {
  const steps = r.black.map((_, i) => {
    const a = judge({ ...r, black: r.black.filter((_, j) => j !== i) });
    test(`${r.count} without ${r.black[i]}`, a.verdict === 'highway');
    return a.from;
  });
  test(`${r.count}: steps`, Math.min(...steps) === r.onsets[0] && Math.max(...steps) === r.onsets[1]);
}
console.log(failures ? `${failures} of ${tests} failed` : `${rows.length} starts pass, and none of ${tests - rows.length} checks for a square that can go found one`);
process.exit(failures ? 1 : 0);
