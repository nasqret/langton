// Langton's ant. White square: turn right. Black square: turn left.
// Then flip the square and step forward. x grows to the east, y to the north.

export const STEP = [[0, 1], [1, 0], [0, -1], [-1, 0]];
export const HEADINGS = ['north', 'east', 'south', 'west'];

/** One walk. cells holds 0 for white, 1 for a black starting square and
    s + 2 for a square painted black at step s. */
export class Walk {
  constructor(board) {
    this.board = board;
    let r = 96;
    for (const [x, y] of [...board.black, board.ant]) r = Math.max(r, Math.abs(x) + 8, Math.abs(y) + 8);
    this.radius = r;
    this.reset();
  }

  reset() {
    const r = this.radius, w = 2 * r + 1;
    this.width = w;
    if (!this.cells || this.cells.length !== w * w) this.cells = new Int32Array(w * w);
    else this.cells.fill(0);
    [this.x, this.y] = this.board.ant;
    this.heading = this.board.heading;
    this.time = 0;
    this.black = 0;
    this.left = this.right = this.x;
    this.bottom = this.top = this.y;
    for (const [x, y] of this.board.black) {
      const i = (y + r) * w + x + r;
      if (!this.cells[i]) this.black++;
      this.cells[i] = 1;
      this.touch(x, y);
    }
  }

  touch(x, y) {
    if (x < this.left) this.left = x;
    if (x > this.right) this.right = x;
    if (y < this.bottom) this.bottom = y;
    if (y > this.top) this.top = y;
  }

  at(x, y) {
    const r = this.radius;
    if (Math.abs(x) > r || Math.abs(y) > r) return 0;
    return this.cells[(y + r) * this.width + x + r];
  }

  /** All black squares as [x, y]. */
  squares() {
    const out = [];
    for (let y = this.bottom; y <= this.top; y++) {
      for (let x = this.left; x <= this.right; x++) if (this.at(x, y)) out.push([x, y]);
    }
    return out;
  }

  grow() {
    const r = this.radius, w = this.width, old = this.cells;
    const R = 2 * r, W = 2 * R + 1, cells = new Int32Array(W * W);
    for (let j = 0; j < w; j++) cells.set(old.subarray(j * w, (j + 1) * w), (j + R - r) * W + R - r);
    this.radius = R;
    this.width = W;
    this.cells = cells;
  }

  /** Advance n steps. If turns is given, record 1 for left and 0 for right. */
  run(n, turns, offset = 0) {
    let { x, y, heading: h, time: t, black, left, right, bottom, top } = this;
    let r = this.radius, w = this.width, cells = this.cells;
    for (let k = 0; k < n; k++, t++) {
      if (x <= -r || x >= r || y <= -r || y >= r) {
        this.grow();
        r = this.radius; w = this.width; cells = this.cells;
      }
      const i = (y + r) * w + x + r;
      if (cells[i]) {
        cells[i] = 0; black--; h = (h + 3) & 3;
        if (turns) turns[offset + k] = 1;
      } else {
        cells[i] = t + 2; black++; h = (h + 1) & 3;
        if (turns) turns[offset + k] = 0;
      }
      if (x < left) left = x; else if (x > right) right = x;
      if (y < bottom) bottom = y; else if (y > top) top = y;
      if (h === 0) y++; else if (h === 1) x++; else if (h === 2) y--; else x--;
    }
    Object.assign(this, { x, y, heading: h, time: t, black, left, right, bottom, top });
    return this;
  }

  /** Go to any step, forwards or backwards. */
  to(step) {
    if (step < this.time) this.reset();
    return this.run(step - this.time);
  }
}
