// A plain ant walks from each start. A square is coloured by the lap that visited it last: every r-th lap has the same colour.
const $ = (s, at = document) => at.querySelector(s);
const number = (n) => n.toLocaleString('en-US');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const all = await (await fetch('spirals.json')).json();
const LAPS = [[10, 114, 173], [229, 154, 0], [138, 31, 92]];
const WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six'];

/** One walk. black and lap hold the colour of a square and the lap that visited it last (0: never, else 1, 2, 3). */
class Spiral {
  constructor(data) {
    Object.assign(this, data);
    const start = data.proofs[data.shown], [w, h] = start.size, [x0, y0] = start.corner, R = Math.max(-x0, -y0, x0 + w, y0 + h) + 190, W = 2 * R + 1;      // room for sixty steps of growth
    const bits = Uint8Array.from(atob(start.bits), (c) => c.charCodeAt(0));
    this.wide = W; this.middle = R * W + R; this.start = [];
    for (let n = 0; n < w * h; n++) if (bits[n >> 3] >> (n & 7) & 1) this.start.push((Math.floor(n / w) + y0 + R) * W + (n % w) + x0 + R);
    this.reset();
    const last = this.begins.length - 1;
    this.steps = (last - this.offset) / this.laps;
  }

  reset() {
    const W = this.wide;
    this.black = new Uint8Array(W * W);
    this.lap = new Uint8Array(W * W);
    for (const i of this.start) this.black[i] = 1;
    this.at = this.middle; this.heading = 0; this.time = 0; this.done = 0;
  }

  /** The step at which growth number s is complete; s may be a fraction. */
  when(s) {
    const { begins: b, offset: o, laps: r } = this, k = Math.floor(s), time = (n) => (n <= 0 ? 0 : b[o + r * (n - 1)]);
    return Math.round(time(k) + (s - k) * (s > k ? time(k + 1) - time(k) : 0));
  }

  /** Which lap of its group is running, from 0 */
  running() { const { laps: r } = this; return (((this.done - this.offset - 1) % r) + r) % r; }

  to(time) {
    if (time < this.time) this.reset();
    const { black, lap, begins, wide: W } = this, D = [W, 1, -W, -1];
    let i = this.at, h = this.heading, t = this.time;
    while (t < time) {
      while (this.done < begins.length && begins[this.done] <= t) this.done++;
      const stop = Math.min(time, begins[this.done] ?? time), l = this.running() + 1;
      for (; t < stop; t++) {
        h = (h + (black[i] ? 3 : 1)) & 3;
        black[i] ^= 1; lap[i] = l; i += D[h];
      }
    }
    Object.assign(this, { at: i, heading: h, time: t });
    return this;
  }

  /** The box of all squares up to growth step s, with a margin. Every side moves out by two squares in a step. */
  frame(s) {
    const W = this.wide;
    if (!this.box) {
      const save = [this.black, this.lap, this.at, this.heading, this.time, this.done];
      this.reset(); this.to(this.when(3));
      let x0 = W, x1 = 0, y0 = W, y1 = 0;
      for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) if (this.lap[y * W + x] || this.black[y * W + x]) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      this.box = [x0, x1, y0, y1];
      [this.black, this.lap, this.at, this.heading, this.time, this.done] = save;
    }
    const [x0, x1, y0, y1] = this.box, g = 2 * Math.max(0, s - 3) + 3;
    return [x0 - g, x1 + g, y0 - g, y1 + g];
  }
}

const channel = (css) => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = css; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
let ink;
function colours() {
  const css = getComputedStyle(document.documentElement), board = channel(css.getPropertyValue('--board')), start = channel(css.getPropertyValue('--ink-square'));
  const pack = ([r, g, b]) => (255 << 24 | b << 16 | g << 8 | r) >>> 0, mix = (c, p) => c.map((v, k) => Math.round(v * p + board[k] * (1 - p)));
  ink = { board: pack(board), start: pack(start), dark: LAPS.map(pack), light: LAPS.map((c) => pack(mix(c, 0.3))), ant: css.getPropertyValue('--ant') };
}
colours();

const buffer = document.createElement('canvas');
/** Draws the spiral into the canvas, so that the picture for growth step s fills it. */
function draw(canvas, spiral, s, ant = true) {
  const box = canvas.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1), cw = Math.round(box.width * dpr), ch = Math.round(box.height * dpr);
  if (!cw) return;
  if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
  const [x0, x1, y0, y1] = spiral.frame(s), w = x1 - x0 + 1, h = y1 - y0 + 1, g = canvas.getContext('2d');
  buffer.width = w; buffer.height = h;
  const b = buffer.getContext('2d'), image = b.createImageData(w, h), px = new Uint32Array(image.data.buffer), { black, lap, wide: W } = spiral;
  for (let y = 0; y < h; y++) {
    let i = (y1 - y) * W + x0, o = y * w;
    for (let x = 0; x < w; x++, i++, o++) { const l = lap[i]; px[o] = l ? (black[i] ? ink.dark : ink.light)[l - 1] : black[i] ? ink.start : ink.board; }
  }
  b.putImageData(image, 0, 0);
  const z = Math.min(cw / w, ch / h), dx = (cw - w * z) / 2, dy = (ch - h * z) / 2;
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--board'); g.fillRect(0, 0, cw, ch);
  g.imageSmoothingEnabled = z < 3; g.imageSmoothingQuality = 'high';
  g.drawImage(buffer, dx, dy, w * z, h * z);
  if (ant) {
    const ax = (spiral.at % W) - x0 + 0.5, ay = y1 - Math.floor(spiral.at / W) + 0.5;
    g.beginPath(); g.arc(dx + ax * z, dy + ay * z, Math.max(4.5 * dpr, z * 0.7), 0, 7); g.fillStyle = ink.ant; g.fill();
    g.lineWidth = 1.5 * dpr; g.strokeStyle = '#fff'; g.stroke();
  }
}

