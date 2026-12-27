import Std

/-!
The arithmetic core of the two-dimensional dyadic packing bound.
A pair stores adjacent column heights and their vertically rounded values.
The hypotheses of the last theorem explicitly isolate the geometric part
of the proof, including the charge for the final unaffordable step.
-/
namespace Tiles

structure Pair where
  left : Nat
  right : Nat
  upLeft : Nat
  upRight : Nat
  decreasing : right ≤ left
  ordered : upRight ≤ upLeft
  leftLe : left ≤ upLeft
  rightLe : right ≤ upRight
  leftEven : upLeft % 2 = 0
  rightEven : upRight % 2 = 0

def total (f : Pair → Nat) : List Pair → Nat
  | [] => 0
  | p :: ps => f p + total f ps

def oddRows (p : Pair) := p.left - p.right
def paddedRows (p : Pair) := p.upLeft - p.upRight
def deficit (p : Pair) := (p.upLeft-p.left) + (p.upRight-p.right)
def rightDeficit (p : Pair) := p.upRight-p.right
def oddCols (p : Pair) := p.left % 2 + p.right % 2
def kept (p : Pair) := p.left % 2

theorem balance (ps : List Pair) :
    total deficit ps + total oddRows ps =
      total paddedRows ps + 2 * total rightDeficit ps := by
  induction ps with
  | nil => simp [total]
  | cons p ps ih =>
    have h₁ := p.decreasing
    have h₂ := p.ordered
    have h₃ := p.leftLe
    have h₄ := p.rightLe
    simp only [total]
    have hp : deficit p + oddRows p = paddedRows p + 2 * rightDeficit p := by
      unfold deficit oddRows paddedRows rightDeficit
      omega
    omega

theorem rightParity (ps : List Pair) :
    total oddCols ps ≤ total kept ps + total rightDeficit ps := by
  induction ps with
  | nil => simp [total]
  | cons p ps ih =>
    have h₁ := p.rightEven
    have h₂ := p.rightLe
    have hp : oddCols p ≤ kept p + rightDeficit p := by
      unfold oddCols kept rightDeficit
      omega
    simp only [total]
    omega

theorem heightPadding (ps : List Pair) :
    total oddCols ps ≤ total deficit ps := by
  induction ps with
  | nil => simp [total]
  | cons p ps ih =>
    have h₁ := p.rightEven
    have h₂ := p.rightLe
    have h₃ := p.leftEven
    have h₄ := p.leftLe
    have hp : oddCols p ≤ deficit p := by
      unfold oddCols deficit
      omega
    simp only [total]
    omega

def Dyadic (n : Nat) := ∃ e : Nat, n = 2^e

theorem productDyadic {a b : Nat} (ha : Dyadic a) (hb : Dyadic b) : Dyadic (a*b) := by
  obtain ⟨i,rfl⟩ := ha
  obtain ⟨j,rfl⟩ := hb
  exact ⟨i+j,(Nat.pow_add 2 i j).symm⟩

theorem twice {a b : Nat} (ha : Dyadic a) (hb : Dyadic b) (h : a < b) : 2*a ≤ b := by
  obtain ⟨i,rfl⟩ := ha
  obtain ⟨j,rfl⟩ := hb
  have ht : i < j := by
    by_cases hs : j ≤ i
    · have hu := Nat.pow_le_pow_right (by decide : 2 > 0) hs
      omega
    · omega
  have hk := Nat.pow_le_pow_right (by decide : 2 > 0) (Nat.succ_le_of_lt ht)
  rw [Nat.pow_succ, Nat.mul_comm] at hk
  exact hk

theorem charge (ps : List Pair) (M L T q o c : Nat)
    (odd : total paddedRows ps = o*M)
    (choice : total oddRows ps ≤ total oddCols ps)
    (width : total kept ps ≤ c)
    (capacity : 2*c + 2*q ≤ L)
    (noMerge : q + 2 ≤ o)
    (stopped : total deficit ps + q*M + 2*c < total oddRows ps + 2*(T*c)) :
    2*((q+1)*M) < T*(L-2*q) := by
  have a := balance ps
  have b := rightParity ps
  have lower : (2*(q+1))*M ≤ (q+o)*M :=
    Nat.mul_le_mul_right M (by omega)
  have upper : T*(2*c) ≤ T*(L-2*q) :=
    Nat.mul_le_mul_left T (by omega)
  rw [Nat.mul_assoc, Nat.add_mul q o M] at lower
  rw [← Nat.mul_assoc, Nat.mul_comm T 2, Nat.mul_assoc] at upper
  omega

