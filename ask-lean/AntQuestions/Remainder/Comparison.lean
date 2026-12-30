/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Statements

/-!
# Tracking untouched ink during a finite walk

Compare the actual walk to a computation in translated coordinates. Only the colours in
the observed set matter. Any extra black squares there are carried through unchanged
provided that the computation leaves each one alone. No condition is imposed outside.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- The mask accepts every departure square, excluding the final uninspected square. -/
def visits (r : Run) (D : Square → Bool) : ℕ → Bool
  | 0 => true
  | n+1 => visits r D n && D (r.walk n).pos

/-- Extract the mask test for any one step of a checked walk. -/
theorem visits_at {r : Run} {D : Square → Bool} {n i : ℕ}
    (h : visits r D n = true) (hi : i < n) : D (r.walk i).pos = true := by
  induction n with
  | zero => omega
  | succ n ih =>
    rw [visits, Bool.and_eq_true] at h
    rcases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ hi) with rfl | hlt
    · exact h.2
    · exact ih h.1 hlt

/-- `s` is the actual walk, `t` the local computation, `o` the origin of its coordinates,
`D` the observed set, `F` the extra ink in local coordinates. -/
structure Tracks (s t : State) (o : Square) (D : Square → Bool) (F : Set Square) : Prop where
  /-- The ant occupies corresponding squares. -/
  pos : s.pos = t.pos + o
  /-- Both ants face in the same direction. -/
  heading : s.heading = t.heading
  /-- Inside the observed set, the only possible differences come from the extra ink. -/
  ink (p : Square) : D p = true → (p + o ∈ s.black ↔ p ∈ t.black ∨ p ∈ F)

variable {s t : State} {o : Square} {D : Square → Bool} {F : Set Square}

/-- A read at an observed square free of extra ink gives identical turns. -/
theorem Tracks.read (h : Tracks s t o D F) (hd : D t.pos = true) (hf : t.pos ∉ F) :
    s.pos ∈ s.black ↔ t.pos ∈ t.black := by
  rw [h.pos, h.ink _ hd, or_iff_left hf]

/-- At one such departure the two flips preserve the comparison on the whole observed set. -/
theorem Tracks.advance (h : Tracks s t o D F) (hd : D t.pos = true) (hf : t.pos ∉ F) :
    Tracks (step s) (step t) o D F := by
  have hr := h.read hd hf
  have ht : s.turned = t.turned := by
    by_cases hc : t.pos ∈ t.black
    · rw [s.turned_of_mem (hr.mpr hc), t.turned_of_mem hc, h.heading]
    · rw [s.turned_of_notMem (mt hr.mp hc), t.turned_of_notMem hc, h.heading]
  refine ⟨?_, ht, ?_⟩
  · rw [step_pos, step_pos, h.pos, ht, add_right_comm]
  · intro p hp
    by_cases he : p = t.pos
    · subst p
      rw [← h.pos, pos_mem_step_black, pos_mem_step_black, or_iff_left hf]
      exact not_congr hr
    · have hne : p + o ≠ s.pos := by simpa [h.pos] using he
      rw [mem_step_black_of_ne hne, mem_step_black_of_ne he]
      exact h.ink p hp

/-- The conclusion at the endpoint depends only on the inspected departures. -/
theorem Tracks.follow {r : Run} {n : ℕ} (h : Tracks s r.state o D F)
    (ht : ∀ i < n, D (r.walk i).pos = true ∧ (r.walk i).pos ∉ F) :
    Tracks (step^[n] s) (r.walk n).state o D F := by
  induction n with
  | zero => exact h
  | succ n ih =>
    rw [Function.iterate_succ_apply', Run.walk_succ, Run.state_step]
    have hn := ht n (Nat.lt_succ_self _)
    exact (ih (fun i hi => ht i (Nat.lt_succ_of_lt hi))).advance hn.1 hn.2

/-- Record every compared read of a finite segment with no additional ink. -/
theorem Tracks.colour {r : Run} {n i : ℕ} (h : Tracks s r.state o D ∅)
    (ht : visits r D n = true) (hi : i < n) :
    ReadsBlack s i ↔ (r.walk i).read = true := by
  have hi' := h.follow (n := i)
    (fun _ hj => ⟨visits_at ht (hj.trans hi), Set.notMem_empty _⟩)
  exact hi'.read (visits_at ht hi) (Set.notMem_empty _)

end AntQuestions.Remainder
