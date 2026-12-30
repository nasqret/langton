/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Comparison
public import AntQuestions.Remainder.Tiles

/-!
# Three entrance states for division by three

We compare colours only where the future walk can read them. At remainder zero
we omit one square at level 147, since the ant can leave a black square there when
it reads a zero. Lean checks the three reference patterns against the finite walks.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- The 109 retained squares at entry 0. -/
def basis0 : List Square :=
  [
    (63,64), (63,65), (64,66), (65,65), (65,66), (65,67), (66,61), (66,63), (66,64), (66,68),
    (67,60), (67,63), (67,67), (67,68), (67,69), (68,60), (68,62), (68,63), (68,65), (68,66),
    (68,70), (69,61), (69,62), (69,65), (69,69), (69,70), (69,71), (70,62), (70,64), (70,65),
    (70,67), (70,68), (70,72), (71,63), (71,64), (71,67), (71,71), (71,72), (71,73), (72,64),
    (72,66), (72,67), (72,69), (72,70), (72,74), (73,65), (73,66), (73,69), (73,73), (73,74),
    (73,75), (74,66), (74,68), (74,69), (74,71), (74,72), (74,76), (75,67), (75,68), (75,71),
    (75,75), (75,76), (75,77), (76,68), (76,70), (76,71), (76,73), (76,74), (76,78), (77,69),
    (77,70), (77,73), (77,77), (77,78), (77,79), (78,70), (78,72), (78,73), (78,75), (78,76),
    (78,80), (79,71), (79,72), (79,75), (79,77), (79,78), (79,79), (79,80), (79,81), (80,72),
    (80,74), (80,75), (80,76), (80,78), (80,79), (80,80), (80,81), (81,73), (81,74), (81,76),
    (81,80), (82,74), (82,76), (82,78), (82,79), (83,75), (83,76), (84,76), (84,77)]

/-- The 113 retained squares at entry 1. -/
def basis1 : List Square :=
  [
    (109,48), (109,49), (110,50), (111,49), (111,50), (111,51), (112,45), (112,47), (112,48),
    (112,52), (113,44), (113,47), (113,51), (113,52), (113,53), (114,44), (114,46), (114,47),
    (114,49), (114,50), (114,54), (115,45), (115,46), (115,49), (115,53), (115,54), (115,55),
    (116,46), (116,48), (116,49), (116,51), (116,52), (116,56), (117,47), (117,48), (117,51),
    (117,55), (117,56), (117,57), (118,48), (118,50), (118,51), (118,53), (118,54), (118,58),
    (119,49), (119,50), (119,53), (119,57), (119,58), (119,59), (120,50), (120,52), (120,53),
    (120,55), (120,56), (120,60), (121,51), (121,52), (121,55), (121,59), (121,60), (121,61),
    (122,52), (122,54), (122,55), (122,57), (122,58), (122,62), (123,53), (123,54), (123,57),
    (123,61), (123,62), (123,63), (124,54), (124,56), (124,57), (124,59), (124,60), (124,64),
    (125,55), (125,56), (125,59), (125,61), (125,62), (125,63), (125,64), (125,65), (126,56),
    (126,58), (126,59), (126,60), (126,62), (126,63), (126,64), (126,65), (127,57), (127,58),
    (127,60), (127,62), (127,63), (127,64), (128,58), (128,60), (128,61), (128,64), (129,59),
    (129,60), (129,61), (129,62), (130,60), (130,61)]

/-- The 109 retained squares at entry 2. -/
def basis2 : List Square :=
  [
    (141,18), (141,19), (142,20), (143,19), (143,20), (143,21), (144,15), (144,17), (144,18),
    (144,22), (145,14), (145,17), (145,21), (145,22), (145,23), (146,14), (146,16), (146,17),
    (146,19), (146,20), (146,24), (147,15), (147,16), (147,19), (147,23), (147,24), (147,25),
    (148,16), (148,18), (148,19), (148,21), (148,22), (148,26), (149,17), (149,18), (149,21),
    (149,25), (149,26), (149,27), (150,18), (150,20), (150,21), (150,23), (150,24), (150,28),
    (151,19), (151,20), (151,23), (151,27), (151,28), (151,29), (152,20), (152,22), (152,23),
    (152,25), (152,26), (152,30), (153,21), (153,22), (153,25), (153,29), (153,30), (153,31),
    (154,22), (154,24), (154,25), (154,27), (154,28), (154,32), (155,23), (155,24), (155,27),
    (155,31), (155,32), (155,33), (156,24), (156,26), (156,27), (156,29), (156,30), (156,34),
    (157,25), (157,26), (157,29), (157,31), (157,32), (157,33), (157,34), (157,35), (158,26),
    (158,28), (158,29), (158,30), (158,32), (158,33), (158,34), (158,35), (159,27), (159,28),
    (159,30), (159,34), (160,28), (160,30), (160,32), (160,33), (161,29), (161,30), (162,30),
    (162,31)]

/-- Three local patterns, one for each possible remainder. -/
def basis (r : ℕ) : List Square :=
  if r = 0 then basis0 else if r = 1 then basis1 else basis2

