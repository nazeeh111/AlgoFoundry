import Contrast

/-! An acceptance module. The accompanying Python script checks the
JSON argmax and its correspondence with the three concrete instances. -/
open Tally
namespace Acceptance

def first : Encoder := ⟨true, .high, .flip⟩
def learned : Encoder := ⟨true, .both, .flip⟩
def small : Encoder := ⟨false, .both, .flip⟩
def supervised : Encoder := ⟨false, .either, .flip⟩

def oddTwos (p : Counts) : Bool := p.2.2.1 % 2 == 1
def anyTwos (p : Counts) : Bool := 0 < p.2.2.1

theorem hiddenTie : countLinks first m6 = countLinks first m10 :=
  retained first (by decide)

theorem teacherCertificate (e : Encoder)
    (a : countLinks e m1 ≠ countLinks e m2)
    (b : countLinks e m15 ≠ countLinks e m30) :
    countLinks e m6 = countLinks e m10 :=
  retained e ((first_converse e).mp ⟨a,b⟩)

theorem unlabeled (f : Forest) :
    Optimal f (total learned.op learned.u false true f) :=
  comparison_to_optimum learned oddTwos (by decide) false true (by decide) f

theorem compact (f : Forest) :
    Optimal f (total small.op small.u false true f) :=
  comparison_to_optimum small oddTwos (by decide) false true (by decide) f

theorem labeled (f : Forest) :
    Optimal f (total supervised.op supervised.u true false f) :=
  comparison_to_optimum supervised anyTwos (by decide) true false (by decide) f

def fork3 : Forest := .node (.node .nil (.node .nil .nil)) .nil

/-- An alternative that passes the path measurement and fails at a fork. -/
theorem wrongRule :
    total .parity .flip true false chain3 = 1 ∧
    ¬ Optimal fork3 (total .parity .flip true false fork3) := by
  constructor
  · decide
  · intro h
    have q := h.2 (score fork3) (optimalScore fork3).1
    exact (by decide : ¬ (score fork3 ≤ total .parity .flip true false fork3)) q

#print axioms Tally.optimalScore
#print axioms Tally.first_converse
#print axioms Tally.misleading
#print axioms Tally.comparison_to_optimum
#print axioms Acceptance.teacherCertificate
#print axioms Acceptance.hiddenTie
#print axioms Acceptance.unlabeled
#print axioms Acceptance.compact
#print axioms Acceptance.labeled
#print axioms Acceptance.wrongRule

end Acceptance
