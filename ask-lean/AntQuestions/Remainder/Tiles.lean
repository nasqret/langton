/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Statements

/-!
# Separation and cardinality of the binary input

The level of a square is the sum of its coordinates. All later columns advance by 112
levels at a time. A digit walk reaches at most level 305. To protect the unread string
it therefore suffices to exclude a list of twelve possible squares in the next column.
The same separation proves that all sites counted in the input are distinct.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- Translation between consecutive frames. -/
def jump : Square := (56,56)

/-- The set of sites specified by a finite list. -/
def ink (xs : List Square) : Set Square := {p | p ∈ xs}

/-- The current group of five in the coordinates of the present digit. -/
def plate (b : Bool) : List Square := digitCells.map (· + place b)

/-- Sites in the first column of any nonempty suffix. -/
def choices : List Square := plate false ++ plate true

/-- All sites in the next column, including the two possible stop marks. -/
def beyond : List Square := (choices ++ lastCells).map (· + jump)

/-- A safe test during the initial approach. -/
def approach (p : Square) : Bool :=
  decide (p.1 + p.2 ≤ 161) && !(Board.ofList choices).mem p

/-- A safe test while processing one digit. -/
def clear (p : Square) : Bool :=
  decide (p.1 + p.2 ≤ 305) && !(Board.ofList beyond).mem p

/-- A list put on the integer board gives its ordinary set of entries. -/
theorem mem_list {p : Square} {xs : List Square} :
    (Board.ofList xs).mem p = true ↔ p ∈ xs := by
  rw [← Board.mem_toSet, Board.toSet_ofList]
  exact Iff.rfl

/-- A translated set of entries is the set of entries of the translated list. -/
theorem moved (q : Square) (xs : List Square) :
    moveBy q xs = ink (xs.map (· + q)) := by
  ext z
  change (∃ p ∈ xs, z = p + q) ↔ z ∈ xs.map (· + q)
  rw [List.mem_map]
  exact exists_congr fun _ => and_congr_right fun _ => eq_comm

/-- The two end markers in local coordinates. -/
theorem end_digits : digits 0 [] = ink lastCells := by
  rw [digits, moved, show column 0 = 0 by rfl]
  simp

/-- One step of the word decomposition in local coordinates. -/
theorem next_digits (b : Bool) (w : List Bool) :
    digits 0 (b :: w) = ink (plate b) ∪ digits 1 w := by
  rw [digits, moved, show column 0 = 0 by rfl, zero_add]
  rfl

/-- Each increment advances by the same vector. -/
theorem column_next (k : ℕ) : column (k+1) = column k + jump := by
  ext <;> simp [column, jump, mul_add]

/-- Pull one change of column through a finite set of squares. -/
theorem moved_next (q z : Square) (xs : List Square) :
    z + jump ∈ moveBy (q + jump) xs ↔ z ∈ moveBy q xs := by
  change (∃ p ∈ xs, z + jump = p + (q + jump)) ↔ ∃ p ∈ xs, z = p + q
  simp only [← add_assoc, add_right_cancel_iff]

/-- Shifting every digit and the stop translates the complete suffix by one column. -/
theorem digits_next (w : List Bool) (k : ℕ) (z : Square) :
    z + jump ∈ digits (k+1) w ↔ z ∈ digits k w := by
  induction w generalizing k with
  | nil => rw [digits, digits, column_next, moved_next]
  | cons b w ih =>
    rw [digits, digits, Set.mem_union, Set.mem_union, ih, column_next,
      add_right_comm (column k) jump, moved_next]

/-- In particular, the next unread string is a translated copy of the input layout. -/
theorem tail_image (w : List Bool) :
    digits 1 w = (fun p => p + jump) '' digits 0 w := by
  ext z
  constructor
  · intro h
    exact ⟨z - jump, (digits_next w 0 _).mp (by rwa [sub_add_cancel]), sub_add_cancel _ _⟩
  · rintro ⟨p,hp,rfl⟩
    exact (digits_next w 0 _).mpr hp

/-- The first column begins at level 142. Only the two digit patterns and the stop can
occur below level 254. -/
theorem first_column {w : List Bool} {z : Square} (h : z ∈ digits 0 w) :
    142 ≤ z.1 + z.2 ∧ (z ∈ choices ++ lastCells ∨ 254 ≤ z.1 + z.2) := by
  induction w generalizing z with
  | nil =>
    rw [end_digits] at h
    have hc : lastCells.all (fun p => decide (142 ≤ p.1 + p.2)) = true := by decide +kernel
    exact ⟨of_decide_eq_true (List.all_eq_true.mp hc z h), Or.inl (List.mem_append_right _ h)⟩
  | cons b w ih =>
    rw [next_digits] at h
    rcases h with hp | ht
    · have hc : choices.all (fun p => decide (142 ≤ p.1 + p.2)) = true := by decide +kernel
      have hm : z ∈ choices := by
        cases b
        · exact List.mem_append_left _ hp
        · exact List.mem_append_right _ hp
      exact ⟨of_decide_eq_true (List.all_eq_true.mp hc z hm), Or.inl (List.mem_append_left _ hm)⟩
    · rw [tail_image] at ht
      rcases ht with ⟨p,hp,rfl⟩
      have hm := (ih hp).1
      change 142 ≤ p.1 + 56 + (p.2 + 56) ∧ (_ ∨ 254 ≤ p.1 + 56 + (p.2 + 56))
      exact ⟨by omega, Or.inr (by omega)⟩

