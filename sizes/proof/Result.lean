import Sizes
namespace Langton.InverseSizes
open TimeDual

theorem iter_next (s : Sparse) (n : Nat) :
    Sparse.iter (n+1) s = (Sparse.iter n s).step := by
  induction n generalizing s with
  | zero => rfl
  | succ n ih => exact ih s.step

theorem distinct (t : Nat) : (atBack t).black.Nodup := by
  induction t with
  | zero => change core.Nodup; decide
  | succ t ih =>
    rw [show atBack (t+1) = (atBack t).step from iter_next dual t]
    simp only [Sparse.step,Sparse.toggle]
    split
    · exact ih.filter _
    · exact List.nodup_cons.mpr ⟨by assumption,ih⟩

private theorem remove_one (zs : List Point) (p : Point) (nd : zs.Nodup) (inZ : p ∈ zs) :
    (zs.filter (· != p)).length + 1 = zs.length := by
  induction zs with
  | nil => simp at inZ
  | cons q qs ih =>
    obtain ⟨fresh,nd'⟩ := List.nodup_cons.mp nd
    by_cases same : q = p
    · subst q
      have eq : qs.filter (· != p) = qs := by
        apply List.filter_eq_self.mpr
        intro z hz
        have h : z ≠ p := by intro e; exact fresh (e ▸ hz)
        simp [h]
      simp [List.filter,eq]
    · have h : p ∈ qs := (List.mem_cons.mp inZ).resolve_left (Ne.symm same)
      have := ih nd' h
      have neq : (q != p) = true := by simpa using same
      simp only [List.filter,neq,List.length_cons]
      omega

theorem change_count (t : Nat) :
    if read (run t dual.toState) then count (t+1) + 1 = count t
    else count (t+1) = count t + 1 := by
  have nd := distinct t
  rw [←Sparse.iter_toState]
  change (if decide ((atBack t).pos ∈ (atBack t).black) then _ else _)
  unfold count
  rw [show atBack (t+1) = (atBack t).step from iter_next dual t]
  by_cases hit : (atBack t).pos ∈ (atBack t).black
  · simpa [Sparse.step,Sparse.toggle,hit] using remove_one _ _ nd hit
  · simp [Sparse.step,Sparse.toggle,hit]

theorem gain (k : Nat) : count (804+k+104) = count (804+k) + 12 := by
  induction k with
  | zero =>
    change count 908 = count 804 + 12
    rw [check_counts.1,check_counts.2]
  | succ k ih =>
    have eq := (flight.2.2 k).2.2
    rw [←run_add,←run_add,←Nat.add_assoc] at eq
    have a := change_count (804+k)
    have b := change_count (804+k+104)
    rw [eq] at b
    change count (804+k+1+104) = count (804+k+1) + 12
    rw [show 804+k+1+104 = 804+k+104+1 by omega]
    split at a <;> rename_i h
    · rw [if_pos h] at b
      omega
    · rw [if_neg h] at b
      omega

theorem population (m : Nat) : count (804+104*m) = 124+12*m := by
  induction m with
  | zero => exact check_counts.1
  | succ m ih =>
    rw [Nat.mul_succ,Nat.mul_succ,←Nat.add_assoc,gain,ih,Nat.add_assoc]

theorem interpolate (t n : Nat) (lo : 12 ≤ n) (hi : n ≤ count t) :
    ∃ k, k ≤ t ∧ count k = n := by
  induction t with
  | zero =>
    have base : count 0 = 12 := rfl
    exact ⟨0,Nat.le_refl _,by omega⟩
  | succ t ih =>
    by_cases small : n ≤ count t
    · obtain ⟨k,hk,h⟩ := ih small
      exact ⟨k,by omega,h⟩
    · have turn := change_count t
      refine ⟨t+1,Nat.le_refl _,?_⟩
      split at turn <;> omega

/-- A list counts precisely the support, with no repetitions. -/
def Exact (s : State) (n : Nat) : Prop :=
  ∃ zs : List Point, zs.Nodup ∧ zs.length = n ∧ ∀ z, s.colouring z = true ↔ z ∈ zs

/-- Unconditional. One can give any such budget and recover the same *complete*
    target state, including all colours, in an explicitly bounded number of steps. -/
theorem every_size (n : Nat) (lo : 12 ≤ n) :
    ∃ s t, Exact s n ∧ t ≤ 804+104*((n+11)/12) ∧ run t s = cai := by
  have hi : n ≤ count (804+104*((n+11)/12)) := by rw [population]; omega
  obtain ⟨k,hk,h⟩ := interpolate _ n lo hi
  refine ⟨start k,k,⟨(atBack k).black,distinct k,h,?_⟩,hk,recovers k⟩
  intro z
  exact decide_eq_true_iff

def EventuallyPeriodic (s : State) : Prop :=
  ∃ a p : Nat, 0 < p ∧ ∀ i, read (run (a+i+p) s) = read (run (a+i) s)

theorem nonperiodic_family (target : ¬ EventuallyPeriodic cai) (n : Nat) (lo : 12 ≤ n) :
    ∃ s, Exact s n ∧ ¬ EventuallyPeriodic s := by
  obtain ⟨s,t,hn,_,h⟩ := every_size n lo
  refine ⟨s,hn,?_⟩
  rintro ⟨a,p,hp,per⟩
  apply target
  refine ⟨a,p,hp,?_⟩
  intro i
  rw [←h,←run_add,←run_add]
  rw [show t+(a+i+p) = a+(t+i)+p by omega,show t+(a+i) = a+(t+i) by omega]
  exact per (t+i)

#print axioms every_size
#print axioms nonperiodic_family
end Langton.InverseSizes
