// The picture behind the proof: fold one double lap back onto the previous one.

import { STEP, Walk } from './ant.js';
import { word } from './fold.js';

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const fold1 = (v, [lo, hi]) => (v < lo ? v + 4 : v >= hi ? v - 4 : v);

export class Folding {
  constructor(canvas) {
    this.canvas = canvas;
    this.amount = 0;
    new ResizeObserver(() => this.draw()).observe(canvas);
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => this.draw());
  }

  load(board, cert) {
    const walk = new Walk(board).run(cert.from);
    const before = new Set(walk.squares().map(String));
    const lap = cert.segments.reduce((s, g) => s + 32 * g.a + g.word.length, 0);
    walk.run(lap);
    this.after = walk.squares();
    // Squares the ant reads in the next double lap.
    let { x, y, heading: h } = walk;
    this.read = new Set();
    for (const { a, k, word: w } of cert.segments) {
      const turns = [...word('RRRLRLLLLRRRRLRLLLLRLRRRRLLLLRLR'.repeat(a + k)), ...word(w)];
      for (const t of turns) {
        this.read.add(`${x},${y}`);
        h = (h + (t ? 3 : 1)) & 3;
        x += STEP[h][0];
        y += STEP[h][1];
      }
    }
    const black = new Set(this.after.map(String));
    this.odd = [];
    this.wrong = new Set();
    for (let j = walk.bottom - 4; j <= walk.top + 4; j++) {
      for (let i = walk.left - 4; i <= walk.right + 4; i++) {
        const was = before.has(`${fold1(i, cert.band_x)},${fold1(j, cert.band_y)}`);
        if (was !== black.has(`${i},${j}`)) {
          this.wrong.add(`${i},${j}`);
          if (was) this.odd.push([i, j]);
        }
      }
    }
    this.bands = [cert.band_x, cert.band_y];
    const read = [...this.read].map((c) => c.split(',').map(Number));
    const xs = read.map((c) => c[0]), ys = read.map((c) => c[1]);
    this.box = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    this.meets = [...this.wrong].filter((c) => this.read.has(c)).length;
    this.draw();
  }

  draw() {
    const { canvas } = this;
    if (!this.after || !canvas.clientWidth) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(canvas.clientWidth * ratio);
    canvas.height = Math.round(canvas.clientHeight * ratio);
    const ctx = canvas.getContext('2d'), W = canvas.width, H = canvas.height;
    const [l, r, b, t] = this.box, [bx, by] = this.bands;
    const s = Math.min(W / (r - l + 3), H / (t - b + 3));
    const X = (x) => W / 2 + (x - (l + r + 1) / 2) * s, Y = (y) => H / 2 - (y - (b + t + 1) / 2) * s;
    const a = this.amount;
    const put = ([x, y], fill) => {
      const u = x + a * (fold1(x, bx) - x), v = y + a * (fold1(y, by) - y);
      ctx.fillStyle = fill;
      const p = Math.round(X(u)), q = Math.round(Y(v + 1));
      ctx.fillRect(p, q, Math.round(X(u + 1)) - p, Math.round(Y(v)) - q);
    };
    ctx.fillStyle = css('--board');
    ctx.fillRect(0, 0, W, H);
    const tint = css('--read'), black = css('--ink-square'), red = css('--ant');
    for (const c of this.read) put(c.split(',').map(Number), tint);
    for (const c of this.after) put(c, this.wrong.has(String(c)) ? red : black);
    ctx.strokeStyle = red;
    ctx.lineWidth = Math.max(1, ratio);
    for (const [x, y] of this.odd) {
      const u = x + a * (fold1(x, bx) - x), v = y + a * (fold1(y, by) - y);
      ctx.strokeRect(X(u) + ratio, Y(v + 1) + ratio, s - 2 * ratio, s - 2 * ratio);
    }
    ctx.strokeStyle = css('--sign');
    ctx.lineWidth = 1.5 * ratio;
    ctx.setLineDash([6 * ratio, 5 * ratio]);
    ctx.beginPath();
    for (const x of [bx[0] , bx[1]]) { ctx.moveTo(X(x), 0); ctx.lineTo(X(x), H); }
    for (const y of [by[0], by[1]]) { ctx.moveTo(0, Y(y)); ctx.lineTo(W, Y(y)); }
    ctx.stroke();
    ctx.setLineDash([]);
  }
}
