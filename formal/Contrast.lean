import Forest

/-!
The five links of the two-junction example are listed in the order
middle, the first two pendant links, the remaining two pendant links.
A false denotes length five. A true denotes length six. Each pendant
link ends at an anchor whose symbol is independent of the recipient.
-/
namespace Tally
set_option maxHeartbeats 4000000
set_option maxRecDepth 4096

structure Encoder where
  a : Bool
  op : Op
  u : Unary
  deriving DecidableEq, Repr

structure Links where
  mid : Bool
  p : Bool
  q : Bool
  r : Bool
  s : Bool

abbrev Counts := Nat × Nat × Nat × Nat

def m1 : Links := ⟨true,false,false,false,false⟩
def m2 : Links := ⟨false,true,false,false,false⟩
def m6 : Links := ⟨false,true,true,false,false⟩
def m10 : Links := ⟨false,true,false,true,false⟩
def m15 : Links := ⟨true,true,true,true,false⟩
def m30 : Links := ⟨false,true,true,true,true⟩

def relay (m : Encoder) (b : Bool) : Nat → Bool
  | 0 => b
  | k+1 => applyU m.u (relay m b k)

def arrive (m : Encoder) (z : Bool) (long : Bool) :=
  relay m z (if long then 5 else 4)

def fork (m : Encoder) (x y : Bool) := applyU m.u (applyOp m.op x y)

def probes (m : Encoder) (x y long : Bool) : List Nat :=
  let distance := if long then 4 else 3
  [x.toNat + (relay m y distance).toNat, y.toNat + (relay m x distance).toNat]

def countLinks (m : Encoder) (t : Links) : Counts :=
  let a := arrive m m.a t.p
  let b := arrive m m.a t.q
  let c := arrive m m.a t.r
  let d := arrive m m.a t.s
  let x := fork m a b
  let y := fork m c d
  let left := arrive m y t.mid
  let right := arrive m x t.mid
  let v := probes m x y t.mid ++ probes m (fork m b left) m.a t.p ++
           probes m (fork m a left) m.a t.q ++ probes m (fork m d right) m.a t.r ++
           probes m (fork m c right) m.a t.s
  (v.count 0, v.count 1, v.count 2, 8)

def FailedFirst (e : Encoder) : Prop :=
  e = ⟨false, .low, .flip⟩ ∨ e = ⟨true, .high, .flip⟩

instance (e : Encoder) : Decidable (FailedFirst e) := by unfold FailedFirst; infer_instance

/-- If this first encoder never retains either spurious pair, there are
    just two possibilities, exchanging state names. -/
theorem first_converse (e : Encoder) :
    (countLinks e m1 ≠ countLinks e m2 ∧ countLinks e m15 ≠ countLinks e m30)
      ↔ FailedFirst e := by
  rcases e with ⟨a,op,u⟩
  cases a <;> cases op <;> cases u <;> decide

/-- Source program 206 flags only symbol two and reduces by parity. -/
def distractor (t : Links) : Nat :=
  (countLinks ⟨false,.low,.flip⟩ t).2.2.1 % 2

theorem misleading :
    distractor m1 ≠ distractor m2 ∧ distractor m15 ≠ distractor m30 ∧
    ¬ Useful .low .flip := by decide

theorem retained (e : Encoder) (h : FailedFirst e) :
    countLinks e m6 = countLinks e m10 := by
  rcases h with rfl|rfl <;> decide

/-- On this specific retained pair, even separating the full histograms
    forces a transferable internal operation. -/
theorem separated (e : Encoder) :
    countLinks e m6 ≠ countLinks e m10 → Useful e.op e.u := by
  rcases e with ⟨a,op,u⟩
  cases a <;> cases op <;> cases u <;> decide

/-- This is a statement for any fixed readout on this pair. It is not
    a claim about arbitrary readouts on every pair in the larger study. -/
theorem comparison_to_optimum (e : Encoder) (readout : Counts → Bool)
    (diff : readout (countLinks e m6) ≠ readout (countLinks e m10))
    (a b : Bool) (label : total e.op e.u a b chain3 = 1) :
    ∀ f, Optimal f (total e.op e.u a b f) := by
  have h : countLinks e m6 ≠ countLinks e m10 := fun eq => diff (congrArg readout eq)
  exact calibrate (separated e h) label

end Tally
