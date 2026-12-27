import Std

/-!
Exact summaries of the least Rice parameter.
The length n and prefix boundary are public. The finite counter for
the number of distinct summaries is checked independently in Python.
-/
namespace Rice

def clip (n room x : Nat) : Nat :=
  if n < x then n+1 else if x+room < n then n-room else x

theorem sameThreshold (n m x r : Nat) (hr : r ≤ m) :
    (n < clip n m x + r ↔ n < x + r) := by
  unfold clip
  split
  · omega
  · split <;> omega

theorem thresholdComplete (n m x y : Nat) :
    clip n m x = clip n m y ↔
      ∀ r, r ≤ m → (n < x + r ↔ n < y + r) := by
  constructor
  · intro h r hr
    rw [← sameThreshold n m x r hr, ← sameThreshold n m y r hr, h]
  · intro h
    have hx : n+1-x ≤ m → (n < x + (n+1-x) ↔ n < y + (n+1-x)) := h _
    have hy : n+1-y ≤ m → (n < x + (n+1-y) ↔ n < y + (n+1-y)) := h _
    unfold clip
    by_cases h1 : n < x <;> by_cases h2 : x+m < n <;>
      by_cases h3 : n < y <;> by_cases h4 : y+m < n <;>
      simp only [h1,h2,h3,h4,if_true,if_false] <;> omega

theorem merge (n m a b x y : Nat) (hx : x ≤ a) (hy : y ≤ b) (sufficient : n ≤ m+a+b) :
    clip n m (clip n (m+b) x + clip n (m+a) y) = clip n m (x+y) := by
  have hcap : clip n (m+b) x ≤ a := by
    unfold clip
    split
    · omega
    · split <;> omega
  apply (thresholdComplete _ _ _ _).mpr
  intro r hr
  have h1 := sameThreshold n (m+a) y (clip n (m+b) x+r) (by omega)
  have h2 := sameThreshold n (m+b) x (y+r) (by omega)
  omega

def digits (xs : List Nat) (j : Nat) : Nat :=
  match xs with
  | [] => 0
  | x::tail => x / 2^j + digits tail j

def moves (xs : List Nat) (j : Nat) : Nat :=
  match xs with
  | [] => 0
  | x::tail => (x / 2^j + 1) / 2 + moves tail j

def cost (n : Nat) (xs : List Nat) (j : Nat) := n*(j+1)+digits xs j

theorem nextDigit (x j : Nat) : x / 2^(j+1) = x / 2^j / 2 := by
  rw [Nat.pow_succ, Nat.div_div_eq_div_mul]

theorem difference (xs : List Nat) (j : Nat) :
    digits xs j = digits xs (j+1) + moves xs j := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [digits, moves, nextDigit]
    omega

theorem descending (xs : List Nat) (j : Nat) :
    moves xs (j+1) ≤ moves xs j := by
  induction xs with
  | nil => exact Nat.le_refl 0
  | cons x xs ih =>
    simp only [moves, nextDigit]
    apply Nat.add_le_add _ ih
    generalize x / 2^j = u
    have : (u / 2 + 1) / 2 ≤ (u+1)/2 := by
      apply (Nat.le_div_iff_mul_le (by decide : 0 < 2)).mpr
      have h := Nat.mul_div_le (u / 2 + 1) 2
      rw [Nat.mul_comm]
      exact Nat.le_trans h (Nat.add_le_add_right (Nat.div_le_self u 2) 1)
    exact this

theorem decreasing (xs : List Nat) (j k : Nat) (h : j ≤ k) :
    moves xs k ≤ moves xs j := by
  obtain ⟨d, rfl⟩ := Nat.le.dest h
  clear h
  induction d with
  | zero => exact Nat.le_refl _
  | succ d ih => exact Nat.le_trans (descending xs (j+d)) ih

theorem priceStep (n : Nat) (xs : List Nat) (j : Nat) :
    cost n xs (j+1) + moves xs j = cost n xs j + n := by
  have := difference xs j
  unfold cost
  rw [Nat.mul_succ n (j+1)]
  omega

