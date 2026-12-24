// A start for every number: the walk backwards from one start passes through all of them.

import { STEP, Walk } from './ant.js';
import { frame, still } from './viewer.js';

/** Undo the steps of a start. An ordinary ant that begins one square behind and
    faces the other way does it: its boards are the earlier boards. */
export class Climb {
  constructor(board) {
    const [dx, dy] = STEP[board.heading];
    this.behind = { black: board.black, ant: [board.ant[0] - dx, board.ant[1] - dy], heading: (board.heading + 2) & 3 };
    this.walk = new Walk(this.behind);
    this.times = new Map([[this.walk.black, 0]]);
  }

  /** How many steps before the start there are n black squares for the first time. */
  steps(n) {
    const { walk, times } = this;
    while (!times.has(n)) {
      walk.run(1);
      if (!times.has(walk.black)) times.set(walk.black, walk.time);
    }
    return times.get(n);
  }

  /** The board with n black squares, and the ant on it, ready to walk forwards. */
  board(n) {
    const walk = new Walk(this.behind).to(this.steps(n));
    const [dx, dy] = STEP[walk.heading];
    return { black: walk.squares(), ant: [walk.x - dx, walk.y - dy], heading: (walk.heading + 2) & 3 };
  }
}

/** The slider, the mark on the line and the small board. */
export function connect(start, watch) {
  const $ = (id) => document.getElementById(id);
  const [left, top, wide, high, back, highest] = $('climb').dataset.plot.split(' ').map(Number);
  const climb = new Climb(start), slider = $('climbto'), mark = $('climbed');
  const show = () => {
    const n = Number(slider.value), steps = climb.steps(n), board = climb.board(n);
    const x = left + (wide * steps) / back, y = top + high * (1 - n / highest);
    mark.setAttribute('transform', `translate(${x} ${y})`);
    mark.firstElementChild.setAttribute('d', `M0 0V${top + high - y}`);
    mark.removeAttribute('hidden');
    $('climbboard').replaceChildren(still(new Walk(board), frame(board), 440, 330));
    const words = document.createElement('b');
    words.textContent = `${n} black squares`;
    $('climbsaid').replaceChildren(words, steps ? `, ${steps.toLocaleString('en-GB')} ${steps === 1 ? 'step' : 'steps'} before Cai’s start.` : ', Cai’s start itself.');
    slider.setAttribute('aria-valuetext', `${n} black squares`);
  };
  slider.oninput = show;
  $('climbgo').onclick = () => {
    const n = Number(slider.value);
    watch(climb.board(n), n, climb.steps(n));
  };
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', show);
  show();
}
