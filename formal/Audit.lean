import Std

/-! A two-attempt policy with fixed, outcome-independent paths.
The Boolean value true denotes a failure. A log reveals individual
labels. The input may reuse the same label at distinct weights. -/
namespace TrialAudit

variable {L W T : Type}

structure Paths (L : Type) where
  first : L
  retry : L

def charge (a b : Bool) : Nat := if a then (if b then 2 else 1) else 0

def loss (f : L → Bool) (p : Paths L) : Nat := charge (f p.first) (f p.retry)

def agrees (truth log f : L → Bool) : Prop :=
  ∀ x, log x = true → f x = truth x

def low (truth log : L → Bool) (x : L) : Bool := log x && truth x

def high (truth log : L → Bool) (x : L) : Bool := !log x || truth x

def seen (truth log : L → Bool) (p : Paths L) : Prop :=
  log p.first = true ∧ (truth p.first = true → log p.retry = true)

theorem lowOk (f q : L → Bool) : agrees f q (low f q) := by
  intro x hx
  simp [low, hx]

theorem highOk (f q : L → Bool) : agrees f q (high f q) := by
  intro x hx
  simp [high, hx]

theorem chargeMono (a b c d : Bool) (h : a = true → c = true)
    (g : b = true → d = true) : charge a b ≤ charge c d := by
  cases a <;> cases b <;> cases c <;> cases d <;> simp_all [charge]

theorem lossLower {f q z : L → Bool} (h : agrees f q z) (p : Paths L) :
    loss (low f q) p ≤ loss z p := by
  have yes : ∀ x, low f q x = true → z x = true := by
    intro x hx
    have a := Bool.and_eq_true _ _ |>.mp hx
    exact (h x a.1).trans a.2
  exact chargeMono _ _ _ _ (yes _) (yes _)

theorem endpoints (a b u v : Bool) :
    charge (u && a) (v && b) = charge (!u || a) (!v || b) ↔
    u = true ∧ (a = true → v = true) := by
  cases a <;> cases b <;> cases u <;> cases v <;> decide

theorem identified (f q : L → Bool) (p : Paths L) :
    loss (low f q) p = loss (high f q) p ↔ seen f q p :=
  endpoints (f p.first) (f p.retry) (q p.first) (q p.retry)

theorem stable {f q z : L → Bool} {p : Paths L}
    (h : agrees f q z) (s : seen f q p) : loss z p = loss f p := by
  unfold loss
  rw [h p.first s.1]
  cases hp : f p.first with
  | false => rfl
  | true => rw [h p.retry (s.2 hp)]

def total (js : List T) (a : T → Nat) : Nat := (js.map a).sum

theorem totalLe {js : List T} {a b : T → Nat}
    (h : ∀ j ∈ js, a j ≤ b j) : total js a ≤ total js b := by
  induction js with
  | nil => exact Nat.le_refl _
  | cons x xs ih =>
    exact Nat.add_le_add (h x (by simp)) (ih (fun j hj => h j (by simp [hj])))

theorem totalEq {js : List T} {a b : T → Nat}
    (h : ∀ j ∈ js, a j = b j) : total js a = total js b :=
  Nat.le_antisymm (totalLe (fun j hj => by rw [h j hj]; exact Nat.le_refl _)) (totalLe (fun j hj => by rw [h j hj]; exact Nat.le_refl _))

theorem coordinateEq {js : List T} {a b : T → Nat} (h : ∀ j, a j ≤ b j)
    (he : total js a = total js b) : ∀ j ∈ js, a j = b j := by
  induction js with
  | nil => simp
  | cons x xs ih =>
    have h1 := h x
    have h2 : total xs a ≤ total xs b := totalLe (fun j _ => h j)
    change a x + total xs a = b x + total xs b at he
    intro j hj
    rcases List.mem_cons.mp hj with rfl | tail
    · omega
    · exact ih (by omega) j tail

def cost (p : W → T → Paths L) (js : List T) (f : L → Bool) (w : W) : Nat :=
  total js (fun j => loss f (p w j))

