// The browser's checker against the stored results of the Python program.
import fs from 'node:fs';
import { check, judge, pullBack, Rejected } from '../site/js/fold.js';
import { Walk } from '../site/js/ant.js';

const data = new URL('../data/', import.meta.url);
const read = (name) => JSON.parse(fs.readFileSync(new URL(name, data)));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
let failures = 0, tests = 0;
const test = (name, ok) => { tests++; if (!ok) { failures++; console.log('FAILED', name); } };

for (const b of read('boards.json').boards) {
  const cert = read(`certificates/${b.id}.json`);
  const facts = check(b, cert);
  for (const k of Object.keys(facts)) test(`${b.id}: ${k}`, same(facts[k], cert.facts[k]));
  const own = judge(b);
  test(`${b.id}: same certificate`, own.verdict === 'spiral'
    && ['from', 'band_x', 'band_y', 'segments'].every((k) => same(own.cert[k], cert[k])));
  if (b.count < 24) {
    for (const [i, gone] of cert.without.entries()) {
      const a = judge({ ...b, black: b.black.filter((_, j) => j !== i) });
      test(`${b.id} without ${gone.square}`, a.verdict === gone.ends && a.from === gone.from);
    }
  }
  const bad = structuredClone(cert);
  bad.segments[0].a++;
  let refused = false;
  try { check(b, bad); } catch (e) { refused = e instanceof Rejected; }
  test(`${b.id}: a changed certificate is refused`, refused);
}
test('empty grid', judge({ black: [], ant: [0, 0], heading: 0 }).from === 9977);
test('square far ahead', judge({ black: [[-718, -700]], ant: [0, 0], heading: 0 }).from === 62130);

// Going back and forth in time gives the same board.
const w = new Walk({ black: [[1, 2]], ant: [0, 0], heading: 1 });
w.run(5000);
const then = [w.x, w.y, w.heading, w.black, w.squares()];
w.to(9000).to(100).to(5000);
test('time travel', same(then, [w.x, w.y, w.heading, w.black, w.squares()]));

for (let n = 0; n < 4000; n++) {
  const r = (k) => Math.floor(Math.random() * k);
  const lo = r(30) - 20, hi = lo + 4 + r(20), u = r(60) - 30, v = u + 4 * r(8), pre = [];
  const f = (x) => (x < lo ? x + 4 : x >= hi ? x - 4 : x);
  for (let x = -80; x <= 100; x++) if (f(x) >= u && f(x) <= v && (f(x) - u) % 4 === 0) pre.push(x);
  const [a, b] = pullBack(u, v, [lo, hi]);
  if (pre[0] !== a || pre.at(-1) !== b) { test(`pullBack ${[u, v, lo, hi]}`, false); break; }
}
console.log(failures ? `${failures} of ${tests} failed` : `${tests} comparisons with the Python results agree`);
process.exit(failures ? 1 : 0);
