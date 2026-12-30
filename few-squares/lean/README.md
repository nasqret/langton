# Surgery for Langton's ant

Lean 4 proofs of the lemmas behind a computer-assisted proof that Langton's ant ends on the highway from every
start with at most four black squares. The lemmas let one finite walk speak for infinitely many starts. The
computation itself is **not** formalized, and no theorem here says that all starts with four squares are done.

The main theorem outside of `Challenge.lean` is `Certified.highway` in `AntSurgery/Sheets.lean`, a form of Theorem B
(Theorem B (`thm:B`)): if a finite list of nodes fulfils the structure `Certified K`, the ant ends on the highway from every start
with at most `K` black squares. `Certified K` asks only for finitely many steps and finitely many points. No list in this
package is shown to fulfil it. For `K` = 1 Aether-254 has published one on 30 December 2026. The section "Theorem B" below says what is weaker than in the article.

The names `lem:…` are the labels in the source of the article, so that this file does not depend on its numbers.

## In `Challenge.lean`

| article | Lean | what it says |
|---|---|---|
| the highway | `reference_period`, `reference_moves` | the highway of the empty grid repeats after 104 steps, moved by (-2, -2) |
| after Lemma 2.2 (`lem:tree`) | `tree_highway` | it is enough to look at starts whose squares are visited one after the other |
| Lemma 3.1 (`lem:strip`) (3) | `strip_along` | between two lines with equal finite crossing lists an empty strip can be taken out or repeated |
| Lemma 4.3 (`lem:clean`) | `clean` | lines that are crossed only on highways have equal lists |
| Lemma 6.2 (`lem:retreat`) | `retreat` | equal lists, visit by visit, count the same number of crossings at a new square |
| Lemma 6.4 (`lem:fair`) | `fair_start`, `close_has`, `fair_close`, `fair_longer` | closing or lengthening the gaps of a node with common limits |
| Lemma 7.1 (`lem:box`) | `box` | finitely many points decide whether one family lies in the union of others |
| Lemma 8.1 (`lem:end`) | `ending` | three periods of the highway far out are enough for ever |

## Article and Lean, statement by statement

*Same*: the Lean theorem says what the article says, or more. *Weaker*: it says less, and the last column says what is
missing. *Internal*: proved, but the theorem is not public. *Same\**: the same up to one step at the end of a passage,
see "Clean values" below. All theorems speak of starts with the ant on (0, 0), facing north. Two signs `s, t` choose
the axis and its direction, and the ant starts below the strip in this direction.