def win (p : W → T → Paths L) (js : List T) (f : L → Bool) (w : W) : Prop :=
  ∀ v, cost p js f w ≤ cost p js f v

/-- Every ordered pair of completions must agree. Quantification in
both directions requires equality of the entire winner sets. -/
def settles (p : W → T → Paths L) (js omitted : List T) (f q : L → Bool) : Prop :=
  ∀ y z, agrees f q y → agrees f q z → ∀ w, win p js y w →
    win p js z w ∧ cost p js y w = cost p js z w ∧
    ∀ j ∈ omitted, loss y (p w j) = loss z (p w j)

def complete (p : W → T → Paths L) (js omitted : List T) (f q : L → Bool) : Prop :=
  ∀ w, win p js (low f q) w → ∀ j ∈ js ++ omitted, seen f q (p w j)

theorem necessary {p : W → T → Paths L} {js os : List T} {f q : L → Bool}
    (cert : settles p js os f q) : complete p js os f q := by
  intro w hw j hj
  have e := cert _ _ (lowOk f q) (highOk f q) w hw
  apply (identified _ _ _).mp
  rcases List.mem_append.mp hj with a | b
  · exact coordinateEq (a := fun i => loss (low f q) (p w i))
      (b := fun i => loss (high f q) (p w i))
      (fun i => lossLower (highOk f q) _) e.2.1 j a
  · exact e.2.2 j b

theorem retained {p : W → T → Paths L} {js os : List T} {f q : L → Bool}
    (cert : settles p js os f q) {w : W} (hw : win p js f w) :
    ∀ j ∈ js ++ os, seen f q (p w j) := by
  have self : agrees f q f := fun _ _ => rfl
  exact necessary cert w (cert _ _ self (lowOk f q) w hw).1

/-- Attainment suffices, without a computational assumption on the
choice rule used to select an optimum. -/
theorem exactStop {p : W → T → Paths L} {js os : List T} {f q : L → Bool}
    {w₀ : W} (witness : win p js (low f q) w₀) :
    settles p js os f q ↔ complete p js os f q := by
  refine ⟨necessary, ?_⟩
  intro done
  have lb : ∀ y, agrees f q y → ∀ w, cost p js (low f q) w ≤ cost p js y w := by
    intro y hy w
    exact totalLe (a:=fun j => loss (low f q) (p w j)) (b:=fun j => loss y (p w j))
      (fun _ _ => lossLower hy _)
  have eq : ∀ y, agrees f q y → ∀ w, win p js (low f q) w →
      cost p js y w = cost p js (low f q) w := by
    intro y hy w hw
    apply totalEq (a:=fun j => loss y (p w j)) (b:=fun j => loss (low f q) (p w j))
    intro j hj
    have known := done w hw j (List.mem_append.mpr (Or.inl hj))
    exact (stable hy known).trans (stable (lowOk f q) known).symm
  intro y z hy hz w hw
  have opt : win p js (low f q) w := by
    intro v
    calc
      cost p js (low f q) w ≤ cost p js y w := lb y hy w
      _ ≤ cost p js y w₀ := hw w₀
      _ = cost p js (low f q) w₀ := eq y hy w₀ witness
      _ ≤ cost p js (low f q) v := witness v
  refine ⟨?_,(eq y hy w opt).trans (eq z hz w opt).symm,?_⟩
  · intro v
    rw [eq z hz w opt]
    exact Nat.le_trans (opt v) (lb z hz v)
  · intro j hj
    have s := done w opt j (List.mem_append.mpr (Or.inr hj))
    exact (stable hy s).trans (stable hz s).symm

/-- Excluding a losing weight is a strict inequality for every sufficient log. -/
theorem rival {p : W → T → Paths L} {js os : List T} {f q : L → Bool}
    (cert : settles p js os f q) {u w : W} (hu : win p js f u) (hw : ¬ win p js f w) :
    cost p js f u + 1 ≤ cost p js (low f q) w := by
  have self : agrees f q f := fun _ _ => rfl
  have h := cert _ _ self (lowOk f q) u hu
  have strict : ¬ cost p js (low f q) w ≤ cost p js (low f q) u := by
    intro wrong
    have winner : win p js (low f q) w := fun v => Nat.le_trans wrong (h.1 v)
    exact hw (cert _ _ (lowOk f q) self w winner).1
  rw [h.2.1]
  omega

