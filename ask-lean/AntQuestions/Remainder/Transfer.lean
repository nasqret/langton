/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Comparison

/-!
# A finite period in a translated region

The finite walk is run only in local coordinates. Its period check is transferred to
the actual state, with no restriction on the unknown exterior of the board. The proof
then uses the library's region theorem to extend the period for all time.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- With no extra ink there is ordinary translated agreement at every observed square. -/
theorem Tracks.cell {s t : State} {o : Square} {D : Square → Bool}
    (h : Tracks s t o D ∅) {p : Square} (hd : D p = true) :
    p + o ∈ s.black ↔ p ∈ t.black :=
  (h.ink p hd).trans (or_iff_left (Set.notMem_empty _))

/-- The ant visits the translated comparison region throughout one computed period.
Afterwards the common shift perpetuates the comparison, regardless of earlier ink. -/
theorem Tracks.forever {s : State} {t : Run} {o : Square} {D L : Square → Bool} {v : Square}
    (h : Tracks s t.state o D ∅) (hv : v ≠ 0)
    (hL : ∀ {p}, L p = true → L (p + v) = true) (hD : ∀ {p}, L p = true → D p = true)
    (hp : (t.walk 104).pos = t.pos + v) (hh : (t.walk 104).heading = t.heading)
    (hc : ∀ p : Square, L p = true →
      (p + v ∈ (t.walk 104).state.black ↔ p ∈ t.state.black))
    (hvis : visits t L 104 = true) : Highway s 104 v := by
  have ht (i : ℕ) (hi : i ≤ 104) :
      Tracks (step^[i] s) (t.walk i).state o D ∅ :=
    h.follow fun _ hj => ⟨hD (visits_at hvis (hj.trans_le hi)), Set.notMem_empty _⟩
  have he := ht 104 (by decide)
  refine Highway.of_region (H := {z | ∃ p, L p = true ∧ z = p + o}) (by decide) hv
    ?_ ?_ (he.heading.trans (hh.trans h.heading.symm)) ?_ ?_
  · rintro _ ⟨p,hp',rfl⟩
    exact ⟨p + v, hL hp', add_right_comm _ _ _⟩
  · rw [he.pos, h.pos]
    exact (congrArg (· + o) hp).trans (add_right_comm _ _ _)
  · rintro _ ⟨p,hp',rfl⟩
    rw [add_right_comm p o v, he.cell (hD (hL hp')), h.cell (hD hp')]
    exact hc p hp'
  · intro i hi
    exact ⟨_, visits_at hvis hi, (ht _ hi.le).pos⟩

/-- Two sparse lists witness the complete sets before and after the period. Checking
both lists also controls white squares everywhere in the infinite region. -/
def paintTest (s t : Run) (v : Square) (L : Square → Bool) (xs ys : List Square) : Bool :=
  decide (s.black.bits = (Board.ofList xs).bits ∧ t.black.bits = (Board.ofList ys).bits) &&
  xs.all (fun p => !L p || t.black.mem (p + v)) &&
  ys.all (fun p => !L (p - v) || s.black.mem (p - v))

/-- A successful comparison in both directions proves region agreement at every point. -/
theorem paint_spec {s t : Run} {v : Square} {L : Square → Bool} {xs ys : List Square}
    (h : paintTest s t v L xs ys = true) (p : Square) (hp : L p = true) :
    p + v ∈ t.state.black ↔ p ∈ s.state.black := by
  simp only [paintTest, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
    Bool.or_eq_true, Bool.not_eq_true'] at h
  constructor
  · intro hmem
    change p + v ∈ t.black.toSet at hmem
    rw [Board.ext h.1.1.2, Board.toSet_ofList] at hmem
    have hn := h.2 _ hmem
    rw [add_sub_cancel_right] at hn
    exact hn.resolve_left (by simp [hp])
  · intro hmem
    change p ∈ s.black.toSet at hmem
    rw [Board.ext h.1.1.1, Board.toSet_ofList] at hmem
    exact (h.1.2 _ hmem).resolve_left (by simp [hp])

end AntQuestions.Remainder