def Least (n : Nat) (xs : List Nat) (k : Nat) : Prop :=
  (∀ j, cost n xs k ≤ cost n xs j) ∧ ∀ j, j < k → cost n xs k < cost n xs j

theorem optimum (n : Nat) (xs : List Nat) (k : Nat) :
    Least n xs k ↔ ∀ j, (j < k ↔ n < moves xs j) := by
  constructor
  · rintro ⟨best,first⟩ j
    constructor
    · intro hj
      obtain _ | k := k
      · omega
      have h := first k (Nat.lt_succ_self _)
      have a := priceStep n xs k
      have b := decreasing xs j k (by omega)
      omega
    · intro hj
      have a := priceStep n xs k
      have m := best (k+1)
      by_cases h : j < k
      · exact h
      have b := decreasing xs k j (by omega)
      omega
  · intro h
    have left : ∀ j, j < k → cost n xs k < cost n xs j := by
      intro j hj
      have f : ∀ m, j ≤ m → m ≤ k → cost n xs m ≤ cost n xs j ∧
          (j < m → cost n xs m < cost n xs j) := by
        intro m hm
        obtain ⟨d,rfl⟩ := Nat.le.dest hm
        clear hm
        induction d with
        | zero => simp
        | succ d ih =>
          intro hi
          have := (h (j+d)).mp (by omega)
          have hs := priceStep n xs (j+d)
          have hl := (ih (by omega)).1
          have lt : cost n xs (j+d+1) < cost n xs j := by omega
          exact ⟨Nat.le_of_lt lt,fun _ => lt⟩
      exact (f k (by omega) (Nat.le_refl _)).2 hj
    refine ⟨?_, left⟩
    intro j
    by_cases hl : j < k
    · exact Nat.le_of_lt (left j hl)
    have hj : k ≤ j := by omega
    clear hl
    obtain ⟨d,rfl⟩ := Nat.le.dest hj
    clear hj
    induction d with
    | zero => exact Nat.le_refl _
    | succ d ih =>
      have x := h (k+d)
      have y := priceStep n xs (k+d)
      have le : cost n xs k ≤ cost n xs (k+d+1) := by omega
      exact le

theorem addLetters (xs ys : List Nat) (j : Nat) :
    moves (xs ++ ys) j = moves xs j + moves ys j := by
  induction xs with
  | nil => simp [moves]
  | cons x xs ih => simp [moves,ih,Nat.add_assoc]

theorem thresholdReadout (n : Nat) (xs ys : List Nat) (k : Nat)
    (h : Least n (xs ++ ys) k) (j : Nat) :
    j < k ↔ n < moves xs j + moves ys j := by
  rw [← addLetters]
  exact (optimum n (xs ++ ys) k).mp h j

/-- Coordinatewise capacity suffices. A common suffix need not attain
arbitrary values at several coordinates simultaneously. -/
theorem equivalent {S : Type} (n b : Nat)
    (x y cap : Nat → Nat) (f g : S → Nat) (u : S → Nat → Nat)
    (lim : ∀ s j, j < b → u s j ≤ cap j)
    (attain : ∀ j, j < b → ∀ z, z ≤ cap j → ∃ s, u s j = z)
    (lf : ∀ s, f s ≤ b) (lg : ∀ s, g s ≤ b)
    (hf : ∀ s j, j < b → (j < f s ↔ n < x j + u s j))
    (hg : ∀ s j, j < b → (j < g s ↔ n < y j + u s j)) :
    (∀ s, f s = g s) ↔ ∀ j, j < b → clip n (cap j) (x j) = clip n (cap j) (y j) := by
  constructor
  · intro same j hj
    apply (thresholdComplete _ _ _ _).mpr
    intro z hz
    obtain ⟨s,hs⟩ := attain j hj z hz
    rw [← hs, ← hf s j hj, ← hg s j hj, same]
  · intro h s
    have boundX := lf s
    have boundY := lg s
    have both : ∀ j, j < b → (j < f s ↔ j < g s) := by
      intro j hj
      rw [hf s j hj,hg s j hj]
      exact (thresholdComplete _ _ _ _).mp (h j hj) (u s j) (lim s j hj)
    have x1 := both (f s)
    have y1 := both (g s)
    omega

