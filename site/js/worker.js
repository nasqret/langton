// Proof checks run here so that the page never freezes.
import { check, judge, Rejected } from './fold.js';

self.onmessage = ({ data: { id, task, board, cert } }) => {
  const start = performance.now();
  let answer;
  try {
    answer = task === 'check' ? { verdict: 'spiral', facts: check(board, cert) } : judge(board);
  } catch (e) {
    answer = { verdict: e instanceof Rejected ? 'rejected' : 'error', why: e.message };
  }
  answer.ms = performance.now() - start;
  self.postMessage({ id, answer });
};
