// The finite check, in the browser. A port of the method, not of the code, of
// tools/fold.py: both read the same certificates and must agree on them.

import { STEP, Walk } from './ant.js';

export const WALL = word('RRRLRLLLLRRRRLRLLLLRLRRRRLLLLRLR');
const UNIT = 4;
const PERIOD = 104;          // of the highway

export class Rejected extends Error {}
const need = (ok, why) => { if (!ok) throw new Rejected(why); };

export function word(letters) {
  return Uint8Array.from(letters, (c) => (c === 'L' ? 1 : 0));
}
const spell = (turns) => Array.from(turns, (t) => (t ? 'L' : 'R')).join('');
const key = (x, y) => (x + 8192) * 16384 + y + 8192;
const xOf = (k) => Math.floor(k / 16384) - 8192;
const yOf = (k) => (k % 16384) - 8192;

const fold1 = (v, [lo, hi]) => (v < lo ? v + UNIT : v >= hi ? v - UNIT : v);
const mod = (a, n) => ((a % n) + n) % n;

/** Ends of the preimage of the progression u, u + 4, ..., v under fold1. */
export function pullBack(u, v, [lo, hi]) {
  const first = lo + mod(u - lo, UNIT);
  const last = hi - 1 - mod(hi - 1 - u, UNIT);
  return [
    u <= first ? u - UNIT : u <= last ? u : u + UNIT,
    v >= last ? v + UNIT : v >= first ? v : v - UNIT,
  ];
}

function trace(turns, x, y, h) {
  const sites = [];
  for (const t of turns) {
    sites.push([x, y]);
    h = (h + (t ? 3 : 1)) & 3;
    x += STEP[h][0];
    y += STEP[h][1];
  }
  return { sites, x, y, h };
}

function lapWord(segments, m) {
  const out = [];
  for (const { a, k, word: w } of segments) {
    for (let i = 0; i < a + k * m; i++) out.push(...WALL);
    out.push(...w);
  }
  return Uint8Array.from(out);
}

function labelSets(segments, m, x, y, h) {
  const sets = [];
  for (const { a, k, word: w } of segments) {
    const copies = a + k * m;
    need(copies >= 1, 'a run of the wall word is empty');
    const wall = trace(WALL, x, y, h);
    need(wall.h === h, 'the wall word must restore the heading');
    const dx = wall.x - x, dy = wall.y - y;
    need(Math.abs(dx) + Math.abs(dy) === UNIT && dx * dy === 0, 'the wall word must travel 4 squares');
    for (const [p, q] of wall.sites) {
      const p2 = p + dx * (copies - 1), q2 = q + dy * (copies - 1);
      sets.push([Math.min(p, p2), Math.max(p, p2), Math.min(q, q2), Math.max(q, q2)]);
    }
    const rest = trace(w, x + dx * copies, y + dy * copies, h);
    for (const [p, q] of rest.sites) sets.push([p, p, q, q]);
    ({ x, y, h } = rest);
  }
  return { sets, x, y, h };
}

const parse = (cert) => cert.segments.map((s) => ({ a: s.a, k: s.k, word: word(s.word) }));

function blackSet(walk) {
  const out = new Set();
  const { cells, width, radius } = walk;
  for (let i = 0; i < cells.length; i++) {
    if (cells[i]) out.add(key((i % width) - radius, Math.floor(i / width) - radius));
  }
  return out;
}

