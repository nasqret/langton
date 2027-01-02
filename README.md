# Langton's ant without a highway

**Dashboard: https://nasqret.github.io/langton/**

Langton's ant turns right on a white square and left on a black one, flips the
square and steps forward. From almost every start people have tried it ends up
building a "highway", a pattern that repeats every 104 steps. On 16 December 2026
**Benjamin Gundersen** found the first finite start from which it never does, with
741 black squares ([paper](https://hexagonmath.org/abs/2612.04270v1),
[code and Lean proof](https://github.com/404RubberDuck/langton-ant)).

This repository collects that start and every published one with fewer than 100
black squares, with credits, pictures, animations and links, and checks each one.

| Black squares | Found by | Published (UTC) |
|---:|---|---|
| 9 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#9) | 2026-12-26 02:27 |
| 9 | [Henrique Balieiro](https://github.com/henriquebalieiro/langton-ant-10-squares) | 2026-12-26 03:22 |
| 9 | [Henrique Balieiro](https://github.com/henriquebalieiro/langton-ant-10-squares) | 2026-12-26 03:38 |
| 9 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#9d) | 2026-12-26 20:40 |
| 9 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#9e) | 2026-12-26 20:40 |
| 9 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#9f) | 2026-12-26 20:40 |
| 9 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#9g) | 2026-12-26 20:40 |
| 10 | [offroad-ant](https://github.com/gtjmpaamgdgtpdj/langton-ant-97#ten-black-squares) | 2026-12-25 10:31 |
| 10 | [offroad-ant](https://github.com/gtjmpaamgdgtpdj/langton-ant-97#ten-black-squares) | 2026-12-25 10:31 |
| 10 | [Henrique Balieiro](https://github.com/henriquebalieiro/langton-ant-10-squares) | 2026-12-25 18:44 |
| 10 | [Henrique Balieiro](https://github.com/henriquebalieiro/langton-ant-10-squares) | 2026-12-25 22:16 |
| 11 | [offroad-ant](https://github.com/gtjmpaamgdgtpdj/langton-ant-97#ten-black-squares) | 2026-12-25 10:31 |
| 12 | [Peiyuan Cai](https://github.com/Peiyuan-Cai/langton-ant-spiral-12) | 2026-12-24 03:06 |
| 12 | [offroad-ant](https://github.com/gtjmpaamgdgtpdj/langton-ant-97) | 2026-12-24 09:35 |
| 14 | [Peiyuan Cai](https://github.com/Peiyuan-Cai/langton-ant-spiral-12#how-we-got-from-fourteen-to-twelve) | 2026-12-24 03:06 |
| 15 | [Not a chance and a friend](https://x.com/aa12312412516/status/2135832678465520070) | 2026-12-23 20:13 |
| 16 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#16) | 2026-12-24 12:39 |
| 18 | [Bartosz Naskręcki](https://hexagonmath.org/abs/2612.06705v1) | 2026-12-23 19:38 |
| 18 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#18b) | 2026-12-26 20:40 |
| 18 | [Bartosz Naskręcki](https://nasqret.github.io/langton/#18c) | 2026-12-29 18:53 |
| 19 | [blueprint202609](https://github.com/blueprint202609/langton-ant-19) | 2026-12-24 07:48 |
| 97 | [offroad-ant](https://github.com/gtjmpaamgdgtpdj/langton-ant-97) | 2026-12-23 11:48 |
| 741 | [Benjamin Gundersen](https://github.com/404RubberDuck/langton-ant) | 2026-12-16 23:47 |

## Every number from 9 up works

**Theorem.** For every whole number n ≥ 9 there is a start with exactly n black
squares from which the turns of the ant never become periodic. In particular, the
ant never builds a highway.

Run Peiyuan Cai's 12 squares backwards. Each step changes the number of black
squares by one, and in the long run every 104 steps leave 12 more. So the number
passes through every value from 12 up, and from each of these boards the ant walks
back to Cai's start and spirals forever. For 11 and 10 squares offroad-ant has found
starts, and a search for this page one with 9. The part from 12 up was proved by Bartosz Naskręcki with OpenAI's
Codex and checked in Lean 4
([statement and picture](https://nasqret.github.io/langton/#every),
[full proof with its Lean files](https://nasqret.github.io/langton/sizes/proof/)).
The Lean library below proves the whole theorem.

## A Lean library on the ant

The folder [`lean`](lean) holds **LangtonAnt**, a library on top of Mathlib with
definitions, facts and complete proofs that you can use in your own Lean project.
[Its reading page](https://nasqret.github.io/langton/lean/) shows every result in plain
mathematics beside the Lean code. Contributions are welcome, but they are accepted only
after a thorough review ([what it looks at](lean/CONTRIBUTING.md)).

## What is proved, what is open

* [What is proved](https://nasqret.github.io/langton/#proved) lists the results of
  everybody who works on the ant, chapter by chapter, with sources, and says how
  each proof was checked: in Lean, by a program, or on paper.
* [What is open](https://nasqret.github.io/langton/#open) lists the open questions,
  what is known about each and what would settle it.

Both lists are plain files, `data/results.json` and `data/open.json`. An entry with
`under` belongs to the main result with that `id`. If your result or your question is missing, please write in the
[open thread](https://github.com/nasqret/langton/issues/1).

## A start for every number

[The first start for each number of squares](https://nasqret.github.io/langton/#first)
has one place for every number from 0 to 741. Zero to four black squares always
lead to the highway. From 9 on every place is taken, by the first start published
with exactly that number or, where we found none, by one we built. Each of those
is the smallest board on its whole walk, and each of its squares is needed.
**The places from 5 to 8 are free.** Find a start for one of them, or an earlier
one for any other place, and it goes to you: please
[open an issue](https://github.com/nasqret/langton/issues/new).

A single walk can also pass through every number.
[Every size from 12 to 741](https://nasqret.github.io/langton/sizes/) runs Peiyuan
Cai's 12 squares backwards and picks a board for each number. Erasing any one
black square of it brings the highway back
([construction and independent checks](sizes/README.md)).

## Talk to us

Everybody who works on the ant, or would like to, is welcome in the
[open thread](https://github.com/nasqret/langton/issues/1): starts, proofs, ideas,
corrections, questions.

## What is here

| Path | Contents |
|---|---|
| `data/boards.json` | the starts: coordinates, the ant, credits, sources |
| `data/certificates/` | the finite check for each start, as JSON |
| `data/firsts.json` | the first start for each number of squares, with its source and its check |
| `sizes/` | every size on the walk of the 12-square start, with proofs |
| `data/results.json`, `data/open.json` | what is proved, by whom and how it was checked; what is open |
| `data/delay.json` | a start by eve-beta that holds off the highway for 113,334,332 steps, as a drawing |
| `data/race.json`, `people.json`, `links.json` | the timeline, the people, further links |
| `data/leads.json` | pages found by the web sweep |
| `site/spirals/` | the [gallery of spirals](https://nasqret.github.io/langton/spirals/) that need two to nine laps to grow: the starts, and a program that proves that they grow for ever |
| `ask-lean/` | the proof in Lean for the page [The ant divides by three](https://nasqret.github.io/langton/ask/), Apache 2.0 |
| `lean/` | the Lean library with its reading page, under the Apache 2.0 licence |
| `few-squares/` | every start with at most four black squares ends on the highway: article, programs, tests |
| `tools/fold.py` | the checking program (Python, standard library only) |
| `tools/highway.py` | proves that a start ends on the highway, from a file in the [common format](https://github.com/oliverboersma/langtons-ant-4x4/blob/main/certificates/FORMAT.md) |
| `tools/walls.py` | twelve walls that the ant can rebuild lap after lap, six of them by Aether-254, and a check |
| `site/js/fold.js` | the same check, written again for the browser |
| `tools/busy.cpp` | counts the busy ant for small boxes (one file, no graphics card) |
| `tools/busy-count/` | counts the busy ant on a graphics card, with complete tables up to (4, 20) and (5, 10) and two checking programs |
| `tools/needed.cpp` | takes away one square at a time and looks for the highway |
| `tools/watch.py` | the web sweep |
| `tools/build.py` | builds the site |
| `tools/render.py` | draws the pictures and films |

## Check it yourself

```
python3 tests/test_fold.py       every start passes, damaged ones are refused
python3 tests/test_firsts.py     the same for the start of every number
python3 tests/test_highway.py    true certificates for highways pass, false ones are refused
python3 tests/test_walls.py      the twelve walls are rebuilt in every lap
python3 tests/test_spirals.py    the starts of the gallery are complete, and the smaller ones grow for ever
node tests/agree.mjs             the browser program agrees with the Python program
node tests/firsts.mjs            and does so for every number
python3 tests/test_lists.py      the lists are complete, and the walk backwards meets every number
node tests/climb.mjs             so does the one in the browser
python3 sizes/catalogue.py --check --jobs 4      every size on one walk
python3 tools/build.py           writes the site to build/public
```

To check a start of your own, paste its coordinates into
[Check a start](https://nasqret.github.io/langton/#try) on the dashboard.

## Updates

Every two hours a GitHub workflow reads GitHub, Hexagon, aiXiv, Wolfram
Community, arXiv, Zenodo, Hacker News, MathOverflow and Mathematics Stack
Exchange. If it finds coordinates it runs the check on them. A lead appears on
the dashboard at once and joins the list after a person has read the source.
Posts on X cannot be read this way.

Found a smaller start, or a mistake? Please
[open an issue](https://github.com/nasqret/langton/issues/new) with the
coordinates, the finder's name and a link.

## Credits and licence

Each start belongs to the people who found it. They are named in
`data/boards.json` and on the dashboard. The code and the pictures drawn here
are free to use under the [BSD Zero Clause License](LICENSE). The Lean library in
`lean/` has its own licence, Apache 2.0.

Kept by Bartosz Naskręcki, built with [Claude Code](https://claude.com/claude-code).