/-- Known successes can be used to rule out a failure even if a competing
log omits them. The unspecified labels may all be treated as failures. -/
theorem upper {f possible : L → Bool} (q : L → Bool) (p : Paths L)
    (h : ∀ l, f l = true → possible l = true) :
    loss (low f q) p ≤ loss (low possible q) p := by
  have cover : ∀ x, low f q x = true → low possible q x = true := by
    intro x hx
    have a := Bool.and_eq_true _ _ |>.mp hx
    exact (Bool.and_eq_true _ _).mpr ⟨a.1,h x a.2⟩
  exact chargeMono _ _ _ _ (cover _) (cover _)

theorem addTotal (ts : List T) (f g : T → Nat) :
    total ts (fun j => f j + g j) = total ts f + total ts g := by
  induction ts with
  | nil => rfl
  | cons x xs ih =>
    change f x + g x + total xs (fun j => f j + g j) =
      f x + total xs f + (g x + total xs g)
    rw [ih]
    omega

theorem scaleTotal (ts : List T) (k : Nat) (u : T → Nat) :
    total ts (fun t => k * u t) = k * total ts u := by
  induction ts with
  | nil => exact (Nat.mul_zero _).symm
  | cons x xs ih =>
    change k * u x + total xs (fun t => k * u t) = k * (u x + total xs u)
    rw [ih,Nat.mul_add]

variable {R : Type}

theorem transpose (rs : List R) (ts : List T) (m : R → T → Nat) :
    total rs (fun r => total ts (m r)) =
    total ts (fun t => total rs (fun r => m r t)) := by
  induction rs with
  | nil =>
    change 0 = total ts (fun _ => 0)
    induction ts with
    | nil => rfl
    | cons t xs ih =>
      change 0 = 0 + total xs (fun _ => 0)
      rw [Nat.zero_add,← ih]
  | cons r xs ih =>
    change total ts (m r) + total xs (fun j => total ts (m j)) =
      total ts (fun t => m r t + total xs (fun j => m j t))
    rw [ih,addTotal]

/-- Weighted rival demands and independently enumerated per-task surplus
bounds give a lower bound on the number of new records. No integrality
or optimality assumption about the solver producing these inputs is used. -/
theorem combine (rs : List R) (ts : List T) (d : R → Nat)
    (m : R → T → Nat) (s e : T → Nat) (price : Nat)
    (demand : ∀ r ∈ rs, d r ≤ total ts (m r))
    (surplus : ∀ t ∈ ts, total rs (fun r => m r t) ≤ s t + price * e t) :
    total rs d ≤ total ts s + price * total ts e := by
  have a := totalLe (js:=rs) (a:=d) (b:=fun r => total ts (m r)) demand
  rw [transpose rs ts m] at a
  have b := totalLe (js:=ts) (a:=fun t => total rs (fun r => m r t))
    (b:=fun t => s t + price * e t) surplus
  rw [addTotal ts s (fun t => price * e t),scaleTotal] at b
  exact Nat.le_trans a b

theorem minimumSize (rs : List R) (ts : List T) (d : R → Nat)
    (m : R → T → Nat) (s e : T → Nat)
    (demand : ∀ r ∈ rs, d r ≤ total ts (m r))
    (surplus : ∀ t ∈ ts, total rs (fun r => m r t) ≤ s t + 40 * e t)
    (needs : total rs d = 108696) (cap : total ts s ≤ 92653) :
    1272 ≤ 870 + total ts e := by
  have h := combine rs ts d m s e 40 demand surplus
  omega

#print axioms TrialAudit.exactStop
#print axioms TrialAudit.retained
#print axioms TrialAudit.rival
#print axioms TrialAudit.upper
#print axioms TrialAudit.combine
#print axioms TrialAudit.minimumSize

end TrialAudit