| article | Lean theorem | file | | difference |
|---|---|---|---|---|
| Lemma 2.2 (`lem:tree`), first sentence | `tree` | `Tree` | same | |
| Lemma 2.2 (`lem:tree`), second sentence | – | | missing | that the walk from `P` with `q` visits the squares of `P` and then `q` is not stated |
| after Lemma 2.2 (`lem:tree`) | `visits`, `tree_all`, `tree_highway` | `Tree` | same | |
| Lemma 3.1 (`lem:strip`) (1), pieces in L and R | `good_of_lists` | `Contact` | same | the steps in L and in R, in their order |
| Lemma 3.1 (`lem:strip`) (1), pieces in the copies | `match_copies` | `Fresh` | weaker, internal | how often each square is visited in each copy, not the order of these steps |
| Lemma 3.1 (`lem:strip`) (1), the m + 1 lines get the list | – | | missing | |
| Lemma 3.1 (`lem:strip`) (1), every other line keeps its list | `lists_below` | `Fresh` | weaker | for lines below the strip, and only: two such lines with equal finite lists have equal finite lists again. Lines above are treated inside of `many` |
| Lemma 3.1 (`lem:strip`) (2) | `good_with_strip` | `Contact` | same | and for the lowest copy and L together |
| Lemma 3.1 (`lem:strip`) (3) | `strip_along` | `Sides` | same | for the second sentence, the highway. That the walk ends with the last piece, moved, is internal (`Match`) |
| Lemma 3.2 (`lem:count`) | `match_copies`, `complete_copies`, `order_kept` | `Fresh`, `Cross` | same, internal | in the form in which it is used |
| Lemma 4.2 (`lem:passages`) | – | | missing | not needed: the files speak of the 104 steps before and after a step and not of passages |
| Lemma 4.3 (`lem:clean`) | `clean`, `same_of_repeats` | `CleanZone`, `Zones` | same | `clean` for the axis x + y; infinite lists agree in their first m entries, for every m. `same_of_repeats` for both axes, but see the next row and "Clean values" below |
| Lemma 4.4 (`lem:ends`) | `same_of_repeats` | `Zones` | weaker in two points | the line `w` must be crossed finitely often, and see "Clean values" below. More: the turns of the highway are not needed, only the period 104 and the shift |
| Lemma 4.5 (`lem:cleanorder`) (1) | `even_of_clean` | `Zones` | same* | also for lines that are crossed for ever |
| Lemma 4.5 (`lem:cleanorder`) (2) | `ordered_of_clean` with `lists_across` | `Zones`, `Cross` | weaker | for the steps that cross a line of the other axis which no step on the zone crosses, not for all steps outside of the zone |
| Lemma 4.6 (`lem:child`) | `clean_child`, `even_child` | `Child` | same* | for any two walks that agree before a step |
| Lemma 4.8 (`lem:contact`) | `contact_above`, `contact_below`, `contact_highway`, `no_contact` | `Contact`, `NoContact` | same | the first three for a last walk off the strip; `no_contact` also for a last walk on the strip with at least one copy. The mirror image is there |
| Lemma 5.1 (`lem:keep`) | `ordered_of_side` with `lists_across` | `Cross` | weaker | the steps over the line may not end in the strip either; the result is that two lines with equal lists have equal lists again |
| Lemma 5.2 (`lem:order`), first sentence | `outside_order` | `Cross` | same | for the first n steps, for every n at which both lines have been crossed equally often, so for all large n |
| Lemma 5.2 (`lem:order`), second sentence | `ordered_of_passages` with `lists_across` | `Cross` | weaker | two lines with equal lists have equal lists again, not: each line keeps its list |
| Lemma 5.3 (`lem:persist`) | `close_copies`, `clean_copies`, `repeats_copies` | `Windows` | same* | the turns of the highway are not needed |
| Lemma 5.4 (`lem:mixed`) (1), Lemma 5.5 (`lem:long`) (1) | `no_contact` | `NoContact` | same | from equal finite lists of the two lines alone, for every length of the strip. The steps before the first step on `q` are internal (`side_steps`). That this is a step of equal count in Lemma 5.4 (`lem:mixed`) is not said and not needed |
| Lemma 5.4 (`lem:mixed`) (2), Lemma 5.5 (`lem:long`) (2) | – | | missing | the lists of the other lines. Needed only if a gap has the reason "lists" next to one without contact |
| Lemma 5.4 (`lem:mixed`) (3), Lemma 5.5 (`lem:long`) (3) | `no_contact_repeats`, `no_contact_clean` | `NoContact` | same* | more: any length of the strip, any place of it in the zone, no margin. `no_contact_repeats` for values that are clean by the period alone, `no_contact_clean` with the turns of the highway |
| several gaps without contact | `NoContact.next_same`, `NoContact.next_later` | `Reasons` | same | for the same square and for a later one, on both axes |
| Lemma 6.1 (`lem:new`) | `fresh` | `Fresh` | same | `two_strips`, `two_axes`, `two_gaps` for two gaps, `many` for any number |
| Lemma 6.2 (`lem:retreat`) | `retreat`, `retreat_above` | `Retreat` | weaker | only for the axis x + y |
| Lemma 6.4 (`lem:fair`) (1) | `fair_start`, `close_has`, `fair_close` | `Limits` | same | |
| Lemma 6.4 (`lem:fair`) (2) | `fair_longer` | `Limits` | same | |
| Lemma 7.1 (`lem:box`) | `box` | `Books` | same | |
| Lemma 8.1 (`lem:end`) | `ending` | `Ending` | same | |
| Proposition 9.2 (`prop:settled`), only lists (L) | `many` (`Decides`), `decides_of_ready` | `Many`, `Nodes` | same | for any number of gaps on both axes. The two lines must have been crossed equally often whenever the ant stands outside of the part; with the numbers of the visits this holds (`Gap.steady_of_numbers`) |
| Proposition 9.2 (`prop:settled`), only clean zones (Z) | `highway_of_clean`, `decides_of_clean` | `Windows` | same* | for any number of gaps; for the new squares both lines must have been crossed equally often when the last square of the start is met, which `Gap.even_last` proves from the distance 9 |
| Proposition 9.2 (`prop:settled`), (L) and (Z) together | `highway_of_ready`, `decides_of_ready` | `Nodes` | same* | with `Gap.steady_of_clean` and `Gap.clear_of_clean` for the zones |
| Proposition 9.2 (`prop:settled`), (N) and (Z) together | `highway_of_reasons`, `new_of_reasons` | `Reasons` | (1) same, (2) weaker | for any number of gaps on both axes. Part (2) in one direction: every new square of a changed start is a copy of a new square of `S`. That every copy is new is not stated here; the tree does not need it. `children_of_reasons` gives the starts with one square more. Part (2) asks for the margins of the clean zones (`Gap.Margins`), as the article does for fewer than K squares |
| Proposition 9.2 (`prop:settled`), (N) and (L) together | – | | missing | a node that needs both reasons at once must be split |
| Definition 2.3 (`def:node`) | `Node`, `Node.Has`, `Node.at_strips` | `NodeTree` | same | the starts of a node are the starts `varied S L` for the strips of the allowed changes, with strips of different widths in one zone. Changes are counted as gains, and the order of the squares does not matter |
| Proposition 9.2 (`prop:settled`) for the whole family of a node | `Node.Settled.highway`, `Node.Settled.next` | `NodeTree` | weaker | the end of the walk, and the starts with one square more. For nodes with the reasons (N) and (Z) or with (L) and (Z), and each gap has one zone for all its changes and is changed without contact either always or never. `Node.Settled` asks for `Facts` or `NodeFacts` for every loss and once for all gains, and it has a decision procedure |
| the check of the reasons (N) and (Z) | `Facts`, `Facts.reasons`, `Facts.highway`, `Facts.children` | `Facts` | – | what has to be computed, as finite data with a decision procedure: the first steps of the walk from `S` and of the walks from the starts before it, and the end of each walk as in Lemma 8.1 (`lem:end`). The theorems say that these facts are enough. It is written to be read, not to be fast |
| the check of the reasons (L) and (Z) | `NodeFacts`, `NodeFacts.ready`, `NodeFacts.highway`, `NodeFacts.children` | `ListFacts` | – | the same for a node without a gap of kind (N), on both axes: the first steps of the walk from `S` alone, and its end |
| an example with equal lists | `ListExample.facts`, `ListExample.not_clean`, `ListExample.family`, `ListExample.decides` | `ListExample` | – | the squares (0, 2) and (-10, 9): two lines between them are crossed 33 times each, in the same way, although the strip is not clean. The kernel checks the facts, and so every start with (0, 2) and (-8 - 2m, 7 + 2m) ends on the highway. For two other lines the new squares are known as well |
| an example with a gap without contact | `Example.facts`, `Example.family`, `Example.no_facts` | `Example` | – | the squares (0, 2) and (-8, 15): the facts are checked by the kernel, and so every start with (0, 2) and (-6 - 2m, 13 + 2m) ends on the highway. For (0, 2) and (-8, 11) the ant comes back to the strip, and the facts do not hold |
| an example of a settled node | `NodeExample.settled`, `NodeExample.family` | `NodeExample` | – | the squares (0, 2) and (-10, 9): the gap may lose one period or win any number |
| an example of a sheet | `SheetExample.covered`, `SheetExample.not_covered` | `SheetExample` | – | the square (0, 2) and a next square (-8 - 2m, 7 + 2m) of the last highway: the kernel checks that all these starts lie in the node of `NodeExample` |
| Definition 9.3 (`def:cert`), Theorem B (`thm:B`) | `Certified.highway` with `Certified` | `Sheets` | weaker | for every `K`, with the rules of the article except (N) and (L) in one node, and with one zone per gap for all its changes. The properties (4) and (5) of a certificate are checks at finitely many points. No certificate is part of this package, see "Theorem B" below |
| the step before it | `tree_highway_of` with `Tree` | `NodeTree` | – | the same induction, with the properties (4) and (5) as hypotheses on whole families |
| Lemma 9.4 (`lem:handon`), Definition 9.5 (`def:last`), Lemma 9.6 (`lem:last`) | – | | missing | here every node that is not split must be settled, also with `K` squares |
| Lemma 7.1 (`lem:box`) used for (4) and (5) | `Sheet.lies_of_cover`, `Node.has_of_sheet`, `Node.reaches_square`, `Node.reaches_ray` | `Sheets` | – | the families of a node, of a node with a next square and of a node with a row of next squares on the highway, in numbers. Whether given patches cover such a family has a decision procedure |
| Theorem B (`thm:B`) for certificates of another form | `reduction` | `Certificate` | – | with a checker that is a Boolean function. Its rules do not cover families of starts that get further squares |

