import Std

/-! Dynamics of the right-on-white, left-on-black square-lattice ant. -/

namespace Langton

abbrev Point := Int × Int
abbrev Colouring := Point → Bool

inductive Dir where
  | north | east | south | west
  deriving DecidableEq, BEq, Repr, Inhabited

structure State where
  pos : Point
  dir : Dir
  colouring : Colouring

/-- Translate a cell by a vector; the vector is the first argument. -/
def shift (v p : Point) : Point := (p.1 + v.1, p.2 + v.2)

@[simp] theorem shift_zero (p : Point) : shift (0, 0) p = p := by
  cases p <;> simp [shift]

theorem shift_injective (v : Point) {p q : Point} (h : shift v p = shift v q) : p = q := by
  apply Prod.ext
  · have hx := congrArg Prod.fst h
    change p.1 + v.1 = q.1 + v.1 at hx
    omega
  · have hy := congrArg Prod.snd h
    change p.2 + v.2 = q.2 + v.2 at hy
    omega

@[simp] theorem shift_eq_shift_iff (v p q : Point) : shift v p = shift v q ↔ p = q :=
  ⟨shift_injective v, congrArg (shift v)⟩

def advance (p : Point) : Dir → Point
  | .north => (p.1, p.2 + 1)
  | .east  => (p.1 + 1, p.2)
  | .south => (p.1, p.2 - 1)
  | .west  => (p.1 - 1, p.2)

/-- False denotes white and true denotes black. -/
def turn : Dir → Bool → Dir
  | .north, false => .east
  | .east,  false => .south
  | .south, false => .west
  | .west,  false => .north
  | .north, true  => .west
  | .west,  true  => .south
  | .south, true  => .east
  | .east,  true  => .north

def flip (b : Colouring) (atPoint : Point) : Colouring :=
  fun p => if p = atPoint then !(b p) else b p

def read (s : State) : Bool := s.colouring s.pos

def step (s : State) : State :=
  let d := turn s.dir (read s)
  ⟨advance s.pos d, d, flip s.colouring s.pos⟩

def run : Nat → State → State
  | 0, s => s
  | n + 1, s => step (run n s)

@[simp] theorem run_zero (s : State) : run 0 s = s := rfl
@[simp] theorem run_succ (n : Nat) (s : State) : run (n + 1) s = step (run n s) := rfl

theorem run_add (m n : Nat) (s : State) : run (m + n) s = run n (run m s) := by
  induction n with
  | zero => rfl
  | succ n ih => simp only [Nat.add_succ, run_succ, ih]

theorem advance_shift (v p : Point) (d : Dir) : advance (shift v p) d = shift v (advance p d) := by
  cases d <;> apply Prod.ext <;> dsimp [advance, shift] <;> omega

/-- Infinite recurrence of the head, heading and read symbol up to one translation. -/
def IsHighway (s : State) (period : Nat) (v : Point) : Prop :=
  0 < period ∧ v ≠ (0, 0) ∧ ∀ t, (run (t + period) s).pos = shift v (run t s).pos ∧
    (run (t + period) s).dir = (run t s).dir ∧ read (run (t + period) s) = read (run t s)

/-- The later configuration agrees with the earlier one after translation, on cells
    indexed by the earlier window. The agreement includes the full head pose. -/
structure Matches (R : Point → Prop) (v : Point) (a b : State) : Prop where
  pos : b.pos = shift v a.pos
  dir : b.dir = a.dir
  colouring : ∀ p, R p → b.colouring (shift v p) = a.colouring p

namespace Matches

theorem read_eq {R v a b} (h : Matches R v a b) (ha : R a.pos) : read b = read a := by
  simpa only [read, h.pos] using h.colouring a.pos ha

theorem step {R v a b} (h : Matches R v a b) (ha : R a.pos) :
    Matches R v (Langton.step a) (Langton.step b) := by
  have hr := h.read_eq ha
  constructor
  · change advance b.pos (turn b.dir (read b)) = shift v (advance a.pos (turn a.dir (read a)))
    rw [h.pos, h.dir, hr, advance_shift]
  · change turn b.dir (read b) = turn a.dir (read a)
    rw [h.dir, hr]
  · intro p hp
    change flip b.colouring b.pos (shift v p) = flip a.colouring a.pos p
    simp only [flip, h.pos, shift_eq_shift_iff, h.colouring p hp]

end Matches

/-- Once a forward-closed window replicates for one complete block, every phase
    remains in that window and replicates forever. The earlier colouring is read at
    every cell of the window, including cells away from the head. -/
