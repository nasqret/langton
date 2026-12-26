import { HEADINGS, Walk } from './ant.js';
import { connect } from './climb.js';
import { Folding } from './folding.js';
import { Viewer, frame, still } from './viewer.js';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const num = (n) => n.toLocaleString('en-GB');
const boards = new Map(JSON.parse($('#boards').textContent).map((b) => [b.id, b]));
const record = Math.min(...[...boards.values()].map((b) => b.black.length));

// --- background checks -------------------------------------------------------

const worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
const waiting = new Map();
let ticket = 0;
worker.onmessage = ({ data }) => { waiting.get(data.id)?.(data.answer); waiting.delete(data.id); };
const ask = (task, board, cert) => new Promise((done) => {
  waiting.set(++ticket, done);
  worker.postMessage({ id: ticket, task, cert, board: { black: board.black, ant: board.ant, heading: board.heading, T: board.T } });
});
const certs = new Map();
const certificate = async (id) => {
  if (!certs.has(id)) certs.set(id, fetch(`data/certificates/${id}.json`).then((r) => r.json()));
  return certs.get(id);
};
const ms = (t) => (t < 1 ? 'under 1 ms' : `${Math.round(t)} ms`);

// --- the viewer ----------------------------------------------------------------

const panel = $('.viewer');
const scrub = $('#scrub');
const playButton = $('#play');
const verdict = $('#verdict');

const viewer = new Viewer($('#board'), (v) => {
  const { walk } = v;
  $('#step').textContent = num(walk.time);
  $('#black').textContent = num(walk.black);
  $('#pose').textContent = `(${walk.x}, ${walk.y}) facing ${HEADINGS[walk.heading]}`.replace(/-/g, '−');
  if (document.activeElement !== scrub || v.playing) scrub.value = Math.round(v.progress * 1000);
  scrub.setAttribute('aria-valuetext', `step ${num(walk.time)}`);
  playButton.setAttribute('aria-pressed', v.playing);
  playButton.lastElementChild.textContent = v.playing ? 'Pause' : 'Play';
  for (const c of $$('#chapters button')) c.setAttribute('aria-current', Number(c.dataset.step) === walk.time);
});

let current = null;

/** Show a start: b from the list above, or one from the table of all numbers. */
function open(b, { play = false, push = false } = {}) {
  current = b;
  edit(false);
  for (const a of $$('.sign a')) {
    if (a.dataset.board === b.id) a.setAttribute('aria-current', 'true');
    else a.removeAttribute('aria-current');
  }
  for (const a of $$('.board')) {
    a.hidden = a.id !== `b${b.id}`;
    a.removeAttribute('data-more');
  }
  $('#chapters').replaceChildren(...b.chapters.map(({ step, label, image, picture }) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.step = step;
    const text = document.createElement('span');
    text.textContent = label;
    button.append(picture ?? Object.assign(new Image(180, 135), { src: image, alt: '', decoding: 'async' }), text);
    button.onclick = () => { viewer.pause(); viewer.fit(); viewer.toStep(step); };
    return button;
  }));
  viewer.pause();
  viewer.load(b, b.end);
  caption(b);
  if (push) history.replaceState(null, '', `#${b.id === 'number' ? b.count : b.id}`);
  if (play) viewer.play();
}

function select(id, options) {
  if (boards.has(id)) open(boards.get(id), options);
}

// One start for each number of squares. Those without a file of their own above are fetched when needed.

const slots = new Map($$('.slots a').map((a) => [Number(a.dataset.n), a]));
const files = new Map();
let asked = 0;

async function go(n, options) {
  const slot = slots.get(n);
  if (!slot) return;
  const mine = ++asked;
  if (slot.dataset.board) { select(slot.dataset.board, options); return; }
  if (!files.has(n)) {
    files.set(n, fetch(`data/firsts/${n}.json`).then((r) => {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }));
  }
  let d;
  try {
    d = await files.get(n);
  } catch {
    files.delete(n);
    if (mine === asked) $('#shown').textContent = `The start with ${n} squares could not be loaded. Try again.`;
    return;
  }
  if (mine !== asked) return;
  const box = frame(d), walk = new Walk(d);
  const chapters = d.chapters.map((c) => ({ ...c, picture: still(walk.to(c.step), box, 360, 270) }));
  certs.set('number', Promise.resolve(d.certificate));
  describe(d);
  open({ ...d, id: 'number', chapters }, options);
}