In the first rows of Proposition 9.2 (`prop:settled`) a gap has one strip with any number of copies. So one reason serves for all lengths that
differ by multiples of this strip, and for a loss of another size one takes another strip. `Node.at_strips` says that these
starts together are the family of a node.

**Clean values.** The article defines a passage by the squares and headings of its steps and asks nothing of the turn at the
last step. `Clean` in `Challenge.lean`, which `clean` uses, asks nothing of it either. `CleanAlong` and `RepeatsAlong` in `Zones.lean` ask for
a little more. For a step `n` on the value they speak of the squares of the steps `n - 104` to `n + 105`, one more than in the
article; `CleanAlong` does this by 209 headings, of which the last one is the turn at step `n + 104`. A value with a step
exactly 104 steps before the end of its passage can be clean in the article and not here. So as hypotheses they are
stronger by one step. This concerns the rows marked with a star and those of Lemma 4.4 (`lem:ends`), Lemma 4.5 (`lem:cleanorder`) (2) and the
nodes with clean zones. It can matter only at the two ends of a zone: if the values `c - 1`, `c` and `c + 1` are clean in the
article, `c` is clean here. This last sentence is an argument on paper and is not proved in Lean.

Theorem 10.2 (`thm:thin`) is not part of this package. It is proved in a package of its own, with other constants: the folder `../lean-thin`.