theorem pump_with_residence {R : Point → Prop} {v : Point} {s : State} {period : Nat}
    (hperiod : 0 < period) (closed : ∀ p, R p → R (shift v p))
    (inside : ∀ i, i < period → R (run i s).pos) (one : Matches R v s (run period s)) :
    ∀ t, R (run t s).pos ∧ Matches R v (run t s) (run (t + period) s) := by
  intro t
  induction t using Nat.strongRecOn with
  | ind t ih =>
    constructor
    · by_cases h : t < period
      · exact inside t h
      · let k := t - period
        have hk : k < t := by dsimp [k]; omega
        have he : k + period = t := by dsimp [k]; omega
        obtain ⟨hr, hm⟩ := ih k hk
        rw [← he, hm.pos]
        exact closed _ hr
    · cases t with
      | zero => simpa only [Nat.zero_add, run_zero] using one
      | succ n =>
        obtain ⟨hr, hm⟩ := ih n (Nat.lt_succ_self n)
        simpa only [Nat.succ_add, run_succ] using hm.step hr

theorem highway_of_window {R : Point → Prop} {v : Point} {s : State} {period : Nat}
    (hperiod : 0 < period) (hv : v ≠ (0, 0)) (closed : ∀ p, R p → R (shift v p))
    (inside : ∀ i, i < period → R (run i s).pos) (one : Matches R v s (run period s)) :
    IsHighway s period v := by
  refine ⟨hperiod, hv, ?_⟩
  intro t
  obtain ⟨hr, hm⟩ := pump_with_residence hperiod closed inside one t
  exact ⟨hm.pos, hm.dir, hm.read_eq hr⟩

/-- A finite list represents precisely the black cells. Duplicate entries are harmless. -/
structure Sparse where
  pos : Point
  dir : Dir
  black : List Point

namespace Sparse

def toState (s : Sparse) : State :=
  ⟨s.pos, s.dir, fun p => decide (p ∈ s.black)⟩

def toggle (cells : List Point) (p : Point) : List Point :=
  if p ∈ cells then cells.filter (· != p) else p :: cells

theorem mem_toggle (cells : List Point) (p q : Point) :
    (q ∈ toggle cells p) ↔ (if q = p then q ∉ cells else q ∈ cells) := by
  by_cases h : q = p
  · subst q
    by_cases hm : p ∈ cells <;> simp [toggle, hm]
  · by_cases hm : p ∈ cells <;> simp [toggle, h, hm]

def step (s : Sparse) : Sparse :=
  let d := turn s.dir (decide (s.pos ∈ s.black))
  ⟨advance s.pos d, d, toggle s.black s.pos⟩

theorem step_toState (s : Sparse) : s.step.toState = Langton.step s.toState := by
  cases s with
  | mk p d cells =>
    apply congrArg (State.mk _ _)
    funext q
    change decide (q ∈ toggle cells p) = (if q = p then !decide (q ∈ cells) else decide (q ∈ cells))
    by_cases h : q = p <;> simp [mem_toggle, h]

def iter : Nat → Sparse → Sparse
  | 0, s => s
  | n+1, s => iter n (step s)

theorem run_succ_start (n : Nat) (s : State) :
    run (n+1) s = run n (Langton.step s) := by
  induction n with
  | zero => rfl
  | succ n ih => exact congrArg Langton.step ih

theorem iter_toState (n : Nat) (s : Sparse) : (iter n s).toState = run n s.toState := by
  induction n generalizing s with
  | zero => rfl
  | succ n ih => rw [iter, ih, step_toState, ←run_succ_start]

/-- Tests every departure, including step zero and excluding the final arrival. -/
def stays (inside : Point → Bool) : Nat → Sparse → Bool
  | 0, _ => true
  | n+1, s => inside s.pos && stays inside n (step s)

theorem stays_sound {inside : Point → Bool} {n : Nat} {s : Sparse}
    (h : stays inside n s = true) :
    ∀ i, i < n → inside (run i s.toState).pos = true := by
  induction n generalizing s with
  | zero => intro i hi; omega
  | succ n ih =>
    obtain ⟨first, rest⟩ := Bool.and_eq_true_iff.mp h
    intro i hi
    cases i with
    | zero => exact first
    | succ i =>
      have h' := ih (s := step s) rest i (by omega)
      rw [step_toState, ← run_succ_start] at h'
      exact h'

/-- The pullback coordinate of a possible final black cell. -/
def unshift (v q : Point) : Point := (q.1-v.1, q.2-v.2)