/-- Where the next digit or the stop is read, facing east. -/
def door (r : ℕ) : Square :=
  if r = 0 then (83,78) else if r = 1 then (129,64) else (161,32)

/-- The lowest level that the respective representative still needs. -/
def cut (r : ℕ) : ℤ := if r = 0 then 127 else if r = 1 then 157 else 159

/-- The retained part of the old trace. At zero one additional site must be forgotten. -/
def seen (r : ℕ) (p : Square) : Bool :=
  decide (cut r ≤ p.1 + p.2 ∧ (r ≠ 0 ∨ p ≠ (129,18)))

/-- The next observed region lies inside the present one, for any two remainders. -/
theorem seen_next {r q : ℕ} {p : Square} (h : seen q p = true) :
    seen r (p + jump) = true := by
  rw [seen, decide_eq_true_eq] at h ⊢
  have hc : 127 ≤ cut q := by unfold cut; split_ifs <;> decide
  have hi : cut r ≤ 159 := by unfold cut; split_ifs <;> decide
  have hb := hc.trans h.1
  constructor
  · change cut r ≤ p.1 + 56 + (p.2 + 56)
    omega
  · right
    intro he
    have hx : p.1 + 56 = 129 := congrArg Prod.fst he
    have hy : p.2 + 56 = 18 := congrArg Prod.snd he
    omega

/-- The actual state at the entrance to a fresh column. The old trace is constrained
only on `seen r`; all unread digits and the stop are specified in local coordinates. -/
structure Entry (s : State) (o : Square) (r : ℕ) (w : List Bool) : Prop where
  /-- The entrance pose is translated by the origin of the current column. -/
  pos : s.pos = door r + o
  /-- Every entry faces east. -/
  heading : s.heading = 1
  /-- The visible ink consists of a reference and the unread string. -/
  cells (p : Square) : seen r p = true → (p + o ∈ s.black ↔ p ∈ basis r ∨ p ∈ digits 0 w)

/-- The finite computation at one entrance, with one digit or the stop included. -/
def atDoor (r : ℕ) (marks : List Square) : Run :=
  ⟨door r, 1, Board.ofList (basis r ++ marks)⟩

/-- Separate the known reference and the additional marks. -/
theorem atDoor_black (r : ℕ) (xs : List Square) (p : Square) :
    p ∈ (atDoor r xs).state.black ↔ p ∈ basis r ∨ p ∈ xs := by
  change p ∈ (Board.ofList (basis r ++ xs)).toSet ↔ _
  rw [Board.toSet_ofList]
  exact List.mem_append

/-- Only the later columns are additional ink for a digit walk. -/
theorem Entry.digit {s : State} {o : Square} {r : ℕ} {b : Bool} {w : List Bool}
    (h : Entry s o r (b::w)) :
    Tracks s (atDoor r (plate b)).state o (seen r) (digits 1 w) := by
  refine ⟨h.pos, h.heading, ?_⟩
  intro p hp
  rw [h.cells _ hp, next_digits, atDoor_black, Set.mem_union, or_assoc]
  rfl

/-- When the string is exhausted the stop gives the whole remaining comparison. -/
theorem Entry.stop {s : State} {o : Square} {r : ℕ} (h : Entry s o r []) :
    Tracks s (atDoor r lastCells).state o (seen r) ∅ := by
  refine ⟨h.pos, h.heading, ?_⟩
  intro p hp
  rw [h.cells _ hp, end_digits, atDoor_black, or_iff_left (Set.notMem_empty _)]
  rfl

/-- At the next entrance, all extra black squares lie outside the observed region.
Comparing the complete final board makes the check account for all white squares as well. -/
def receives (t : Run) (a : Square) (q : ℕ) (old : List Square) : Bool :=
  decide (t.pos = door q + a ∧ t.heading = 1 ∧
    t.black.bits = (Board.ofList ((basis q).map (· + a) ++ old)).bits) &&
  old.all (fun z => !seen q (z - a))

/-- The check fixes the arrival position, heading and visible black squares. -/
theorem receives_spec {t : Run} {a : Square} {q : ℕ} {old : List Square}
    (h : receives t a q old = true) :
    t.pos = door q + a ∧ t.heading = 1 ∧
    ∀ p : Square, seen q p = true → (p + a ∈ t.state.black ↔ p ∈ basis q) := by
  simp only [receives, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
    Bool.not_eq_true'] at h
  refine ⟨h.1.1, h.1.2.1, ?_⟩
  intro p hp
  have hb := Board.ext h.1.2.2
  change p + a ∈ t.black.toSet ↔ _
  rw [hb, Board.toSet_ofList]
  change p + a ∈ (basis q).map (· + a) ++ old ↔ _
  have hn : p + a ∉ old := by
    intro hc
    have hh := h.2 _ hc
    rw [add_sub_cancel_right, hp] at hh
    contradiction
  rw [List.mem_append, or_iff_left hn, List.mem_map]
  constructor
  · rintro ⟨z,hz,he⟩
    exact (add_right_cancel he) ▸ hz
  · exact fun hz => ⟨p,hz,rfl⟩

end AntQuestions.Remainder