The programs of the article and their run are not formalized: apart from the examples no start is checked against
`Facts` or `NodeFacts` here. The theorem on four squares is not proved in Lean.

## Theorem B

`Certified.highway (cert : Certified K T) (S) : S.length ≤ K → Highway (start S)` speaks of a finite list `T` of nodes, each
with the way in which it is settled, or split. The fields of `Certified K T` are what has to be delivered. Each speaks of
finitely many steps and finitely many points:

* `root`: the empty start without gaps is a node.
* `settled`, `margins`: each node is settled, and with fewer than `K` squares it also has the margins for the next squares.
* `parts`: patches show that the family of a split node lies in the nodes that come later in the list.
* `near`: patches show that the nodes contain the starts with a next square of the first steps. For every gap there
  are finitely many ways in which this square lies to its strips, and it may lie in the zones of several gaps.
* `far`: the same for the next squares on the last highway. The first `b` periods are looked at one by one, and all later
  ones are one family, in which the number of the period is the length of one more gap.

`tree_highway_of` is the step before it. There `parts`, `near` and `far` are hypotheses about infinitely many starts, and
`Certified.tree` derives them from the patches by Lemma 7.1 (`lem:box`).

What is weaker than in the article:

* A node in which a gap has the reason (N) and another gap the reason (L) is not settled by any rule. It must be split until
  no node needs both.
