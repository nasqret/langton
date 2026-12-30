/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Reference

/-!
# Three translated regions for the infinite exits

In local coordinates the three rays have the same strip after an appropriate rotation.
Closure under the corresponding shift and containment in the observed set allow the first
period comparison to continue for ever.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- Origin of the aligned period at each exit. -/
def corner (r : ℕ) : Square :=
  if r = 0 then (82,77) else if r = 1 then (123,69) else (157,15)

/-- The inequalities in a frame where every highway moves two squares southwest. -/
def strip (a b : ℤ) : Bool :=
  decide (-7 ≤ b-a ∧ b-a ≤ 3 ∧ b ≤ 0 ∧ (a ≤ 0 ∨ a = 1 ∧ -3 ≤ b ∧ b ≤ -2))

/-- The diagonal region turns with the requested shift. -/
def region (r : ℕ) (p : Square) : Bool :=
  let x := p.1 - (corner r).1
  let y := p.2 - (corner r).2
  if r = 0 then strip (-x) (-y) else if r = 1 then strip (-y) x else strip y (-x)

/-- Every highway shift is nonzero. -/
theorem drift_ne (r : ℕ) : driftFor r ≠ 0 := by
  unfold driftFor
  split_ifs <;> decide

/-- Each region is stable under every forward repetition of its shift. -/
theorem region_closed {r : ℕ} {p : Square} (h : region r p = true) :
    region r (p + driftFor r) = true := by
  by_cases hz : r = 0
  · simp [region, strip, driftFor, corner, hz] at h ⊢
    omega
  by_cases ho : r = 1
  · simp [region, strip, driftFor, corner, ho] at h ⊢
    omega
  · simp [region, strip, driftFor, corner, hz, ho] at h ⊢
    omega

/-- Every square of a highway region belongs to the observed set at entry. -/
theorem region_seen {r : ℕ} {p : Square} (h : region r p = true) :
    seen r p = true := by
  by_cases hz : r = 0
  · subst r
    rw [seen, decide_eq_true_eq]
    refine ⟨?_,Or.inr ?_⟩
    · simp [region, strip, corner] at h
      change 127 ≤ p.1 + p.2
      omega
    · rintro rfl
      exact (by decide +kernel : region 0 (129,18) ≠ true) h
  by_cases ho : r = 1
  · simp [region, strip, corner, ho, seen, cut] at h ⊢
    omega
  · simp [region, strip, corner, hz, ho, seen, cut] at h ⊢
    omega

end AntQuestions.Remainder
