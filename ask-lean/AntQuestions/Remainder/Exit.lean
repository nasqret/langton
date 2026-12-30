/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Regions
public import AntQuestions.Remainder.Transfer
public import AntQuestions.Remainder.Phase

/-!
# The stop at an arbitrary translated entrance

An exit must establish both infinite periodicity in space and time, and the exact
empty-grid phase. The entire period including the read on its first square is checked.
The ant may have left any ink elsewhere on the grid.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions.Remainder

/-- A stronger departure mask can be relaxed without computing the walk again. -/
theorem visits_relax {s : Run} {A B : Square → Bool} {n : ℕ}
    (h : visits s A n = true) (hle : ∀ {p}, A p = true → B p = true) :
    visits s B n = true := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [visits, Bool.and_eq_true] at h ⊢
    exact ⟨ih h.1, hle h.2⟩

/-- All tests on a period, starting at its aligned phase. -/
def periodTest (r : ℕ) (s : Run) (xs ys : List Square) : Bool :=
  let t := s.walk 104
  let v := driftFor r
  decide (t.pos = s.pos + v ∧ t.heading = s.heading) &&
  visits s (region r) 104 && paintTest s t v (region r) xs ys &&
  decide (sample s 0 104 = word)

/-- Assemble the local period, the infinite strip and the phase of the turn word. -/
theorem period_sound {s : State} {r : ℕ} {o : Square} {t : Run} {xs ys : List Square}
    (ht : Tracks s t.state o (seen r) ∅) (h : periodTest r t xs ys = true) :
    Aligned s r := by
  simp only [periodTest, Bool.and_eq_true, decide_eq_true_eq] at h
  obtain ⟨⟨⟨⟨hp,hh⟩,hv⟩,hc⟩,hw⟩ := h
  have hu : visits t (seen r) 104 = true :=
    visits_relax hv (fun hv' => region_seen hv')
  apply align_checked ht hu hw
  exact ht.forever (L := region r) (v := driftFor r) (drift_ne r)
    (fun hp' => region_closed hp') (fun hp' => region_seen hp') hp hh (paint_spec hc) hv

/-- A finite delay with only observed departures, followed by one complete period. -/
def exitTest (r n : ℕ) (xs ys : List Square) : Bool :=
  let t := atDoor r lastCells
  visits t (seen r) n && periodTest r (t.walk n) xs ys

/-- Every board entering this residue with the empty suffix has the specified highway,
independently of unseen squares. -/
def Exit (r : ℕ) : Prop := ∀ {s : State} {o : Square}, Entry s o r [] → Finished s r

/-- Transfer a checked delay and exit from the local finite representative to the actual ant. -/
theorem exit_sound {r n : ℕ} {xs ys : List Square} (h : exitTest r n xs ys = true) :
    Exit r := by
  rw [exitTest, Bool.and_eq_true] at h
  intro s o he
  refine ⟨n, ?_⟩
  have ht := he.stop.follow (n := n)
    (fun _ hi => ⟨visits_at h.1 hi, Set.notMem_empty _⟩)
  exact period_sound ht h.2

end AntQuestions.Remainder