theorem roundCharge (M L T q : Nat)
    (hm : Dyadic M) (hl : Dyadic L) (ht : Dyadic T)
    (h : 2*((q+1)*M) < T*(L-2*q)) : 4*M ≤ T*(L-2*q) := by
  by_cases z : q = 0
  · subst q
    simp only [Nat.zero_add, Nat.one_mul, Nat.mul_zero, Nat.sub_zero] at h ⊢
    have two : Dyadic 2 := ⟨1,rfl⟩
    have u := twice (productDyadic two hm) (productDyadic ht hl) h
    omega
  · have lower : 2*M ≤ (q+1)*M := Nat.mul_le_mul_right M (by omega)
    omega

theorem squares (L q J : Nat) (h : L = J+q) (hq : 2*q ≤ L) :
    (L-2*q)*L + q*q = J*J := by
  have a : L = (L-2*q)+q+q := by omega
  have b : J = (L-2*q)+q := by omega
  let d := L-2*q
  change d*L + q*q = J*J
  have a' : L=d+q+q := a
  have b' : J=d+q := b
  rw [a', b']
  simp only [Nat.mul_add, Nat.add_mul, Nat.mul_comm q d]
  omega

theorem capacityBound (L M T J q : Nat) (sum : L = J+q) (hq : 2*q ≤ L)
    (hm : 4*M ≤ T*(L-2*q)) : 4*(M*L) ≤ T*(J*J) := by
  have h := squares L q J sum hq
  calc
    4*(M*L) = 4*M*L := by ac_rfl
    _ ≤ T*(L-2*q)*L := Nat.mul_le_mul_right L hm
    _ = T*((L-2*q)*L) := by ac_rfl
    _ ≤ T*(J*J) := Nat.mul_le_mul_left T (by omega)

theorem ratioCore (K T G J : Nat) (ht : 2 ≤ T)
    (hk : 4*K ≤ T*(J*J)) (fits : T*G ≤ K) : 8*(G*G) ≤ K*(J*J) := by
  have a : (4*T)*(G*G) ≤ K*(J*J) := by
    apply Nat.le_of_mul_le_mul_left (c:=T) _ (by omega)
    calc
      T*((4*T)*(G*G)) = 4*((T*G)*(T*G)) := by ac_rfl
      _ ≤ 4*(K*K) := Nat.mul_le_mul_left 4 (Nat.mul_le_mul fits fits)
      _ = K*(4*K) := by ac_rfl
      _ ≤ K*(T*(J*J)) := Nat.mul_le_mul_left K hk
      _ = T*(K*(J*J)) := by ac_rfl
  exact Nat.le_trans (Nat.mul_le_mul_right _ (by omega : 8 ≤ 4*T)) a

/-- T is the area multiplier after departure. K=M*L is the normalized
    capacity. The conclusion has no division or real square roots. -/
theorem staircase (ps : List Pair) (M L T G J q o c B : Nat)
    (hm : Dyadic M) (hl : Dyadic L) (ht : Dyadic T)
    (steps : 2 ≤ T) (sum : L = J+q) (budget : M*L ≤ B) (fits : T*G ≤ M*L)
    (odd : total paddedRows ps = o*M)
    (choice : total oddRows ps ≤ total oddCols ps)
    (width : total kept ps ≤ c)
    (capacity : 2*c + 2*q ≤ L)
    (noMerge : q + 2 ≤ o)
    (stopped : total deficit ps + q*M + 2*c < total oddRows ps + 2*(T*c)) :
    8*(G*G) ≤ B*(J*J) := by
  have h := charge ps M L T q o c odd choice width capacity noMerge stopped
  have r := roundCharge M L T q hm hl ht h
  have k := capacityBound L M T J q sum (by omega) r
  exact Nat.le_trans (ratioCore (M*L) T G J steps k fits) (Nat.mul_le_mul_right _ budget)

#print axioms balance
#print axioms rightParity
#print axioms heightPadding
#print axioms productDyadic
#print axioms twice
#print axioms charge
#print axioms roundCharge
#print axioms squares
#print axioms capacityBound
#print axioms ratioCore
#print axioms staircase
end Tiles
