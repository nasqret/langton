import SizeBase

/-! A concrete, unbounded family of predecessors of Cai's public board.
No forward nonperiodicity oracle is needed for the reachability theorem. -/
namespace Langton.InverseSizes
open TimeDual

def core : List Point := [(-2,1),(1,9),(1,11),(2,-11),(2,-3),(2,0),
  (2,11),(3,-10),(4,10),(9,-2),(9,4),(11,-1)]

def cai : State := (Sparse.mk (0,0) .north core).toState
def dual : Sparse := ⟨(0,-1), .south, core⟩
def atBack (t : Nat) := Sparse.iter t dual
def start (t : Nat) := face (atBack t).toState
def count (t : Nat) := (atBack t).black.length

theorem recovers (t : Nat) : run t (start t) = cai := by
  unfold start atBack
  rw [Sparse.iter_toState]
  have h := run_mirror dual.toState 0 t
  rw [Nat.zero_add] at h
  exact h

def front (p : Point) := decide (17 ≤ p.2-p.1)

set_option maxHeartbeats 4000000
set_option maxRecDepth 100000

theorem reverse_cert : Sparse.certificate front (-2,2) 104 (atBack 804) = true := by
  decide +kernel

theorem check_counts : count 804 = 124 ∧ count 908 = 136 := by
  decide +kernel

theorem flight : IsHighway (run 804 dual.toState) 104 (-2,2) := by
  rw [←Sparse.iter_toState]
  apply Sparse.certificate_highway (inside := front) (by decide) (by decide) _ reverse_cert
  intro p h
  have h' : 17 ≤ p.2 - p.1 := of_decide_eq_true h
  exact decide_eq_true (by show 17 ≤ (p.2 + 2) - (p.1 + -2); omega)

end Langton.InverseSizes
