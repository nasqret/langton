/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Comparison

/-!
# The exact empty-grid phase

Matching shifts alone would not compare the colour words. An explicit reference period
is checked at time 9977, so all exits can use the same test. A simultaneous induction
using both periodicity theorems then compares every later read.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- The ant's last `n` reads in reverse order starting at step `k`. -/
def sample (t : Run) (k : ℕ) : ℕ → List Bool
  | 0 => []
  | n + 1 => (t.walk (k + n)).read :: sample t k n

/-- Equality of samples gives equality of the corresponding individual reads. -/
theorem sample_at {s t : Run} {k l n i : ℕ} (h : sample s k n = sample t l n)
    (hi : i < n) : (s.walk (k + i)).read = (t.walk (l + i)).read := by
  induction n with
  | zero => omega
  | succ n ih =>
    rw [sample, sample, List.cons.injEq] at h
    rcases Nat.eq_or_lt_of_le (Nat.le_of_lt_succ hi) with rfl | hl
    · exact h.1
    · exact ih h.2 hl

/-- One complete period of colours. The most recent read is first. -/
def word : List Bool :=
  [false, true, true, false, true, true, false, true, false, false, true, true, false,
   false, false, false, true, true, false, false, true, true, true, true, false, false,
   true, true, false, true, false, false, false, false, true, false, true, true, true,
   true, false, false, false, false, true, false, false, false, false, true, false, true,
   true, true, true, false, false, false, false, true, false, false, true, false, false,
   false, false, true, true, true, true, false, true, false, false, false, false, true,
   false, true, true, false, false, false, false, true, true, false, false, false, false,
   true, true, false, true, true, false, false, false, false, true, true, false, true]

set_option maxRecDepth 1000000 in
/-- The empty walk from time 9977 supplies this word, checked once for all exits.
-/
theorem empty_sample : sample (Run.start []) 9977 104 = word := by
  decide +kernel

/-- At the exit the observed reads must have the empty-grid phase and the assigned vector. -/
def Aligned (s : State) (r : ℕ) : Prop :=
  (∀ i, ReadsBlack s i ↔ ReadsBlack (start ∅) (9977 + i)) ∧ Highway s 104 (driftFor r)

/-- A finite prefix precedes an aligned exit. -/
def Finished (s : State) (r : ℕ) : Prop := ∃ n : ℕ, Aligned (step^[n] s) r

/-- Prefixing a finite walk simply adds its duration to the alignment time. -/
theorem Finished.prefix {s : State} {r n : ℕ} (h : Finished (step^[n] s) r) :
    Finished s r := by
  obtain ⟨k,hk⟩ := h
  exact ⟨k + n, by rwa [Function.iterate_add_apply]⟩

/-- One block of 104 equal reads determines the exact infinite phase of two highways. -/
theorem align_period {s : State} {r : ℕ} (hh : Highway s 104 (driftFor r))
    (hf : ∀ i < 104, ReadsBlack s i ↔ ReadsBlack (start ∅) (9977 + i)) :
    Aligned s r := by
  refine ⟨?_,hh⟩
  intro i
  induction i using Nat.strong_induction_on with
  | ind i ih =>
    by_cases hi : i < 104
    · exact hf i hi
    rw [← Nat.sub_add_cancel (Nat.le_of_not_gt hi), hh.readsBlack,
      ← Nat.add_assoc, readsBlack_empty_add]
    exact ih _ (by omega)

/-- Convert a checked turn word inside a comparison region into the required phase. -/
theorem align_checked {s : State} {r : ℕ} {t : Run} {o : Square} {D : Square → Bool}
    (h : Tracks s t.state o D ∅) (ht : visits t D 104 = true)
    (hw : sample t 0 104 = word) (hh : Highway s 104 (driftFor r)) : Aligned s r := by
  apply align_period hh
  intro i hi
  have he := sample_at (hw.trans empty_sample.symm) hi
  rw [Nat.zero_add] at he
  rw [h.colour ht hi, he, Run.read_walk, Run.state_start]
  simp

end AntQuestions.Remainder
