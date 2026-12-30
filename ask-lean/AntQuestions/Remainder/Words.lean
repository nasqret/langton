/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Enter
public import AntQuestions.Remainder.Rows0
public import AntQuestions.Remainder.Rows1
public import AntQuestions.Remainder.Rows2
public import AntQuestions.Remainder.Finish0
public import AntQuestions.Remainder.Finish1
public import AntQuestions.Remainder.Finish2

/-!
# The residue of a binary word

Induct on the unread suffix. At each bit, the next remainder selects another
entrance state. When the suffix is empty, the current remainder chooses one
of the three exits. The same six transitions work for words of every length.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions

namespace Remainder

/-- Select the walk for the current remainder and bit, at any position in the word. -/
theorem transition {r : ℕ} (hr : r < 3) (b : Bool) : Edge r b := by
  rcases show r = 0 ∨ r = 1 ∨ r = 2 by omega with rfl | rfl | rfl
  · cases b
    · exact row00
    · exact row01
  · cases b
    · exact row10
    · exact row11
  · cases b
    · exact row20
    · exact row21

/-- Every legal residue has a certified exit at the two stop marks. -/
theorem stop_case {r : ℕ} (hr : r < 3) : Exit r := by
  rcases show r = 0 ∨ r = 1 ∨ r = 2 by omega with rfl | rfl | rfl
  · exact finish0
  · exact finish1
  · exact finish2

/-- Suffix induction in the moving frame. No condition on the forgotten part of the trace
is inherited by the induction hypothesis. -/
theorem solve (w : List Bool) {s : State} {o : Square} {r : ℕ} (hr : r < 3)
    (he : Entry s o r w) : Finished s (w.foldl update r) := by
  induction w generalizing s o r with
  | nil => exact stop_case hr he
  | cons b w ih =>
    obtain ⟨n,hn⟩ := transition hr b
    have hu : update r b < 3 := Nat.mod_lt _ (by decide)
    exact (ih hu (hn he)).prefix

end Remainder

open Remainder

/-- The same time witnesses the exact empty-grid phase and the period with displacement
determined by the word's residue. This conclusion includes the empty string as well. -/
theorem binary_aligned (w : List Bool) :
    ∃ T : ℕ, referenceFrom (start (binary w)) T ∧
      Highway (step^[T] (start (binary w))) 104 (driftFor (residue w)) := by
  have hw : Finished (start (binary w)) (residue w) :=
    (solve w (by decide) (enter w)).prefix
  obtain ⟨T,hr,hh⟩ := hw
  refine ⟨T,?_,hh⟩
  intro i
  rw [Nat.add_comm T i, ← readsBlack_iterate]
  exact hr i

end AntQuestions
