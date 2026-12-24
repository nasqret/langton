# Every size from 12 to 741

[Open the table](https://nasqret.github.io/langton/sizes/) · [Download the offline page](https://raw.githubusercontent.com/nasqret/langton/main/sizes/index.html) · [Counts and times](sizes.csv)

**For each integer from 12 through 741 there is a start of Langton’s ant with exactly that many black squares whose turns are not eventually periodic. Erasing any single black square from the chosen start, without moving or turning the ant, gives a highway with period 104.**

These 730 starts are derived from [Peiyuan Cai’s 12-square example](https://github.com/Peiyuan-Cai/langton-ant-spiral-12). They share its future up to a change of place, orientation and time. The table distinguishes them from the [historical discoveries](https://nasqret.github.io/langton/#race), beginning with [Benjamin Gundersen’s 741](https://github.com/404RubberDuck/langton-ant). See also [Cai’s intermediate boards](https://github.com/Peiyuan-Cai/langton-ant-spiral/tree/d658d4b2f5743271069ada8a3cf4618b59ef85aa/records) and [the L-shaped example at 594](https://github.com/SyntaxDavi/langtons-ant-spirals). The [companion index](../data/firsts.json) distinguishes published boards, intermediate search logs, reported counts and starts built to fill gaps. For the four reports at 237, 238, 382 and 740, the construction displayed there has a separate source. The examples below make no claim of priority.

The starting coordinates come from [Peiyuan Cai’s paper](https://hexagonmath.org/2612.06991v1) and [seed file](https://github.com/Peiyuan-Cai/langton-ant-spiral-12/blob/main/seed.json), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The 12-square row preserves those coordinates. Rows 13–741 apply inverse moves, translations and rotations.

The single-deletion property is local. It says nothing about removing two or more squares together, moving the ant or using a different arrangement. In particular it leaves the minimum open.

## All larger sizes

**For every integer $n\ge12$ there is a start with exactly $n$ black squares whose turns are not eventually periodic.** The [illustrated proof and calculator](https://nasqret.github.io/langton/sizes/proof/) explain why the same construction continues without an upper limit. [Replay the theorem in Lean](proof/README.md). The single-deletion result above concerns the 730 selected starts.

## Get a board

Open `index.html` in a browser, expand the table and select any size. Download the board with its certificate or a CSV of its black squares. The page works offline. Clicking a black square selects a deletion to replay. All boards start at the origin facing north, with east and north positive. The ant turns right on white and left on black, flips and steps. Step zero is the first departure.

Run these commands from the repository root with Python 3.9 or later. No extra packages are needed.

```sh
python3 sizes/catalogue.py 13
python3 sizes/catalogue.py 741 > largest.json
python3 sizes/catalogue.py > all.jsonl
python3 sizes/catalogue.py --check --jobs 4
```

Each JSON object has `size`, `back_steps`, `board` and `certificate`. In Python the last two fields can be passed directly to [`fold.check`](../tools/fold.py). The full check reconstructs every board, verifies its fold proof, checks that every initial black square is read, and proves the single-deletion result.

## One inverse step

Write $B_t$ for the complete state obtained by reversing $t$ moves from Cai’s start $B_0$. To undo a move, step back along the current heading. If that square is now black, erase it and turn left. If it is white, paint it black and turn right. This undoes both possible forward moves, including the heading. Thus a forward run from $B_t$ reaches the exact state $B_0$ after $t$ moves.

Count visits to a given population starting with $t=0$. Take the first visit except as follows.

| Number of black squares | Visit used |
|---|---:|
| 97 | second |
| $113+12k$ or $114+12k$ | third |
| $115+12k$ | second |

Here $k$ is a nonnegative integer and the table ends at 741. For example, 13 uses $B_1$, 17 uses $B_7$, 97 uses $B_{603}$ and 741 uses $B_{6131}$. These choices suffice for all the checks below. We make no claim that earlier visits cannot work.

Translate the ant to the origin and rotate the whole state so that it faces north. Apply the same change to the bands in [Cai’s certificate](../data/certificates/12.json), and add $t$ to its starting time. Negating an integer coordinate takes a half-open band $[a,b)$ to $[1-b,1-a)$. The certificate proves the subsequent spiral by induction, with arbitrarily long runs of a fixed wall word followed by a departure from that word. An eventually periodic tail cannot have this property. The checker replays the proof separately for each normalized board.

## Why every larger population occurs

The Lean proof starts the comparison at step 804 using a half-plane. The following independent calculation starts one period earlier using only squares along translated paths. Start a second ordinary ant on the same board at $(0,-1)$ facing south. At every instant it sits one step behind the ant being run backward and faces in the opposite direction. A black square makes both turn left and a white one makes both turn right. After the flip, the second ant steps to the next square to be undone. This proves by induction that the second ant paints precisely the boards of $B_t$.

At time 700 this second ant has 112 black squares. The translation test below verifies a 104-step highway with 58 right and 46 left turns. The population at $700+104k$ is therefore $112+12k$. Each move changes it by exactly one. Starting at 12 and becoming unbounded, it must attain **every integer at least 12**.

Every initial mark on any $B_t$ is read. A mark missed in the first $t$ moves is still black at $B_0$, and each of Cai’s twelve marks is read by step 2977. This argument applies beyond 741. The single-deletion check here is limited to 12 through 741.

## How to check all 274,845 deletions

Suppose one erases the black square $z$ of $B_t$. The changed run agrees with the original until the first read of $z$. If that happens on the way to $B_0$, say in state $B_j$, the changed run has now reached precisely $B_j$ with the square under the ant erased. Otherwise it reaches $B_0$ with one of its twelve marks erased. Thus many separate deletions lead to exactly the same state.

Label the original twelve marks $-1,\ldots,-12$ in increasing lexicographic order of their coordinates. At inverse step $j$ delete the label if the square becomes white, and give it label $j$ if it becomes black. A surviving label identifies exactly the case just described. The 730 boards use [2,534 distinct labels](highways.csv). The Python checker recreates each case and proves it enters a highway. The times in that file are sufficient bounds from the case state, sampled every 10,000 moves.

Here is the finite test. Let $A$ be the board at the proposed start of the highway, $A'$ the board after 104 steps, $d$ the displacement and $F$ the sites read in those steps. Require the same heading and displacement $(\pm2,\pm2)$. Check

$$
A(z)=A'(z+d)\qquad
\text{for all }z\in\bigcup_{k\ge0}(F+kd).
$$

On this set the next block starts with the same colours after translation. It reads the same turns and makes the same flips. The rest of the set after translation is contained in the original set, so induction gives all future blocks. The two boards have finite support. [Python](../tools/ant.py) checks exactly the relevant black squares by grouping points on the same translation line and residue class.

A second implementation [in C++](deletions.cpp) performs **every deletion separately** on the normalized boards. It compares all the translated rays out to the enclosing square of the two finite boards. A repeated word alone never counts as success. The search caps give an error on an unresolved case. The largest certified starting time across these checks is 462,904. [Direct results](direct.csv) give the largest witness time per board, not necessarily the earliest time possible.

```sh
c++ -O3 -std=c++17 sizes/deletions.cpp -o check-deletions
python3 sizes/catalogue.py --emit > boards.in
./check-deletions < boards.in > results.csv
diff sizes/direct.csv results.csv
```

Use `-fopenmp` with GCC to check in parallel. To refresh the offline page after updating the data, run `python3 sizes/refresh.py`. It embeds this repository’s JavaScript checkers and public source links. These are computer-assisted proofs using finite checks and induction. This supplement has no Lean dependency.