/** Verify a certificate for a board. Returns measured facts or throws Rejected. */
export function check(board, cert) {
  const segments = parse(cert);
  const bx = cert.band_x, by = cert.band_y;
  need(new Set(board.black.map(([x, y]) => key(x, y))).size === board.black.length, 'a square is listed twice');
  need(segments.every((s) => s.k >= 0) && segments[0].k >= 1, 'the runs must grow');
  need(bx[1] - bx[0] >= UNIT && by[1] - by[0] >= UNIT, 'the central band is too narrow');

  // Replay from the literal start, then read two double laps.
  const q0 = lapWord(segments, 0), q1 = lapWord(segments, 1);
  const walk = new Walk(board).run(cert.from);
  const at = () => [walk.x, walk.y, walk.heading];
  const p0 = at(), b0 = blackSet(walk);
  const read = (want, name) => {
    const got = new Uint8Array(want.length);
    walk.run(want.length, got);
    need(got.every((t, i) => t === want[i]), `the walk does not read ${name}`);
  };
  read(q0, 'the first double lap');
  const p1 = at(), b1 = blackSet(walk);
  read(q1, 'the second double lap');
  const p2 = at(), n2 = walk.black;

  // Starting poses in arithmetic progression.
  need(p0[2] === p1[2] && p1[2] === p2[2], 'the heading is not restored');
  need(p2[0] - p1[0] === p1[0] - p0[0] && p2[1] - p1[1] === p1[1] - p0[1], 'the shift is not constant');

  // Every label pulls back under the fold.
  const e0 = labelSets(segments, 0, ...p0), e1 = labelSets(segments, 1, ...p1);
  need(e0.x === p1[0] && e0.y === p1[1] && e1.x === p2[0] && e1.y === p2[1], 'geometry and walk disagree');
  e0.sets.forEach(([x0, x1, y0, y1], i) => {
    const got = [...pullBack(x0, x1, bx), ...pullBack(y0, y1, by)];
    need(got.every((v, j) => v === e1.sets[i][j]), 'a label is not the preimage of its earlier self');
  });

  // Discrepancies between the board and its folded predecessor are never read.
  const readSet = new Set(trace(q0, ...p0).sites.map(([x, y]) => key(x, y)));
  const fold = (k) => key(fold1(xOf(k), bx), fold1(yOf(k), by));
  const pulled = new Set();
  for (const k of b0) {
    const x = xOf(k), y = yOf(k);
    for (const u of [x - UNIT, x, x + UNIT]) {
      for (const v of [y - UNIT, y, y + UNIT]) {
        const c = key(u, v);
        if (fold(c) === k) pulled.add(c);
      }
    }
  }
  const differ = new Set([...b1].filter((k) => !pulled.has(k)));
  for (const k of pulled) if (!b1.has(k)) differ.add(k);
  const images = new Set();
  let frontier = [...differ];
  while (frontier.length) {
    frontier = [...new Set(frontier.map(fold))].filter((k) => !images.has(k));
    frontier.forEach((k) => images.add(k));
  }
  for (const k of images) need(!readSet.has(k), 'a discrepancy meets a square that is read');

  // The first fixed word leaves the pattern of the wall word.
  need(segments[0].word.some((t, i) => t !== WALL[i % 32]), 'the first joint merely continues the wall');
  need(n2 - b1.size === b1.size - b0.size, 'the gain is not constant');

  return {
    black: board.black.length, from: cert.from, population: b0.size, lap: q0.length,
    lap_growth: 32 * segments.reduce((s, g) => s + g.k, 0), gain: b1.size - b0.size,
    shift: [p1[0] - p0[0], p1[1] - p0[1]], runs: segments.length, labels: e0.sets.length,
    read: readSet.size, differ: differ.size, images: images.size,
  };
}

/** Do the next 104 turns repeat forever? Decided exactly, as explained in
    tools/ant.py, and written into `turns` from `at` on. Advances the walk. */
function repeatsForever(walk, turns, at) {
  const { x, y, heading } = walk, before = walk.squares(), read = [];
  for (let i = 0; i < PERIOD; i++) {
    read.push([walk.x, walk.y]);
    walk.run(1, turns, at + i);
  }
  const dx = walk.x - x, dy = walk.y - y;
  if (walk.heading !== heading || Math.abs(dx) !== 2 || Math.abs(dy) !== 2) return false;
  const line = (a, b) => `${a * dy - b * dx},${a & 1}`, place = (a) => (a - (a & 1)) / dx;
  const first = new Map();
  for (const [a, b] of read) first.set(line(a, b), Math.min(place(a), first.get(line(a, b)) ?? Infinity));
  const ahead = ([a, b]) => place(a) >= (first.get(line(a, b)) ?? Infinity);
  const now = new Set(before.filter(ahead).map(String));
  const then = walk.squares().map(([a, b]) => [a - dx, b - dy]).filter(ahead).map(String);
  return now.size === then.length && then.every((c) => now.has(c));
}

/** First step from which the first n turns repeat every 104 steps. */
function repeatsFrom(turns, n) {
  let i = n - 1;
  while (i >= PERIOD && turns[i] === turns[i - PERIOD]) i--;
  return Math.max(i - PERIOD + 1, 0);
}

