// The picture for the theorem: going back from Cai's start the browser finds a board
// for every number from 12 to 741, and from each of them the ant returns to his start.

import { readFileSync } from 'node:fs';
import { Climb } from '../site/js/climb.js';
import { Walk } from '../site/js/ant.js';

const { boards } = JSON.parse(readFileSync(new URL('../data/boards.json', import.meta.url)));
const base = boards.find((b) => b.id === '12');
const key = (squares) => JSON.stringify(squares.map(([x, y]) => [x, y]).sort((a, b) => a[0] - b[0] || a[1] - b[1]));
const climb = new Climb(base);
let before = -1;
for (let n = 12; n <= 741; n++) {
  const steps = climb.steps(n), board = climb.board(n);
  if (board.black.length !== n || steps <= before) throw new Error(`wrong board for ${n}`);
  before = steps;
  const walk = new Walk(board).run(steps);
  if (key(walk.squares()) !== key(base.black) || walk.x !== base.ant[0] || walk.y !== base.ant[1] || walk.heading !== base.heading) {
    throw new Error(`the board for ${n} does not lead back`);
  }
}
console.log(`730 boards found on the way back, each leads to Cai's start again. 741 squares: ${before} steps.`);