/** Who and how many, over the board, with the way to the neighbours. */
function caption(b) {
  const n = b.black.length, bold = document.createElement('b');
  bold.textContent = `${n} squares`;
  $('#shown').replaceChildren(bold, ` ${b.credit}`);
  for (const [button, m, text] of [[$('#less'), n - 1, `‹ ${n - 1}`], [$('#more'), n + 1, `${n + 1} ›`]]) {
    button.textContent = text;
    button.disabled = !slots.has(m);
    button.title = slots.has(m) ? `Show the start with ${m} squares` : 'No start is known';
    button.onclick = () => go(m, { play: viewer.playing || !calm(), push: true });
  }
  for (const [m, a] of slots) {
    if (m === n && (a.dataset.board ?? 'number') === b.id) a.setAttribute('aria-current', 'true');
    else a.removeAttribute('aria-current');
  }
}

/** Fill in the details of a start from the table. */
function describe(d) {
  const field = (name) => $(`#bnumber [data-field="${name}"]`);
  const minus = (t) => String(t).replace(/-/g, '−');
  for (const name of ['title', 'date', 'story', 'drop']) field(name).textContent = d[name];
  field('links').replaceChildren(...d.links.map(({ url, label }) => {
    const item = document.createElement('li');
    item.append(Object.assign(document.createElement('a'), { href: url, textContent: label }));
    return item;
  }));
  const f = d.facts;
  field('facts').replaceChildren(...[
    ['Box of the start', `${f.box[0]} × ${f.box[1]}`],
    ['Ant', minus(`(${d.ant.join(', ')}), facing ${HEADINGS[d.heading]}`)],
    ['Pattern sets in at step', num(f.settles)],
    ['Black squares gained per double lap', f.gain],
    ['Extra steps per double lap', f.lap_growth],
  ].map(([name, value]) => {
    const row = document.createElement('div');
    row.append(Object.assign(document.createElement('dt'), { textContent: name }), Object.assign(document.createElement('dd'), { textContent: value }));
    return row;
  }));
  field('coords').textContent = minus(d.black.map((c) => `(${c.join(', ')})`).join(', '));
  field('file').href = `data/firsts/${d.count}.json`;
  $('#bnumber output').textContent = '';
}

const toBoard = () => panel.scrollIntoView({ block: 'start', behavior: calm() ? 'auto' : 'smooth' });

