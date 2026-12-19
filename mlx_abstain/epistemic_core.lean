import Std
set_option autoImplicit false
set_option maxHeartbeats 5000000
set_option maxRecDepth 8192
namespace Epistemic

-- Each atom holds a unique identifier, positive multiplicity and category.
structure Atom where
  id : Nat
  weight : Nat
  category : Nat
deriving DecidableEq, Repr

def total : List Atom → Nat
  | [] => 0
  | a :: xs => a.weight + total xs

def mass (c : Nat) : List Atom → Nat
  | [] => 0
  | a :: xs => (if a.category = c then a.weight else 0) + mass c xs

def other (c : Nat) : List Atom → Nat
  | [] => 0
  | a :: xs => (if a.category = c then 0 else a.weight) + other c xs

theorem mass_partition (c : Nat) (xs : List Atom) :
    mass c xs + other c xs = total xs := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    by_cases h : a.category = c
    · simp [mass, other, total, h]
      omega
    · simp [mass, other, total, h]
      omega

def valid (k : Nat) (xs : List Atom) : Prop :=
  (xs.map Atom.id).Nodup ∧ (xs.all fun a => decide (0 < a.weight ∧ a.category < k)) = true ∧
  0 < total xs

instance (k : Nat) (xs : List Atom) : Decidable (valid k xs) := by
  unfold valid
  infer_instance

def categoryMasses (k : Nat) (xs : List Atom) : List Nat :=
  (List.range k).map (fun c => mass c xs)

-- Finite model constructors. Weights represent elementary outcome counts
-- or explicitly supplied multiplicities, not a claim about the outside world.
def urnAtoms (g b : Nat) : List Atom :=
  [⟨0, g * (g-1), 0⟩, ⟨1, 2*g*b, 1⟩, ⟨2, b*(b-1), 2⟩]

def coinAtoms (g₁ b₁ g₂ b₂ : Nat) : List Atom :=
  [⟨0,g₁*g₂,0⟩, ⟨1,g₁*b₂,1⟩, ⟨2,b₁*g₂,2⟩, ⟨3,b₁*b₂,3⟩]

def diceAtoms (s t : Nat) : List Atom :=
  (List.range s).flatMap fun i =>
    (List.range s).map fun j =>
      ⟨i*s+j,1,if i+j+2 ≥ t then 0 else if i+j+3 = t then 1 else 2⟩

def conditionalAtoms (joint : List Atom) : List Atom :=
  joint.filter (fun a => decide (a.category < 2))

-- Conditional evidence atoms are categories 0 and 1; others are excluded.
-- The denominator of the probability is the total mass of this subset.

-- Product of independent repeated two-outcome experiments.
-- Recursion describes weighted elementary paths, not an observed dataset.
def allGoodMass (good : Nat) : Nat → Nat
  | 0 => 1
  | n+1 => allGoodMass good n * good

def allPathMass (good bad : Nat) : Nat → Nat
  | 0 => 1
  | n+1 => allPathMass good bad n * good + allPathMass good bad n * bad

theorem good_power (good n : Nat) : allGoodMass good n = good ^ n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [allGoodMass, ih, Nat.pow_succ]

theorem path_power (good bad n : Nat) : allPathMass good bad n = (good + bad) ^ n := by
  induction n with
  | zero => rfl
  | succ n ih => simp [allPathMass, ih, Nat.pow_succ, Nat.mul_add]

-- True null risk at least 1-q/d, expressed as good/total <= q/d.
-- A bound at the boundary q/d controls the probability of observing zero
-- errors for every rational probability in the null family. Integer
-- cross-multiplication avoids floating-point and division by zero.
theorem zero_failure_bound
    (good bad q d alphaNum alphaDen n : Nat)
    (hd : 0 < d)
    (hnull : good * d ≤ q * (good + bad))
    (hboundary : alphaDen * q^n ≤ alphaNum * d^n) :
    alphaDen * allGoodMass good n ≤ alphaNum * allPathMass good bad n := by
  rw [good_power, path_power]
  have hp : (good*d)^n ≤ (q*(good+bad))^n := Nat.pow_le_pow_left hnull n
  simp only [Nat.mul_pow] at hp
  have hc : (alphaDen * good^n) * d^n ≤ (alphaNum * (good+bad)^n) * d^n := calc
    (alphaDen * good^n) * d^n = alphaDen * (good^n * d^n) := by rw [Nat.mul_assoc]
    _ ≤ alphaDen * (q^n * (good+bad)^n) := Nat.mul_le_mul_left _ hp
    _ = (alphaDen * q^n) * (good+bad)^n := by rw [Nat.mul_assoc]
    _ ≤ (alphaNum * d^n) * (good+bad)^n := Nat.mul_le_mul_right _ hboundary
    _ = (alphaNum * (good+bad)^n) * d^n := by
      simp only [Nat.mul_assoc]
      rw [Nat.mul_comm (d^n) ((good+bad)^n)]
  exact Nat.le_of_mul_le_mul_right hc (Nat.pow_pos hd)

#print axioms mass_partition
#print axioms good_power
#print axioms path_power
#print axioms zero_failure_bound
end Epistemic
