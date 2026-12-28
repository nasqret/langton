# Programs for "Langton's ant with few black squares"

This folder holds the programs behind the article `four.pdf` (Langton's ant with few black squares: surgery on walks and finite certificates). They go through all starts with at most K black squares, case by case, wherever the squares lie, and decide for whole families at once whether Langton's ant ends on the highway.

There are two texts with the same results. `four.pdf` is the full article with all proofs, the tests of the programs and the story of the work. `four-short.pdf` is a formal version of 10 pages: definitions, theorems and proofs in formulas. Its last table says where each statement stands in the full article and in Lean.

**What has been run.** K = 1, 2, 3 and 4 are complete. For K = 4 all 1,024 parts are there, with nothing open, nothing wrong and nothing that is not covered. `runs.json` holds the sums. Another AI agent added up the raw outputs again with a program of its own and got the same sums. What the result rests on: the text of the programs, the C++ and CUDA tools that translated them, and the machines.

**State of review.** Two AI agents tested earlier versions with programs of their own and found mistakes; the article tells which. A third one examined the proof and the final programs, and in the end the outputs of the run. It found no way in which the programs could lose a start for K up to 4, two flaws, but no case in which they lost a start (see below), and gaps in the written proof. These have been closed, one of them by two new lemmas, which two further agents then read. Another agent checked the books of samples with a program of its own. On 27 December 2026 Kenichi Osaki, with the help of an AI assistant, [reported a partial check of their own](https://github.com/nasqret/langton/issues/1#issuecomment-8133279355): the proofs of Sections 3 to 9 read, K = 1 and 2 run in full, samples for K = 3 and 4, and many starts walked by a separate simulator. They found no error. We know of no review of the whole proof by a person yet. The reduction to finitely many cases is proved in Lean for every K, with four restrictions on the rules (folder `lean`); the programs and their run are not formalized.

## The files

| File | What it does |
|---|---|
| `cover.cpp`, `book.h` | goes down the tree of starts and settles whole families of them (version 5). `cover K` alone is a complete check for K = 1, 2, 3. For every node with fewer than K squares `book.h` checks that the cases cover all starts of the family |
| `cover-v4.cpp` | version 4 of the same file. The first stage of the run was made with it. It differs in one condition: version 5 protects at least four values where a gap has no contact. The option PARENTS=1 of version 5 counts the nodes for which this makes a difference |
| `four.cpp`, `lanes.h`, `chip.h` | the first stage for the last level, on a graphics card (NVIDIA, CUDA). Without a card the same text compiles for a processor |
| `rest.cpp`, `starts.h` | the second stage: the difficult cases that `four.cpp` puts aside |
| `highway_depth.py` | the two facts about the steady highway: the ant never goes back by more than 9 values, and a square that is read again was visited at most 116 steps before |
| `complete.cpp`, `ant.h` | a test with a simulator of its own: are all new squares of random starts among the cases? |
| `refuse.py` | makes a version of `cover.cpp` that refuses its rules at random. It may have to split more cases, but it must still cover every start |
| `runs.json` | the sums of all runs |

## Known flaws

The programs are published as they were run. Every output of the run names the SHA-256 values of its sources:

| File | SHA-256 |
|---|---|
| `cover-v4.cpp` (first stage, there under the name `cover.cpp`) | 723db7db1e2df5a4db85636bf77914b9f4e2b299d171d62c37b3e284568c2628 |
| `cover.cpp` (second stage) | 7bd24b01a9e1496c7ff090bfb14e69c8d8556f4faa462006bd0b1578afd6fb11 |
| `book.h` | b378f88611cb78b47815caa9af8175e52b493e8361bab724deb6058ca2f7b40a |
| `four.cpp` | ecf69570f1eb53381bc5fc92b1572dc095df0c20375b39a8460970e060bcfcce |
| `rest.cpp` | a669019750645789955d933a2a5cf496904a667bfac486f99b2d91da6d53a67f |
| `lanes.h` | fc44445075eccc8edaaf061ef7b0e75e6d5e01185e888476e79f7c2997b7f453 |
| `chip.h` | f4c5227a0701b7b3d4e8a75236108e38025847c9e011fa52127e3e40482b3196 |
| `starts.h` | 59580f797bf5f70ce96038769dbfacc06b13f53f5434ee2e84aee258eeb17400 |

The last reading found two flaws. We know of no case in which one of them lost a start for K up to 4.

* `cover.cpp`, in `settle()`: for a gap of a node with fewer than K squares that is changed by equal lists, `gu1[i]` and `gu2[i]` get no value and may be read afterwards. If the compiled program simply uses the two values in the comparisons, the only effect is that more lines may be forbidden than necessary. The language C++ does not promise this, and we have not proved it for the compiled programs. In the two stages for K = 4 the two values are never read before they are set; this was tested for all 134,081 starts where it could happen. Repair: `gu1[i] = us1[i], gu2[i] = us2[i];`.
* The program does not test the forbidden lines along the same axis (article, end of Section 5). For K = 5 and more this test has to be added.

The count of the nodes for which version 4 is not enough was made with `cover.cpp` and the option PARENTS=1. In that copy the line with the version still said "version 4", and any value of PARENTS switched the count on; nothing else was different (SHA-256 43c400c1dc65b9fc...).

## Run it yourself

One and two black squares, a minute on a laptop:

    c++ -std=c++20 -O3 -march=native -pthread -o cover cover.cpp
    THREADS=8 TEST=1 ./cover 1
    THREADS=8 TEST=1 ./cover 2

The summary line of every run must contain `wrong 0` and `open 0`, and the word `WRONG` in capital letters must not stand anywhere in the output. "wrong" counts comparisons that failed: walks of longer and shorter starts are put together from pieces, as the rules say, and compared with a direct walk step by step. "open" counts families that no rule could settle. The line that begins with `GUARD` (for `four` and `rest` with `books` or `GUARD` in it) must contain `NOT COVERED 0`: every start of a family is in one of its cases. All three must be 0.

Three black squares, 40 minutes on 96 processor cores:

    THREADS=96 TEST=10000 ./cover 3

or some minutes on one graphics card:

    nvcc -O3 -std=c++20 -arch=native -maxrregcount=168 -x cu four.cpp -o four
    nvcc -O3 -std=c++20 -arch=native -maxrregcount=168 -DBOARD=2048 -DPLANE=32768 -x cu rest.cpp -o rest
    THREADS=16 OLD=aside.3 PLACES=1 LANETEST=1000000 TEST=20000 ./four 3
    THREADS=16 FAR=4000 TEST=100 FINTEST=20000 ./rest 3 aside.3

Four black squares, for every PART from 0 to 1023:

    THREADS=16 OLD=aside.$PART PLACES=1 LANETEST=1000000 TEST=20000 ./four 4 40 $PART 1024
    THREADS=16 FAR=4000 TEST=100 FINTEST=20000 ./rest 4 aside.$PART

Both programs include `cover.cpp`, that is version 5. To repeat our run exactly, build `four` in a folder of its own in which `cover-v4.cpp` has the name `cover.cpp`. We did 284 of the 1,024 parts four at a time (`./four 4 40 P 256`). The numbers of walks and steps differ a little from run to run, because cards and processors share the work as it comes. A part is complete if the last line of both programs ends with `, everything` (and not with `NOT EVERYTHING`), if the word `WRONG` stands nowhere, if `rest` has done as many cases as `four` has put aside, and if both say `wrong 0`, `open 0` and `NOT COVERED 0`. In the line of `four` that begins with `part`, the last number of starts must be 0, and the one before it must be the sum of the numbers behind `parents with 0, 1, ... gaps`. `rest` must not print a line about `single starts that never meet one of their squares`. (Otherwise a start has been left out without another message; `cover` prints nothing about this.) All parts must print the same fingerprint of the list of starts. No case is ever repeated from printed lines.

Without a card, `rest` compiles for processors, and with `CHIP=0` it settles the same cases. The number of steps is then larger: in a slow walk, a start with no gap left is walked for M + 1 more periods (41 for M = 40) once the highway is found, and a card stops earlier. Without `CHIP=0` a processor does what the card would do. The walks made for `TEST` and `FINTEST` are counted, too.

    c++ -std=c++20 -O3 -march=native -w -pthread -DPLANE=32768 -o rest rest.cpp
    CHIP=0 FAR=4000 THREADS=50 TEST=100 ./rest 4 aside.$PART

## What is not in this folder

A reader can repeat the run and the tests below, but not everything that the article mentions. Missing are:

* the outputs of the 1,024 parts, the lists of cases that the first program put aside, and the scripts that compared and added them. `runs.json` holds the sums only;
* the test programs of the referees, their random samples, the earlier versions with mistakes, and the copies of the programs with extra counters (three conditions named after Theorem C);
* the programs for the numbers 68, 170 and 288 in Section 10;
* the lists and commands for Proposition 13.1 and for the starts with five squares among the first 700. 77 of the starts with ten squares used there are not published yet;
* the Lean proof on the squares (-10, 5), (-6, 10), (-2, 1) and any fourth one, which the article calls "not published yet".

If you want to check something that needs one of these files, ask in the open thread of the repository.

## Test the bookkeeping

`complete.cpp` takes random nodes of the tree and random lengths of their gaps, walks these starts with the simulator in `ant.h`, which shares nothing with the programs, and looks up every new square: is it in one of the cases? The answer "NOT COVERED" must be 0.

    c++ -std=c++20 -O3 -march=native -w -pthread -o test complete.cpp
    ./test leaves 3 60 1 1          60 seconds, seed 1, nodes with at least one gap, three black squares
    ./test deep 4 60 1 2            the same for the last level of four black squares, nodes with at least two gaps

With `-DCHIP` the logic of the graphics card is tested, run by the processor. With the refusing version the cases become more, but none may be lost:

    python3 refuse.py
    c++ -std=c++20 -O3 -march=native -w -pthread -DCOVER='"cover_refuse.cpp"' -o test_refuse complete.cpp
    ./test_refuse leaves 3 60 1 1