/-- Realization of every level of the suffix at one shift.
A symbol has width d+1+j, where j is the comparison shift. -/
theorem oneSymbol (d j z : Nat) (h : z ≤ 2^d) :
    ∃ x : Nat, x < 2^(d+1+j) ∧ (x / 2^j + 1) / 2 = z := by
  cases z with
  | zero =>
    refine ⟨0,Nat.pow_pos (by decide : 0 < 2),?_⟩
    simp
  | succ z =>
    refine ⟨(2*z+1)*2^j,?_,?_⟩
    · rw [Nat.pow_add, Nat.pow_succ]
      apply Nat.mul_lt_mul_of_pos_right _ (Nat.pow_pos (by decide : 0 < 2))
      omega
    · rw [Nat.mul_div_cancel _ (Nat.pow_pos (by decide : 0 < 2))]
      omega

theorem realize (d j m z : Nat) (h : z ≤ m * 2^d) :
    ∃ xs : List Nat, xs.length = m ∧ (∀ x ∈ xs, x < 2^(d+1+j)) ∧ moves xs j = z := by
  induction m generalizing z with
  | zero =>
    have : z = 0 := by simpa using h
    exact ⟨[],rfl,by simp,by rw [this]; rfl⟩
  | succ m ih =>
    rw [Nat.succ_mul] at h
    let p := min z (2^d)
    have hp : p ≤ 2^d := Nat.min_le_right _ _
    have small : z-p ≤ m*2^d := by unfold p; omega
    obtain ⟨x,hx,xval⟩ := oneSymbol d j p hp
    obtain ⟨ys,len,bnd,val⟩ := ih (z-p) small
    refine ⟨x::ys, by simp [len],?_,?_⟩
    · intro w hw
      rcases List.mem_cons.mp hw with h | h
      · exact h ▸ hx
      · exact bnd w h
    · rw [moves,xval,val]
      exact Nat.add_sub_of_le (Nat.min_le_left _ _)

theorem capacity (d j : Nat) (xs : List Nat) (h : ∀ x ∈ xs, x < 2^(d+1+j)) :
    moves xs j ≤ xs.length * 2^d := by
  induction xs with
  | nil => simp [moves]
  | cons x xs ih =>
    have hx := h x (by simp)
    rw [Nat.pow_add, Nat.pow_succ] at hx
    have bound := (Nat.div_lt_iff_lt_mul (Nat.pow_pos (by decide : 0 < 2))).mpr hx
    have rest := ih (fun y hy => h y (by simp [hy]))
    rw [moves, List.length_cons, Nat.succ_mul]
    omega

/-- A further bit-cost readout at the zero suffix fixes the price
at every shift that can become optimal after completion. -/
theorem transport (a c : List Nat) (n l k : Nat) (room : Nat → Nat)
    (order : l ≤ k)
    (start : digits a l = digits c l)
    (same : ∀ j, l ≤ j → j < k →
      clip n (room j) (moves a j) = clip n (room j) (moves c j))
    (live : ∀ j, l ≤ j → j < k → moves a j ≤ n ∧ n < moves a j + room j) :
    digits a k = digits c k := by
  have upto : ∀ r, r ≤ k → l ≤ r → digits a r = digits c r := by
    intro r
    induction r with
    | zero =>
      intro _ h
      have lo : l=0 := by omega
      exact lo ▸ start
    | succ r ih =>
      intro bound low
      by_cases h : l = r+1
      · exact h ▸ start
      have old := ih (by omega) (by omega)
      have x := same r (by omega) (by omega)
      have y := live r (by omega) (by omega)
      have eq : moves a r = moves c r := by
        have z := (thresholdComplete _ _ _ _).mp x
        have u := z (n-moves a r) (by omega)
        have v := z (n+1-moves a r) (by omega)
        omega
      have ah := difference a r
      have ch := difference c r
      change digits a (r+1) = digits c (r+1)
      omega
  exact upto k (Nat.le_refl _) order