/** Play, pause and a slider for growth steps, shared by all spirals in one row. */
class Deck {
  constructor(root, last, show) { Object.assign(this, { root, last, show, s: 0, playing: false }); this.play = $('.go', root); this.scrub = $('input', root); this.said = $('.time', root); this.scrub.max = last;
    this.play.onclick = () => (this.playing ? this.pause() : this.run());
    this.scrub.oninput = () => { this.pause(); this.set(Number(this.scrub.value)); };
  }
  set(s) { this.s = Math.min(this.last, s); this.scrub.value = this.s; cancelAnimationFrame(this.wait); this.wait = requestAnimationFrame(() => this.show(this.s)); }
  label(text) { if (this.said.textContent !== text) this.said.textContent = text; }
  pause() { this.playing = false; cancelAnimationFrame(this.frame); this.face(); }
  face() { this.play.textContent = this.playing ? 'Pause' : 'Play'; this.play.setAttribute('aria-pressed', this.playing); }
  run() {
    if (this.s >= this.last) this.s = 0;
    this.playing = true; this.face(); let before;
    const go = (now) => {
      if (!this.playing) return;
      if (before) this.s = Math.min(this.last, this.s + Math.min(60, now - before) / 1000 * (this.s < 3 ? 0.22 : 0.22 + (this.s - 3) * 0.16));      // the first steps slowly, then faster and faster
      before = now; this.scrub.value = this.s; this.show(this.s);
      if (this.s >= this.last) return this.pause();
      this.frame = requestAnimationFrame(go);
    };
    this.frame = requestAnimationFrame(go);
  }
}

const spirals = Object.fromEntries(all.map((d) => [d.id, d]));
const made = {};
const make = (id) => (made[id] ??= new Spiral(spirals[id]));

// --- the first of each kind, side by side
const SHOWN = 24, row = ['g741', 'g8318', 't25568'].map((id) => ({ spiral: new Spiral(spirals[id]), root: $(`#${id}`) }));
const compare = new Deck($('#compare .deck'), SHOWN, (s) => {
  for (const { spiral, root } of row) {
    draw($('canvas', root), spiral.to(spiral.when(s)), SHOWN);
    const now = spiral.running(), count = Math.floor(s + 1e-9) * spiral.laps;
    [...root.querySelectorAll('.laps li')].forEach((li, k) => li.classList.toggle('on', k === now && s > 0));
    const text = `${number(count)} ${count === 1 ? 'lap' : 'laps'}`, el = $('output', root);
    if (el.textContent !== text) el.textContent = text;
  }
  const k = Math.floor(s + 1e-9);
  compare.label(k ? `Each side moved out ${k} ${k === 1 ? 'time' : 'times'}` : 'The start');
});
if (calm) compare.set(10); else { compare.set(0); compare.run(); }

// --- the collection
const big = $('#large'), bigDeck = new Deck($('.deck', big), 60, (s) => {
  const p = big.spiral; draw($('canvas', big), p.to(p.when(s)), 60 < s ? s : Math.max(s, 12));
  bigDeck.label(`Step ${number(p.time)}`);
});
function open(id) {
  const d = spirals[id]; big.spiral = make(id);
  $('h2', big).textContent = d.title; $('.about', big).textContent = d.look ?? '';
  $('.laps', big).innerHTML = Array.from({ length: d.laps }, (_, k) => `<li class="lap${k + 1}">lap ${k + 1}</li>`).join('');
  $('.starts', big).replaceChildren(...starts(d));
  $('.shown-start', big).textContent = d.starts.length > 1 ? `The picture begins with the ${number(d.starts[d.shown].squares)} squares.` : '';
  big.showModal(); bigDeck.pause(); bigDeck.set(20);
}
big.addEventListener('close', () => bigDeck.pause());
big.addEventListener('click', (e) => { if (e.target === big) big.close(); });
$('.close', big).onclick = () => big.close();

const day = (d) => new Date(`${d}T12:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'long' });
const starts = (d) => d.starts.map((s) => { const li = document.createElement('li'); li.innerHTML = `<b>${number(s.squares)}</b> squares, <a href="${s.link}">${s.by}</a>, ${day(s.when)}`; return li; });
const near = new IntersectionObserver((list) => { for (const e of list) if (e.isIntersecting) { near.unobserve(e.target); const p = make(e.target.dataset.id); draw(e.target, p.to(p.when(20)), 20, false); } }, { rootMargin: '300px' });
for (const d of all) {
  if (d.laps < 2 || d.picture) continue;      // the first spiral with four laps stands in the page as a picture
  const li = document.createElement('li'); li.className = 'card';
  li.innerHTML = `<button aria-label="Open: ${d.title}"><canvas data-id="${d.id}"></canvas></button><h3>${d.title}</h3><p>${d.look}</p><ul class="starts"></ul>`;
  $('.starts', li).append(...starts(d)); $('button', li).onclick = () => open(d.id);
  $(`#kind-${WORDS[d.laps]}`).append(li); near.observe($('canvas', li));
}
const again = () => { colours(); if (!compare.playing) compare.show(compare.s); if (big.open && !bigDeck.playing) bigDeck.show(bigDeck.s); for (const c of document.querySelectorAll('.card canvas')) if (made[c.dataset.id]) { const p = made[c.dataset.id]; if (p !== big.spiral || !big.open) draw(c, p.to(p.when(20)), 20, false); } };
let later; addEventListener('resize', () => { clearTimeout(later); later = setTimeout(again, 120); });
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', again);
