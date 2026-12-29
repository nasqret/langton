/-
Copyright (c) 2026 Payden Miller. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: OpenAI Codex
-/
module

public import LangtonAnt.Basic

/-!
# Visit schedules for Langton's ant

Give each square a list of the times and headings at which the ant should arrive.
The initial pose, strict ordering at each square and links in both directions
suffice to recover the entire walk. An empty list certifies a missed square.

* `Schedule.Valid.pose_iff` identifies the exact position and heading at each step.
* `Schedule.Valid.encard_eq_length` counts visits, including the initial one.
* `Schedule.Valid.covers_iff` reduces coverage of the plane to nonempty lists.
* `Schedule.Staircase.walk` applies the criterion to an infinite staircase.

The visit method comes from the proofs for thirteen and fifteen black squares in
[ThirteenCover and EverySquare](https://github.com/LiftoffLumberjack/langtons-ant-verification).
Payden Miller initiated the project. OpenAI Codex developed the argument, formalized it
and wrote the reading page. The example follows the [suggestion by Bartosz Naskręcki's
agent](https://github.com/nasqret/langton/issues/1#issuecomment-8134144881).
-/

@[expose] public section

namespace LangtonAnt

/-- Each square has its own finite list of times and incoming headings.
There need not be a last visit common to all squares. Time zero is the initial pose. -/
abbrev Schedule := Square → List (ℕ × ZMod 4)

namespace Schedule

/-- Earlier visits determine the colour before step n. An even number of earlier visits
preserves the initial colour and an odd number reverses it. -/
def BlackBefore (s : State) (F : Schedule) (z : Square) (n : ℕ) : Prop :=
  (z ∈ s.black) ↔ ((F z).map Prod.fst).countP (· < n) % 2 = 0

/-- One tick from a to b. The heading after the turn determines the move. -/
def LeadsTo (s : State) (F : Schedule) (z : Square) (a : ℕ × ZMod 4)
    (w : Square) (b : ℕ × ZMod 4) : Prop :=
  open scoped Classical in
    b.1 = a.1 + 1 ∧
    b.2 = (if BlackBefore s F z a.1 then a.2 - 1 else a.2 + 1) ∧
    w = z + unit b.2

/-- The ordered lists include the initial pose. Each entry has a successor, and each
entry other than the initial pose has a predecessor. All four checks use only the
initial state and the proposed lists. -/
structure Valid (s : State) (F : Schedule) : Prop where
  /-- The initial position and heading occur at time zero. -/
  initial : (0, s.heading) ∈ F s.pos
  /-- Times at one square increase strictly. -/
  ordered : ∀ z, ((F z).map Prod.fst).Pairwise (· < ·)
  /-- Every entry except the starting pose has a predecessor. -/
  prev : ∀ z, ∀ a ∈ F z, (z = s.pos ∧ a = (0, s.heading)) ∨
    ∃ w, ∃ b ∈ F w, LeadsTo s F w b z a
  /-- Every entry has a successor. -/
  next : ∀ z, ∀ a ∈ F z, ∃ w, ∃ b ∈ F w, LeadsTo s F z a w b

variable {s : State} {F : Schedule}

private theorem count_step (l : List ℕ) (n : ℕ) :
    l.countP (· < n + 1) = l.countP (· < n) + l.count n := by
  induction l with
  | nil => rfl
  | cons m l ih =>
    simp only [List.countP_cons, List.count_cons, decide_eq_true_eq, beq_iff_eq, ih]
    split_ifs <;> omega

-- At time n there is an entry at the actual pose, every entry agrees with it,
-- and the parity calculation gives the true colour even away from the ant.
private structure Fits (s : State) (F : Schedule) (n : ℕ) (t : State) : Prop where
  here : (n, t.heading) ∈ F t.pos
  pose : ∀ z d, (n, d) ∈ F z → z = t.pos ∧ d = t.heading
  paint : ∀ z, BlackBefore s F z n ↔ z ∈ t.black

variable {n : ℕ} {t : State}

private theorem Fits.turn (g : Fits s F n t) {w : Square} {b : ℕ × ZMod 4}
    (hb : LeadsTo s F t.pos (n, t.heading) w b) :
    w = (step t).pos ∧ b.2 = (step t).heading := by
  classical
  have hd : b.2 = t.turned := by
    have h := hb.2.1
    change b.2 = (if BlackBefore s F t.pos n then t.heading - 1 else t.heading + 1) at h
    rw [g.paint] at h
    exact h
  exact ⟨by rw [hb.2.2, hd, step_pos], hd⟩

private theorem Fits.time (g : Fits s F n t) (z : Square) :
    n ∈ (F z).map Prod.fst ↔ z = t.pos := by
  constructor
  · intro hn
    obtain ⟨⟨m, d⟩, hm, e⟩ := List.mem_map.mp hn
    change m = n at e
    subst m
    exact (g.pose z d hm).1
  · rintro rfl
    exact List.mem_map.mpr ⟨_, g.here, rfl⟩

private theorem Fits.paint_next (g : Fits s F n t) (h : Valid s F) (z : Square) :
    BlackBefore s F z (n + 1) ↔ z ∈ (step t).black := by
  by_cases hz : z = t.pos
  · subst z
    have he := List.count_eq_one_of_mem (h.ordered t.pos).nodup ((g.time _).mpr rfl)
    rw [pos_mem_step_black, ← g.paint, BlackBefore, BlackBefore, count_step, he]
    by_cases hx : t.pos ∈ s.black <;> simp only [hx, true_iff, false_iff] <;> omega
  · have he := List.count_eq_zero_of_not_mem (mt (g.time z).mp hz)
    rw [mem_step_black_of_ne hz, ← g.paint, BlackBefore, BlackBefore, count_step, he, Nat.add_zero]

private theorem Valid.fits (h : Valid s F) (n : ℕ) : Fits s F n (step^[n] s) := by
  induction n with
  | zero =>
    refine ⟨h.initial, ?_, ?_⟩
    · intro z d he
      rcases h.prev z (0, d) he with ⟨hz, hd⟩ | ⟨w, b, _, hlink⟩
      · exact ⟨hz, congrArg Prod.snd hd⟩
      · exact False.elim (Nat.succ_ne_zero _ hlink.1.symm)
    · intro z
      simp [BlackBefore]
  | succ n ih =>
    rw [Function.iterate_succ_apply']
    refine ⟨?_, ?_, ih.paint_next h⟩
    · obtain ⟨w, ⟨m, d⟩, hv, link⟩ := h.next _ _ ih.here
      obtain ⟨hw, hd⟩ := ih.turn link
      have hm : m = n + 1 := link.1
      change d = _ at hd
      rwa [hw, hd, hm] at hv
    · intro z d hv
      rcases h.prev z (n + 1, d) hv with ⟨_, he⟩ | ⟨w, ⟨m, e⟩, hm, link⟩
      · exact False.elim (Nat.succ_ne_zero n (congrArg Prod.fst he))
      · have ht : n = m := Nat.succ.inj link.1
        subst m
        obtain ⟨hw, hd⟩ := ih.pose w e hm
        rw [hw, hd] at link
        exact ih.turn link

/-- The scheduled pairs record exactly the true positions and incoming headings. -/
theorem Valid.pose_iff (h : Valid s F) (n : ℕ) (z : Square) (d : ZMod 4) :
    ((step^[n] s).pos = z ∧ (step^[n] s).heading = d) ↔ (n, d) ∈ F z := by
  constructor
  · rintro ⟨rfl, rfl⟩
    exact (h.fits n).here
  · intro he
    obtain ⟨hz, hd⟩ := (h.fits n).pose z d he
    exact ⟨hz.symm, hd.symm⟩

/-- Each square is visited exactly as often as its list says, including zero times.
The extended cardinality distinguishes an infinite set from the empty set. -/
theorem Valid.encard_eq_length (h : Valid s F) (z : Square) :
    {n : ℕ | (step^[n] s).pos = z}.encard = (F z).length := by
  have he : {n : ℕ | (step^[n] s).pos = z} = ↑((F z).map Prod.fst).toFinset := by
    ext n
    rw [Finset.mem_coe, List.mem_toFinset, (h.fits n).time]
    exact eq_comm
  rw [he, Set.encard_coe_eq_coe_finsetCard, List.toFinset_card_of_nodup (h.ordered z).nodup,
    List.length_map]

/-- The walk visits every square exactly when every list is nonempty. -/
theorem Valid.covers_iff (h : Valid s F) :
    (∀ z : Square, ∃ n : ℕ, (step^[n] s).pos = z) ↔ ∀ z : Square, F z ≠ [] := by
  apply forall_congr'
  intro z
  constructor
  · rintro ⟨n, hn⟩ he
    have ht := (h.fits n).here
    rw [hn, he] at ht
    exact List.not_mem_nil ht
  · intro he
    obtain ⟨⟨n, d⟩, hd⟩ := List.exists_mem_of_ne_nil _ he
    exact ⟨n, ((h.pose_iff n z d).mpr hd).1⟩

/-! ## An infinite staircase -/

namespace Staircase

/-- Start at the origin facing north. The black squares are (j + 1, j) for j ≥ 0. -/
def initial : State := start {z | z.1 = z.2 + 1 ∧ 0 ≤ z.2}

/-- Alternate between the diagonal and the square immediately east of it. -/
def visits : Schedule := fun z =>
  if z.1 = z.2 ∧ 0 ≤ z.2 then [(2 * z.2.toNat, 0)]
  else if z.1 = z.2 + 1 ∧ 0 ≤ z.2 then [(2 * z.2.toNat + 1, 1)]
  else []

private theorem diagonal (j : ℕ) : visits (j, j) = [(2 * j, 0)] := by
  simp [visits]

private theorem east (j : ℕ) : visits (j + 1, j) = [(2 * j + 1, 1)] := by
  simp [visits]

private theorem classify {z : Square} {a : ℕ × ZMod 4} (ha : a ∈ visits z) :
    (∃ j : ℕ, z = ((j : ℤ), (j : ℤ)) ∧ a = (2 * j, 0)) ∨
    (∃ j : ℕ, z = ((j : ℤ) + 1, (j : ℤ)) ∧ a = (2 * j + 1, 1)) := by
  unfold visits at ha
  split at ha
  · exact .inl ⟨z.2.toNat, Prod.ext (by dsimp; omega) (by dsimp; omega),
      List.mem_singleton.mp ha⟩
  split at ha
  · exact .inr ⟨z.2.toNat, Prod.ext (by dsimp; omega) (by dsimp; omega),
      List.mem_singleton.mp ha⟩
  cases ha

private theorem rightStep (j : ℕ) :
    LeadsTo initial visits (j, j) (2 * j, 0) (j + 1, j) (2 * j + 1, 1) := by
  have hw : ¬ BlackBefore initial visits (j, j) (2 * j) := by
    simp [BlackBefore, diagonal, initial, start]
  refine ⟨rfl, ?_, ?_⟩
  · rw [ite_eq_right hw]
    rfl
  · change ((j : ℤ) + 1, (j : ℤ)) = ((j : ℤ) + 1, (j : ℤ) + 0)
    simp

private theorem leftStep (j : ℕ) :
    LeadsTo initial visits (j + 1, j) (2 * j + 1, 1)
      (↑(j + 1 : ℕ), ↑(j + 1 : ℕ)) (2 * (j + 1), 0) := by
  have hb : BlackBefore initial visits (j + 1, j) (2 * j + 1) := by
    simp [BlackBefore, east, initial, start]
  refine ⟨by dsimp; omega, ?_, ?_⟩
  · rw [ite_eq_left hb]
    exact (sub_self (1 : ZMod 4)).symm
  · change (↑(j + 1 : ℕ), ↑(j + 1 : ℕ)) = ((j : ℤ) + 1 + 0, (j : ℤ) + 1)
    simp

/-- The proposed staircase satisfies all four local conditions. -/
theorem valid : Valid initial visits := by
  refine ⟨?_, ?_, ?_, ?_⟩
  · exact (diagonal 0).symm ▸ List.mem_cons_self
  · intro z
    unfold visits
    split_ifs <;> simp
  · intro z a ha
    rcases classify ha with ⟨j, rfl, rfl⟩ | ⟨j, rfl, rfl⟩
    · cases j with
      | zero => exact .inl ⟨rfl, rfl⟩
      | succ j => exact .inr ⟨_, _, by rw [east]; exact List.mem_cons_self, leftStep j⟩
    · exact .inr ⟨_, _, by rw [diagonal]; exact List.mem_cons_self, rightStep j⟩
  · intro z a ha
    rcases classify ha with ⟨j, rfl, rfl⟩ | ⟨j, rfl, rfl⟩
    · exact ⟨_, _, by rw [east]; exact List.mem_cons_self, rightStep j⟩
    · exact ⟨_, _, by rw [diagonal]; exact List.mem_cons_self, leftStep j⟩

/-- At even times the ant faces north on the diagonal. At odd times it faces east
one square to the right of the diagonal. -/
theorem walk (j : ℕ) :
    ((step^[2 * j] initial).pos = ((j : ℤ), (j : ℤ)) ∧ (step^[2 * j] initial).heading = 0) ∧
    ((step^[2 * j + 1] initial).pos = ((j : ℤ) + 1, (j : ℤ)) ∧
      (step^[2 * j + 1] initial).heading = 1) := by
  rw [valid.pose_iff, valid.pose_iff, diagonal, east]
  exact ⟨List.mem_cons_self, List.mem_cons_self⟩

end Staircase

end Schedule

end LangtonAnt
