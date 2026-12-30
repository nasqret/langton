# The ant divides by three, in Lean

This is the proof for the page [The ant divides by three](https://nasqret.github.io/langton/ask/).

Langton's ant turns right on a white square and left on a black one, changes the colour of the square and goes one
square ahead. At time 0 it stands on (0, 0) and faces north. East and north are positive.

Take a binary word w with n ≥ 1 digits, the most significant one first. Zeros in front are allowed. The start `binary w`
has 5n + 3 black squares, and from it the ant always reaches the highway. In 104 steps it then moves by (2, 2), (−2, 2) or
(2, −2) if the number leaves the remainder 0, 1 or 2 when divided by three.

## Where to look

* [`AntQuestions/Statements.lean`](AntQuestions/Statements.lean): the squares and the exact statement `RemainderClaim`. Read
  this file first. The ant itself is defined in [`Basic.lean`](../lean/LangtonAnt/Basic.lean) of the library LangtonAnt.
* [`AntQuestions.lean`](AntQuestions.lean): the theorem `remainder`.
* [`Axioms.md`](Axioms.md): the axioms used by each of the 57 public theorems. There are no others than `propext`,
  `Classical.choice` and `Quot.sound`.

Lean's kernel checks a fixed list of finite walks. Induction extends them to words of any length.

## Checking the proof

The folder uses the library in `../lean`, so clone the whole repository. Then, in this folder:

```sh
lake exe cache get
lake build
```

With Mathlib from the cache, a clean build took 50 seconds with four threads. The highest total that we saw was about 11 GB,
with shared pages counted once for each process, and the largest process used about 4 GB.

## Credit

The squares were found, and the proof written, by AI agents (Claude Code and OpenAI Codex) in a project of Bartosz
Naskręcki. Lean has checked the proof. No person has reviewed it yet.

Earlier work: Anahí Gajardo, Andrés Moreira and Eric Goles built [logical circuits for the ant](https://arxiv.org/abs/nlin/0306022)
(2002). Hao Ke chained collisions of a highway with single black squares
([paper](https://www.kehao.me/papers/langtons-ant-four-cell-port/paper-v0.2.1-reading-20261101.pdf), 2026).

Licence: Apache 2.0.
