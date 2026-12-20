import Std

/-!
A rooted ordered forest, in first-child / next-sibling representation.
A matching of the forest may use at most one of the edges connecting a
root to an extra parent. The Bool index says if such an edge is used,
and that edge counts towards the Nat index. At the top we require false.
-/
namespace Tally

inductive Forest where
  | nil
  | node (children siblings : Forest)
  deriving Repr

open Forest

/-- Structural semantics of a matching, with a single port to a virtual parent. -/
inductive Packing : Forest → Bool → Nat → Prop where
  | nil : Packing .nil false 0
  /-- The first root does not use its parent edge. It may meet a child. -/
  | skip {c r bc br i j} : Packing c bc i → Packing r br j →
      Packing (.node c r) br (i + j)
  /-- The first root takes the parent edge. Both other ports must be clear. -/
  | take {c r i j} : Packing c false i → Packing r false j →
      Packing (.node c r) true (i + j + 1)

def Optimal (f : Forest) (v : Nat) : Prop :=
  Packing f false v ∧ ∀ k, Packing f false k → k ≤ v

/-- At least one root has no available child. -/
def avail : Forest → Bool
  | .nil => false
  | .node c r => (!avail c) || avail r

def score : Forest → Nat
  | .nil => 0
  | .node c r => score c + (avail c).toNat + score r

theorem packing_bound {f : Forest} {b : Bool} {k : Nat} (h : Packing f b k) :
    k ≤ score f + (b && avail f).toNat := by
  induction h with
  | nil => decide
  | @skip c r bc br i j hc hr ic ir =>
    simp only [score, avail]
    cases bc <;> cases br <;> cases h₁ : avail c <;> cases h₂ : avail r <;>
      simp_all [Bool.toNat] <;> omega
  | @take c r i j hc hr ic ir =>
    simp only [score, avail]
    cases h₁ : avail c <;> cases h₂ : avail r <;>
      simp_all [Bool.toNat] <;> omega

theorem attained (f : Forest) :
    Packing f false (score f) ∧
    (avail f = true → Packing f true (score f + 1)) := by
  induction f with
  | nil =>
    constructor
    · exact .nil
    · simp [avail]
  | node c r ic ir =>
    cases e : avail c with
    | false =>
      constructor
      · simpa [score, e] using Packing.skip ic.1 ir.1
      · intro _
        simpa [score, e] using Packing.take ic.1 ir.1
    | true =>
      constructor
      · simpa [score, e] using Packing.skip (ic.2 e) ir.1
      · intro available
        have h : avail r = true := by simpa [avail, e] using available
        simpa [score, e, Nat.add_assoc] using Packing.skip (ic.2 e) (ir.2 h)

theorem optimalScore (f : Forest) : Optimal f (score f) := by
  refine ⟨(attained f).1, ?_⟩
  intro k h
  simpa using packing_bound h

inductive Op where
  | low | both | parity | either | same | high
  deriving DecidableEq, Repr

inductive Unary where
  | low | keep | flip | high
  deriving DecidableEq, Repr

def applyOp : Op → Bool → Bool → Bool
  | .low, _, _ => false
  | .both, a, b => a && b
  | .parity, a, b => xor a b
  | .either, a, b => a || b
  | .same, a, b => a == b
  | .high, _, _ => true

def applyU : Unary → Bool → Bool
  | .low, _ => false
  | .keep, a => a
  | .flip, a => !a
  | .high, _ => true

def emptyFold : Op → Bool
  | .both | .same => true
  | _ => false

/-- The input of an ordinary sender is a fold over its children. In particular
    with one child the fold is the child's bit, even for constant operators. -/
def aggregate (op : Op) (u : Unary) : Forest → Bool
  | .nil => emptyFold op
  | .node c r =>
    let v := applyU u (aggregate op u c)
    match op, r with
    | .low, .nil | .high, .nil => v
    | _, _ => applyOp op v (aggregate op u r)

def total (op : Op) (u : Unary) (a b : Bool) : Forest → Nat
  | .nil => 0
  | .node c r =>
    let bit := applyU u (aggregate op u c)
    total op u a b c + (if bit then b else a).toNat + total op u a b r

def chain3 := node (node (node nil nil) nil) nil

def Useful (o : Op) (u : Unary) : Prop :=
  (o = .both ∨ o = .either) ∧ u = .flip

instance (o : Op) (u : Unary) : Decidable (Useful o u) := by unfold Useful; infer_instance

theorem stateOr (f : Forest) : aggregate .either .flip f = avail f := by
  induction f <;> simp_all [aggregate, avail, emptyFold, applyOp, applyU]

theorem stateAnd (f : Forest) : aggregate .both .flip f = (!avail f) := by
  induction f <;> simp_all [aggregate, avail, emptyFold, applyOp, applyU]

theorem scoreOr (f : Forest) : total .either .flip true false f = score f := by
  induction f <;> simp_all [total, score, stateOr, applyU]

theorem scoreAnd (f : Forest) : total .both .flip false true f = score f := by
  induction f <;> simp_all [total, score, stateAnd, applyU]

theorem calibrate {o : Op} {u : Unary} {a b : Bool}
    (good : Useful o u) (sample : total o u a b chain3 = 1) (f : Forest) :
    Optimal f (total o u a b f) := by
  rcases good with ⟨(rfl|rfl),rfl⟩
  · cases a <;> cases b <;> first | contradiction | exact scoreAnd f ▸ optimalScore f
  · cases a <;> cases b <;> first | contradiction | exact scoreOr f ▸ optimalScore f

end Tally