* A gap has one zone for all its changes, and it is changed without contact either always or never.
* Nodes with `K` squares must be settled, like all others. In the article they may be *finished* instead (Definition 9.5 (`def:last`)), which
  asks for less. Lemma 9.6 (`lem:last`), which says that this is enough, and Lemma 9.4 (`lem:handon`), which says that the zones of a node are clean
  for the next squares of all its starts, are not formalized. Here the zones are looked at again in every node.
* `Certified` has no decision procedure as a whole, because it says that patches exist. They have to be given. For given
  patches there is one (`Sheet.Covered`), and one for `Node.Settled`.
* No list of nodes in this package is shown to fulfil `Certified`, not even for `K` = 1.

*What this means for one square.* If a list of 1,661 nodes (the empty start, 1,638 single starts, 22 families) fulfils
`Certified 1`, the ant ends on the highway from every start with at most one black square. This implication is proved.
That the actual list fulfils it is not proved in this package. Missing are the facts of the nodes, the patches, the numbers `b`
and the computation.

*A list for one square, by Aether-254.* On 30 December 2026 Aether-254 published
[a list of 1,693 nodes](https://github.com/Aether-254/langtonsant/tree/a817e64c094b00a4a09d7b55290e222dbdd87295/research/ant-surgery-k1) with a Lean proof that it
fulfils `Certified 1`. It builds on this package. We have read all its files and built them with Lean 4.36.0 on 30 December 2026.
The kernel accepts the proof, and `Cert1.all_one_square_highway` depends only on `propext`, `Classical.choice` and `Quot.sound`.

*A test of the families.* The proof shows that every start that is reached lies in one of the families. That the families
are not larger, which would ask for too much, was only tested: for one artificial node with two crossing gaps and a common
limit, and for nine next squares, the starts up to a bound agreed in both directions.

*A test of the nodes.* A C++ program, which is not part of this package, holds its own copy of the definitions of `Node.Settled`
and `Tree`. It looked at nodes that the program of the article had found, and did not make patches:

| | nodes with K squares, all settled | starts with a next square | in no node |
|---|---|---|---|
| K = 1, complete | 1,660 | 4,907 | 0 |
| K = 2, the nodes with one square | 1,692 | 4,907 | 0 |
| K = 2, behind the 22 nodes with one square and a gap, and behind the 194 lengths of these gaps that are nodes of their own | 473,940 | 3,676,795 | 0 |
| K = 2, behind one in 40 of the nodes with one square | 33,944 | 207,204 | 0 |
| K = 3, behind 86 nodes with two squares | 99,704 | 475,799 | 0 |

This is not a proof, and it has limits. Next squares on the last highway were tried up to 3,000 periods for K = 1, 400 for
K = 2 and 100 for K = 3, and only some of the infinitely many gains of a gap. The field `parts` was not tested; in these samples
the settled nodes contain the next starts directly. The margins of a node with equal lists (`LastFacts`) never occurred. Nothing
was tested for K = 4.

## Files

* `Challenge.lean`: all definitions and the statements, with `sorry` on purpose. This is the file to read.
* `Solution.lean`: imports the proofs. `comparator.json` names the theorems that are compared.
* `AntSurgery/`: the proofs. `Defs.lean` repeats the definitions of `Challenge.lean`; those of the strips,
  of the tree and of the nodes are in `Sides.lean`, `Tree.lean`, `Retreat.lean` and `Limits.lean`, with the same text.
* `tests/`: files that print the axioms.

## Check

The toolchain is in `lean-toolchain`. There are no dependencies, not even Mathlib.

```bash
lake build                       # about a minute; warnings: the `sorry`s of Challenge.lean, two notes in Grid.lean
lake comparator --config comparator.json --paranoid
```

The comparator needs `bwrap` for its sandbox. The proofs use the axioms `propext`, `Quot.sound` and
`Classical.choice`, no `sorry` and no `native_decide`.

Licence: MIT.
