import Std

/-!
Conditional certificates for empirical risk over changing proof libraries.

The finite optimization inputs to these implications are checked separately
by verification/teaching_order.py. No measurement or optimization result is
introduced as an axiom. The theorems quantify over abstract cost functions,
orders, examples, candidate banks and sets of selected additions.
-/
namespace TeachingOrder

variable {W E : Type}

def Best (cost : W → Int) (w : W) : Prop := ∀ p, cost w ≤ cost p

/-- The upper endpoint has the cheaper, more informative verifier.
The inequalities permit different stopping times for different orders. -/
theorem interval (low mid high : W → Int) (w : W)
    (up : ∀ v, high v ≤ mid v) (down : ∀ v, mid v ≤ low v)
    (win : Best high w) (agrees : low w = high w) :
    Best mid w ∧ mid w = high w ∧ ∀ v, Best mid v → Best high v := by
  have eq : mid w = high w := by
    have := up w
    have := down w
    omega
  refine ⟨?_, eq, ?_⟩
  · intro v
    have := win v
    have := up v
    omega
  · intro v hv p
    have := hv w
    have := up v
    have := win p
    omega

/-- If no earlier winner exists at the upper endpoint, none can occur
in the interval. No enumeration or finiteness assumption is required. -/
theorem canonical (low mid high : W → Int) (w : W) (earlier : W → W → Prop)
    (up : ∀ v, high v ≤ mid v) (down : ∀ v, mid v ≤ low v)
    (win : Best high w) (agrees : low w = high w)
    (least : ∀ v, Best high v → ¬earlier v w) :
    Best mid w ∧ ∀ v, Best mid v → ¬earlier v w := by
  obtain ⟨h, _, transfer⟩ := interval low mid high w up down win agrees
  exact ⟨h, fun v hv => least v (transfer v hv)⟩

def total : List E → (E → Int) → Int
  | [], _ => 0
  | e :: rest, price => price e + total rest price

def use (mark : E → Bool) (cost : E → Int) (e : E) : Int :=
  if mark e then cost e else 0

def count (pool : List E) (mark : E → Bool) : Int :=
  total pool (use mark (fun _ => 1))

def cap (anchor : Int) : Int := max 1 (anchor-1)

def clipped (w b : E → Int) (e : E) : Int :=
  min (w e) (cap (b e)) - cap (b e)

theorem oneRow (x y : Int) (m : Bool) :
    min x (cap y) - cap y ≤ (if m then x else 0) -
      (if m then y else 0) + (if m then 1 else 0) := by
  unfold cap
  cases m <;> simp <;> omega

/-- The relaxed cut is exact for the objective with a unit penalty
per added record. The optimal mask includes every positive excess. -/
theorem attainable (pool : List E) (w b : E → Int)
    (positive : ∀ e, 1 ≤ w e) :
    let take := fun e => decide (w e + 1 < b e)
    total pool (clipped w b) = total pool (use take w) -
      total pool (use take b) + count pool take := by
  dsimp only [count]
  induction pool with
  | nil => simp [total]
  | cons e es ih =>
    simp only [total]
    have hp := positive e
    have he : clipped w b e =
        use (fun i => decide (w i + 1 < b i)) w e -
        use (fun i => decide (w i + 1 < b i)) b e +
        use (fun i => decide (w i + 1 < b i)) (fun _ => 1) e := by
      simp only [clipped, cap, use, decide_eq_true_eq]
      split <;> omega
    omega

theorem discount (pool : List E) (w b : E → Int) (mark : E → Bool) :
    total pool (clipped w b) ≤ total pool (use mark w) -
      total pool (use mark b) + count pool mark := by
  unfold count
  induction pool with
  | nil => simp [total]
  | cons e es ih =>
    simp only [total]
    have he : clipped w b e ≤ use mark w e - use mark b e +
        use mark (fun _ => 1) e := oneRow _ _ (mark e)
    omega