/-- b is the largest candidate parameter. Symbols have b+1 bits. -/
def choose (n : Nat) (xs : List Nat) : Nat → Nat
  | 0 => 0
  | b+1 => if n < moves xs b then b+1 else choose n xs b

theorem inRange (n b : Nat) (xs : List Nat) :
    choose n xs b ≤ b ∧ ∀ j, j < b → (j < choose n xs b ↔ n < moves xs j) := by
  induction b with
  | zero => simp [choose]
  | succ b ih =>
    rw [choose]
    obtain ⟨limit,tail⟩ := ih
    split
    · rename_i h
      refine ⟨Nat.le_refl _,?_⟩
      intro j hj
      have := decreasing xs j b (by omega)
      omega
    · rename_i h
      refine ⟨by omega,?_⟩
      intro j hj
      by_cases eq : j=b
      · subst j; omega
      · exact tail j (by omega)

theorem correct (n b : Nat) (xs : List Nat)
    (size : xs.length ≤ n) (fits : ∀ x ∈ xs, x < 2^(b+1)) :
    Least n xs (choose n xs b) := by
  apply (optimum _ _ _).mpr
  intro j
  obtain ⟨lim,threshold⟩ := inRange n b xs
  by_cases h : j < b
  · exact threshold j h
  have cap : moves xs b ≤ xs.length := by
    have := capacity 0 b xs (by rw [show 0+1+b=b+1 by omega]; exact fits)
    simpa using this
  have := decreasing xs b j (by omega)
  omega

