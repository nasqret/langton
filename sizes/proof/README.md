# A spiral at every size from twelve onward

[Illustrated proof and calculator](https://nasqret.github.io/langton/sizes/proof/) · [Lean theorem](Join.lean#L66-L68) · [Examples from 12 to 741](../README.md)

**Theorem.** For every integer $n\ge 12$ there is an initial configuration of exactly $n$ black squares whose Langton ant has a turn sequence that is not eventually periodic.

## Proof

Let $B_0$ be [Peiyuan Cai’s twelve-square start](https://github.com/Peiyuan-Cai/langton-ant-spiral-12). From a state we can undo one move. Step back along the heading. A black square was white before the move, so erase it and undo the right turn by turning left. A white square was black, so paint it black and turn right. Write $B_t$ for the result of $t$ inverse moves. Running forward from $B_t$ for $t$ moves recovers $B_0$, including every colour, the head position and heading.

A second ordinary ant, initially at $(0,-1)$ facing south, produces the same colourings as the inverse walk. It stands one step behind the forward ant, facing the other way. One ordinary move by the second ant flips the square just reached by the inverse move, makes the required turn, and puts it in position for the next inverse move.

The second ant has a [finite translation certificate](Sizes.lean#L29-L40). Between times $804$ and $908$ it moves by $v=(-2,2)$ with unchanged heading. All 104 reads occur in $H=\{(x,y): y-x\ge17\}$. Every $p$ in $H$ has the same colour at time $804$ as $p+v$ at time $908$. This last assertion reduces to matching finite sets of black squares in both directions. The read colours, turns and flips thus agree on corresponding cells. Since $H+v\subseteq H$, the translated block stays in $H$, so the comparison continues by induction forever.

Put $b(t)=|\operatorname{black}(B_t)|$. The same check gives $b(804)=124$ and $b(908)=136$. A white read adds one black square and a black read removes one. These increments repeat with period 104 from time 804 onwards. Hence

$$b(t+104)=b(t)+12\quad(t\ge804),\qquad b(804+104k)=124+12k\quad(k\ge0).$$

The count is unbounded, starts at twelve and changes by one at every step. It visits every integer $n\ge12$. We can choose such a $t$ with $t\le804+104\lceil n/12\rceil$. After $t$ moves from $B_t$ the subsequent turns are precisely Cai’s. Eventual periodicity would pass to that tail, contrary to Cai’s theorem. ∎

## Formal proof

Run `bash check.sh` in this directory with Lean 4.28.0 and `leanchecker`. The script checks the [source hashes](SHA256SUMS), compiles at trust level zero and replays the proof in a fresh kernel. It needs no Mathlib. The dependencies reported for `Langton.InverseSizes.all_sizes_nonperiodic` are `propext`, `Classical.choice` and `Quot.sound`.

* [SizeBase.lean](SizeBase.lean) defines the ant, proves the translation criterion and establishes reversibility.
* [Sizes.lean](Sizes.lean) checks the finite window, counts and exact recovery of the original state.
* [Result.lean](Result.lean) proves the gain, the intermediate value argument and the time bound. `Exact` describes the entire black support by a list of distinct points. The starting head position and heading are existential.
* [Cai.lean](Cai.lean) is [Cai’s proof](https://github.com/Peiyuan-Cai/langton-ant-spiral-12/blob/a4baa035151822c85247b982f154661ea3296f44/lean/Counterexample.lean), adapted upstream from offroad-ant. Only the namespace `Langton` and its qualifications change to `Cai`. Reversing this substitution restores SHA-256 `c4c378b2489e60c9c14b51e90240b46f98f7af11588f2304925f2f69af25b3b0`. See the [Cai](LICENSE-Cai) and [offroad-ant](LICENSE-offroad-ant) MIT notices.
* [Join.lean](Join.lean) identifies the steps in both definitions, proves that the initial states agree, then applies Cai’s nonperiodicity theorem.

The starting pattern comes from [Peiyuan Cai’s paper](https://hexagonmath.org/2612.06991v1) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The witnesses here are time shifts along the same walk. This result leaves the minimum open. The additional single-deletion checks for 730 selected starts belong to the separate [finite supplement](../README.md).

## Using the calculator

The page tests all times before 804 directly. For every $804\le s<908$, it solves $n=b(s)+12k$ for a nonnegative integer $k$ and takes the least time $s+104k$ among these and any earlier solutions. This covers all times. The interface accepts up to 160 decimal digits and offers JSON downloads up to 10,000 squares. The downloads give `size`, `back_steps` and `board`, with `ant` in the original coordinates and `heading` numbered north, east, south, west from zero. The first occurrence may differ from the visit chosen in the finite supplement. The viewer and calculator illustrate the mathematics and are outside the Lean proof.
