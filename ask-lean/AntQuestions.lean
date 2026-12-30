/-
Copyright (c) 2026 Bartosz Naskręcki. All rights reserved.
Released under Apache 2.0 license as described in the file LICENSE.
Authors: Bartosz Naskręcki
-/
module

public import AntQuestions.Remainder.Words

/-!
# The highway direction and the remainder modulo three

AI agents (Claude Code and OpenAI Codex) wrote these files. No person has reviewed them.

For a word of length `n`, a set of `5n + 3` black squares determines the walk.
The word's remainder modulo three selects one of three highway directions.
-/

@[expose] public section

open LangtonAnt

namespace AntQuestions

/-- Every nonempty Boolean word starts with precisely five black squares per digit and
three more, matches the turn tail of the empty grid, and has the requested highway shift. -/
theorem remainder : RemainderClaim := by
  intro w _
  obtain ⟨T,hr,hh⟩ := binary_aligned w
  exact ⟨(Remainder.binary_count w).1, (Remainder.binary_count w).2, ⟨T,hr⟩, T, hh⟩

end AntQuestions