$('#first').addEventListener('click', (e) => {
  const slot = e.target.closest('.slots a');
  if (!slot || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  go(Number(slot.dataset.n), { play: !calm(), push: true });
  toBoard();
});
$('#jump').onsubmit = (e) => {
  e.preventDefault();
  go(Number($('#jumpto').value), { play: !calm(), push: true });
  toBoard();
};

$('.sign').addEventListener('click', (e) => {
  const row = e.target.closest('a[data-board]');
  if (!row || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  select(row.dataset.board, { play: !calm(), push: true });
  if (panel.getBoundingClientRect().top > innerHeight * 0.6 || panel.getBoundingClientRect().bottom < 200) {
    panel.scrollIntoView({ block: 'start', behavior: calm() ? 'auto' : 'smooth' });
  }
});

const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

playButton.onclick = () => (viewer.playing ? viewer.pause() : viewer.play());
$('#back').onclick = (e) => { viewer.pause(); viewer.toStep(viewer.walk.time - (e.shiftKey ? 100 : 1)); };
$('#forward').onclick = (e) => { viewer.pause(); viewer.toStep(viewer.walk.time + (e.shiftKey ? 100 : 1)); };
$('#speed').onchange = (e) => { viewer.rate = Number(e.target.value); };
$('#fit').onclick = () => viewer.fit();
$('#in').onclick = () => viewer.zoom(1.4);
$('#out').onclick = () => viewer.zoom(1 / 1.4);
scrub.oninput = () => { const to = scrub.value / 1000; viewer.pause(); viewer.seek(to); };   // pause() moves the slider back
$('#goto').onsubmit = (e) => {
  e.preventDefault();
  const n = Number($('#gotostep').value);
  if (!Number.isFinite(n) || n < 0) return;
  viewer.pause();
  viewer.toStep(Math.min(n, 5e6));
};
panel.addEventListener('keydown', (e) => {
  if (e.target.matches('input, select, textarea')) return;
  const act = { ' ': playButton, ArrowLeft: $('#back'), ArrowRight: $('#forward') }[e.key];
  if (!act || (e.key === ' ' && e.target.matches('button'))) return;
  e.preventDefault();
  act.onclick(e);
});

// Editing the start.

function edit(on) {
  viewer.editing = on;
  $('#edit').setAttribute('aria-pressed', on);
  panel.classList.toggle('editing', on);
  verdict.hidden = !on;
  if (on) {
    verdict.textContent = 'Click a square to paint it black or white.';
    viewer.pause();
    viewer.fit();
    viewer.toStep(0);
  }
}
$('#edit').onclick = () => {
  const on = !viewer.editing;
  if (!on && viewer.board.edited) viewer.load(current, current.end);
  edit(on);
};
let editing = 0;
viewer.onEdit = async (board) => {
  const mine = ++editing;
  viewer.load(board, 60000);
  verdict.textContent = 'Checking.';
  const answer = await ask('judge', board);
  if (mine !== editing) return;
  verdict.textContent = `${board.black.length} black squares. ${say(answer)}`;
  if (answer.verdict === 'highway') viewer.end = Math.max(12000, Math.round(answer.from * 1.25));
};

const say = (a) => ({
  highway: `Highway from step ${num(a.from ?? 0)}.`,
  spiral: 'Never builds a highway, proved just now in your browser.',
  open: `Undecided after ${num(a.steps ?? 0)} steps: no highway yet, and no spiral of the known kind.`,
  rejected: `The check failed: ${a.why}.`,
  error: `The check stopped with an error: ${a.why}.`,
}[a.verdict]);

// --- details of a board --------------------------------------------------------

for (const button of $$('.board [data-check]')) {
  button.onclick = async () => {
    const id = button.dataset.check, out = button.nextElementSibling;
    out.textContent = 'Checking.';
    const answer = await ask('check', boards.get(id) ?? current, await certificate(id));
    out.textContent = answer.verdict === 'spiral'
      ? `Passed in ${ms(answer.ms)}. ${num(answer.facts.labels)} positions in the pattern fold correctly, and none of the ${num(answer.facts.differ)} leftover squares is ever read.`
      : say(answer);
  };
}
for (const button of $$('[data-copy]')) {
  button.onclick = async () => {
    const said = button.textContent;
    try {
      await navigator.clipboard.writeText($(button.dataset.copy).textContent);
      button.textContent = 'Copied';
    } catch {
      getSelection().selectAllChildren($(button.dataset.copy));
      button.textContent = 'Selected, press copy';
    }
    setTimeout(() => { button.textContent = said; }, 1600);
  };
}

// --- comparison table ------------------------------------------------------------

for (const head of $$('.compare th button')) {
  head.onclick = () => {
    const th = head.closest('th'), body = $('.compare tbody');
    const down = th.getAttribute('aria-sort') === 'ascending';
    for (const other of $$('.compare th')) other.removeAttribute('aria-sort');
    th.setAttribute('aria-sort', down ? 'descending' : 'ascending');
    const value = (row) => {
      const v = row.cells[th.cellIndex].dataset.value;
      return Number.isNaN(Number(v)) ? v : Number(v);
    };
    const rows = [...body.rows].sort((a, b) => {
      const p = value(a), q = value(b);
      return (p > q ? 1 : p < q ? -1 : 0) * (down ? -1 : 1);
    });
    body.append(...rows);
  };
}
$('.compare tbody').addEventListener('click', (e) => {
  const link = e.target.closest('a[data-board]');
  if (!link) return;
  e.preventDefault();
  select(link.dataset.board, { play: !calm(), push: true });
  toBoard();
});

// --- a start for every number --------------------------------------------------------

connect(boards.get('12'), (board, n, steps) => {
  edit(false);
  viewer.load({ ...board, edited: true }, steps + 60000);
  caption({ ...board, id: 'climb', credit: steps ? 'on the way to Peiyuan Cai’s start' : 'Peiyuan Cai' });
  verdict.hidden = false;
  verdict.textContent = steps ? `After ${num(steps)} ${steps === 1 ? 'step' : 'steps'} the ant reaches Cai’s 12 squares, then it spirals forever.` : 'Cai’s 12 squares.';
  toBoard();
  if (!calm()) viewer.play();
});

// --- what is proved ------------------------------------------------------------------

for (const button of $$('.choose button')) {
  button.onclick = () => {
    const how = button.dataset.how;
    for (const b of $$('.choose button')) b.setAttribute('aria-pressed', b === button);
    for (const row of $$('.results tr[data-how]')) row.hidden = Boolean(how) && row.dataset.how !== how;
    for (const body of $$('.results tbody')) body.hidden = ![...body.rows].some((r) => r.dataset.how && !r.hidden);
  };
}

// --- all starts with 10, 11 and 12 squares -------------------------------------------

const lists = {};
for (const box of $$('.thumbs[data-starts]')) box.addEventListener('click', async (e) => {
  const button = e.target.closest('[data-start]');
  if (!button) return;
  const file = box.dataset.starts;
  lists[file] ??= fetch(file).then((r) => r.json());
  const i = Number(button.dataset.start), start = (await lists[file]).starts[i];
  edit(false);
  for (const b of $$('.thumbs button')) b.setAttribute('aria-pressed', b === button);
  viewer.load({ black: start.black, ant: [0, 0], heading: 0, edited: true }, start.settles + 60000);
  verdict.hidden = false;
  verdict.textContent = `Start ${i + 1} by ${start.by}. The pattern sets in at step ${num(start.settles)}.`;
  panel.scrollIntoView({ block: 'start', behavior: calm() ? 'auto' : 'smooth' });
  if (!calm()) viewer.play();
});

// --- the busy ant ----------------------------------------------------------------------

let slow;
$('.busy').onclick = async (e) => {
  const button = e.target.closest('[data-slow]');
  if (!button) return;
  slow ??= fetch('data/busy.json').then((r) => r.json());
  const start = (await slow).starts[Number(button.dataset.slow)], n = start.black.length;
  edit(false);
  viewer.load({ black: start.black, ant: [0, 0], heading: 0, edited: true }, start.steps + 20000);
  $('#shown').replaceChildren(Object.assign(document.createElement('b'), { textContent: `${n} ${n === 1 ? 'square' : 'squares'}` }), ` ${button.nextElementSibling.textContent}`);
  verdict.hidden = false;
  verdict.textContent = `The highway begins at step ${num(start.steps)}.`;
  toBoard();
  if (!calm()) viewer.play();
};

// --- a start that takes long ---------------------------------------------------------

for (const button of $$('[data-watch]')) {
  button.onclick = async () => {
    const d = await fetch(button.dataset.watch).then((r) => r.json());
    const black = [], [left, top] = d.corner;
    d.rows.forEach((r, j) => [...r].forEach((c, i) => { if (c === 'X') black.push([left + i, top - j]); }));
    edit(false);
    viewer.load({ black, ant: d.ant, heading: d.heading, edited: true }, d.T + 20000);
    $('#shown').replaceChildren(Object.assign(document.createElement('b'), { textContent: `${num(black.length)} squares` }), ` ${d.credit}`);
    verdict.hidden = false;
    verdict.textContent = `The highway begins at step ${num(d.T)}.`;
    toBoard();
    if (!calm()) viewer.play();
  };
}

// --- check a board of your own --------------------------------------------------------

function readBoard(text) {
  text = text.replace(/[−–]/g, '-');
  try {
    const d = JSON.parse(text);
    const black = Array.isArray(d) ? d : d.black ?? d.cells ?? d.seed;
    if (Array.isArray(black) && black.every((c) => Array.isArray(c) && c.length === 2)) {
      const h = d.heading ?? d.dir;
      return { black, ant: d.pos ?? d.ant ?? d.start, heading: Number.isInteger(h) ? h & 3 : undefined, T: d.T };
    }
  } catch { /* not JSON */ }
  const rows = text.split('\n').map((r) => r.trimEnd()).filter(Boolean);
  // Board files of Muller and Aether-254: row, column and direction of the ant, then rows of X and .
  const pose = (rows[0] ?? '').trim().split(/\s+/).map(Number);
  if (rows.length > 1 && pose.length === 3 && pose.every(Number.isInteger) && pose[2] >= 0 && pose[2] < 4 && rows.slice(1).every((r) => /^[X.]+$/.test(r))) {
    const [row, column, heading] = pose, black = [];
    rows.slice(1).forEach((r, j) => [...r].forEach((c, i) => { if (c === 'X') black.push([i - column, row - j]); }));
    return { black, ant: [0, 0], heading };
  }
  if (rows.length > 1 && rows.every((r) => /^[xX#█1.·0_ -]+$/.test(r)) && rows.some((r) => /[xX#█]/.test(r))) {
    const black = [];
    rows.forEach((r, j) => [...r].forEach((c, i) => { if (/[xX#█1]/.test(c)) black.push([i, -j]); }));
    return { black };
  }
  const [, count, list] = text.match(/^\s*(\d+)\s*:(.*)$/s) ?? [text, undefined, text];   // 4: 2,2 -3,1 -3,0 -2,-4
  const n = (list.match(/-?\d+/g) ?? []).map(Number);
  if (!n.length || n.length % 2) return null;
  const black = [];
  for (let i = 0; i < n.length; i += 2) black.push([n[i], n[i + 1]]);
  return { black, count: count && Number(count) };
}

const form = $('#try');
form.onsubmit = async (e) => {
  e.preventDefault();
  const out = $('#tried'), text = form.squares.value.trim();
  const got = readBoard(text);
  const tell = (...parts) => out.replaceChildren(...parts);
  if (!got) { tell('Give each black square as two whole numbers, x and y. An odd number of values was found.'); return; }
  const unique = new Map(got.black.map((c) => [String(c), c.map(Number)]));
  const black = [...unique.values()];
  if (got.count && got.count !== black.length) { tell(`The number in front is ${num(got.count)}, but the list has ${num(black.length)} different squares.`); return; }
  if (black.length > 40000 || black.some(([x, y]) => Math.abs(x) > 2000 || Math.abs(y) > 2000)) {
    tell('This page checks up to 40,000 squares, each within 2,000 of the origin.');
    return;
  }
  if (got.ant) { [form.x.value, form.y.value] = got.ant; }
  if (got.heading !== undefined) form.heading.value = got.heading;
  const board = { black, ant: [Number(form.x.value) || 0, Number(form.y.value) || 0], heading: Number(form.heading.value), T: got.T };
  tell('Checking.');
  const answer = await ask('judge', board);
  const line = document.createElement('p');
  line.className = `result ${answer.verdict}`;
  line.textContent = `${black.length} black squares. ${say(answer)}`;
  if (answer.verdict === 'spiral' && black.length < record) line.textContent += ` That is fewer than ${record}, the current record.`;
  const watch = document.createElement('button');
  watch.type = 'button';
  watch.textContent = 'Watch it run';
  watch.onclick = () => {
    viewer.load({ ...board, edited: true }, answer.verdict === 'highway' ? Math.max(12000, Math.min(Math.round(answer.from * 1.25), answer.from + 90000)) : 80000);
    panel.scrollIntoView({ block: 'start', behavior: calm() ? 'auto' : 'smooth' });
    viewer.play();
  };
  const parts = [line, watch];
  if (answer.verdict === 'spiral') {
    const report = document.createElement('a');
    const body = `Ant: (${board.ant.join(', ')}), heading ${HEADINGS[board.heading]}\nBlack squares: ${black.map((c) => `(${c.join(', ')})`).join(' ')}\n\nFound by:\nFirst published at:\n`;
    report.href = `${form.dataset.repo}/issues/new?${new URLSearchParams({ title: `A start with ${black.length} black squares`, body })}`;
    report.textContent = 'Report it on GitHub';
    parts.push(report);
  }
  tell(...parts);
};
$('#fill').onclick = () => {
  form.squares.value = current.black.map((c) => c.join(' ')).join('\n');
  [form.x.value, form.y.value] = current.ant;
  form.heading.value = current.heading;
  form.squares.focus();
};

// --- the proof ---------------------------------------------------------------------------

const folding = new Folding($('#folding'));
const slide = $('#fold');
slide.oninput = () => { folding.amount = slide.value / 100; folding.draw(); };
const foldBoard = boards.get(slide.dataset.board);
new IntersectionObserver(async ([e], seen) => {
  if (!e.isIntersecting) return;
  seen.disconnect();
  folding.load(foldBoard, await certificate(foldBoard.id));
}, { rootMargin: '400px' }).observe($('#folding'));

$('#checkall').onclick = async () => {
  const body = $('#checked');
  body.closest('table').hidden = false;
  body.replaceChildren();
  for (const [id, b] of boards) {
    const answer = await ask('check', b, await certificate(id));
    const f = answer.facts;
    const row = body.insertRow();
    const cells = answer.verdict === 'spiral'
      ? [b.black.length, b.credit, num(f.from), num(f.labels), num(f.read), num(f.differ), `Passed, ${ms(answer.ms)}`]
      : [b.black.length, b.credit, '', '', '', '', say(answer)];
    for (const c of cells) row.insertCell().textContent = c;
  }
};

// --- updates --------------------------------------------------------------------------------

const ago = (iso) => {
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  if (m < 2) return 'just now';
  if (m < 120) return `${m} minutes ago`;
  if (m < 2880) return `${Math.round(m / 60)} hours ago`;
  return `${Math.round(m / 1440)} days ago`;
};
const stamp = (iso) => `${new Date(iso).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC' })} UTC`;

fetch('data/watch.json', { cache: 'no-cache' }).then((r) => r.json()).then((w) => {
  for (const el of $$('.swept')) {
    el.textContent = ago(w.time);
    el.title = stamp(w.time);
  }
  $('#sources').replaceChildren(...w.sources.map((s) => {
    const row = document.createElement('tr');
    const name = row.insertCell(), found = row.insertCell(), state = row.insertCell();
    const a = document.createElement('a');
    a.href = s.url;
    a.textContent = s.name;
    name.append(a);
    found.textContent = s.ok ? num(s.items) : '';
    state.textContent = s.ok ? 'Read' : `Not reached: ${s.error}`;
    row.className = s.ok ? '' : 'missed';
    return row;
  }));
  const fresh = w.leads.filter((l) => l.status === 'new');
  const list = $('#leads');
  if (fresh.length) {
    list.replaceChildren(...fresh.map((l) => {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = l.url;
      a.rel = 'nofollow noopener';
      a.textContent = l.url.replace(/^https?:\/\//, '');
      const note = document.createElement('span');
      note.textContent = l.changed ? `${l.source}, changed ${stamp(l.changed)}, not read again yet` : `${l.source}, seen ${stamp(l.seen)}`;
      li.append(a, note);
      if (l.best && !l.changed) {
        const best = document.createElement('strong');
        best.textContent = `Contains a start with ${l.best} black squares that passes our check.`;
        li.append(best);
      }
      return li;
    }));
    const best = Math.min(...fresh.filter((l) => !l.changed || l.board).map((l) => l.best ?? Infinity));
    if (best < record) {
      const flag = $('#flag');
      flag.hidden = false;
      $('#flagcount').textContent = best;
    }
  }
}).catch(() => {
  for (const el of $$('.swept')) el.textContent = 'time not available';
});

// --- start -----------------------------------------------------------------------------------

const wanted = () => decodeURIComponent(location.hash.slice(1));
function follow() {
  const id = wanted();
  if (boards.has(id)) select(id, { play: !calm() });
  else if (slots.has(Number(id))) go(Number(id), { play: !calm() });
  else return false;
  return true;
}
addEventListener('hashchange', follow);
if (!follow() || !current) select([...boards.keys()][0], { play: !calm() });
if (calm()) viewer.seek(1);
