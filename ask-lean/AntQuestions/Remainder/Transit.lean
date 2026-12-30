/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Reference

/-!
# From a single computation to all unread strings

For each remainder and next bit, check a finite walk and compute the new remainder.
It suffices to check where the ant steps and which black squares it leaves behind.
The next column lies 112 levels higher. Every square that matters there is still
covered by the comparison in the current column.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- The displacement selected by a residue. -/
def update (r : ℕ) (b : Bool) : ℕ := (2*r + if b then 1 else 0)%3

/-- The walk stays inside the observed region and avoids the unread digits. -/
def rowMask (r : ℕ) (p : Square) : Bool := seen r p && clear p

/-- Check a walk and compare its final board with the next reference pattern. -/
def rowTest (r : ℕ) (b : Bool) (n : ℕ) (old : List Square) : Bool :=
  let t := atDoor r (plate b)
  visits t (rowMask r) n && receives (t.walk n) jump (update r b) old

/-- A row has to carry every unread string and every translated origin. -/
def Edge (r : ℕ) (b : Bool) : Prop :=
  ∃ n : ℕ, ∀ {s : State} {o : Square} {w : List Bool},
    Entry s o r (b::w) → Entry (step^[n] s) (jump + o) (update r b) w

/-- A checked walk reads one bit, leaves the remaining marks alone and reaches the next
entrance in translated coordinates. -/
theorem row_sound {r : ℕ} {b : Bool} {n : ℕ} {old : List Square}
    (h : rowTest r b n old = true) : Edge r b := by
  rw [rowTest, Bool.and_eq_true] at h
  obtain ⟨hp,hh,hc⟩ := receives_spec h.2
  refine ⟨n, ?_⟩
  intro s o w he
  have ht := he.digit.follow (n := n) (by
    intro i hi
    have hu := visits_at h.1 hi
    rw [rowMask, Bool.and_eq_true] at hu
    exact ⟨hu.1, clear_free hu.2 w⟩)
  refine ⟨ht.pos.trans ?_, ht.heading.trans hh, ?_⟩
  · exact (congrArg (· + o) hp).trans (add_assoc _ _ _)
  · intro p hv
    rw [← add_assoc, ht.ink _ (seen_next hv), hc _ hv, digits_next w 0]

/-- Comparison for the first 4389 steps, before the first digit. -/
def firstTest (old : List Square) : Bool :=
  let t := Run.start firstCells
  visits t approach 4389 && receives (t.walk 4389) 0 0 old

/-- Reassemble the local approach data in the initial frame. -/
private theorem first_entry {s : State} {t : Run} {w : List Bool} {old : List Square}
    (ht : Tracks s t.state 0 (fun _ => true) (digits 0 w))
    (hr : receives t 0 0 old = true) : Entry s 0 0 w := by
  obtain ⟨hp,hh,hc⟩ := receives_spec hr
  refine ⟨ht.pos.trans ?_, ht.heading.trans hh, ?_⟩
  · change t.pos + 0 = door 0 + 0
    rw [add_zero, hp]
  · intro p hv
    have h0 := hc p hv
    rw [add_zero] at h0
    rw [ht.ink p rfl, h0]

/-- The approach walk reaches residue zero without having inspected the string. -/
theorem first_sound {old : List Square} (h : firstTest old = true) (w : List Bool) :
    Entry (step^[4389] (start (binary w))) 0 0 w := by
  rw [firstTest, Bool.and_eq_true] at h
  have hi : Tracks (start (binary w)) (Run.start firstCells).state 0
      (fun _ => true) (digits 0 w) := by
    rw [Run.state_start]
    refine ⟨(add_zero _).symm, rfl, ?_⟩
    intro p _
    rw [add_zero]
    rfl
  have ht := hi.follow (n := 4389)
    (fun _ hj => ⟨rfl, approach_free (visits_at h.1 hj) w⟩)
  exact first_entry ht h.2

end AntQuestions.Remainder
