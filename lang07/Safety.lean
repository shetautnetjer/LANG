structure Crystal where
  revision : Nat
  checked : Option Nat
  live : Bool
  agreed : Bool

def Safe (s : Crystal) : Prop :=
  s.live = true → s.checked = some s.revision ∧ s.agreed = true

inductive Step : Crystal → Crystal → Prop where
  | verify (s : Crystal) (idle : s.live = false) :
    Step s { s with checked := some s.revision, agreed := true }
  | merge (s : Crystal) (current : s.checked = some s.revision) (ok : s.agreed = true) :
    Step s { s with live := true }
  | edit (s : Crystal) :
    Step s { s with revision := s.revision + 1, live := false, agreed := false }
  | erase (s : Crystal) :
    Step s { s with live := false, checked := none, agreed := false }
  | dispute (s : Crystal) :
    Step s { s with live := false, agreed := false }

theorem preservation {s t : Crystal} (step : Step s t) : Safe t := by
  cases step <;> simp_all [Safe]

-- The economic comparison uses integer risk points, with probability in basis points.
theorem worthChecking (risk loss fee : Nat) :
    fee * 10000 < risk * loss ↔ 0 < risk * loss - fee * 10000 := by
  omega