def augmented (pool : List E) (mark : E → Bool) (history : W → Int)
    (reads : W → E → Int) (w : W) : Int :=
  history w + total pool (use mark (reads w))

/-- A strict improvement is necessary. Tying the undesired anchor
cannot certify a property of every empirical minimizer. -/
theorem teachingFloor (pool : List E) (mark : E → Bool) (history : W → Int)
    (reads : W → E → Int) (desired : W → Prop) (instant : W → Bool) (b : W) (g : Int)
    (bad : ¬ desired b)
    (bound : ∀ w, instant w →
      g ≤ history w - history b + total pool (clipped (reads w) (reads b)))
    (delay : ∀ w, desired w → ¬instant w →
      augmented pool mark history reads b ≤ augmented pool mark history reads w)
    (existsBest : ∃ w, Best (augmented pool mark history reads) w)
    (allGood : ∀ w, Best (augmented pool mark history reads) w → desired w) :
    g < count pool mark := by
  obtain ⟨w,hw⟩ := existsBest
  have good := allGood w hw
  have strict : augmented pool mark history reads w <
      augmented pool mark history reads b := by
    apply Int.lt_of_not_ge
    intro h
    exact bad (allGood b (fun p => Int.le_trans h (hw p)))
  by_cases h : instant w
  · have lower := bound w h
    have upper := discount pool (reads w) (reads b) mark
    unfold augmented at strict
    omega
  · have := delay w good h
    omega

inductive Kind where
  | desired
  | rival
  | other

/-- Sufficient certificate for the entire class of optimal programs.
'upper' charges history at the interval's strongest library. 'hist'
uses the actual intermediate library. The new log contains the special
point and arbitrary screened additions. 'rivalMin' already includes
the exceptional point, and permits joint reoptimization on it. -/
theorem repaired (kind : W → Kind) (base upper hist extra : W → Int)
    (a : W) (best rivalMin n : Int)
    (stronger : ∀ w, upper w ≤ hist w)
    (target : ∀ w, kind w = .desired → best ≤ upper w)
    (ties : ∀ w, kind w = .desired → upper w = best → Best base w)
    (screen : ∀ w, kind w = .desired → 3 + 2*n ≤ extra w)
    (rival : ∀ w, kind w = .rival → rivalMin + 3*n ≤ hist w + extra w)
    (other : ∀ w, kind w = .other → 4850 ≤ hist w + extra w)
    (witness : hist a + extra a = best + 3 + 2*n)
    (gap : best + 3 + 2*n < rivalMin + 3*n)
    (budget : best + 3 + 2*n < 4850) :
    Best (fun w => hist w + extra w) a ∧
    ∀ w, Best (fun v => hist v + extra v) w → Best base w := by
  constructor
  · intro w
    change hist a + extra a ≤ hist w + extra w
    cases k : kind w with
    | desired =>
      have := target w k
      have := stronger w
      have := screen w k
      omega
    | rival =>
      have := rival w k
      omega
    | other =>
      have := other w k
      omega
  · intro w hw
    have pays : hist w + extra w ≤ hist a + extra a := hw a
    cases k : kind w with
    | desired =>
      apply ties w k
      have := stronger w
      have := target w k
      have := screen w k
      omega
    | rival =>
      exfalso
      have := rival w k
      omega
    | other =>
      exfalso
      have := other w k
      omega

/-- Transfer after repair, allowing every training tie and every
additional verifier that reduces bills for each fixed program. -/
theorem transfer (source changed before after : W → Int) (limit : Int)
    (repair : ∀ w, Best changed w → Best source w)
    (oldBound : ∀ w, Best source w → before w ≤ limit)
    (more : ∀ w, after w ≤ before w) :
    ∀ w, Best changed w → after w ≤ limit := by
  intro w h
  exact Int.le_trans (more w) (oldBound w (repair w h))

#print axioms interval
#print axioms canonical
#print axioms oneRow
#print axioms attainable
#print axioms discount
#print axioms teachingFloor
#print axioms repaired
#print axioms transfer
end TeachingOrder