/-- None of the initially unread squares can occur at an accepted approach departure. -/
theorem approach_free {p : Square} (h : approach p = true) (w : List Bool) :
    p ∉ digits 0 w := by
  simp only [approach, Bool.and_eq_true, decide_eq_true_eq, Bool.not_eq_true'] at h
  have hn : p ∉ choices := fun hm => by
    have := mem_list.mpr hm
    simp [h.2] at this
  intro hp
  rcases w with _ | ⟨b,w⟩
  · rw [end_digits] at hp
    have hc : lastCells.all (fun q => decide (161 < q.1 + q.2)) = true := by decide +kernel
    exact (not_lt.mpr h.1) (of_decide_eq_true (List.all_eq_true.mp hc p hp))
  · rw [next_digits] at hp
    rcases hp with he | ht
    · apply hn
      cases b
      · exact List.mem_append_left _ he
      · exact List.mem_append_right _ he
    · rw [tail_image] at ht
      rcases ht with ⟨q,hq,rfl⟩
      have hh := (first_column hq).1
      have hb := h.1
      change q.1 + 56 + (q.2 + 56) ≤ 161 at hb
      omega

/-- Every unread suffix square misses the departure mask for this digit. -/
theorem clear_free {p : Square} (h : clear p = true) (w : List Bool) :
    p ∉ digits 1 w := by
  simp only [clear, Bool.and_eq_true, decide_eq_true_eq, Bool.not_eq_true'] at h
  intro hp
  rw [tail_image] at hp
  rcases hp with ⟨q,hq,rfl⟩
  rcases (first_column hq).2 with hm | hi
  · have hb := mem_list.mpr (List.mem_map_of_mem (f := (· + jump)) hm)
    change (Board.ofList beyond).mem (q + jump) = true at hb
    simp [h.2] at hb
  · have hh := h.1
    change q.1 + 56 + (q.2 + 56) ≤ 305 at hh
    omega

/-- Lists give finite sets; duplicates are irrelevant. -/
theorem ink_finite (xs : List Square) : (ink xs).Finite := by
  apply Set.Finite.subset xs.toFinset.finite_toSet
  intro p hp
  exact List.mem_toFinset.mpr hp

/-- Count a list as a set, using its list of distinct sites. -/
theorem ink_card (xs : List Square) : (ink xs).ncard = xs.toFinset.card := by
  have he : ink xs = (↑xs.toFinset : Set Square) := by
    ext p
    exact List.mem_toFinset.symm
  rw [he, Set.ncard_coe_finset]

/-- Every digit has five distinct sites; these may all be inspected before the next column. -/
theorem plate_data (b : Bool) :
    (ink (plate b)).ncard = 5 ∧ (plate b).all clear = true := by
  rw [ink_card]
  cases b <;> decide +kernel

/-- Translation, disjointness and the size of one plate give a word count by induction. -/
theorem digits_count (w : List Bool) :
    (digits 0 w).Finite ∧ (digits 0 w).ncard = 5*w.length+2 := by
  induction w with
  | nil =>
    rw [end_digits, ink_card]
    exact ⟨ink_finite _, by decide +kernel⟩
  | cons b w ih =>
    rw [next_digits]
    have hd : Disjoint (ink (plate b)) (digits 1 w) := by
      exact Set.disjoint_left.mpr fun p hp =>
        clear_free (List.all_eq_true.mp (plate_data b).2 p hp) w
    have hf : (digits 1 w).Finite := by rw [tail_image]; exact ih.1.image _
    refine ⟨(ink_finite _).union hf, ?_⟩
    rw [Set.ncard_union_eq hd (ink_finite _) hf, (plate_data b).1, tail_image,
      Set.ncard_image_of_injective _ (add_left_injective _), ih.2, List.length_cons]
    omega

/-- The starting square of ink, all digits and both stop marks are pairwise disjoint parts
of the given layout. The count also holds on the empty string. -/
theorem binary_count (w : List Bool) :
    (binary w).Finite ∧ (binary w).ncard = 5*w.length+3 := by
  have hf := (digits_count w).1
  have h0 : firstCells.all approach = true := by decide +kernel
  have hd : Disjoint (ink firstCells) (digits 0 w) :=
    Set.disjoint_left.mpr fun p hp => approach_free (List.all_eq_true.mp h0 p hp) w
  have hc : (ink firstCells).ncard = 1 := by rw [ink_card]; decide +kernel
  change (ink firstCells ∪ digits 0 w).Finite ∧ (ink firstCells ∪ digits 0 w).ncard = _
  refine ⟨(ink_finite _).union hf, ?_⟩
  rw [Set.ncard_union_eq hd (ink_finite _) hf, hc, (digits_count w).2]
  omega

end AntQuestions.Remainder
