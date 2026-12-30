/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module
public import LangtonAnt.EmptyGrid

/-!
# Black squares for a binary word

Read the bits from left to right, most significant first. Each bit contributes five
black squares. One square precedes the word and two more mark its end.
-/

@[expose] public section
open LangtonAnt

namespace AntQuestions

def firstCells : List Square :=
  [(3,1)]

def lastCells : List Square :=
  [(129,64), (161,32)]

/-- The five squares of one digit. -/
def digitCells : List Square :=
  [(135,68), (140,90), (150,34), (181,54), (185,74)]

/-- For a one, shift the zero group 52 columns west and ten rows north. -/
def place (b : Bool) : Square := if b then (-52,10) else (0,0)

def moveBy (q : Square) (xs : List Square) : Set Square :=
  {z | ∃ p ∈ xs, z = (p.1 + q.1,p.2 + q.2)}

def referenceFrom (s : State) (T : ℕ) : Prop :=
  ∀ i, ReadsBlack s (T+i) ↔ ReadsBlack (start ∅) (9977+i)

def column (k : ℕ) : Square := (56*(k : ℤ),56*(k : ℤ))

def digits : ℕ → List Bool → Set Square
  | k, [] => moveBy (column k) lastCells
  | k, b::bs =>
    moveBy (column k + place b) digitCells ∪ digits (k+1) bs

def binary (w : List Bool) : Set Square :=
  {p | p ∈ firstCells} ∪ digits 0 w

def residue (w : List Bool) := w.foldl
  (fun r b => (2*r + if b then 1 else 0)%3) 0

def driftFor (r : ℕ) : Square :=
  if r=0 then (2,2) else if r=1 then (-2,2) else (2,-2)

def RemainderClaim : Prop := ∀ w : List Bool, w ≠ [] →
  (binary w).Finite ∧ (binary w).ncard = 5*w.length+3 ∧
  EndsOnHighway (start (binary w)) ∧
  ∃ T : ℕ, Highway (step^[T] (start (binary w))) 104 (driftFor (residue w))

end AntQuestions