const matches = (turns, w, at) => {
  if (at + w.length > turns.length) return false;
  for (let i = 0; i < w.length; i++) if (turns[at + i] !== w[i]) return false;
  return true;
};

/** Candidate certificates, without the bands. */
function* propose(turns) {
  const runs = [];
  for (let i = 0; i + 32 <= turns.length;) {
    let j = i;
    while (matches(turns, WALL, j)) j += 32;
    if (j > i) { runs.push([i, (j - i) / 32]); i = j; } else i++;
  }
  if (runs.length) {
    const [s, n] = runs[runs.length - 1];
    if (s + 32 * n + 64 > turns.length) runs.pop();
  }
  const joint = (i) => spell(turns.subarray(runs[i][0] + 32 * runs[i][1], runs[i + 1][0]));
  for (let per = 4; per <= 32 && runs.length >= 3 * per + 1; per++) {
    const base = runs.length - 3 * per - 1;
    const grow = [];
    for (let i = 0; i < per; i++) grow.push(runs[base + i + per][1] - runs[base + i][1]);
    if (grow.some((g) => g < 0 || g > 2) || grow.reduce((s, g) => s + g, 0) !== 16) continue;
    const same = (i) => runs[i + per][1] - runs[i][1] === grow[mod(i - base, per)] && joint(i) === joint(i + per);
    let ok = true;
    for (let i = base; ok && i < base + 2 * per; i++) ok = same(i);
    if (!ok) continue;
    let first = base;
    while (first > 0 && same(first - 1)) first--;
    for (let s = first; s < base + per; s++) {
      const segments = [];
      for (let i = s; i < s + per; i++) {
        segments.push({ a: runs[i][1], k: grow[mod(i - base, per)], word: joint(i) });
      }
      if (segments[0].k >= 1) yield { from: runs[s][0], segments };
    }
  }
}

/** Central bands under which every label pulls back correctly, or null. */
function bands(board, cert) {
  const segments = parse(cert);
  const walk = new Walk(board).run(cert.from);
  const e0 = labelSets(segments, 0, walk.x, walk.y, walk.heading);
  const e1 = labelSets(segments, 1, e0.x, e0.y, e0.h);
  const axis = (j) => {
    const pairs = new Map();
    let min = Infinity, max = -Infinity;
    e0.sets.forEach((s, i) => {
      const p = [s[j], s[j + 1], e1.sets[i][j], e1.sets[i][j + 1]];
      pairs.set(p.join(), p);
      min = Math.min(min, ...p);
      max = Math.max(max, ...p);
    });
    const all = [...pairs.values()];
    for (let lo = min; lo < max; lo++) {
      for (let hi = max; hi >= lo + UNIT; hi--) {
        if (all.every(([u, v, s, t]) => {
          const [a, b] = pullBack(u, v, [lo, hi]);
          return a === s && b === t;
        })) return [lo, hi];
      }
    }
    return null;
  };
  const x = axis(0), y = x && axis(2);
  return y ? [x, y] : null;
}

/** Decide a board as far as possible within a number of steps. One walk, looked at
    every 40,000 steps: soon after the highway begins the ant is already far away,
    and following it further costs more than everything before. */
export function judge(board, limit = 5e6) {
  const walk = new Walk(board);
  let turns = new Uint8Array(1 << 16), steps = 0, look = 40000;
  for (;;) {
    if (steps + 40000 + PERIOD > turns.length) {
      const more = new Uint8Array(2 * turns.length);
      more.set(turns);
      turns = more;
    }
    walk.run(40000, turns, steps);
    steps += 40000;
    if (steps - repeatsFrom(turns, steps) >= 2 * PERIOD) {
      const forever = repeatsForever(walk, turns, steps);
      steps += PERIOD;
      if (forever) return { verdict: 'highway', from: repeatsFrom(turns, steps), steps };
    }
    if (steps < look && steps < limit) continue;
    look = 2 * steps;
    for (const cert of propose(turns.subarray(0, steps))) {
      try {
        const found = bands(board, cert);
        if (!found) continue;
        [cert.band_x, cert.band_y] = found;
        return { verdict: 'spiral', cert, facts: check(board, cert), steps };
      } catch (e) {
        if (!(e instanceof Rejected)) throw e;
      }
    }
    if (steps >= limit) return { verdict: 'open', steps };
  }
}