def Tail (b m : Nat) :=
  {ys : List Nat // ys.length = m ∧ ∀ y ∈ ys, y < 2^(b+1)}

def space (b m j : Nat) := m * 2^(b-j)

theorem boundTail (b m j : Nat) (s : Tail b m) (hj : j ≤ b) :
    moves s.val j ≤ space b m j := by
  have q : ∀ z ∈ s.val, z < 2^(b-j+1+j) := by
    rw [show b-j+1+j = b+1 by omega]
    exact s.property.2
  have c := capacity (b-j) j s.val q
  rw [s.property.1] at c
  exact c

theorem everyTail (b m j : Nat) (hj : j ≤ b) (z : Nat) (hz : z ≤ space b m j) :
    ∃ s : Tail b m, moves s.val j = z := by
  obtain ⟨xs,len,good,h⟩ := realize (b-j) j m z hz
  rw [show b-j+1+j = b+1 by omega] at good
  exact ⟨⟨xs,len,good⟩,h⟩

def Same (n b m : Nat) (xs ys : List Nat) : Prop :=
  ∀ j, j < b → clip n (space b m j) (moves xs j) = clip n (space b m j) (moves ys j)

theorem leastStates (n b m : Nat) (xs ys : List Nat) :
    (∀ s : Tail b m, choose n (xs++s.val) b = choose n (ys++s.val) b) ↔ Same n b m xs ys := by
  apply equivalent (S := Tail b m) n b (moves xs) (moves ys) (space b m)
      (fun s => choose n (xs++s.val) b) (fun s => choose n (ys++s.val) b)
      (fun s => moves s.val)
  · exact fun s j hj => boundTail b m j s (Nat.le_of_lt hj)
  · exact fun j hj => everyTail b m j (Nat.le_of_lt hj)
  · exact fun s => (inRange n b (xs++s.val)).1
  · exact fun s => (inRange n b (ys++s.val)).1
  · intro s j hj
    rw [← addLetters]
    exact (inRange n b _).2 j hj
  · intro s j hj
    rw [← addLetters]
    exact (inRange n b _).2 j hj

theorem addDigits (xs ys : List Nat) (j : Nat) :
    digits (xs ++ ys) j = digits xs j + digits ys j := by
  induction xs with
  | nil => simp [digits]
  | cons x xs ih => simp [digits,ih,Nat.add_assoc]

theorem padded (n b m : Nat) (xs : List Nat) :
    choose n (xs++List.replicate m 0) b = choose n xs b := by
  have zero : ∀ j, moves (List.replicate m 0) j = 0 := by
    intro j
    induction m with
    | zero => rfl
    | succ m ih => simp [List.replicate_succ,moves,ih]
  induction b with
  | zero => rfl
  | succ b ih =>
    simp only [choose,addLetters,zero,Nat.add_zero,ih]

def pair (n b : Nat) (xs : List Nat) :=
  (choose n xs b, cost n xs (choose n xs b))

theorem jointStates (n b m : Nat) (xs ys : List Nat) :
    (∀ s : Tail b m, pair n b (xs++s.val) = pair n b (ys++s.val)) ↔
    Same n b m xs ys ∧ digits xs (choose n xs b) = digits ys (choose n xs b) := by
  constructor
  · intro h
    have eq : ∀ s : Tail b m, choose n (xs++s.val) b = choose n (ys++s.val) b :=
      fun s => congrArg Prod.fst (h s)
    refine ⟨(leastStates n b m xs ys).mp eq, ?_⟩
    let s : Tail b m := ⟨List.replicate m 0, by simp, by
      intro v hv
      have hv0 : v = 0 := (List.mem_replicate.mp hv).2
      rw [hv0]
      exact Nat.pow_pos (by decide : 0 < 2)⟩
    have a : cost n (xs++s.val) (choose n (xs++s.val) b) =
        cost n (ys++s.val) (choose n (ys++s.val) b) := congrArg Prod.snd (h s)
    rw [← eq s] at a
    change cost n (xs++List.replicate m 0) (choose n (xs++List.replicate m 0) b) =
        cost n (ys++List.replicate m 0) (choose n (xs++List.replicate m 0) b) at a
    rw [padded] at a
    unfold cost at a
    rw [addDigits,addDigits] at a
    omega
  · rintro ⟨same,first⟩ s
    have eq := (leastStates n b m xs ys).mpr same s
    let l := choose n xs b
    let k := choose n (xs++s.val) b
    obtain ⟨startLimit,threshold⟩ := inRange n b xs
    obtain ⟨endLimit,extended⟩ := inRange n b (xs++s.val)
    have le : l ≤ k := by
      by_cases hk : k < b
      · have below := threshold k hk
        have above := extended k hk
        rw [addLetters] at above
        change k < k ↔ _ at above
        change k < l ↔ _ at below
        omega
      · exact Nat.le_trans startLimit (Nat.le_of_not_lt hk)
    have lim : k ≤ b := endLimit
    have goal : digits xs k = digits ys k := by
      apply transport xs ys n l k (space b m) le first
      · exact fun j _ hj => same j (by omega)
      · intro j lo hi
        have hj : j < b := by omega
        have h1 := threshold j hj
        change j < l ↔ _ at h1
        have h2 := (extended j hj).mp hi
        rw [addLetters] at h2
        have := boundTail b m j s (Nat.le_of_lt hj)
        omega
    unfold pair
    rw [← eq]
    change (k,cost n (xs++s.val) k)=(k,cost n (ys++s.val) k)
    rw [cost,cost,addDigits,addDigits,goal]

#print axioms inRange
#print axioms correct
#print axioms boundTail
#print axioms everyTail
#print axioms leastStates
#print axioms addDigits
#print axioms padded
#print axioms jointStates

#print axioms oneSymbol
#print axioms realize
#print axioms capacity
#print axioms transport
#print axioms sameThreshold
#print axioms thresholdComplete
#print axioms merge
#print axioms nextDigit
#print axioms difference
#print axioms descending
#print axioms decreasing
#print axioms priceStep
#print axioms optimum
#print axioms addLetters
#print axioms thresholdReadout
#print axioms equivalent
end Rice