theorem unshift_shift (v p : Point) : unshift v (shift v p) = p := by
  cases p
  simp [unshift, shift]

/-- Test the forward and backward inclusions only on listed black cells. -/
def checkMatch (inside : Point → Bool) (v : Point) (s t : Sparse) : Bool :=
  decide (t.pos = shift v s.pos) && decide (t.dir = s.dir) &&
  s.black.all (fun p => !(inside p) || decide (shift v p ∈ t.black)) &&
  t.black.all (fun q => !(inside (unshift v q)) || decide (unshift v q ∈ s.black))

theorem matches_sound {inside : Point → Bool} {v : Point} {s t : Sparse}
    (h : checkMatch inside v s t = true) :
    Matches (fun p => inside p = true) v s.toState t.toState := by
  simp only [checkMatch, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at h
  obtain ⟨⟨⟨hp, hd⟩, forward⟩, backward⟩ := h
  refine ⟨hp, hd, ?_⟩
  intro p hInside
  change decide (shift v p ∈ t.black) = decide (p ∈ s.black)
  by_cases hb : p ∈ s.black
  · have h' := forward p hb
    simpa [hInside, hb] using h'
  · have hn : shift v p ∉ t.black := by
      intro hm
      have h' := backward (shift v p) hm
      simp [unshift_shift, hInside, hb] at h'
    simp [hn, hb]

/-- A finite check for an infinite translating trace on a forward-closed region. -/
def certificate (inside : Point → Bool) (v : Point) (period : Nat) (s : Sparse) : Bool :=
  stays inside period s && checkMatch inside v s (iter period s)

theorem certificate_highway {inside : Point → Bool} {s : Sparse} {v : Point} {period : Nat}
    (positive : 0 < period) (moves : v ≠ (0, 0))
    (closed : ∀ p, inside p = true → inside (shift v p) = true)
    (passes : certificate inside v period s = true) : IsHighway s.toState period v := by
  obtain ⟨hs, hm⟩ := Bool.and_eq_true_iff.mp passes
  have one := matches_sound hm
  rw [iter_toState] at one
  exact highway_of_window positive moves closed (stays_sound hs) one

end Sparse
end Langton

/-! Reversing the directed edge on which an ant arrives puts its inverse evolution
back into the ordinary right-on-white model, with the same colouring. -/
namespace Langton.TimeDual

def opposite : Dir → Dir
  | .north => .south | .east => .west | .south => .north | .west => .east

/-- The observer facing backwards stands one step behind the forward head. -/
def face (s : State) : State :=
  ⟨advance s.pos (opposite s.dir), opposite s.dir, s.colouring⟩

private theorem undo_advance (p : Point) (d : Dir) :
    advance (advance p d) (opposite d) = p := by
  cases d <;> apply Prod.ext <;> dsimp [advance,opposite] <;> omega

@[simp] theorem face_face (s : State) : face (face s) = s := by
  obtain ⟨p,d,b⟩ := s
  have inv (e : Dir) : opposite (opposite e) = e := by cases e <;> rfl
  have undo := undo_advance p (opposite d)
  rw [inv] at undo
  simp only [face,inv,undo]

theorem pos_face_step (s : State) : (face (step s)).pos = s.pos :=
  undo_advance _ _

theorem read_face_step (s : State) : read (face (step s)) = !read s := by
  change flip s.colouring s.pos (face (step s)).pos = _
  simp [pos_face_step,flip,read]

theorem step_face_step (s : State) : step (face (step s)) = face s := by
  have dir : turn (opposite (turn s.dir (read s))) (!read s) = opposite s.dir := by
    cases s.dir <;> cases read s <;> rfl
  have colouring : flip (flip s.colouring s.pos) s.pos = s.colouring := by
    funext p
    by_cases h : p=s.pos <;> simp [flip,h]
  unfold step
  change State.mk (advance (face (Langton.step s)).pos
    (turn (opposite (turn s.dir (read s))) (read (face (Langton.step s)))))
    (turn (opposite (turn s.dir (read s))) (read (face (Langton.step s))))
    (flip (flip s.colouring s.pos) (face (Langton.step s)).pos) = _
  rw [pos_face_step,read_face_step,dir,colouring]
  rfl

/-- Replaying the last l crossings backwards recovers the complete earlier state. -/
theorem run_mirror (s : State) (k l : Nat) :
    run l (face (run (k+l) s)) = face (run k s) := by
  induction l with
  | zero => rfl
  | succ l ih =>
    rw [Sparse.run_succ_start, Nat.add_succ, run_succ, step_face_step, ih]

end Langton.TimeDual
