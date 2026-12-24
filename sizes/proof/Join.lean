import Result
import Cai

/-! Only the namespace of the upstream proof is changed. The transition
    lemma connects the two independent definitions for every board and pose. -/
namespace Langton.InverseSizes

def vector : Dir → Point
  | .north => (0,1)
  | .east => (1,0)
  | .south => (0,-1)
  | .west => (-1,0)

def exportState (s : State) : Cai.State :=
  ⟨fun x y => s.colouring (x,y),s.pos.1,s.pos.2,(vector s.dir).1,(vector s.dir).2⟩

private theorem colors (b : Colouring) (x y : Int) :
    (fun a c => flip b (x,y) (a,c)) =
      (fun a c => if a=x ∧ c=y then !(b (x,y)) else b (a,c)) := by
  funext a c
  by_cases eq : a=x ∧ c=y
  · rcases eq with ⟨rfl,rfl⟩
    simp [flip]
  · simp [flip,eq]

theorem export_step (s : State) : exportState (step s) = Cai.step (exportState s) := by
  rcases s with ⟨⟨x,y⟩,d,b⟩
  have hc := colors b x y
  cases d <;> cases ht : b (x,y) <;>
    simp only [exportState,step,Cai.step,read,ht,turn,advance,vector,hc,
      Bool.false_eq_true,↓reduceIte,Int.add_zero,Int.neg_zero,Int.neg_neg,Int.sub_eq_add_neg]

theorem export_run (n : Nat) (s : State) :
    exportState (run n s) = Cai.run n (exportState s) := by
  induction n generalizing s with
  | zero => rfl
  | succ n ih =>
    rw [Sparse.run_succ_start,ih,export_step]
    rfl

theorem same_seed : exportState cai = Cai.start := by
  have h : (fun a b : Int => decide ((a,b) ∈ core)) =
      (fun a b : Int => Cai.cells.contains (a,b)) := by
    funext a b
    change decide ((a,b) ∈ core) = core.contains (a,b)
    simp
  exact congrArg (fun f => Cai.State.mk f 0 0 0 1) h

theorem same_symbol (t : Nat) : read (run t cai) = Cai.turn t := by
  have eq := export_run t cai
  rw [same_seed] at eq
  unfold Cai.turn
  rw [←eq]
  rfl

theorem target : ¬ EventuallyPeriodic cai := by
  rintro ⟨a,p,hp,h⟩
  apply Cai.never_periodic p hp
  refine ⟨a,?_⟩
  intro t ht
  rw [←same_symbol,←same_symbol]
  simpa only [Nat.add_sub_of_le ht] using h (t-a)

/-- Every prescribed population of at least twelve admits a finite start
    with non-eventually-periodic turn sequence. -/
theorem all_sizes_nonperiodic (n : Nat) (hn : 12 ≤ n) :
    ∃ s, Exact s n ∧ ¬ EventuallyPeriodic s :=
  nonperiodic_family target n hn

#print axioms all_sizes_nonperiodic
end Langton.InverseSizes
