// The board on screen: camera, playback, drawing and editing.

import { Walk } from './ant.js';

const POWER = 2.5;      // steps grow like (play time) ^ POWER: slow start, fast finish
const SECONDS = 42;     // one full play at normal speed

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const rgba = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return (255 << 24) | ((n & 255) << 16) | (n & 0xff00) | (n >> 16);
};

export class Viewer {
  constructor(canvas, onChange) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.onChange = onChange;
    this.small = document.createElement('canvas');
    this.middle = document.createElement('canvas');
    this.playing = false;
    this.rate = 1;
    this.follow = true;
    this.editing = false;
    this.visible = true;
    this.readColours();
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
      this.readColours();
      this.draw();
    });
    this.frame = this.frame.bind(this);
    this.resize();
    new ResizeObserver(() => this.resize()).observe(canvas);
    new IntersectionObserver(([e]) => {
      this.visible = e.isIntersecting;
      if (this.visible) this.draw();
    }).observe(canvas);
    this.pointer();
  }

  readColours() {
    this.colours = {
      white: css('--board'), black: css('--ink-square'), fresh: css('--fresh'),
      grid: css('--grid'), ant: css('--ant'), start: css('--start'),
    };
    this.packed = Object.fromEntries(
      Object.entries(this.colours).map(([k, v]) => [k, /^#[0-9a-f]{6}$/i.test(v) ? rgba(v) : 0]));
  }

  resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h || (w === this.w && h === this.h && ratio === this.ratio)) return;
    this.w = w;
    this.h = h;
    this.ratio = ratio;
    this.canvas.width = Math.round(w * ratio);
    this.canvas.height = Math.round(h * ratio);
    if (this.follow) this.camera = null;
    this.draw();
  }

  load(board, end, { at = 0 } = {}) {
    this.board = board;
    this.end = end;
    this.walk = new Walk(board);
    this.box = frame(board);
    this.follow = true;
    this.camera = null;
    this.toStep(at);
  }

  // --- time -----------------------------------------------------------------

  get progress() { return this.head; }

  seek(p) {
    this.head = Math.min(1, Math.max(0, p));
    this.walk.to(Math.round(this.end * this.head ** POWER));
    this.changed();
  }

  toStep(n) {
    const step = Math.max(0, Math.round(n));
    this.walk.to(step);
    this.head = Math.min(1, (step / this.end) ** (1 / POWER));
    this.changed();
  }

  play() {
    if (this.playing) return;
    if (this.head >= 1) this.seek(0);
    this.playing = true;
    this.changed();
  }

  pause() {
    this.playing = false;
    this.changed();
  }

  /** Start the animation loop unless it is running. */
  wake() {
    if (this.awake) return;
    this.awake = true;
    this.last = performance.now();
    requestAnimationFrame(this.frame);
  }

  frame(now) {
    this.awake = false;
    if (!this.walk || !this.w || !this.visible) return;
    const dt = Math.min(0.1, Math.max(0, now - this.last) / 1000);
    if (this.playing) {
      this.head = Math.min(1, this.head + (dt * this.rate) / SECONDS);
      this.walk.to(Math.round(this.end * this.head ** POWER));
      if (this.head >= 1) this.playing = false;
      this.onChange(this);
    }
    const settled = this.steer(dt);
    this.paint();
    if (this.playing || !settled) {
      this.awake = true;
      this.last = now;
      requestAnimationFrame(this.frame);
    }
  }

  changed() {
    if (!this.walk) return;
    this.onChange(this);
    this.draw();
  }

  /** Redraw, letting the camera glide to its place. */
  draw() {
    if (!this.walk || !this.w) return;
    if (!this.camera) {
      this.steer(0);
      this.paint();
    }
    this.wake();
  }

  // --- camera ---------------------------------------------------------------

  target() {
    const { left, right, bottom, top } = this.walk;
    const pad = this.editing ? 5 : 2.5;
    const w = right - left + 1, h = top - bottom + 1;
    return {
      x: (left + right + 1) / 2, y: (bottom + top + 1) / 2,
      scale: Math.min(44, this.w / (w + 2 * pad + w * 0.04), this.h / (h + 2 * pad + h * 0.04)),
    };
  }

  steer(dt) {
    if (!this.follow && this.camera) return true;
    const goal = this.target();
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!this.camera || calm) { this.camera = goal; return true; }
    const c = this.camera, a = 1 - Math.exp(-dt * 7);
    c.x += (goal.x - c.x) * a;
    c.y += (goal.y - c.y) * a;
    c.scale *= (goal.scale / c.scale) ** a;
    if (Math.abs(goal.scale / c.scale - 1) < 0.002 && Math.hypot(goal.x - c.x, goal.y - c.y) * c.scale < 0.5) {
      this.camera = goal;
      return true;
    }
    return false;
  }

  zoom(factor, px = this.w / 2, py = this.h / 2) {
    const c = this.camera;
    const x = c.x + (px - this.w / 2) / c.scale, y = c.y - (py - this.h / 2) / c.scale;
    c.scale = Math.min(80, Math.max(0.8, c.scale * factor));
    c.x = x - (px - this.w / 2) / c.scale;
    c.y = y + (py - this.h / 2) / c.scale;
    this.follow = false;
    this.changed();
  }

  fit() {
    this.follow = true;
    this.changed();
  }

  pointer() {
    const el = this.canvas, down = new Map();
    let moved = 0, spread = 0;
    const place = (e) => {
      const r = el.getBoundingClientRect();
      return [e.clientX - r.left, e.clientY - r.top];
    };
    el.addEventListener('pointerdown', (e) => {
      down.set(e.pointerId, place(e));
      moved = 0;
      if (down.size === 2) {
        const [p, q] = [...down.values()];
        spread = Math.hypot(p[0] - q[0], p[1] - q[1]);
      }
      if (e.pointerType === 'mouse' || down.size === 2) el.setPointerCapture(e.pointerId);
    });
    el.addEventListener('pointermove', (e) => {
      const before = down.get(e.pointerId);
      if (!before || !this.camera) return;
      const now = place(e);
      down.set(e.pointerId, now);
      moved += Math.hypot(now[0] - before[0], now[1] - before[1]);
      if (down.size === 2) {
        const [p, q] = [...down.values()];
        const s = Math.hypot(p[0] - q[0], p[1] - q[1]);
        if (spread) this.zoom(s / spread, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2);
        spread = s;
      } else if (e.pointerType === 'mouse' && moved > 4) {
        this.camera.x -= (now[0] - before[0]) / this.camera.scale;
        this.camera.y += (now[1] - before[1]) / this.camera.scale;
        this.follow = false;
        this.changed();
      }
    });
    const up = (e) => {
      const at = down.get(e.pointerId);
      down.delete(e.pointerId);
      if (e.type === 'pointerup' && at && moved <= 4 && this.editing) this.flip(...place(e));
    };
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('wheel', (e) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      this.zoom(Math.exp(-e.deltaY * 0.01), ...place(e));
    }, { passive: false });
  }

  flip(px, py) {
    const c = this.camera;
    const x = Math.floor(c.x + (px - this.w / 2) / c.scale);
    const y = Math.floor(c.y - (py - this.h / 2) / c.scale);
    const kept = this.board.black.filter(([a, b]) => a !== x || b !== y);
    const black = kept.length < this.board.black.length ? kept : [...kept, [x, y]];
    this.onEdit({ ...this.board, black, edited: true });
  }

  // --- drawing ----------------------------------------------------------------

  paint() {
    const { ctx, walk, camera: c, ratio, colours } = this;
    if (!c) return;
    const W = this.canvas.width, H = this.canvas.height;
    const s = c.scale * ratio;
    const X = (x) => W / 2 + (x - c.x) * s, Y = (y) => H / 2 - (y - c.y) * s;
    const x0 = Math.floor(c.x - W / 2 / s), x1 = Math.ceil(c.x + W / 2 / s);
    const y0 = Math.floor(c.y - H / 2 / s), y1 = Math.ceil(c.y + H / 2 / s);
    const old = walk.time - 16 * Math.sqrt(walk.time);   // older than one circuit
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = colours.white;
    ctx.fillRect(0, 0, W, H);

    if (s >= 11) {
      for (const fresh of [false, true]) {
        ctx.fillStyle = fresh ? colours.fresh : colours.black;
        for (let y = y0; y <= y1; y++) {
          for (let x = x0; x <= x1; x++) {
            const v = walk.at(x, y);
            if (!v || (v > 1 && v - 2 >= old) !== fresh) continue;
            const l = Math.round(X(x)), t = Math.round(Y(y + 1));
            ctx.fillRect(l, t, Math.round(X(x + 1)) - l, Math.round(Y(y)) - t);
          }
        }
      }
      ctx.globalAlpha = Math.min(1, (s / ratio - 5) / 6);
      ctx.fillStyle = colours.grid;
      const line = Math.max(1, Math.round(ratio * 0.75));
      for (let x = x0; x <= x1; x++) ctx.fillRect(Math.round(X(x)), 0, line, H);
      for (let y = y0; y <= y1; y++) ctx.fillRect(0, Math.round(Y(y)), W, line);
      ctx.globalAlpha = 1;
    } else {
      this.bitmap(x0, x1, y0, y1, s, X, Y, old);
    }

    if (this.editing || walk.time > 0) this.outline(X, Y, s);
    this.arrow(X(walk.x + 0.5), Y(walk.y + 0.5), s);
  }

  bitmap(x0, x1, y0, y1, s, X, Y, old) {
    const { ctx, walk, packed, small, middle } = this;
    const l = Math.max(x0, walk.left), r = Math.min(x1, walk.right);
    const b = Math.max(y0, walk.bottom), t = Math.min(y1, walk.top);
    const cols = r - l + 1, rows = t - b + 1;
    if (cols < 1 || rows < 1) return;
    small.width = cols;
    small.height = rows;
    const image = new ImageData(cols, rows), out = new Uint32Array(image.data.buffer);
    for (let j = 0; j < rows; j++) {
      for (let i = 0; i < cols; i++) {
        const v = walk.at(l + i, t - j);
        out[j * cols + i] = !v ? packed.white : v > 1 && v - 2 >= old ? packed.fresh : packed.black;
      }
    }
    small.getContext('2d').putImageData(image, 0, 0);
    const k = Math.max(1, Math.ceil(s));
    middle.width = cols * k;
    middle.height = rows * k;
    const m = middle.getContext('2d');
    m.imageSmoothingEnabled = false;
    m.drawImage(small, 0, 0, cols * k, rows * k);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(middle, X(l), Y(t + 1), cols * s, rows * s);
  }

  outline(X, Y, s) {
    const { ctx, ratio, colours } = this;
    const [l, r, b, t] = this.box;
    const x = X(l) - 2 * ratio, y = Y(t + 1) - 2 * ratio;
    const w = (r - l + 1) * s + 4 * ratio, h = (t - b + 1) * s + 4 * ratio;
    ctx.lineWidth = 2 * ratio;
    ctx.strokeStyle = colours.start;
    ctx.strokeRect(x, y, w, h);
  }

  arrow(x, y, s) {
    const { ctx, ratio, colours, walk } = this;
    const size = Math.max(s * 0.42, 6.5 * ratio);
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate((walk.heading * Math.PI) / 2);
    ctx.beginPath();
    ctx.moveTo(0, -size);
    ctx.lineTo(size * 0.82, size * 0.86);
    ctx.lineTo(0, size * 0.42);
    ctx.lineTo(-size * 0.82, size * 0.86);
    ctx.closePath();
    if (s < 16 * ratio) {
      ctx.lineWidth = 3 * ratio;
      ctx.strokeStyle = colours.white;
      ctx.lineJoin = 'round';
      ctx.stroke();
    }
    ctx.fillStyle = colours.ant;
    ctx.fill();
    ctx.restore();
  }
}

/** A still picture of a walk, drawn like the board on screen. */
export function still(walk, box, width, height) {
  const v = Object.create(Viewer.prototype);
  const canvas = Object.assign(document.createElement('canvas'), { width, height });
  Object.assign(v, {
    canvas, ctx: canvas.getContext('2d'), walk, box, ratio: 2, w: width / 2, h: height / 2, editing: false,
    small: document.createElement('canvas'), middle: document.createElement('canvas'),
  });
  v.readColours();
  v.camera = v.target();
  v.paint();
  return canvas;
}

/** The box around the black squares and the ant: left, right, bottom, top. */
export function frame(board) {
  const xs = board.black.map((c) => c[0]).concat(board.ant[0]);
  const ys = board.black.map((c) => c[1]).concat(board.ant[1]);
  return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
}
