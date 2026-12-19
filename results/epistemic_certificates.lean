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


namespace Epistemic

theorem case_0000 : (936 + 476 = 1412) := by decide
#print axioms case_0000
theorem case_0001 : (836 * 213 = 178068) := by decide
#print axioms case_0001
theorem case_0002 : ¬ (Nat.gcd 309 5 = 2) := by decide
#print axioms case_0002
theorem case_0003 : ¬ (602 % 706 = 601) := by decide
#print axioms case_0003
theorem case_0004 : (428 * 365 ≤ 156220) := by decide
#print axioms case_0004
theorem case_0005 : (620 + 990 = 1610) := by decide
#print axioms case_0005
theorem case_0006 : ¬ (509 * 167 = 85002) := by decide
#print axioms case_0006
theorem case_0007 : (Nat.gcd 453 140 = 1) := by decide
#print axioms case_0007
theorem case_0008 : ¬ (794 % 7 = 4) := by decide
#print axioms case_0008
theorem case_0009 : (862 * 639 ≤ 550818) := by decide
#print axioms case_0009
theorem case_0010 : ¬ (473 + 671 = 1145) := by decide
#print axioms case_0010
theorem case_0011 : (7 * 184 = 1288) := by decide
#print axioms case_0011
theorem case_0012 : (Nat.gcd 787 742 = 1) := by decide
#print axioms case_0012
theorem case_0013 : ¬ (725 % 337 = 52) := by decide
#print axioms case_0013
theorem case_0014 : (707 * 312 ≤ 220584) := by decide
#print axioms case_0014
theorem case_0015 : (467 + 685 = 1152) := by decide
#print axioms case_0015
theorem case_0016 : ¬ (560 * 109 = 61041) := by decide
#print axioms case_0016
theorem case_0017 : ¬ (Nat.gcd 29 419 = 2) := by decide
#print axioms case_0017
theorem case_0018 : ¬ (686 % 55 = 25) := by decide
#print axioms case_0018
theorem case_0019 : ¬ (115 * 317 ≤ 36454) := by decide
#print axioms case_0019
theorem case_0020 : ¬ (82 + 233 = 314) := by decide
#print axioms case_0020
theorem case_0021 : ¬ (411 * 140 = 57541) := by decide
#print axioms case_0021
theorem case_0022 : ¬ (Nat.gcd 990 643 = 2) := by decide
#print axioms case_0022
theorem case_0023 : (214 % 615 = 214) := by decide
#print axioms case_0023
theorem case_0024 : ¬ (636 * 719 ≤ 457283) := by decide
#print axioms case_0024
theorem case_0025 : ¬ (592 + 896 = 1489) := by decide
#print axioms case_0025
theorem case_0026 : ¬ (17 * 93 = 1582) := by decide
#print axioms case_0026
theorem case_0027 : (Nat.gcd 434 929 = 1) := by decide
#print axioms case_0027
theorem case_0028 : (30 % 458 = 30) := by decide
#print axioms case_0028
theorem case_0029 : (88 * 170 ≤ 14960) := by decide
#print axioms case_0029
theorem case_0030 : (540 + 533 = 1073) := by decide
#print axioms case_0030
theorem case_0031 : ¬ (265 * 324 = 85859) := by decide
#print axioms case_0031
theorem case_0032 : (Nat.gcd 178 492 = 2) := by decide
#print axioms case_0032
theorem case_0033 : (52 % 726 = 52) := by decide
#print axioms case_0033
theorem case_0034 : (700 * 700 ≤ 490000) := by decide
#print axioms case_0034
theorem case_0035 : (398 + 887 = 1285) := by decide
#print axioms case_0035
theorem case_0036 : ¬ (290 * 945 = 274051) := by decide
#print axioms case_0036
theorem case_0037 : (Nat.gcd 846 64 = 2) := by decide
#print axioms case_0037
theorem case_0038 : ¬ (449 % 318 = 130) := by decide
#print axioms case_0038
theorem case_0039 : (490 * 826 ≤ 404740) := by decide
#print axioms case_0039
theorem case_0040 : ¬ (730 + 624 = 1353) := by decide
#print axioms case_0040
theorem case_0041 : (516 * 107 = 55212) := by decide
#print axioms case_0041
theorem case_0042 : ¬ (Nat.gcd 838 307 = 0) := by decide
#print axioms case_0042
theorem case_0043 : (337 % 364 = 337) := by decide
#print axioms case_0043
theorem case_0044 : (538 * 984 ≤ 529393) := by decide
#print axioms case_0044
theorem case_0045 : ¬ (675 + 937 = 1613) := by decide
#print axioms case_0045
theorem case_0046 : ¬ (765 * 49 = 37484) := by decide
#print axioms case_0046
theorem case_0047 : ¬ (Nat.gcd 205 982 = 2) := by decide
#print axioms case_0047
theorem case_0048 : (573 % 629 = 573) := by decide
#print axioms case_0048
theorem case_0049 : (956 * 555 ≤ 530580) := by decide
#print axioms case_0049
theorem case_0050 : ¬ (447 + 170 = 618) := by decide
#print axioms case_0050
theorem case_0051 : ¬ (869 * 347 = 301544) := by decide
#print axioms case_0051
theorem case_0052 : ¬ (Nat.gcd 425 644 = 2) := by decide
#print axioms case_0052
theorem case_0053 : (232 % 463 = 232) := by decide
#print axioms case_0053
theorem case_0054 : (869 * 925 ≤ 803826) := by decide
#print axioms case_0054
theorem case_0055 : ¬ (396 + 67 = 462) := by decide
#print axioms case_0055
theorem case_0056 : (422 * 246 = 103812) := by decide
#print axioms case_0056
theorem case_0057 : ¬ (Nat.gcd 274 712 = 1) := by decide
#print axioms case_0057
theorem case_0058 : (602 % 990 = 602) := by decide
#print axioms case_0058
theorem case_0059 : (893 * 144 ≤ 128593) := by decide
#print axioms case_0059
theorem case_0060 : ¬ (936 + 648 = 1583) := by decide
#print axioms case_0060
theorem case_0061 : ¬ (35 * 110 = 3851) := by decide
#print axioms case_0061
theorem case_0062 : (Nat.gcd 678 747 = 3) := by decide
#print axioms case_0062
theorem case_0063 : ¬ (948 % 662 = 287) := by decide
#print axioms case_0063
theorem case_0064 : (68 * 192 ≤ 13057) := by decide
#print axioms case_0064
theorem case_0065 : ¬ (986 + 2 = 987) := by decide
#print axioms case_0065
theorem case_0066 : (44 * 798 = 35112) := by decide
#print axioms case_0066
theorem case_0067 : ¬ (Nat.gcd 105 226 = 0) := by decide
#print axioms case_0067
theorem case_0068 : (909 % 47 = 16) := by decide
#print axioms case_0068
theorem case_0069 : (959 * 169 ≤ 162071) := by decide
#print axioms case_0069
theorem case_0070 : (743 + 900 = 1643) := by decide
#print axioms case_0070
theorem case_0071 : (96 * 941 = 90336) := by decide
#print axioms case_0071
theorem case_0072 : ¬ (Nat.gcd 261 277 = 0) := by decide
#print axioms case_0072
theorem case_0073 : (35 % 264 = 35) := by decide
#print axioms case_0073
theorem case_0074 : ¬ (211 * 634 ≤ 133773) := by decide
#print axioms case_0074
theorem case_0075 : (362 + 405 = 767) := by decide
#print axioms case_0075
theorem case_0076 : (906 * 280 = 253680) := by decide
#print axioms case_0076
theorem case_0077 : ¬ (Nat.gcd 101 145 = 2) := by decide
#print axioms case_0077
theorem case_0078 : (24 % 641 = 24) := by decide
#print axioms case_0078
theorem case_0079 : ¬ (520 * 68 ≤ 35359) := by decide
#print axioms case_0079
theorem case_0080 : (274 + 434 = 708) := by decide
#print axioms case_0080
theorem case_0081 : ¬ (560 * 38 = 21279) := by decide
#print axioms case_0081
theorem case_0082 : ¬ (Nat.gcd 710 847 = 0) := by decide
#print axioms case_0082
theorem case_0083 : ¬ (371 % 810 = 370) := by decide
#print axioms case_0083
theorem case_0084 : (323 * 26 ≤ 8398) := by decide
#print axioms case_0084
theorem case_0085 : ¬ (829 + 636 = 1464) := by decide
#print axioms case_0085
theorem case_0086 : ¬ (537 * 227 = 121900) := by decide
#print axioms case_0086
theorem case_0087 : (Nat.gcd 876 506 = 2) := by decide
#print axioms case_0087
theorem case_0088 : ¬ (45 % 820 = 44) := by decide
#print axioms case_0088
theorem case_0089 : (332 * 139 ≤ 46148) := by decide
#print axioms case_0089
theorem case_0090 : ¬ (353 + 144 = 496) := by decide
#print axioms case_0090
theorem case_0091 : ¬ (737 * 15 = 11054) := by decide
#print axioms case_0091
theorem case_0092 : ¬ (Nat.gcd 542 453 = 2) := by decide
#print axioms case_0092
theorem case_0093 : ¬ (471 % 838 = 470) := by decide
#print axioms case_0093
theorem case_0094 : (126 * 314 ≤ 39564) := by decide
#print axioms case_0094
theorem case_0095 : ¬ (670 + 809 = 1478) := by decide
#print axioms case_0095
theorem case_0096 : ¬ (338 * 916 = 309607) := by decide
#print axioms case_0096
theorem case_0097 : (Nat.gcd 42 118 = 2) := by decide
#print axioms case_0097
theorem case_0098 : (352 % 985 = 352) := by decide
#print axioms case_0098
theorem case_0099 : (806 * 718 ≤ 578708) := by decide
#print axioms case_0099
theorem case_0100 : let xs := [⟨0,980,0⟩, ⟨1,10,1⟩, ⟨2,7,2⟩, ⟨3,3,3⟩]; valid 4 xs ∧ total xs = 1000 ∧ categoryMasses 4 xs = [980, 10, 7, 3] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 20 ∧ mass 0 xs * 50 = total xs * 49 ∧ Nat.gcd 49 50 = 1 ∧ mass 1 xs * 100 = total xs * 1 ∧ Nat.gcd 1 100 = 1 ∧ mass 2 xs * 1000 = total xs * 7 ∧ Nat.gcd 7 1000 = 1 ∧ mass 3 xs * 1000 = total xs * 3 ∧ Nat.gcd 3 1000 = 1 ∧ other 0 xs * 50 = total xs * 1 := by decide
#print axioms case_0100
theorem case_0101 : let xs := [⟨0,51,0⟩, ⟨1,98,1⟩]; valid 2 xs ∧ total xs = 149 ∧ categoryMasses 2 xs = [51, 98] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 98 ∧ mass 0 xs * 149 = total xs * 51 ∧ Nat.gcd 51 149 = 1 ∧ mass 1 xs * 149 = total xs * 98 ∧ Nat.gcd 98 149 = 1 ∧ other 0 xs * 149 = total xs * 98 := by decide
#print axioms case_0101
theorem case_0102 : let xs := [⟨0,4900,0⟩, ⟨1,89,1⟩, ⟨2,92,2⟩, ⟨3,97,3⟩, ⟨4,31,4⟩, ⟨5,34,5⟩]; valid 6 xs ∧ total xs = 5243 ∧ categoryMasses 6 xs = [4900, 89, 92, 97, 31, 34] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 343 ∧ mass 0 xs * 107 = total xs * 100 ∧ Nat.gcd 100 107 = 1 ∧ mass 1 xs * 5243 = total xs * 89 ∧ Nat.gcd 89 5243 = 1 ∧ mass 2 xs * 5243 = total xs * 92 ∧ Nat.gcd 92 5243 = 1 ∧ mass 3 xs * 5243 = total xs * 97 ∧ Nat.gcd 97 5243 = 1 ∧ mass 4 xs * 5243 = total xs * 31 ∧ Nat.gcd 31 5243 = 1 ∧ mass 5 xs * 5243 = total xs * 34 ∧ Nat.gcd 34 5243 = 1 ∧ other 0 xs * 107 = total xs * 7 := by decide
#print axioms case_0102
theorem case_0103 : let xs := [⟨0,1,0⟩, ⟨1,2,1⟩]; valid 2 xs ∧ total xs = 3 ∧ categoryMasses 2 xs = [1, 2] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2 ∧ mass 0 xs * 3 = total xs * 1 ∧ Nat.gcd 1 3 = 1 ∧ mass 1 xs * 3 = total xs * 2 ∧ Nat.gcd 2 3 = 1 ∧ other 0 xs * 3 = total xs * 2 := by decide
#print axioms case_0103
theorem case_0104 : let xs := [⟨0,7300,0⟩, ⟨1,12,1⟩, ⟨2,13,2⟩, ⟨3,15,3⟩, ⟨4,12,4⟩]; valid 5 xs ∧ total xs = 7352 ∧ categoryMasses 5 xs = [7300, 12, 13, 15, 12] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 52 ∧ mass 0 xs * 1838 = total xs * 1825 ∧ Nat.gcd 1825 1838 = 1 ∧ mass 1 xs * 1838 = total xs * 3 ∧ Nat.gcd 3 1838 = 1 ∧ mass 2 xs * 7352 = total xs * 13 ∧ Nat.gcd 13 7352 = 1 ∧ mass 3 xs * 7352 = total xs * 15 ∧ Nat.gcd 15 7352 = 1 ∧ mass 4 xs * 1838 = total xs * 3 ∧ Nat.gcd 3 1838 = 1 ∧ other 0 xs * 1838 = total xs * 13 := by decide
#print axioms case_0104
theorem case_0105 : let xs := [⟨0,69,0⟩, ⟨1,36,1⟩, ⟨2,39,2⟩, ⟨3,82,3⟩]; valid 4 xs ∧ total xs = 226 ∧ categoryMasses 4 xs = [69, 36, 39, 82] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 157 ∧ mass 0 xs * 226 = total xs * 69 ∧ Nat.gcd 69 226 = 1 ∧ mass 1 xs * 113 = total xs * 18 ∧ Nat.gcd 18 113 = 1 ∧ mass 2 xs * 226 = total xs * 39 ∧ Nat.gcd 39 226 = 1 ∧ mass 3 xs * 113 = total xs * 41 ∧ Nat.gcd 41 113 = 1 ∧ other 0 xs * 226 = total xs * 157 := by decide
#print axioms case_0105
theorem case_0106 : let xs := [⟨0,2400,0⟩, ⟨1,27,1⟩]; valid 2 xs ∧ total xs = 2427 ∧ categoryMasses 2 xs = [2400, 27] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 27 ∧ mass 0 xs * 809 = total xs * 800 ∧ Nat.gcd 800 809 = 1 ∧ mass 1 xs * 809 = total xs * 9 ∧ Nat.gcd 9 809 = 1 ∧ other 0 xs * 809 = total xs * 9 := by decide
#print axioms case_0106
theorem case_0107 : let xs := [⟨0,24,0⟩, ⟨1,15,1⟩, ⟨2,74,2⟩]; valid 3 xs ∧ total xs = 113 ∧ categoryMasses 3 xs = [24, 15, 74] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 89 ∧ mass 0 xs * 113 = total xs * 24 ∧ Nat.gcd 24 113 = 1 ∧ mass 1 xs * 113 = total xs * 15 ∧ Nat.gcd 15 113 = 1 ∧ mass 2 xs * 113 = total xs * 74 ∧ Nat.gcd 74 113 = 1 ∧ other 0 xs * 113 = total xs * 89 := by decide
#print axioms case_0107
theorem case_0108 : let xs := [⟨0,7900,0⟩, ⟨1,81,1⟩, ⟨2,14,2⟩, ⟨3,8,3⟩]; valid 4 xs ∧ total xs = 8003 ∧ categoryMasses 4 xs = [7900, 81, 14, 8] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 103 ∧ mass 0 xs * 8003 = total xs * 7900 ∧ Nat.gcd 7900 8003 = 1 ∧ mass 1 xs * 8003 = total xs * 81 ∧ Nat.gcd 81 8003 = 1 ∧ mass 2 xs * 8003 = total xs * 14 ∧ Nat.gcd 14 8003 = 1 ∧ mass 3 xs * 8003 = total xs * 8 ∧ Nat.gcd 8 8003 = 1 ∧ other 0 xs * 8003 = total xs * 103 := by decide
#print axioms case_0108
theorem case_0109 : let xs := [⟨0,29,0⟩, ⟨1,84,1⟩, ⟨2,81,2⟩, ⟨3,71,3⟩, ⟨4,20,4⟩, ⟨5,47,5⟩, ⟨6,51,6⟩]; valid 7 xs ∧ total xs = 383 ∧ categoryMasses 7 xs = [29, 84, 81, 71, 20, 47, 51] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 354 ∧ mass 0 xs * 383 = total xs * 29 ∧ Nat.gcd 29 383 = 1 ∧ mass 1 xs * 383 = total xs * 84 ∧ Nat.gcd 84 383 = 1 ∧ mass 2 xs * 383 = total xs * 81 ∧ Nat.gcd 81 383 = 1 ∧ mass 3 xs * 383 = total xs * 71 ∧ Nat.gcd 71 383 = 1 ∧ mass 4 xs * 383 = total xs * 20 ∧ Nat.gcd 20 383 = 1 ∧ mass 5 xs * 383 = total xs * 47 ∧ Nat.gcd 47 383 = 1 ∧ mass 6 xs * 383 = total xs * 51 ∧ Nat.gcd 51 383 = 1 ∧ other 0 xs * 383 = total xs * 354 := by decide
#print axioms case_0109
theorem case_0110 : let xs := [⟨0,1600,0⟩, ⟨1,92,1⟩, ⟨2,56,2⟩, ⟨3,39,3⟩]; valid 4 xs ∧ total xs = 1787 ∧ categoryMasses 4 xs = [1600, 92, 56, 39] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 187 ∧ mass 0 xs * 1787 = total xs * 1600 ∧ Nat.gcd 1600 1787 = 1 ∧ mass 1 xs * 1787 = total xs * 92 ∧ Nat.gcd 92 1787 = 1 ∧ mass 2 xs * 1787 = total xs * 56 ∧ Nat.gcd 56 1787 = 1 ∧ mass 3 xs * 1787 = total xs * 39 ∧ Nat.gcd 39 1787 = 1 ∧ other 0 xs * 1787 = total xs * 187 := by decide
#print axioms case_0110
theorem case_0111 : let xs := [⟨0,55,0⟩, ⟨1,30,1⟩, ⟨2,89,2⟩, ⟨3,94,3⟩, ⟨4,31,4⟩, ⟨5,12,5⟩, ⟨6,54,6⟩]; valid 7 xs ∧ total xs = 365 ∧ categoryMasses 7 xs = [55, 30, 89, 94, 31, 12, 54] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 310 ∧ mass 0 xs * 73 = total xs * 11 ∧ Nat.gcd 11 73 = 1 ∧ mass 1 xs * 73 = total xs * 6 ∧ Nat.gcd 6 73 = 1 ∧ mass 2 xs * 365 = total xs * 89 ∧ Nat.gcd 89 365 = 1 ∧ mass 3 xs * 365 = total xs * 94 ∧ Nat.gcd 94 365 = 1 ∧ mass 4 xs * 365 = total xs * 31 ∧ Nat.gcd 31 365 = 1 ∧ mass 5 xs * 365 = total xs * 12 ∧ Nat.gcd 12 365 = 1 ∧ mass 6 xs * 365 = total xs * 54 ∧ Nat.gcd 54 365 = 1 ∧ other 0 xs * 73 = total xs * 62 := by decide
#print axioms case_0111
theorem case_0112 : let xs := [⟨0,4800,0⟩, ⟨1,93,1⟩, ⟨2,24,2⟩, ⟨3,86,3⟩, ⟨4,20,4⟩, ⟨5,96,5⟩, ⟨6,24,6⟩]; valid 7 xs ∧ total xs = 5143 ∧ categoryMasses 7 xs = [4800, 93, 24, 86, 20, 96, 24] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 343 ∧ mass 0 xs * 5143 = total xs * 4800 ∧ Nat.gcd 4800 5143 = 1 ∧ mass 1 xs * 5143 = total xs * 93 ∧ Nat.gcd 93 5143 = 1 ∧ mass 2 xs * 5143 = total xs * 24 ∧ Nat.gcd 24 5143 = 1 ∧ mass 3 xs * 5143 = total xs * 86 ∧ Nat.gcd 86 5143 = 1 ∧ mass 4 xs * 5143 = total xs * 20 ∧ Nat.gcd 20 5143 = 1 ∧ mass 5 xs * 5143 = total xs * 96 ∧ Nat.gcd 96 5143 = 1 ∧ mass 6 xs * 5143 = total xs * 24 ∧ Nat.gcd 24 5143 = 1 ∧ other 0 xs * 5143 = total xs * 343 := by decide
#print axioms case_0112
theorem case_0113 : let xs := [⟨0,87,0⟩, ⟨1,76,1⟩, ⟨2,82,2⟩, ⟨3,7,3⟩, ⟨4,71,4⟩]; valid 5 xs ∧ total xs = 323 ∧ categoryMasses 5 xs = [87, 76, 82, 7, 71] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 236 ∧ mass 0 xs * 323 = total xs * 87 ∧ Nat.gcd 87 323 = 1 ∧ mass 1 xs * 17 = total xs * 4 ∧ Nat.gcd 4 17 = 1 ∧ mass 2 xs * 323 = total xs * 82 ∧ Nat.gcd 82 323 = 1 ∧ mass 3 xs * 323 = total xs * 7 ∧ Nat.gcd 7 323 = 1 ∧ mass 4 xs * 323 = total xs * 71 ∧ Nat.gcd 71 323 = 1 ∧ other 0 xs * 323 = total xs * 236 := by decide
#print axioms case_0113
theorem case_0114 : let xs := [⟨0,4200,0⟩, ⟨1,45,1⟩]; valid 2 xs ∧ total xs = 4245 ∧ categoryMasses 2 xs = [4200, 45] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 45 ∧ mass 0 xs * 283 = total xs * 280 ∧ Nat.gcd 280 283 = 1 ∧ mass 1 xs * 283 = total xs * 3 ∧ Nat.gcd 3 283 = 1 ∧ other 0 xs * 283 = total xs * 3 := by decide
#print axioms case_0114
theorem case_0115 : let xs := [⟨0,31,0⟩, ⟨1,28,1⟩, ⟨2,30,2⟩, ⟨3,44,3⟩, ⟨4,19,4⟩, ⟨5,90,5⟩]; valid 6 xs ∧ total xs = 242 ∧ categoryMasses 6 xs = [31, 28, 30, 44, 19, 90] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 211 ∧ mass 0 xs * 242 = total xs * 31 ∧ Nat.gcd 31 242 = 1 ∧ mass 1 xs * 121 = total xs * 14 ∧ Nat.gcd 14 121 = 1 ∧ mass 2 xs * 121 = total xs * 15 ∧ Nat.gcd 15 121 = 1 ∧ mass 3 xs * 11 = total xs * 2 ∧ Nat.gcd 2 11 = 1 ∧ mass 4 xs * 242 = total xs * 19 ∧ Nat.gcd 19 242 = 1 ∧ mass 5 xs * 121 = total xs * 45 ∧ Nat.gcd 45 121 = 1 ∧ other 0 xs * 242 = total xs * 211 := by decide
#print axioms case_0115
theorem case_0116 : let xs := [⟨0,9600,0⟩, ⟨1,35,1⟩, ⟨2,84,2⟩, ⟨3,87,3⟩, ⟨4,22,4⟩, ⟨5,82,5⟩, ⟨6,3,6⟩]; valid 7 xs ∧ total xs = 9913 ∧ categoryMasses 7 xs = [9600, 35, 84, 87, 22, 82, 3] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 313 ∧ mass 0 xs * 9913 = total xs * 9600 ∧ Nat.gcd 9600 9913 = 1 ∧ mass 1 xs * 9913 = total xs * 35 ∧ Nat.gcd 35 9913 = 1 ∧ mass 2 xs * 9913 = total xs * 84 ∧ Nat.gcd 84 9913 = 1 ∧ mass 3 xs * 9913 = total xs * 87 ∧ Nat.gcd 87 9913 = 1 ∧ mass 4 xs * 9913 = total xs * 22 ∧ Nat.gcd 22 9913 = 1 ∧ mass 5 xs * 9913 = total xs * 82 ∧ Nat.gcd 82 9913 = 1 ∧ mass 6 xs * 9913 = total xs * 3 ∧ Nat.gcd 3 9913 = 1 ∧ other 0 xs * 9913 = total xs * 313 := by decide
#print axioms case_0116
theorem case_0117 : let xs := [⟨0,9,0⟩, ⟨1,1,1⟩]; valid 2 xs ∧ total xs = 10 ∧ categoryMasses 2 xs = [9, 1] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1 ∧ mass 0 xs * 10 = total xs * 9 ∧ Nat.gcd 9 10 = 1 ∧ mass 1 xs * 10 = total xs * 1 ∧ Nat.gcd 1 10 = 1 ∧ other 0 xs * 10 = total xs * 1 := by decide
#print axioms case_0117
theorem case_0118 : let xs := [⟨0,4100,0⟩, ⟨1,18,1⟩, ⟨2,73,2⟩]; valid 3 xs ∧ total xs = 4191 ∧ categoryMasses 3 xs = [4100, 18, 73] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 91 ∧ mass 0 xs * 4191 = total xs * 4100 ∧ Nat.gcd 4100 4191 = 1 ∧ mass 1 xs * 1397 = total xs * 6 ∧ Nat.gcd 6 1397 = 1 ∧ mass 2 xs * 4191 = total xs * 73 ∧ Nat.gcd 73 4191 = 1 ∧ other 0 xs * 4191 = total xs * 91 := by decide
#print axioms case_0118
theorem case_0119 : let xs := [⟨0,91,0⟩, ⟨1,78,1⟩, ⟨2,64,2⟩]; valid 3 xs ∧ total xs = 233 ∧ categoryMasses 3 xs = [91, 78, 64] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 142 ∧ mass 0 xs * 233 = total xs * 91 ∧ Nat.gcd 91 233 = 1 ∧ mass 1 xs * 233 = total xs * 78 ∧ Nat.gcd 78 233 = 1 ∧ mass 2 xs * 233 = total xs * 64 ∧ Nat.gcd 64 233 = 1 ∧ other 0 xs * 233 = total xs * 142 := by decide
#print axioms case_0119
theorem case_0120 : let xs := [⟨0,9200,0⟩, ⟨1,52,1⟩, ⟨2,8,2⟩, ⟨3,2,3⟩]; valid 4 xs ∧ total xs = 9262 ∧ categoryMasses 4 xs = [9200, 52, 8, 2] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 62 ∧ mass 0 xs * 4631 = total xs * 4600 ∧ Nat.gcd 4600 4631 = 1 ∧ mass 1 xs * 4631 = total xs * 26 ∧ Nat.gcd 26 4631 = 1 ∧ mass 2 xs * 4631 = total xs * 4 ∧ Nat.gcd 4 4631 = 1 ∧ mass 3 xs * 4631 = total xs * 1 ∧ Nat.gcd 1 4631 = 1 ∧ other 0 xs * 4631 = total xs * 31 := by decide
#print axioms case_0120
theorem case_0121 : let xs := [⟨0,70,0⟩, ⟨1,57,1⟩, ⟨2,73,2⟩, ⟨3,61,3⟩, ⟨4,3,4⟩]; valid 5 xs ∧ total xs = 264 ∧ categoryMasses 5 xs = [70, 57, 73, 61, 3] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 194 ∧ mass 0 xs * 132 = total xs * 35 ∧ Nat.gcd 35 132 = 1 ∧ mass 1 xs * 88 = total xs * 19 ∧ Nat.gcd 19 88 = 1 ∧ mass 2 xs * 264 = total xs * 73 ∧ Nat.gcd 73 264 = 1 ∧ mass 3 xs * 264 = total xs * 61 ∧ Nat.gcd 61 264 = 1 ∧ mass 4 xs * 88 = total xs * 1 ∧ Nat.gcd 1 88 = 1 ∧ other 0 xs * 132 = total xs * 97 := by decide
#print axioms case_0121
theorem case_0122 : let xs := [⟨0,1100,0⟩, ⟨1,13,1⟩, ⟨2,95,2⟩, ⟨3,84,3⟩, ⟨4,9,4⟩, ⟨5,38,5⟩]; valid 6 xs ∧ total xs = 1339 ∧ categoryMasses 6 xs = [1100, 13, 95, 84, 9, 38] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 239 ∧ mass 0 xs * 1339 = total xs * 1100 ∧ Nat.gcd 1100 1339 = 1 ∧ mass 1 xs * 103 = total xs * 1 ∧ Nat.gcd 1 103 = 1 ∧ mass 2 xs * 1339 = total xs * 95 ∧ Nat.gcd 95 1339 = 1 ∧ mass 3 xs * 1339 = total xs * 84 ∧ Nat.gcd 84 1339 = 1 ∧ mass 4 xs * 1339 = total xs * 9 ∧ Nat.gcd 9 1339 = 1 ∧ mass 5 xs * 1339 = total xs * 38 ∧ Nat.gcd 38 1339 = 1 ∧ other 0 xs * 1339 = total xs * 239 := by decide
#print axioms case_0122
theorem case_0123 : let xs := [⟨0,7,0⟩, ⟨1,63,1⟩, ⟨2,33,2⟩, ⟨3,61,3⟩, ⟨4,54,4⟩, ⟨5,7,5⟩, ⟨6,85,6⟩]; valid 7 xs ∧ total xs = 310 ∧ categoryMasses 7 xs = [7, 63, 33, 61, 54, 7, 85] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 303 ∧ mass 0 xs * 310 = total xs * 7 ∧ Nat.gcd 7 310 = 1 ∧ mass 1 xs * 310 = total xs * 63 ∧ Nat.gcd 63 310 = 1 ∧ mass 2 xs * 310 = total xs * 33 ∧ Nat.gcd 33 310 = 1 ∧ mass 3 xs * 310 = total xs * 61 ∧ Nat.gcd 61 310 = 1 ∧ mass 4 xs * 155 = total xs * 27 ∧ Nat.gcd 27 155 = 1 ∧ mass 5 xs * 310 = total xs * 7 ∧ Nat.gcd 7 310 = 1 ∧ mass 6 xs * 62 = total xs * 17 ∧ Nat.gcd 17 62 = 1 ∧ other 0 xs * 310 = total xs * 303 := by decide
#print axioms case_0123
theorem case_0124 : let xs := [⟨0,7100,0⟩, ⟨1,97,1⟩]; valid 2 xs ∧ total xs = 7197 ∧ categoryMasses 2 xs = [7100, 97] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 97 ∧ mass 0 xs * 7197 = total xs * 7100 ∧ Nat.gcd 7100 7197 = 1 ∧ mass 1 xs * 7197 = total xs * 97 ∧ Nat.gcd 97 7197 = 1 ∧ other 0 xs * 7197 = total xs * 97 := by decide
#print axioms case_0124
theorem case_0125 : let xs := [⟨0,42,0⟩, ⟨1,88,1⟩, ⟨2,91,2⟩, ⟨3,13,3⟩, ⟨4,86,4⟩, ⟨5,81,5⟩, ⟨6,82,6⟩]; valid 7 xs ∧ total xs = 483 ∧ categoryMasses 7 xs = [42, 88, 91, 13, 86, 81, 82] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 441 ∧ mass 0 xs * 23 = total xs * 2 ∧ Nat.gcd 2 23 = 1 ∧ mass 1 xs * 483 = total xs * 88 ∧ Nat.gcd 88 483 = 1 ∧ mass 2 xs * 69 = total xs * 13 ∧ Nat.gcd 13 69 = 1 ∧ mass 3 xs * 483 = total xs * 13 ∧ Nat.gcd 13 483 = 1 ∧ mass 4 xs * 483 = total xs * 86 ∧ Nat.gcd 86 483 = 1 ∧ mass 5 xs * 161 = total xs * 27 ∧ Nat.gcd 27 161 = 1 ∧ mass 6 xs * 483 = total xs * 82 ∧ Nat.gcd 82 483 = 1 ∧ other 0 xs * 23 = total xs * 21 := by decide
#print axioms case_0125
theorem case_0126 : let xs := [⟨0,7300,0⟩, ⟨1,4,1⟩, ⟨2,100,2⟩, ⟨3,85,3⟩]; valid 4 xs ∧ total xs = 7489 ∧ categoryMasses 4 xs = [7300, 4, 100, 85] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 189 ∧ mass 0 xs * 7489 = total xs * 7300 ∧ Nat.gcd 7300 7489 = 1 ∧ mass 1 xs * 7489 = total xs * 4 ∧ Nat.gcd 4 7489 = 1 ∧ mass 2 xs * 7489 = total xs * 100 ∧ Nat.gcd 100 7489 = 1 ∧ mass 3 xs * 7489 = total xs * 85 ∧ Nat.gcd 85 7489 = 1 ∧ other 0 xs * 7489 = total xs * 189 := by decide
#print axioms case_0126
theorem case_0127 : let xs := [⟨0,34,0⟩, ⟨1,83,1⟩, ⟨2,79,2⟩, ⟨3,58,3⟩]; valid 4 xs ∧ total xs = 254 ∧ categoryMasses 4 xs = [34, 83, 79, 58] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 220 ∧ mass 0 xs * 127 = total xs * 17 ∧ Nat.gcd 17 127 = 1 ∧ mass 1 xs * 254 = total xs * 83 ∧ Nat.gcd 83 254 = 1 ∧ mass 2 xs * 254 = total xs * 79 ∧ Nat.gcd 79 254 = 1 ∧ mass 3 xs * 127 = total xs * 29 ∧ Nat.gcd 29 127 = 1 ∧ other 0 xs * 127 = total xs * 110 := by decide
#print axioms case_0127
theorem case_0128 : let xs := [⟨0,3000,0⟩, ⟨1,78,1⟩, ⟨2,18,2⟩, ⟨3,97,3⟩, ⟨4,58,4⟩]; valid 5 xs ∧ total xs = 3251 ∧ categoryMasses 5 xs = [3000, 78, 18, 97, 58] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 251 ∧ mass 0 xs * 3251 = total xs * 3000 ∧ Nat.gcd 3000 3251 = 1 ∧ mass 1 xs * 3251 = total xs * 78 ∧ Nat.gcd 78 3251 = 1 ∧ mass 2 xs * 3251 = total xs * 18 ∧ Nat.gcd 18 3251 = 1 ∧ mass 3 xs * 3251 = total xs * 97 ∧ Nat.gcd 97 3251 = 1 ∧ mass 4 xs * 3251 = total xs * 58 ∧ Nat.gcd 58 3251 = 1 ∧ other 0 xs * 3251 = total xs * 251 := by decide
#print axioms case_0128
theorem case_0129 : let xs := [⟨0,33,0⟩, ⟨1,27,1⟩]; valid 2 xs ∧ total xs = 60 ∧ categoryMasses 2 xs = [33, 27] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 27 ∧ mass 0 xs * 20 = total xs * 11 ∧ Nat.gcd 11 20 = 1 ∧ mass 1 xs * 20 = total xs * 9 ∧ Nat.gcd 9 20 = 1 ∧ other 0 xs * 20 = total xs * 9 := by decide
#print axioms case_0129
theorem case_0130 : let xs := [⟨0,3100,0⟩, ⟨1,95,1⟩]; valid 2 xs ∧ total xs = 3195 ∧ categoryMasses 2 xs = [3100, 95] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 95 ∧ mass 0 xs * 639 = total xs * 620 ∧ Nat.gcd 620 639 = 1 ∧ mass 1 xs * 639 = total xs * 19 ∧ Nat.gcd 19 639 = 1 ∧ other 0 xs * 639 = total xs * 19 := by decide
#print axioms case_0130
theorem case_0131 : let xs := [⟨0,42,0⟩, ⟨1,24,1⟩, ⟨2,35,2⟩, ⟨3,13,3⟩, ⟨4,70,4⟩, ⟨5,47,5⟩]; valid 6 xs ∧ total xs = 231 ∧ categoryMasses 6 xs = [42, 24, 35, 13, 70, 47] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 189 ∧ mass 0 xs * 11 = total xs * 2 ∧ Nat.gcd 2 11 = 1 ∧ mass 1 xs * 77 = total xs * 8 ∧ Nat.gcd 8 77 = 1 ∧ mass 2 xs * 33 = total xs * 5 ∧ Nat.gcd 5 33 = 1 ∧ mass 3 xs * 231 = total xs * 13 ∧ Nat.gcd 13 231 = 1 ∧ mass 4 xs * 33 = total xs * 10 ∧ Nat.gcd 10 33 = 1 ∧ mass 5 xs * 231 = total xs * 47 ∧ Nat.gcd 47 231 = 1 ∧ other 0 xs * 11 = total xs * 9 := by decide
#print axioms case_0131
theorem case_0132 : let xs := [⟨0,6900,0⟩, ⟨1,80,1⟩, ⟨2,60,2⟩, ⟨3,70,3⟩, ⟨4,70,4⟩, ⟨5,40,5⟩, ⟨6,60,6⟩]; valid 7 xs ∧ total xs = 7280 ∧ categoryMasses 7 xs = [6900, 80, 60, 70, 70, 40, 60] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 380 ∧ mass 0 xs * 364 = total xs * 345 ∧ Nat.gcd 345 364 = 1 ∧ mass 1 xs * 91 = total xs * 1 ∧ Nat.gcd 1 91 = 1 ∧ mass 2 xs * 364 = total xs * 3 ∧ Nat.gcd 3 364 = 1 ∧ mass 3 xs * 104 = total xs * 1 ∧ Nat.gcd 1 104 = 1 ∧ mass 4 xs * 104 = total xs * 1 ∧ Nat.gcd 1 104 = 1 ∧ mass 5 xs * 182 = total xs * 1 ∧ Nat.gcd 1 182 = 1 ∧ mass 6 xs * 364 = total xs * 3 ∧ Nat.gcd 3 364 = 1 ∧ other 0 xs * 364 = total xs * 19 := by decide
#print axioms case_0132
theorem case_0133 : let xs := [⟨0,60,0⟩, ⟨1,81,1⟩, ⟨2,85,2⟩, ⟨3,67,3⟩, ⟨4,74,4⟩]; valid 5 xs ∧ total xs = 367 ∧ categoryMasses 5 xs = [60, 81, 85, 67, 74] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 307 ∧ mass 0 xs * 367 = total xs * 60 ∧ Nat.gcd 60 367 = 1 ∧ mass 1 xs * 367 = total xs * 81 ∧ Nat.gcd 81 367 = 1 ∧ mass 2 xs * 367 = total xs * 85 ∧ Nat.gcd 85 367 = 1 ∧ mass 3 xs * 367 = total xs * 67 ∧ Nat.gcd 67 367 = 1 ∧ mass 4 xs * 367 = total xs * 74 ∧ Nat.gcd 74 367 = 1 ∧ other 0 xs * 367 = total xs * 307 := by decide
#print axioms case_0133
theorem case_0134 : let xs := [⟨0,2500,0⟩, ⟨1,14,1⟩]; valid 2 xs ∧ total xs = 2514 ∧ categoryMasses 2 xs = [2500, 14] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 14 ∧ mass 0 xs * 1257 = total xs * 1250 ∧ Nat.gcd 1250 1257 = 1 ∧ mass 1 xs * 1257 = total xs * 7 ∧ Nat.gcd 7 1257 = 1 ∧ other 0 xs * 1257 = total xs * 7 := by decide
#print axioms case_0134
theorem case_0135 : let xs := [⟨0,41,0⟩, ⟨1,42,1⟩, ⟨2,45,2⟩, ⟨3,4,3⟩, ⟨4,5,4⟩]; valid 5 xs ∧ total xs = 137 ∧ categoryMasses 5 xs = [41, 42, 45, 4, 5] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 96 ∧ mass 0 xs * 137 = total xs * 41 ∧ Nat.gcd 41 137 = 1 ∧ mass 1 xs * 137 = total xs * 42 ∧ Nat.gcd 42 137 = 1 ∧ mass 2 xs * 137 = total xs * 45 ∧ Nat.gcd 45 137 = 1 ∧ mass 3 xs * 137 = total xs * 4 ∧ Nat.gcd 4 137 = 1 ∧ mass 4 xs * 137 = total xs * 5 ∧ Nat.gcd 5 137 = 1 ∧ other 0 xs * 137 = total xs * 96 := by decide
#print axioms case_0135
theorem case_0136 : let xs := [⟨0,1400,0⟩, ⟨1,68,1⟩, ⟨2,89,2⟩, ⟨3,7,3⟩, ⟨4,70,4⟩, ⟨5,63,5⟩]; valid 6 xs ∧ total xs = 1697 ∧ categoryMasses 6 xs = [1400, 68, 89, 7, 70, 63] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 297 ∧ mass 0 xs * 1697 = total xs * 1400 ∧ Nat.gcd 1400 1697 = 1 ∧ mass 1 xs * 1697 = total xs * 68 ∧ Nat.gcd 68 1697 = 1 ∧ mass 2 xs * 1697 = total xs * 89 ∧ Nat.gcd 89 1697 = 1 ∧ mass 3 xs * 1697 = total xs * 7 ∧ Nat.gcd 7 1697 = 1 ∧ mass 4 xs * 1697 = total xs * 70 ∧ Nat.gcd 70 1697 = 1 ∧ mass 5 xs * 1697 = total xs * 63 ∧ Nat.gcd 63 1697 = 1 ∧ other 0 xs * 1697 = total xs * 297 := by decide
#print axioms case_0136
theorem case_0137 : let xs := [⟨0,37,0⟩, ⟨1,29,1⟩, ⟨2,23,2⟩, ⟨3,77,3⟩, ⟨4,38,4⟩, ⟨5,71,5⟩, ⟨6,41,6⟩]; valid 7 xs ∧ total xs = 316 ∧ categoryMasses 7 xs = [37, 29, 23, 77, 38, 71, 41] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 279 ∧ mass 0 xs * 316 = total xs * 37 ∧ Nat.gcd 37 316 = 1 ∧ mass 1 xs * 316 = total xs * 29 ∧ Nat.gcd 29 316 = 1 ∧ mass 2 xs * 316 = total xs * 23 ∧ Nat.gcd 23 316 = 1 ∧ mass 3 xs * 316 = total xs * 77 ∧ Nat.gcd 77 316 = 1 ∧ mass 4 xs * 158 = total xs * 19 ∧ Nat.gcd 19 158 = 1 ∧ mass 5 xs * 316 = total xs * 71 ∧ Nat.gcd 71 316 = 1 ∧ mass 6 xs * 316 = total xs * 41 ∧ Nat.gcd 41 316 = 1 ∧ other 0 xs * 316 = total xs * 279 := by decide
#print axioms case_0137
theorem case_0138 : let xs := [⟨0,5700,0⟩, ⟨1,87,1⟩]; valid 2 xs ∧ total xs = 5787 ∧ categoryMasses 2 xs = [5700, 87] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 87 ∧ mass 0 xs * 1929 = total xs * 1900 ∧ Nat.gcd 1900 1929 = 1 ∧ mass 1 xs * 1929 = total xs * 29 ∧ Nat.gcd 29 1929 = 1 ∧ other 0 xs * 1929 = total xs * 29 := by decide
#print axioms case_0138
theorem case_0139 : let xs := [⟨0,27,0⟩, ⟨1,64,1⟩, ⟨2,78,2⟩, ⟨3,10,3⟩]; valid 4 xs ∧ total xs = 179 ∧ categoryMasses 4 xs = [27, 64, 78, 10] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 152 ∧ mass 0 xs * 179 = total xs * 27 ∧ Nat.gcd 27 179 = 1 ∧ mass 1 xs * 179 = total xs * 64 ∧ Nat.gcd 64 179 = 1 ∧ mass 2 xs * 179 = total xs * 78 ∧ Nat.gcd 78 179 = 1 ∧ mass 3 xs * 179 = total xs * 10 ∧ Nat.gcd 10 179 = 1 ∧ other 0 xs * 179 = total xs * 152 := by decide
#print axioms case_0139
theorem case_0140 : let xs := [⟨0,7000,0⟩, ⟨1,67,1⟩, ⟨2,83,2⟩, ⟨3,46,3⟩]; valid 4 xs ∧ total xs = 7196 ∧ categoryMasses 4 xs = [7000, 67, 83, 46] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 196 ∧ mass 0 xs * 257 = total xs * 250 ∧ Nat.gcd 250 257 = 1 ∧ mass 1 xs * 7196 = total xs * 67 ∧ Nat.gcd 67 7196 = 1 ∧ mass 2 xs * 7196 = total xs * 83 ∧ Nat.gcd 83 7196 = 1 ∧ mass 3 xs * 3598 = total xs * 23 ∧ Nat.gcd 23 3598 = 1 ∧ other 0 xs * 257 = total xs * 7 := by decide
#print axioms case_0140
theorem case_0141 : let xs := [⟨0,15,0⟩, ⟨1,40,1⟩, ⟨2,86,2⟩, ⟨3,5,3⟩, ⟨4,57,4⟩]; valid 5 xs ∧ total xs = 203 ∧ categoryMasses 5 xs = [15, 40, 86, 5, 57] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 188 ∧ mass 0 xs * 203 = total xs * 15 ∧ Nat.gcd 15 203 = 1 ∧ mass 1 xs * 203 = total xs * 40 ∧ Nat.gcd 40 203 = 1 ∧ mass 2 xs * 203 = total xs * 86 ∧ Nat.gcd 86 203 = 1 ∧ mass 3 xs * 203 = total xs * 5 ∧ Nat.gcd 5 203 = 1 ∧ mass 4 xs * 203 = total xs * 57 ∧ Nat.gcd 57 203 = 1 ∧ other 0 xs * 203 = total xs * 188 := by decide
#print axioms case_0141
theorem case_0142 : let xs := [⟨0,3000,0⟩, ⟨1,15,1⟩, ⟨2,80,2⟩, ⟨3,9,3⟩, ⟨4,66,4⟩, ⟨5,38,5⟩]; valid 6 xs ∧ total xs = 3208 ∧ categoryMasses 6 xs = [3000, 15, 80, 9, 66, 38] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 208 ∧ mass 0 xs * 401 = total xs * 375 ∧ Nat.gcd 375 401 = 1 ∧ mass 1 xs * 3208 = total xs * 15 ∧ Nat.gcd 15 3208 = 1 ∧ mass 2 xs * 401 = total xs * 10 ∧ Nat.gcd 10 401 = 1 ∧ mass 3 xs * 3208 = total xs * 9 ∧ Nat.gcd 9 3208 = 1 ∧ mass 4 xs * 1604 = total xs * 33 ∧ Nat.gcd 33 1604 = 1 ∧ mass 5 xs * 1604 = total xs * 19 ∧ Nat.gcd 19 1604 = 1 ∧ other 0 xs * 401 = total xs * 26 := by decide
#print axioms case_0142
theorem case_0143 : let xs := [⟨0,26,0⟩, ⟨1,50,1⟩, ⟨2,15,2⟩, ⟨3,77,3⟩]; valid 4 xs ∧ total xs = 168 ∧ categoryMasses 4 xs = [26, 50, 15, 77] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 142 ∧ mass 0 xs * 84 = total xs * 13 ∧ Nat.gcd 13 84 = 1 ∧ mass 1 xs * 84 = total xs * 25 ∧ Nat.gcd 25 84 = 1 ∧ mass 2 xs * 56 = total xs * 5 ∧ Nat.gcd 5 56 = 1 ∧ mass 3 xs * 24 = total xs * 11 ∧ Nat.gcd 11 24 = 1 ∧ other 0 xs * 84 = total xs * 71 := by decide
#print axioms case_0143
theorem case_0144 : let xs := [⟨0,9500,0⟩, ⟨1,14,1⟩, ⟨2,6,2⟩, ⟨3,50,3⟩, ⟨4,4,4⟩]; valid 5 xs ∧ total xs = 9574 ∧ categoryMasses 5 xs = [9500, 14, 6, 50, 4] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 74 ∧ mass 0 xs * 4787 = total xs * 4750 ∧ Nat.gcd 4750 4787 = 1 ∧ mass 1 xs * 4787 = total xs * 7 ∧ Nat.gcd 7 4787 = 1 ∧ mass 2 xs * 4787 = total xs * 3 ∧ Nat.gcd 3 4787 = 1 ∧ mass 3 xs * 4787 = total xs * 25 ∧ Nat.gcd 25 4787 = 1 ∧ mass 4 xs * 4787 = total xs * 2 ∧ Nat.gcd 2 4787 = 1 ∧ other 0 xs * 4787 = total xs * 37 := by decide
#print axioms case_0144
theorem case_0145 : let xs := [⟨0,14,0⟩, ⟨1,48,1⟩, ⟨2,1,2⟩, ⟨3,63,3⟩, ⟨4,59,4⟩, ⟨5,69,5⟩, ⟨6,57,6⟩]; valid 7 xs ∧ total xs = 311 ∧ categoryMasses 7 xs = [14, 48, 1, 63, 59, 69, 57] ∧ (categoryMasses 7 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 297 ∧ mass 0 xs * 311 = total xs * 14 ∧ Nat.gcd 14 311 = 1 ∧ mass 1 xs * 311 = total xs * 48 ∧ Nat.gcd 48 311 = 1 ∧ mass 2 xs * 311 = total xs * 1 ∧ Nat.gcd 1 311 = 1 ∧ mass 3 xs * 311 = total xs * 63 ∧ Nat.gcd 63 311 = 1 ∧ mass 4 xs * 311 = total xs * 59 ∧ Nat.gcd 59 311 = 1 ∧ mass 5 xs * 311 = total xs * 69 ∧ Nat.gcd 69 311 = 1 ∧ mass 6 xs * 311 = total xs * 57 ∧ Nat.gcd 57 311 = 1 ∧ other 0 xs * 311 = total xs * 297 := by decide
#print axioms case_0145
theorem case_0146 : let xs := [⟨0,3000,0⟩, ⟨1,39,1⟩]; valid 2 xs ∧ total xs = 3039 ∧ categoryMasses 2 xs = [3000, 39] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 39 ∧ mass 0 xs * 1013 = total xs * 1000 ∧ Nat.gcd 1000 1013 = 1 ∧ mass 1 xs * 1013 = total xs * 13 ∧ Nat.gcd 13 1013 = 1 ∧ other 0 xs * 1013 = total xs * 13 := by decide
#print axioms case_0146
theorem case_0147 : let xs := [⟨0,41,0⟩, ⟨1,90,1⟩, ⟨2,23,2⟩, ⟨3,8,3⟩]; valid 4 xs ∧ total xs = 162 ∧ categoryMasses 4 xs = [41, 90, 23, 8] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 121 ∧ mass 0 xs * 162 = total xs * 41 ∧ Nat.gcd 41 162 = 1 ∧ mass 1 xs * 9 = total xs * 5 ∧ Nat.gcd 5 9 = 1 ∧ mass 2 xs * 162 = total xs * 23 ∧ Nat.gcd 23 162 = 1 ∧ mass 3 xs * 81 = total xs * 4 ∧ Nat.gcd 4 81 = 1 ∧ other 0 xs * 162 = total xs * 121 := by decide
#print axioms case_0147
theorem case_0148 : let xs := [⟨0,4600,0⟩, ⟨1,71,1⟩, ⟨2,61,2⟩, ⟨3,3,3⟩, ⟨4,75,4⟩]; valid 5 xs ∧ total xs = 4810 ∧ categoryMasses 5 xs = [4600, 71, 61, 3, 75] ∧ (categoryMasses 5 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 210 ∧ mass 0 xs * 481 = total xs * 460 ∧ Nat.gcd 460 481 = 1 ∧ mass 1 xs * 4810 = total xs * 71 ∧ Nat.gcd 71 4810 = 1 ∧ mass 2 xs * 4810 = total xs * 61 ∧ Nat.gcd 61 4810 = 1 ∧ mass 3 xs * 4810 = total xs * 3 ∧ Nat.gcd 3 4810 = 1 ∧ mass 4 xs * 962 = total xs * 15 ∧ Nat.gcd 15 962 = 1 ∧ other 0 xs * 481 = total xs * 21 := by decide
#print axioms case_0148
theorem case_0149 : let xs := [⟨0,86,0⟩, ⟨1,50,1⟩, ⟨2,81,2⟩, ⟨3,78,3⟩, ⟨4,26,4⟩, ⟨5,33,5⟩]; valid 6 xs ∧ total xs = 354 ∧ categoryMasses 6 xs = [86, 50, 81, 78, 26, 33] ∧ (categoryMasses 6 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 268 ∧ mass 0 xs * 177 = total xs * 43 ∧ Nat.gcd 43 177 = 1 ∧ mass 1 xs * 177 = total xs * 25 ∧ Nat.gcd 25 177 = 1 ∧ mass 2 xs * 118 = total xs * 27 ∧ Nat.gcd 27 118 = 1 ∧ mass 3 xs * 59 = total xs * 13 ∧ Nat.gcd 13 59 = 1 ∧ mass 4 xs * 177 = total xs * 13 ∧ Nat.gcd 13 177 = 1 ∧ mass 5 xs * 118 = total xs * 11 ∧ Nat.gcd 11 118 = 1 ∧ other 0 xs * 177 = total xs * 134 := by decide
#print axioms case_0149
theorem case_0150 : let xs := urnAtoms 2 14; valid 3 xs ∧ total xs = 240 ∧ categoryMasses 3 xs = [2, 56, 182] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 238 ∧ mass 0 xs * 120 = total xs * 1 ∧ Nat.gcd 1 120 = 1 ∧ mass 1 xs * 30 = total xs * 7 ∧ Nat.gcd 7 30 = 1 ∧ mass 2 xs * 120 = total xs * 91 ∧ Nat.gcd 91 120 = 1 ∧ other 0 xs * 120 = total xs * 119 ∧ total xs = 16 * (16-1) := by decide
#print axioms case_0150
theorem case_0151 : let xs := urnAtoms 18 16; valid 3 xs ∧ total xs = 1122 ∧ categoryMasses 3 xs = [306, 576, 240] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 816 ∧ mass 0 xs * 11 = total xs * 3 ∧ Nat.gcd 3 11 = 1 ∧ mass 1 xs * 187 = total xs * 96 ∧ Nat.gcd 96 187 = 1 ∧ mass 2 xs * 187 = total xs * 40 ∧ Nat.gcd 40 187 = 1 ∧ other 0 xs * 11 = total xs * 8 ∧ total xs = 34 * (34-1) := by decide
#print axioms case_0151
theorem case_0152 : let xs := urnAtoms 11 26; valid 3 xs ∧ total xs = 1332 ∧ categoryMasses 3 xs = [110, 572, 650] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1222 ∧ mass 0 xs * 666 = total xs * 55 ∧ Nat.gcd 55 666 = 1 ∧ mass 1 xs * 333 = total xs * 143 ∧ Nat.gcd 143 333 = 1 ∧ mass 2 xs * 666 = total xs * 325 ∧ Nat.gcd 325 666 = 1 ∧ other 0 xs * 666 = total xs * 611 ∧ total xs = 37 * (37-1) := by decide
#print axioms case_0152
theorem case_0153 : let xs := urnAtoms 4 16; valid 3 xs ∧ total xs = 380 ∧ categoryMasses 3 xs = [12, 128, 240] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 368 ∧ mass 0 xs * 95 = total xs * 3 ∧ Nat.gcd 3 95 = 1 ∧ mass 1 xs * 95 = total xs * 32 ∧ Nat.gcd 32 95 = 1 ∧ mass 2 xs * 19 = total xs * 12 ∧ Nat.gcd 12 19 = 1 ∧ other 0 xs * 95 = total xs * 92 ∧ total xs = 20 * (20-1) := by decide
#print axioms case_0153
theorem case_0154 : let xs := urnAtoms 15 28; valid 3 xs ∧ total xs = 1806 ∧ categoryMasses 3 xs = [210, 840, 756] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1596 ∧ mass 0 xs * 43 = total xs * 5 ∧ Nat.gcd 5 43 = 1 ∧ mass 1 xs * 43 = total xs * 20 ∧ Nat.gcd 20 43 = 1 ∧ mass 2 xs * 43 = total xs * 18 ∧ Nat.gcd 18 43 = 1 ∧ other 0 xs * 43 = total xs * 38 ∧ total xs = 43 * (43-1) := by decide
#print axioms case_0154
theorem case_0155 : let xs := urnAtoms 28 26; valid 3 xs ∧ total xs = 2862 ∧ categoryMasses 3 xs = [756, 1456, 650] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2106 ∧ mass 0 xs * 53 = total xs * 14 ∧ Nat.gcd 14 53 = 1 ∧ mass 1 xs * 1431 = total xs * 728 ∧ Nat.gcd 728 1431 = 1 ∧ mass 2 xs * 1431 = total xs * 325 ∧ Nat.gcd 325 1431 = 1 ∧ other 0 xs * 53 = total xs * 39 ∧ total xs = 54 * (54-1) := by decide
#print axioms case_0155
theorem case_0156 : let xs := urnAtoms 17 21; valid 3 xs ∧ total xs = 1406 ∧ categoryMasses 3 xs = [272, 714, 420] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1134 ∧ mass 0 xs * 703 = total xs * 136 ∧ Nat.gcd 136 703 = 1 ∧ mass 1 xs * 703 = total xs * 357 ∧ Nat.gcd 357 703 = 1 ∧ mass 2 xs * 703 = total xs * 210 ∧ Nat.gcd 210 703 = 1 ∧ other 0 xs * 703 = total xs * 567 ∧ total xs = 38 * (38-1) := by decide
#print axioms case_0156
theorem case_0157 : let xs := urnAtoms 22 9; valid 3 xs ∧ total xs = 930 ∧ categoryMasses 3 xs = [462, 396, 72] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 468 ∧ mass 0 xs * 155 = total xs * 77 ∧ Nat.gcd 77 155 = 1 ∧ mass 1 xs * 155 = total xs * 66 ∧ Nat.gcd 66 155 = 1 ∧ mass 2 xs * 155 = total xs * 12 ∧ Nat.gcd 12 155 = 1 ∧ other 0 xs * 155 = total xs * 78 ∧ total xs = 31 * (31-1) := by decide
#print axioms case_0157
theorem case_0158 : let xs := urnAtoms 9 4; valid 3 xs ∧ total xs = 156 ∧ categoryMasses 3 xs = [72, 72, 12] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 84 ∧ mass 0 xs * 13 = total xs * 6 ∧ Nat.gcd 6 13 = 1 ∧ mass 1 xs * 13 = total xs * 6 ∧ Nat.gcd 6 13 = 1 ∧ mass 2 xs * 13 = total xs * 1 ∧ Nat.gcd 1 13 = 1 ∧ other 0 xs * 13 = total xs * 7 ∧ total xs = 13 * (13-1) := by decide
#print axioms case_0158
theorem case_0159 : let xs := urnAtoms 16 28; valid 3 xs ∧ total xs = 1892 ∧ categoryMasses 3 xs = [240, 896, 756] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1652 ∧ mass 0 xs * 473 = total xs * 60 ∧ Nat.gcd 60 473 = 1 ∧ mass 1 xs * 473 = total xs * 224 ∧ Nat.gcd 224 473 = 1 ∧ mass 2 xs * 473 = total xs * 189 ∧ Nat.gcd 189 473 = 1 ∧ other 0 xs * 473 = total xs * 413 ∧ total xs = 44 * (44-1) := by decide
#print axioms case_0159
theorem case_0160 : let xs := urnAtoms 2 3; valid 3 xs ∧ total xs = 20 ∧ categoryMasses 3 xs = [2, 12, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 18 ∧ mass 0 xs * 10 = total xs * 1 ∧ Nat.gcd 1 10 = 1 ∧ mass 1 xs * 5 = total xs * 3 ∧ Nat.gcd 3 5 = 1 ∧ mass 2 xs * 10 = total xs * 3 ∧ Nat.gcd 3 10 = 1 ∧ other 0 xs * 10 = total xs * 9 ∧ total xs = 5 * (5-1) := by decide
#print axioms case_0160
theorem case_0161 : let xs := urnAtoms 3 7; valid 3 xs ∧ total xs = 90 ∧ categoryMasses 3 xs = [6, 42, 42] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 84 ∧ mass 0 xs * 15 = total xs * 1 ∧ Nat.gcd 1 15 = 1 ∧ mass 1 xs * 15 = total xs * 7 ∧ Nat.gcd 7 15 = 1 ∧ mass 2 xs * 15 = total xs * 7 ∧ Nat.gcd 7 15 = 1 ∧ other 0 xs * 15 = total xs * 14 ∧ total xs = 10 * (10-1) := by decide
#print axioms case_0161
theorem case_0162 : let xs := urnAtoms 7 28; valid 3 xs ∧ total xs = 1190 ∧ categoryMasses 3 xs = [42, 392, 756] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1148 ∧ mass 0 xs * 85 = total xs * 3 ∧ Nat.gcd 3 85 = 1 ∧ mass 1 xs * 85 = total xs * 28 ∧ Nat.gcd 28 85 = 1 ∧ mass 2 xs * 85 = total xs * 54 ∧ Nat.gcd 54 85 = 1 ∧ other 0 xs * 85 = total xs * 82 ∧ total xs = 35 * (35-1) := by decide
#print axioms case_0162
theorem case_0163 : let xs := urnAtoms 26 10; valid 3 xs ∧ total xs = 1260 ∧ categoryMasses 3 xs = [650, 520, 90] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 610 ∧ mass 0 xs * 126 = total xs * 65 ∧ Nat.gcd 65 126 = 1 ∧ mass 1 xs * 63 = total xs * 26 ∧ Nat.gcd 26 63 = 1 ∧ mass 2 xs * 14 = total xs * 1 ∧ Nat.gcd 1 14 = 1 ∧ other 0 xs * 126 = total xs * 61 ∧ total xs = 36 * (36-1) := by decide
#print axioms case_0163
theorem case_0164 : let xs := urnAtoms 29 28; valid 3 xs ∧ total xs = 3192 ∧ categoryMasses 3 xs = [812, 1624, 756] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2380 ∧ mass 0 xs * 114 = total xs * 29 ∧ Nat.gcd 29 114 = 1 ∧ mass 1 xs * 57 = total xs * 29 ∧ Nat.gcd 29 57 = 1 ∧ mass 2 xs * 38 = total xs * 9 ∧ Nat.gcd 9 38 = 1 ∧ other 0 xs * 114 = total xs * 85 ∧ total xs = 57 * (57-1) := by decide
#print axioms case_0164
theorem case_0165 : let xs := urnAtoms 7 3; valid 3 xs ∧ total xs = 90 ∧ categoryMasses 3 xs = [42, 42, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 48 ∧ mass 0 xs * 15 = total xs * 7 ∧ Nat.gcd 7 15 = 1 ∧ mass 1 xs * 15 = total xs * 7 ∧ Nat.gcd 7 15 = 1 ∧ mass 2 xs * 15 = total xs * 1 ∧ Nat.gcd 1 15 = 1 ∧ other 0 xs * 15 = total xs * 8 ∧ total xs = 10 * (10-1) := by decide
#print axioms case_0165
theorem case_0166 : let xs := urnAtoms 7 30; valid 3 xs ∧ total xs = 1332 ∧ categoryMasses 3 xs = [42, 420, 870] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1290 ∧ mass 0 xs * 222 = total xs * 7 ∧ Nat.gcd 7 222 = 1 ∧ mass 1 xs * 111 = total xs * 35 ∧ Nat.gcd 35 111 = 1 ∧ mass 2 xs * 222 = total xs * 145 ∧ Nat.gcd 145 222 = 1 ∧ other 0 xs * 222 = total xs * 215 ∧ total xs = 37 * (37-1) := by decide
#print axioms case_0166
theorem case_0167 : let xs := urnAtoms 21 28; valid 3 xs ∧ total xs = 2352 ∧ categoryMasses 3 xs = [420, 1176, 756] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1932 ∧ mass 0 xs * 28 = total xs * 5 ∧ Nat.gcd 5 28 = 1 ∧ mass 1 xs * 2 = total xs * 1 ∧ Nat.gcd 1 2 = 1 ∧ mass 2 xs * 28 = total xs * 9 ∧ Nat.gcd 9 28 = 1 ∧ other 0 xs * 28 = total xs * 23 ∧ total xs = 49 * (49-1) := by decide
#print axioms case_0167
theorem case_0168 : let xs := urnAtoms 8 18; valid 3 xs ∧ total xs = 650 ∧ categoryMasses 3 xs = [56, 288, 306] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 594 ∧ mass 0 xs * 325 = total xs * 28 ∧ Nat.gcd 28 325 = 1 ∧ mass 1 xs * 325 = total xs * 144 ∧ Nat.gcd 144 325 = 1 ∧ mass 2 xs * 325 = total xs * 153 ∧ Nat.gcd 153 325 = 1 ∧ other 0 xs * 325 = total xs * 297 ∧ total xs = 26 * (26-1) := by decide
#print axioms case_0168
theorem case_0169 : let xs := urnAtoms 8 24; valid 3 xs ∧ total xs = 992 ∧ categoryMasses 3 xs = [56, 384, 552] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 936 ∧ mass 0 xs * 124 = total xs * 7 ∧ Nat.gcd 7 124 = 1 ∧ mass 1 xs * 31 = total xs * 12 ∧ Nat.gcd 12 31 = 1 ∧ mass 2 xs * 124 = total xs * 69 ∧ Nat.gcd 69 124 = 1 ∧ other 0 xs * 124 = total xs * 117 ∧ total xs = 32 * (32-1) := by decide
#print axioms case_0169
theorem case_0170 : let xs := urnAtoms 14 16; valid 3 xs ∧ total xs = 870 ∧ categoryMasses 3 xs = [182, 448, 240] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 688 ∧ mass 0 xs * 435 = total xs * 91 ∧ Nat.gcd 91 435 = 1 ∧ mass 1 xs * 435 = total xs * 224 ∧ Nat.gcd 224 435 = 1 ∧ mass 2 xs * 29 = total xs * 8 ∧ Nat.gcd 8 29 = 1 ∧ other 0 xs * 435 = total xs * 344 ∧ total xs = 30 * (30-1) := by decide
#print axioms case_0170
theorem case_0171 : let xs := urnAtoms 22 10; valid 3 xs ∧ total xs = 992 ∧ categoryMasses 3 xs = [462, 440, 90] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 530 ∧ mass 0 xs * 496 = total xs * 231 ∧ Nat.gcd 231 496 = 1 ∧ mass 1 xs * 124 = total xs * 55 ∧ Nat.gcd 55 124 = 1 ∧ mass 2 xs * 496 = total xs * 45 ∧ Nat.gcd 45 496 = 1 ∧ other 0 xs * 496 = total xs * 265 ∧ total xs = 32 * (32-1) := by decide
#print axioms case_0171
theorem case_0172 : let xs := urnAtoms 11 30; valid 3 xs ∧ total xs = 1640 ∧ categoryMasses 3 xs = [110, 660, 870] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1530 ∧ mass 0 xs * 164 = total xs * 11 ∧ Nat.gcd 11 164 = 1 ∧ mass 1 xs * 82 = total xs * 33 ∧ Nat.gcd 33 82 = 1 ∧ mass 2 xs * 164 = total xs * 87 ∧ Nat.gcd 87 164 = 1 ∧ other 0 xs * 164 = total xs * 153 ∧ total xs = 41 * (41-1) := by decide
#print axioms case_0172
theorem case_0173 : let xs := urnAtoms 5 12; valid 3 xs ∧ total xs = 272 ∧ categoryMasses 3 xs = [20, 120, 132] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 252 ∧ mass 0 xs * 68 = total xs * 5 ∧ Nat.gcd 5 68 = 1 ∧ mass 1 xs * 34 = total xs * 15 ∧ Nat.gcd 15 34 = 1 ∧ mass 2 xs * 68 = total xs * 33 ∧ Nat.gcd 33 68 = 1 ∧ other 0 xs * 68 = total xs * 63 ∧ total xs = 17 * (17-1) := by decide
#print axioms case_0173
theorem case_0174 : let xs := urnAtoms 22 4; valid 3 xs ∧ total xs = 650 ∧ categoryMasses 3 xs = [462, 176, 12] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 188 ∧ mass 0 xs * 325 = total xs * 231 ∧ Nat.gcd 231 325 = 1 ∧ mass 1 xs * 325 = total xs * 88 ∧ Nat.gcd 88 325 = 1 ∧ mass 2 xs * 325 = total xs * 6 ∧ Nat.gcd 6 325 = 1 ∧ other 0 xs * 325 = total xs * 94 ∧ total xs = 26 * (26-1) := by decide
#print axioms case_0174
theorem case_0175 : let xs := urnAtoms 15 22; valid 3 xs ∧ total xs = 1332 ∧ categoryMasses 3 xs = [210, 660, 462] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1122 ∧ mass 0 xs * 222 = total xs * 35 ∧ Nat.gcd 35 222 = 1 ∧ mass 1 xs * 111 = total xs * 55 ∧ Nat.gcd 55 111 = 1 ∧ mass 2 xs * 222 = total xs * 77 ∧ Nat.gcd 77 222 = 1 ∧ other 0 xs * 222 = total xs * 187 ∧ total xs = 37 * (37-1) := by decide
#print axioms case_0175
theorem case_0176 : let xs := urnAtoms 20 25; valid 3 xs ∧ total xs = 1980 ∧ categoryMasses 3 xs = [380, 1000, 600] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1600 ∧ mass 0 xs * 99 = total xs * 19 ∧ Nat.gcd 19 99 = 1 ∧ mass 1 xs * 99 = total xs * 50 ∧ Nat.gcd 50 99 = 1 ∧ mass 2 xs * 33 = total xs * 10 ∧ Nat.gcd 10 33 = 1 ∧ other 0 xs * 99 = total xs * 80 ∧ total xs = 45 * (45-1) := by decide
#print axioms case_0176
theorem case_0177 : let xs := urnAtoms 13 21; valid 3 xs ∧ total xs = 1122 ∧ categoryMasses 3 xs = [156, 546, 420] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 966 ∧ mass 0 xs * 187 = total xs * 26 ∧ Nat.gcd 26 187 = 1 ∧ mass 1 xs * 187 = total xs * 91 ∧ Nat.gcd 91 187 = 1 ∧ mass 2 xs * 187 = total xs * 70 ∧ Nat.gcd 70 187 = 1 ∧ other 0 xs * 187 = total xs * 161 ∧ total xs = 34 * (34-1) := by decide
#print axioms case_0177
theorem case_0178 : let xs := urnAtoms 24 4; valid 3 xs ∧ total xs = 756 ∧ categoryMasses 3 xs = [552, 192, 12] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 204 ∧ mass 0 xs * 63 = total xs * 46 ∧ Nat.gcd 46 63 = 1 ∧ mass 1 xs * 63 = total xs * 16 ∧ Nat.gcd 16 63 = 1 ∧ mass 2 xs * 63 = total xs * 1 ∧ Nat.gcd 1 63 = 1 ∧ other 0 xs * 63 = total xs * 17 ∧ total xs = 28 * (28-1) := by decide
#print axioms case_0178
theorem case_0179 : let xs := urnAtoms 30 16; valid 3 xs ∧ total xs = 2070 ∧ categoryMasses 3 xs = [870, 960, 240] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1200 ∧ mass 0 xs * 69 = total xs * 29 ∧ Nat.gcd 29 69 = 1 ∧ mass 1 xs * 69 = total xs * 32 ∧ Nat.gcd 32 69 = 1 ∧ mass 2 xs * 69 = total xs * 8 ∧ Nat.gcd 8 69 = 1 ∧ other 0 xs * 69 = total xs * 40 ∧ total xs = 46 * (46-1) := by decide
#print axioms case_0179
theorem case_0180 : let xs := urnAtoms 14 26; valid 3 xs ∧ total xs = 1560 ∧ categoryMasses 3 xs = [182, 728, 650] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1378 ∧ mass 0 xs * 60 = total xs * 7 ∧ Nat.gcd 7 60 = 1 ∧ mass 1 xs * 15 = total xs * 7 ∧ Nat.gcd 7 15 = 1 ∧ mass 2 xs * 12 = total xs * 5 ∧ Nat.gcd 5 12 = 1 ∧ other 0 xs * 60 = total xs * 53 ∧ total xs = 40 * (40-1) := by decide
#print axioms case_0180
theorem case_0181 : let xs := urnAtoms 24 12; valid 3 xs ∧ total xs = 1260 ∧ categoryMasses 3 xs = [552, 576, 132] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 708 ∧ mass 0 xs * 105 = total xs * 46 ∧ Nat.gcd 46 105 = 1 ∧ mass 1 xs * 35 = total xs * 16 ∧ Nat.gcd 16 35 = 1 ∧ mass 2 xs * 105 = total xs * 11 ∧ Nat.gcd 11 105 = 1 ∧ other 0 xs * 105 = total xs * 59 ∧ total xs = 36 * (36-1) := by decide
#print axioms case_0181
theorem case_0182 : let xs := urnAtoms 29 15; valid 3 xs ∧ total xs = 1892 ∧ categoryMasses 3 xs = [812, 870, 210] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1080 ∧ mass 0 xs * 473 = total xs * 203 ∧ Nat.gcd 203 473 = 1 ∧ mass 1 xs * 946 = total xs * 435 ∧ Nat.gcd 435 946 = 1 ∧ mass 2 xs * 946 = total xs * 105 ∧ Nat.gcd 105 946 = 1 ∧ other 0 xs * 473 = total xs * 270 ∧ total xs = 44 * (44-1) := by decide
#print axioms case_0182
theorem case_0183 : let xs := urnAtoms 14 27; valid 3 xs ∧ total xs = 1640 ∧ categoryMasses 3 xs = [182, 756, 702] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1458 ∧ mass 0 xs * 820 = total xs * 91 ∧ Nat.gcd 91 820 = 1 ∧ mass 1 xs * 410 = total xs * 189 ∧ Nat.gcd 189 410 = 1 ∧ mass 2 xs * 820 = total xs * 351 ∧ Nat.gcd 351 820 = 1 ∧ other 0 xs * 820 = total xs * 729 ∧ total xs = 41 * (41-1) := by decide
#print axioms case_0183
theorem case_0184 : let xs := urnAtoms 30 11; valid 3 xs ∧ total xs = 1640 ∧ categoryMasses 3 xs = [870, 660, 110] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 770 ∧ mass 0 xs * 164 = total xs * 87 ∧ Nat.gcd 87 164 = 1 ∧ mass 1 xs * 82 = total xs * 33 ∧ Nat.gcd 33 82 = 1 ∧ mass 2 xs * 164 = total xs * 11 ∧ Nat.gcd 11 164 = 1 ∧ other 0 xs * 164 = total xs * 77 ∧ total xs = 41 * (41-1) := by decide
#print axioms case_0184
theorem case_0185 : let xs := urnAtoms 20 30; valid 3 xs ∧ total xs = 2450 ∧ categoryMasses 3 xs = [380, 1200, 870] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2070 ∧ mass 0 xs * 245 = total xs * 38 ∧ Nat.gcd 38 245 = 1 ∧ mass 1 xs * 49 = total xs * 24 ∧ Nat.gcd 24 49 = 1 ∧ mass 2 xs * 245 = total xs * 87 ∧ Nat.gcd 87 245 = 1 ∧ other 0 xs * 245 = total xs * 207 ∧ total xs = 50 * (50-1) := by decide
#print axioms case_0185
theorem case_0186 : let xs := urnAtoms 5 5; valid 3 xs ∧ total xs = 90 ∧ categoryMasses 3 xs = [20, 50, 20] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 70 ∧ mass 0 xs * 9 = total xs * 2 ∧ Nat.gcd 2 9 = 1 ∧ mass 1 xs * 9 = total xs * 5 ∧ Nat.gcd 5 9 = 1 ∧ mass 2 xs * 9 = total xs * 2 ∧ Nat.gcd 2 9 = 1 ∧ other 0 xs * 9 = total xs * 7 ∧ total xs = 10 * (10-1) := by decide
#print axioms case_0186
theorem case_0187 : let xs := urnAtoms 8 25; valid 3 xs ∧ total xs = 1056 ∧ categoryMasses 3 xs = [56, 400, 600] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1000 ∧ mass 0 xs * 132 = total xs * 7 ∧ Nat.gcd 7 132 = 1 ∧ mass 1 xs * 66 = total xs * 25 ∧ Nat.gcd 25 66 = 1 ∧ mass 2 xs * 44 = total xs * 25 ∧ Nat.gcd 25 44 = 1 ∧ other 0 xs * 132 = total xs * 125 ∧ total xs = 33 * (33-1) := by decide
#print axioms case_0187
theorem case_0188 : let xs := urnAtoms 25 13; valid 3 xs ∧ total xs = 1406 ∧ categoryMasses 3 xs = [600, 650, 156] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 806 ∧ mass 0 xs * 703 = total xs * 300 ∧ Nat.gcd 300 703 = 1 ∧ mass 1 xs * 703 = total xs * 325 ∧ Nat.gcd 325 703 = 1 ∧ mass 2 xs * 703 = total xs * 78 ∧ Nat.gcd 78 703 = 1 ∧ other 0 xs * 703 = total xs * 403 ∧ total xs = 38 * (38-1) := by decide
#print axioms case_0188
theorem case_0189 : let xs := urnAtoms 4 7; valid 3 xs ∧ total xs = 110 ∧ categoryMasses 3 xs = [12, 56, 42] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 98 ∧ mass 0 xs * 55 = total xs * 6 ∧ Nat.gcd 6 55 = 1 ∧ mass 1 xs * 55 = total xs * 28 ∧ Nat.gcd 28 55 = 1 ∧ mass 2 xs * 55 = total xs * 21 ∧ Nat.gcd 21 55 = 1 ∧ other 0 xs * 55 = total xs * 49 ∧ total xs = 11 * (11-1) := by decide
#print axioms case_0189
theorem case_0190 : let xs := urnAtoms 10 18; valid 3 xs ∧ total xs = 756 ∧ categoryMasses 3 xs = [90, 360, 306] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 666 ∧ mass 0 xs * 42 = total xs * 5 ∧ Nat.gcd 5 42 = 1 ∧ mass 1 xs * 21 = total xs * 10 ∧ Nat.gcd 10 21 = 1 ∧ mass 2 xs * 42 = total xs * 17 ∧ Nat.gcd 17 42 = 1 ∧ other 0 xs * 42 = total xs * 37 ∧ total xs = 28 * (28-1) := by decide
#print axioms case_0190
theorem case_0191 : let xs := urnAtoms 7 18; valid 3 xs ∧ total xs = 600 ∧ categoryMasses 3 xs = [42, 252, 306] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 558 ∧ mass 0 xs * 100 = total xs * 7 ∧ Nat.gcd 7 100 = 1 ∧ mass 1 xs * 50 = total xs * 21 ∧ Nat.gcd 21 50 = 1 ∧ mass 2 xs * 100 = total xs * 51 ∧ Nat.gcd 51 100 = 1 ∧ other 0 xs * 100 = total xs * 93 ∧ total xs = 25 * (25-1) := by decide
#print axioms case_0191
theorem case_0192 : let xs := urnAtoms 5 9; valid 3 xs ∧ total xs = 182 ∧ categoryMasses 3 xs = [20, 90, 72] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 162 ∧ mass 0 xs * 91 = total xs * 10 ∧ Nat.gcd 10 91 = 1 ∧ mass 1 xs * 91 = total xs * 45 ∧ Nat.gcd 45 91 = 1 ∧ mass 2 xs * 91 = total xs * 36 ∧ Nat.gcd 36 91 = 1 ∧ other 0 xs * 91 = total xs * 81 ∧ total xs = 14 * (14-1) := by decide
#print axioms case_0192
theorem case_0193 : let xs := urnAtoms 4 8; valid 3 xs ∧ total xs = 132 ∧ categoryMasses 3 xs = [12, 64, 56] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 120 ∧ mass 0 xs * 11 = total xs * 1 ∧ Nat.gcd 1 11 = 1 ∧ mass 1 xs * 33 = total xs * 16 ∧ Nat.gcd 16 33 = 1 ∧ mass 2 xs * 33 = total xs * 14 ∧ Nat.gcd 14 33 = 1 ∧ other 0 xs * 11 = total xs * 10 ∧ total xs = 12 * (12-1) := by decide
#print axioms case_0193
theorem case_0194 : let xs := urnAtoms 11 13; valid 3 xs ∧ total xs = 552 ∧ categoryMasses 3 xs = [110, 286, 156] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 442 ∧ mass 0 xs * 276 = total xs * 55 ∧ Nat.gcd 55 276 = 1 ∧ mass 1 xs * 276 = total xs * 143 ∧ Nat.gcd 143 276 = 1 ∧ mass 2 xs * 46 = total xs * 13 ∧ Nat.gcd 13 46 = 1 ∧ other 0 xs * 276 = total xs * 221 ∧ total xs = 24 * (24-1) := by decide
#print axioms case_0194
theorem case_0195 : let xs := urnAtoms 10 28; valid 3 xs ∧ total xs = 1406 ∧ categoryMasses 3 xs = [90, 560, 756] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1316 ∧ mass 0 xs * 703 = total xs * 45 ∧ Nat.gcd 45 703 = 1 ∧ mass 1 xs * 703 = total xs * 280 ∧ Nat.gcd 280 703 = 1 ∧ mass 2 xs * 703 = total xs * 378 ∧ Nat.gcd 378 703 = 1 ∧ other 0 xs * 703 = total xs * 658 ∧ total xs = 38 * (38-1) := by decide
#print axioms case_0195
theorem case_0196 : let xs := urnAtoms 26 17; valid 3 xs ∧ total xs = 1806 ∧ categoryMasses 3 xs = [650, 884, 272] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1156 ∧ mass 0 xs * 903 = total xs * 325 ∧ Nat.gcd 325 903 = 1 ∧ mass 1 xs * 903 = total xs * 442 ∧ Nat.gcd 442 903 = 1 ∧ mass 2 xs * 903 = total xs * 136 ∧ Nat.gcd 136 903 = 1 ∧ other 0 xs * 903 = total xs * 578 ∧ total xs = 43 * (43-1) := by decide
#print axioms case_0196
theorem case_0197 : let xs := urnAtoms 7 15; valid 3 xs ∧ total xs = 462 ∧ categoryMasses 3 xs = [42, 210, 210] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 420 ∧ mass 0 xs * 11 = total xs * 1 ∧ Nat.gcd 1 11 = 1 ∧ mass 1 xs * 11 = total xs * 5 ∧ Nat.gcd 5 11 = 1 ∧ mass 2 xs * 11 = total xs * 5 ∧ Nat.gcd 5 11 = 1 ∧ other 0 xs * 11 = total xs * 10 ∧ total xs = 22 * (22-1) := by decide
#print axioms case_0197
theorem case_0198 : let xs := urnAtoms 13 13; valid 3 xs ∧ total xs = 650 ∧ categoryMasses 3 xs = [156, 338, 156] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 494 ∧ mass 0 xs * 25 = total xs * 6 ∧ Nat.gcd 6 25 = 1 ∧ mass 1 xs * 25 = total xs * 13 ∧ Nat.gcd 13 25 = 1 ∧ mass 2 xs * 25 = total xs * 6 ∧ Nat.gcd 6 25 = 1 ∧ other 0 xs * 25 = total xs * 19 ∧ total xs = 26 * (26-1) := by decide
#print axioms case_0198
theorem case_0199 : let xs := urnAtoms 8 13; valid 3 xs ∧ total xs = 420 ∧ categoryMasses 3 xs = [56, 208, 156] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 364 ∧ mass 0 xs * 15 = total xs * 2 ∧ Nat.gcd 2 15 = 1 ∧ mass 1 xs * 105 = total xs * 52 ∧ Nat.gcd 52 105 = 1 ∧ mass 2 xs * 35 = total xs * 13 ∧ Nat.gcd 13 35 = 1 ∧ other 0 xs * 15 = total xs * 13 ∧ total xs = 21 * (21-1) := by decide
#print axioms case_0199
theorem case_0200 : let xs := coinAtoms 36 49 82 40; valid 4 xs ∧ total xs = 10370 ∧ categoryMasses 4 xs = [2952, 1440, 4018, 1960] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7418 ∧ mass 0 xs * 5185 = total xs * 1476 ∧ Nat.gcd 1476 5185 = 1 ∧ mass 1 xs * 1037 = total xs * 144 ∧ Nat.gcd 144 1037 = 1 ∧ mass 2 xs * 5185 = total xs * 2009 ∧ Nat.gcd 2009 5185 = 1 ∧ mass 3 xs * 1037 = total xs * 196 ∧ Nat.gcd 196 1037 = 1 ∧ other 0 xs * 5185 = total xs * 3709 ∧ total xs = (36+49) * (82+40) := by decide
#print axioms case_0200
theorem case_0201 : let xs := coinAtoms 27 79 14 33; valid 4 xs ∧ total xs = 4982 ∧ categoryMasses 4 xs = [378, 891, 1106, 2607] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 4604 ∧ mass 0 xs * 2491 = total xs * 189 ∧ Nat.gcd 189 2491 = 1 ∧ mass 1 xs * 4982 = total xs * 891 ∧ Nat.gcd 891 4982 = 1 ∧ mass 2 xs * 2491 = total xs * 553 ∧ Nat.gcd 553 2491 = 1 ∧ mass 3 xs * 4982 = total xs * 2607 ∧ Nat.gcd 2607 4982 = 1 ∧ other 0 xs * 2491 = total xs * 2302 ∧ total xs = (27+79) * (14+33) := by decide
#print axioms case_0201
theorem case_0202 : let xs := coinAtoms 98 99 53 64; valid 4 xs ∧ total xs = 23049 ∧ categoryMasses 4 xs = [5194, 6272, 5247, 6336] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 17855 ∧ mass 0 xs * 23049 = total xs * 5194 ∧ Nat.gcd 5194 23049 = 1 ∧ mass 1 xs * 23049 = total xs * 6272 ∧ Nat.gcd 6272 23049 = 1 ∧ mass 2 xs * 2561 = total xs * 583 ∧ Nat.gcd 583 2561 = 1 ∧ mass 3 xs * 2561 = total xs * 704 ∧ Nat.gcd 704 2561 = 1 ∧ other 0 xs * 23049 = total xs * 17855 ∧ total xs = (98+99) * (53+64) := by decide
#print axioms case_0202
theorem case_0203 : let xs := coinAtoms 47 11 58 79; valid 4 xs ∧ total xs = 7946 ∧ categoryMasses 4 xs = [2726, 3713, 638, 869] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 5220 ∧ mass 0 xs * 137 = total xs * 47 ∧ Nat.gcd 47 137 = 1 ∧ mass 1 xs * 7946 = total xs * 3713 ∧ Nat.gcd 3713 7946 = 1 ∧ mass 2 xs * 137 = total xs * 11 ∧ Nat.gcd 11 137 = 1 ∧ mass 3 xs * 7946 = total xs * 869 ∧ Nat.gcd 869 7946 = 1 ∧ other 0 xs * 137 = total xs * 90 ∧ total xs = (47+11) * (58+79) := by decide
#print axioms case_0203
theorem case_0204 : let xs := coinAtoms 89 76 33 74; valid 4 xs ∧ total xs = 17655 ∧ categoryMasses 4 xs = [2937, 6586, 2508, 5624] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 14718 ∧ mass 0 xs * 535 = total xs * 89 ∧ Nat.gcd 89 535 = 1 ∧ mass 1 xs * 17655 = total xs * 6586 ∧ Nat.gcd 6586 17655 = 1 ∧ mass 2 xs * 535 = total xs * 76 ∧ Nat.gcd 76 535 = 1 ∧ mass 3 xs * 17655 = total xs * 5624 ∧ Nat.gcd 5624 17655 = 1 ∧ other 0 xs * 535 = total xs * 446 ∧ total xs = (89+76) * (33+74) := by decide
#print axioms case_0204
theorem case_0205 : let xs := coinAtoms 68 5 33 16; valid 4 xs ∧ total xs = 3577 ∧ categoryMasses 4 xs = [2244, 1088, 165, 80] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1333 ∧ mass 0 xs * 3577 = total xs * 2244 ∧ Nat.gcd 2244 3577 = 1 ∧ mass 1 xs * 3577 = total xs * 1088 ∧ Nat.gcd 1088 3577 = 1 ∧ mass 2 xs * 3577 = total xs * 165 ∧ Nat.gcd 165 3577 = 1 ∧ mass 3 xs * 3577 = total xs * 80 ∧ Nat.gcd 80 3577 = 1 ∧ other 0 xs * 3577 = total xs * 1333 ∧ total xs = (68+5) * (33+16) := by decide
#print axioms case_0205
theorem case_0206 : let xs := coinAtoms 19 86 67 77; valid 4 xs ∧ total xs = 15120 ∧ categoryMasses 4 xs = [1273, 1463, 5762, 6622] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 13847 ∧ mass 0 xs * 15120 = total xs * 1273 ∧ Nat.gcd 1273 15120 = 1 ∧ mass 1 xs * 2160 = total xs * 209 ∧ Nat.gcd 209 2160 = 1 ∧ mass 2 xs * 7560 = total xs * 2881 ∧ Nat.gcd 2881 7560 = 1 ∧ mass 3 xs * 1080 = total xs * 473 ∧ Nat.gcd 473 1080 = 1 ∧ other 0 xs * 15120 = total xs * 13847 ∧ total xs = (19+86) * (67+77) := by decide
#print axioms case_0206
theorem case_0207 : let xs := coinAtoms 49 20 78 56; valid 4 xs ∧ total xs = 9246 ∧ categoryMasses 4 xs = [3822, 2744, 1560, 1120] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 5424 ∧ mass 0 xs * 1541 = total xs * 637 ∧ Nat.gcd 637 1541 = 1 ∧ mass 1 xs * 4623 = total xs * 1372 ∧ Nat.gcd 1372 4623 = 1 ∧ mass 2 xs * 1541 = total xs * 260 ∧ Nat.gcd 260 1541 = 1 ∧ mass 3 xs * 4623 = total xs * 560 ∧ Nat.gcd 560 4623 = 1 ∧ other 0 xs * 1541 = total xs * 904 ∧ total xs = (49+20) * (78+56) := by decide
#print axioms case_0207
theorem case_0208 : let xs := coinAtoms 58 32 7 29; valid 4 xs ∧ total xs = 3240 ∧ categoryMasses 4 xs = [406, 1682, 224, 928] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2834 ∧ mass 0 xs * 1620 = total xs * 203 ∧ Nat.gcd 203 1620 = 1 ∧ mass 1 xs * 1620 = total xs * 841 ∧ Nat.gcd 841 1620 = 1 ∧ mass 2 xs * 405 = total xs * 28 ∧ Nat.gcd 28 405 = 1 ∧ mass 3 xs * 405 = total xs * 116 ∧ Nat.gcd 116 405 = 1 ∧ other 0 xs * 1620 = total xs * 1417 ∧ total xs = (58+32) * (7+29) := by decide
#print axioms case_0208
theorem case_0209 : let xs := coinAtoms 92 32 71 74; valid 4 xs ∧ total xs = 17980 ∧ categoryMasses 4 xs = [6532, 6808, 2272, 2368] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 11448 ∧ mass 0 xs * 4495 = total xs * 1633 ∧ Nat.gcd 1633 4495 = 1 ∧ mass 1 xs * 4495 = total xs * 1702 ∧ Nat.gcd 1702 4495 = 1 ∧ mass 2 xs * 4495 = total xs * 568 ∧ Nat.gcd 568 4495 = 1 ∧ mass 3 xs * 4495 = total xs * 592 ∧ Nat.gcd 592 4495 = 1 ∧ other 0 xs * 4495 = total xs * 2862 ∧ total xs = (92+32) * (71+74) := by decide
#print axioms case_0209
theorem case_0210 : let xs := coinAtoms 19 47 73 59; valid 4 xs ∧ total xs = 8712 ∧ categoryMasses 4 xs = [1387, 1121, 3431, 2773] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7325 ∧ mass 0 xs * 8712 = total xs * 1387 ∧ Nat.gcd 1387 8712 = 1 ∧ mass 1 xs * 8712 = total xs * 1121 ∧ Nat.gcd 1121 8712 = 1 ∧ mass 2 xs * 8712 = total xs * 3431 ∧ Nat.gcd 3431 8712 = 1 ∧ mass 3 xs * 8712 = total xs * 2773 ∧ Nat.gcd 2773 8712 = 1 ∧ other 0 xs * 8712 = total xs * 7325 ∧ total xs = (19+47) * (73+59) := by decide
#print axioms case_0210
theorem case_0211 : let xs := coinAtoms 80 22 53 62; valid 4 xs ∧ total xs = 11730 ∧ categoryMasses 4 xs = [4240, 4960, 1166, 1364] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7490 ∧ mass 0 xs * 1173 = total xs * 424 ∧ Nat.gcd 424 1173 = 1 ∧ mass 1 xs * 1173 = total xs * 496 ∧ Nat.gcd 496 1173 = 1 ∧ mass 2 xs * 5865 = total xs * 583 ∧ Nat.gcd 583 5865 = 1 ∧ mass 3 xs * 5865 = total xs * 682 ∧ Nat.gcd 682 5865 = 1 ∧ other 0 xs * 1173 = total xs * 749 ∧ total xs = (80+22) * (53+62) := by decide
#print axioms case_0211
theorem case_0212 : let xs := coinAtoms 87 40 17 91; valid 4 xs ∧ total xs = 13716 ∧ categoryMasses 4 xs = [1479, 7917, 680, 3640] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 12237 ∧ mass 0 xs * 4572 = total xs * 493 ∧ Nat.gcd 493 4572 = 1 ∧ mass 1 xs * 4572 = total xs * 2639 ∧ Nat.gcd 2639 4572 = 1 ∧ mass 2 xs * 3429 = total xs * 170 ∧ Nat.gcd 170 3429 = 1 ∧ mass 3 xs * 3429 = total xs * 910 ∧ Nat.gcd 910 3429 = 1 ∧ other 0 xs * 4572 = total xs * 4079 ∧ total xs = (87+40) * (17+91) := by decide
#print axioms case_0212
theorem case_0213 : let xs := coinAtoms 75 50 10 32; valid 4 xs ∧ total xs = 5250 ∧ categoryMasses 4 xs = [750, 2400, 500, 1600] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 4500 ∧ mass 0 xs * 7 = total xs * 1 ∧ Nat.gcd 1 7 = 1 ∧ mass 1 xs * 35 = total xs * 16 ∧ Nat.gcd 16 35 = 1 ∧ mass 2 xs * 21 = total xs * 2 ∧ Nat.gcd 2 21 = 1 ∧ mass 3 xs * 105 = total xs * 32 ∧ Nat.gcd 32 105 = 1 ∧ other 0 xs * 7 = total xs * 6 ∧ total xs = (75+50) * (10+32) := by decide
#print axioms case_0213
theorem case_0214 : let xs := coinAtoms 67 41 37 69; valid 4 xs ∧ total xs = 11448 ∧ categoryMasses 4 xs = [2479, 4623, 1517, 2829] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 8969 ∧ mass 0 xs * 11448 = total xs * 2479 ∧ Nat.gcd 2479 11448 = 1 ∧ mass 1 xs * 3816 = total xs * 1541 ∧ Nat.gcd 1541 3816 = 1 ∧ mass 2 xs * 11448 = total xs * 1517 ∧ Nat.gcd 1517 11448 = 1 ∧ mass 3 xs * 3816 = total xs * 943 ∧ Nat.gcd 943 3816 = 1 ∧ other 0 xs * 11448 = total xs * 8969 ∧ total xs = (67+41) * (37+69) := by decide
#print axioms case_0214
theorem case_0215 : let xs := coinAtoms 94 11 83 42; valid 4 xs ∧ total xs = 13125 ∧ categoryMasses 4 xs = [7802, 3948, 913, 462] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 5323 ∧ mass 0 xs * 13125 = total xs * 7802 ∧ Nat.gcd 7802 13125 = 1 ∧ mass 1 xs * 625 = total xs * 188 ∧ Nat.gcd 188 625 = 1 ∧ mass 2 xs * 13125 = total xs * 913 ∧ Nat.gcd 913 13125 = 1 ∧ mass 3 xs * 625 = total xs * 22 ∧ Nat.gcd 22 625 = 1 ∧ other 0 xs * 13125 = total xs * 5323 ∧ total xs = (94+11) * (83+42) := by decide
#print axioms case_0215
theorem case_0216 : let xs := coinAtoms 30 38 12 93; valid 4 xs ∧ total xs = 7140 ∧ categoryMasses 4 xs = [360, 2790, 456, 3534] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6780 ∧ mass 0 xs * 119 = total xs * 6 ∧ Nat.gcd 6 119 = 1 ∧ mass 1 xs * 238 = total xs * 93 ∧ Nat.gcd 93 238 = 1 ∧ mass 2 xs * 595 = total xs * 38 ∧ Nat.gcd 38 595 = 1 ∧ mass 3 xs * 1190 = total xs * 589 ∧ Nat.gcd 589 1190 = 1 ∧ other 0 xs * 119 = total xs * 113 ∧ total xs = (30+38) * (12+93) := by decide
#print axioms case_0216
theorem case_0217 : let xs := coinAtoms 83 3 31 18; valid 4 xs ∧ total xs = 4214 ∧ categoryMasses 4 xs = [2573, 1494, 93, 54] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1641 ∧ mass 0 xs * 4214 = total xs * 2573 ∧ Nat.gcd 2573 4214 = 1 ∧ mass 1 xs * 2107 = total xs * 747 ∧ Nat.gcd 747 2107 = 1 ∧ mass 2 xs * 4214 = total xs * 93 ∧ Nat.gcd 93 4214 = 1 ∧ mass 3 xs * 2107 = total xs * 27 ∧ Nat.gcd 27 2107 = 1 ∧ other 0 xs * 4214 = total xs * 1641 ∧ total xs = (83+3) * (31+18) := by decide
#print axioms case_0217
theorem case_0218 : let xs := coinAtoms 92 16 8 38; valid 4 xs ∧ total xs = 4968 ∧ categoryMasses 4 xs = [736, 3496, 128, 608] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 4232 ∧ mass 0 xs * 27 = total xs * 4 ∧ Nat.gcd 4 27 = 1 ∧ mass 1 xs * 27 = total xs * 19 ∧ Nat.gcd 19 27 = 1 ∧ mass 2 xs * 621 = total xs * 16 ∧ Nat.gcd 16 621 = 1 ∧ mass 3 xs * 621 = total xs * 76 ∧ Nat.gcd 76 621 = 1 ∧ other 0 xs * 27 = total xs * 23 ∧ total xs = (92+16) * (8+38) := by decide
#print axioms case_0218
theorem case_0219 : let xs := coinAtoms 17 8 13 9; valid 4 xs ∧ total xs = 550 ∧ categoryMasses 4 xs = [221, 153, 104, 72] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 329 ∧ mass 0 xs * 550 = total xs * 221 ∧ Nat.gcd 221 550 = 1 ∧ mass 1 xs * 550 = total xs * 153 ∧ Nat.gcd 153 550 = 1 ∧ mass 2 xs * 275 = total xs * 52 ∧ Nat.gcd 52 275 = 1 ∧ mass 3 xs * 275 = total xs * 36 ∧ Nat.gcd 36 275 = 1 ∧ other 0 xs * 550 = total xs * 329 ∧ total xs = (17+8) * (13+9) := by decide
#print axioms case_0219
theorem case_0220 : let xs := coinAtoms 30 43 41 87; valid 4 xs ∧ total xs = 9344 ∧ categoryMasses 4 xs = [1230, 2610, 1763, 3741] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 8114 ∧ mass 0 xs * 4672 = total xs * 615 ∧ Nat.gcd 615 4672 = 1 ∧ mass 1 xs * 4672 = total xs * 1305 ∧ Nat.gcd 1305 4672 = 1 ∧ mass 2 xs * 9344 = total xs * 1763 ∧ Nat.gcd 1763 9344 = 1 ∧ mass 3 xs * 9344 = total xs * 3741 ∧ Nat.gcd 3741 9344 = 1 ∧ other 0 xs * 4672 = total xs * 4057 ∧ total xs = (30+43) * (41+87) := by decide
#print axioms case_0220
theorem case_0221 : let xs := coinAtoms 42 80 80 9; valid 4 xs ∧ total xs = 10858 ∧ categoryMasses 4 xs = [3360, 378, 6400, 720] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7498 ∧ mass 0 xs * 5429 = total xs * 1680 ∧ Nat.gcd 1680 5429 = 1 ∧ mass 1 xs * 5429 = total xs * 189 ∧ Nat.gcd 189 5429 = 1 ∧ mass 2 xs * 5429 = total xs * 3200 ∧ Nat.gcd 3200 5429 = 1 ∧ mass 3 xs * 5429 = total xs * 360 ∧ Nat.gcd 360 5429 = 1 ∧ other 0 xs * 5429 = total xs * 3749 ∧ total xs = (42+80) * (80+9) := by decide
#print axioms case_0221
theorem case_0222 : let xs := coinAtoms 69 50 72 57; valid 4 xs ∧ total xs = 15351 ∧ categoryMasses 4 xs = [4968, 3933, 3600, 2850] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10383 ∧ mass 0 xs * 5117 = total xs * 1656 ∧ Nat.gcd 1656 5117 = 1 ∧ mass 1 xs * 5117 = total xs * 1311 ∧ Nat.gcd 1311 5117 = 1 ∧ mass 2 xs * 5117 = total xs * 1200 ∧ Nat.gcd 1200 5117 = 1 ∧ mass 3 xs * 5117 = total xs * 950 ∧ Nat.gcd 950 5117 = 1 ∧ other 0 xs * 5117 = total xs * 3461 ∧ total xs = (69+50) * (72+57) := by decide
#print axioms case_0222
theorem case_0223 : let xs := coinAtoms 4 99 99 32; valid 4 xs ∧ total xs = 13493 ∧ categoryMasses 4 xs = [396, 128, 9801, 3168] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 13097 ∧ mass 0 xs * 13493 = total xs * 396 ∧ Nat.gcd 396 13493 = 1 ∧ mass 1 xs * 13493 = total xs * 128 ∧ Nat.gcd 128 13493 = 1 ∧ mass 2 xs * 13493 = total xs * 9801 ∧ Nat.gcd 9801 13493 = 1 ∧ mass 3 xs * 13493 = total xs * 3168 ∧ Nat.gcd 3168 13493 = 1 ∧ other 0 xs * 13493 = total xs * 13097 ∧ total xs = (4+99) * (99+32) := by decide
#print axioms case_0223
theorem case_0224 : let xs := coinAtoms 71 62 35 22; valid 4 xs ∧ total xs = 7581 ∧ categoryMasses 4 xs = [2485, 1562, 2170, 1364] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 5096 ∧ mass 0 xs * 1083 = total xs * 355 ∧ Nat.gcd 355 1083 = 1 ∧ mass 1 xs * 7581 = total xs * 1562 ∧ Nat.gcd 1562 7581 = 1 ∧ mass 2 xs * 1083 = total xs * 310 ∧ Nat.gcd 310 1083 = 1 ∧ mass 3 xs * 7581 = total xs * 1364 ∧ Nat.gcd 1364 7581 = 1 ∧ other 0 xs * 1083 = total xs * 728 ∧ total xs = (71+62) * (35+22) := by decide
#print axioms case_0224
theorem case_0225 : let xs := coinAtoms 63 57 20 48; valid 4 xs ∧ total xs = 8160 ∧ categoryMasses 4 xs = [1260, 3024, 1140, 2736] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6900 ∧ mass 0 xs * 136 = total xs * 21 ∧ Nat.gcd 21 136 = 1 ∧ mass 1 xs * 170 = total xs * 63 ∧ Nat.gcd 63 170 = 1 ∧ mass 2 xs * 136 = total xs * 19 ∧ Nat.gcd 19 136 = 1 ∧ mass 3 xs * 170 = total xs * 57 ∧ Nat.gcd 57 170 = 1 ∧ other 0 xs * 136 = total xs * 115 ∧ total xs = (63+57) * (20+48) := by decide
#print axioms case_0225
theorem case_0226 : let xs := coinAtoms 10 9 77 4; valid 4 xs ∧ total xs = 1539 ∧ categoryMasses 4 xs = [770, 40, 693, 36] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 769 ∧ mass 0 xs * 1539 = total xs * 770 ∧ Nat.gcd 770 1539 = 1 ∧ mass 1 xs * 1539 = total xs * 40 ∧ Nat.gcd 40 1539 = 1 ∧ mass 2 xs * 171 = total xs * 77 ∧ Nat.gcd 77 171 = 1 ∧ mass 3 xs * 171 = total xs * 4 ∧ Nat.gcd 4 171 = 1 ∧ other 0 xs * 1539 = total xs * 769 ∧ total xs = (10+9) * (77+4) := by decide
#print axioms case_0226
theorem case_0227 : let xs := coinAtoms 12 99 77 48; valid 4 xs ∧ total xs = 13875 ∧ categoryMasses 4 xs = [924, 576, 7623, 4752] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 12951 ∧ mass 0 xs * 4625 = total xs * 308 ∧ Nat.gcd 308 4625 = 1 ∧ mass 1 xs * 4625 = total xs * 192 ∧ Nat.gcd 192 4625 = 1 ∧ mass 2 xs * 4625 = total xs * 2541 ∧ Nat.gcd 2541 4625 = 1 ∧ mass 3 xs * 4625 = total xs * 1584 ∧ Nat.gcd 1584 4625 = 1 ∧ other 0 xs * 4625 = total xs * 4317 ∧ total xs = (12+99) * (77+48) := by decide
#print axioms case_0227
theorem case_0228 : let xs := coinAtoms 65 61 87 80; valid 4 xs ∧ total xs = 21042 ∧ categoryMasses 4 xs = [5655, 5200, 5307, 4880] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 15387 ∧ mass 0 xs * 7014 = total xs * 1885 ∧ Nat.gcd 1885 7014 = 1 ∧ mass 1 xs * 10521 = total xs * 2600 ∧ Nat.gcd 2600 10521 = 1 ∧ mass 2 xs * 7014 = total xs * 1769 ∧ Nat.gcd 1769 7014 = 1 ∧ mass 3 xs * 10521 = total xs * 2440 ∧ Nat.gcd 2440 10521 = 1 ∧ other 0 xs * 7014 = total xs * 5129 ∧ total xs = (65+61) * (87+80) := by decide
#print axioms case_0228
theorem case_0229 : let xs := coinAtoms 85 79 20 68; valid 4 xs ∧ total xs = 14432 ∧ categoryMasses 4 xs = [1700, 5780, 1580, 5372] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 12732 ∧ mass 0 xs * 3608 = total xs * 425 ∧ Nat.gcd 425 3608 = 1 ∧ mass 1 xs * 3608 = total xs * 1445 ∧ Nat.gcd 1445 3608 = 1 ∧ mass 2 xs * 3608 = total xs * 395 ∧ Nat.gcd 395 3608 = 1 ∧ mass 3 xs * 3608 = total xs * 1343 ∧ Nat.gcd 1343 3608 = 1 ∧ other 0 xs * 3608 = total xs * 3183 ∧ total xs = (85+79) * (20+68) := by decide
#print axioms case_0229
theorem case_0230 : let xs := coinAtoms 10 16 4 36; valid 4 xs ∧ total xs = 1040 ∧ categoryMasses 4 xs = [40, 360, 64, 576] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1000 ∧ mass 0 xs * 26 = total xs * 1 ∧ Nat.gcd 1 26 = 1 ∧ mass 1 xs * 26 = total xs * 9 ∧ Nat.gcd 9 26 = 1 ∧ mass 2 xs * 65 = total xs * 4 ∧ Nat.gcd 4 65 = 1 ∧ mass 3 xs * 65 = total xs * 36 ∧ Nat.gcd 36 65 = 1 ∧ other 0 xs * 26 = total xs * 25 ∧ total xs = (10+16) * (4+36) := by decide
#print axioms case_0230
theorem case_0231 : let xs := coinAtoms 29 90 61 95; valid 4 xs ∧ total xs = 18564 ∧ categoryMasses 4 xs = [1769, 2755, 5490, 8550] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 16795 ∧ mass 0 xs * 18564 = total xs * 1769 ∧ Nat.gcd 1769 18564 = 1 ∧ mass 1 xs * 18564 = total xs * 2755 ∧ Nat.gcd 2755 18564 = 1 ∧ mass 2 xs * 3094 = total xs * 915 ∧ Nat.gcd 915 3094 = 1 ∧ mass 3 xs * 3094 = total xs * 1425 ∧ Nat.gcd 1425 3094 = 1 ∧ other 0 xs * 18564 = total xs * 16795 ∧ total xs = (29+90) * (61+95) := by decide
#print axioms case_0231
theorem case_0232 : let xs := coinAtoms 71 60 79 40; valid 4 xs ∧ total xs = 15589 ∧ categoryMasses 4 xs = [5609, 2840, 4740, 2400] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 9980 ∧ mass 0 xs * 15589 = total xs * 5609 ∧ Nat.gcd 5609 15589 = 1 ∧ mass 1 xs * 15589 = total xs * 2840 ∧ Nat.gcd 2840 15589 = 1 ∧ mass 2 xs * 15589 = total xs * 4740 ∧ Nat.gcd 4740 15589 = 1 ∧ mass 3 xs * 15589 = total xs * 2400 ∧ Nat.gcd 2400 15589 = 1 ∧ other 0 xs * 15589 = total xs * 9980 ∧ total xs = (71+60) * (79+40) := by decide
#print axioms case_0232
theorem case_0233 : let xs := coinAtoms 14 92 81 94; valid 4 xs ∧ total xs = 18550 ∧ categoryMasses 4 xs = [1134, 1316, 7452, 8648] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 17416 ∧ mass 0 xs * 1325 = total xs * 81 ∧ Nat.gcd 81 1325 = 1 ∧ mass 1 xs * 1325 = total xs * 94 ∧ Nat.gcd 94 1325 = 1 ∧ mass 2 xs * 9275 = total xs * 3726 ∧ Nat.gcd 3726 9275 = 1 ∧ mass 3 xs * 9275 = total xs * 4324 ∧ Nat.gcd 4324 9275 = 1 ∧ other 0 xs * 1325 = total xs * 1244 ∧ total xs = (14+92) * (81+94) := by decide
#print axioms case_0233
theorem case_0234 : let xs := coinAtoms 9 4 5 81; valid 4 xs ∧ total xs = 1118 ∧ categoryMasses 4 xs = [45, 729, 20, 324] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 1073 ∧ mass 0 xs * 1118 = total xs * 45 ∧ Nat.gcd 45 1118 = 1 ∧ mass 1 xs * 1118 = total xs * 729 ∧ Nat.gcd 729 1118 = 1 ∧ mass 2 xs * 559 = total xs * 10 ∧ Nat.gcd 10 559 = 1 ∧ mass 3 xs * 559 = total xs * 162 ∧ Nat.gcd 162 559 = 1 ∧ other 0 xs * 1118 = total xs * 1073 ∧ total xs = (9+4) * (5+81) := by decide
#print axioms case_0234
theorem case_0235 : let xs := coinAtoms 94 30 82 42; valid 4 xs ∧ total xs = 15376 ∧ categoryMasses 4 xs = [7708, 3948, 2460, 1260] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7668 ∧ mass 0 xs * 3844 = total xs * 1927 ∧ Nat.gcd 1927 3844 = 1 ∧ mass 1 xs * 3844 = total xs * 987 ∧ Nat.gcd 987 3844 = 1 ∧ mass 2 xs * 3844 = total xs * 615 ∧ Nat.gcd 615 3844 = 1 ∧ mass 3 xs * 3844 = total xs * 315 ∧ Nat.gcd 315 3844 = 1 ∧ other 0 xs * 3844 = total xs * 1917 ∧ total xs = (94+30) * (82+42) := by decide
#print axioms case_0235
theorem case_0236 : let xs := coinAtoms 50 74 51 58; valid 4 xs ∧ total xs = 13516 ∧ categoryMasses 4 xs = [2550, 2900, 3774, 4292] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10966 ∧ mass 0 xs * 6758 = total xs * 1275 ∧ Nat.gcd 1275 6758 = 1 ∧ mass 1 xs * 3379 = total xs * 725 ∧ Nat.gcd 725 3379 = 1 ∧ mass 2 xs * 6758 = total xs * 1887 ∧ Nat.gcd 1887 6758 = 1 ∧ mass 3 xs * 3379 = total xs * 1073 ∧ Nat.gcd 1073 3379 = 1 ∧ other 0 xs * 6758 = total xs * 5483 ∧ total xs = (50+74) * (51+58) := by decide
#print axioms case_0236
theorem case_0237 : let xs := coinAtoms 73 91 80 27; valid 4 xs ∧ total xs = 17548 ∧ categoryMasses 4 xs = [5840, 1971, 7280, 2457] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 11708 ∧ mass 0 xs * 4387 = total xs * 1460 ∧ Nat.gcd 1460 4387 = 1 ∧ mass 1 xs * 17548 = total xs * 1971 ∧ Nat.gcd 1971 17548 = 1 ∧ mass 2 xs * 4387 = total xs * 1820 ∧ Nat.gcd 1820 4387 = 1 ∧ mass 3 xs * 17548 = total xs * 2457 ∧ Nat.gcd 2457 17548 = 1 ∧ other 0 xs * 4387 = total xs * 2927 ∧ total xs = (73+91) * (80+27) := by decide
#print axioms case_0237
theorem case_0238 : let xs := coinAtoms 67 27 46 42; valid 4 xs ∧ total xs = 8272 ∧ categoryMasses 4 xs = [3082, 2814, 1242, 1134] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 5190 ∧ mass 0 xs * 4136 = total xs * 1541 ∧ Nat.gcd 1541 4136 = 1 ∧ mass 1 xs * 4136 = total xs * 1407 ∧ Nat.gcd 1407 4136 = 1 ∧ mass 2 xs * 4136 = total xs * 621 ∧ Nat.gcd 621 4136 = 1 ∧ mass 3 xs * 4136 = total xs * 567 ∧ Nat.gcd 567 4136 = 1 ∧ other 0 xs * 4136 = total xs * 2595 ∧ total xs = (67+27) * (46+42) := by decide
#print axioms case_0238
theorem case_0239 : let xs := coinAtoms 72 87 38 49; valid 4 xs ∧ total xs = 13833 ∧ categoryMasses 4 xs = [2736, 3528, 3306, 4263] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 11097 ∧ mass 0 xs * 1537 = total xs * 304 ∧ Nat.gcd 304 1537 = 1 ∧ mass 1 xs * 1537 = total xs * 392 ∧ Nat.gcd 392 1537 = 1 ∧ mass 2 xs * 159 = total xs * 38 ∧ Nat.gcd 38 159 = 1 ∧ mass 3 xs * 159 = total xs * 49 ∧ Nat.gcd 49 159 = 1 ∧ other 0 xs * 1537 = total xs * 1233 ∧ total xs = (72+87) * (38+49) := by decide
#print axioms case_0239
theorem case_0240 : let xs := coinAtoms 82 79 37 38; valid 4 xs ∧ total xs = 12075 ∧ categoryMasses 4 xs = [3034, 3116, 2923, 3002] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 9041 ∧ mass 0 xs * 12075 = total xs * 3034 ∧ Nat.gcd 3034 12075 = 1 ∧ mass 1 xs * 12075 = total xs * 3116 ∧ Nat.gcd 3116 12075 = 1 ∧ mass 2 xs * 12075 = total xs * 2923 ∧ Nat.gcd 2923 12075 = 1 ∧ mass 3 xs * 12075 = total xs * 3002 ∧ Nat.gcd 3002 12075 = 1 ∧ other 0 xs * 12075 = total xs * 9041 ∧ total xs = (82+79) * (37+38) := by decide
#print axioms case_0240
theorem case_0241 : let xs := coinAtoms 11 94 51 29; valid 4 xs ∧ total xs = 8400 ∧ categoryMasses 4 xs = [561, 319, 4794, 2726] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7839 ∧ mass 0 xs * 2800 = total xs * 187 ∧ Nat.gcd 187 2800 = 1 ∧ mass 1 xs * 8400 = total xs * 319 ∧ Nat.gcd 319 8400 = 1 ∧ mass 2 xs * 1400 = total xs * 799 ∧ Nat.gcd 799 1400 = 1 ∧ mass 3 xs * 4200 = total xs * 1363 ∧ Nat.gcd 1363 4200 = 1 ∧ other 0 xs * 2800 = total xs * 2613 ∧ total xs = (11+94) * (51+29) := by decide
#print axioms case_0241
theorem case_0242 : let xs := coinAtoms 42 74 86 6; valid 4 xs ∧ total xs = 10672 ∧ categoryMasses 4 xs = [3612, 252, 6364, 444] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7060 ∧ mass 0 xs * 2668 = total xs * 903 ∧ Nat.gcd 903 2668 = 1 ∧ mass 1 xs * 2668 = total xs * 63 ∧ Nat.gcd 63 2668 = 1 ∧ mass 2 xs * 2668 = total xs * 1591 ∧ Nat.gcd 1591 2668 = 1 ∧ mass 3 xs * 2668 = total xs * 111 ∧ Nat.gcd 111 2668 = 1 ∧ other 0 xs * 2668 = total xs * 1765 ∧ total xs = (42+74) * (86+6) := by decide
#print axioms case_0242
theorem case_0243 : let xs := coinAtoms 71 40 41 86; valid 4 xs ∧ total xs = 14097 ∧ categoryMasses 4 xs = [2911, 6106, 1640, 3440] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 11186 ∧ mass 0 xs * 14097 = total xs * 2911 ∧ Nat.gcd 2911 14097 = 1 ∧ mass 1 xs * 14097 = total xs * 6106 ∧ Nat.gcd 6106 14097 = 1 ∧ mass 2 xs * 14097 = total xs * 1640 ∧ Nat.gcd 1640 14097 = 1 ∧ mass 3 xs * 14097 = total xs * 3440 ∧ Nat.gcd 3440 14097 = 1 ∧ other 0 xs * 14097 = total xs * 11186 ∧ total xs = (71+40) * (41+86) := by decide
#print axioms case_0243
theorem case_0244 : let xs := coinAtoms 27 65 35 59; valid 4 xs ∧ total xs = 8648 ∧ categoryMasses 4 xs = [945, 1593, 2275, 3835] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7703 ∧ mass 0 xs * 8648 = total xs * 945 ∧ Nat.gcd 945 8648 = 1 ∧ mass 1 xs * 8648 = total xs * 1593 ∧ Nat.gcd 1593 8648 = 1 ∧ mass 2 xs * 8648 = total xs * 2275 ∧ Nat.gcd 2275 8648 = 1 ∧ mass 3 xs * 8648 = total xs * 3835 ∧ Nat.gcd 3835 8648 = 1 ∧ other 0 xs * 8648 = total xs * 7703 ∧ total xs = (27+65) * (35+59) := by decide
#print axioms case_0244
theorem case_0245 : let xs := coinAtoms 27 92 18 43; valid 4 xs ∧ total xs = 7259 ∧ categoryMasses 4 xs = [486, 1161, 1656, 3956] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6773 ∧ mass 0 xs * 7259 = total xs * 486 ∧ Nat.gcd 486 7259 = 1 ∧ mass 1 xs * 7259 = total xs * 1161 ∧ Nat.gcd 1161 7259 = 1 ∧ mass 2 xs * 7259 = total xs * 1656 ∧ Nat.gcd 1656 7259 = 1 ∧ mass 3 xs * 7259 = total xs * 3956 ∧ Nat.gcd 3956 7259 = 1 ∧ other 0 xs * 7259 = total xs * 6773 ∧ total xs = (27+92) * (18+43) := by decide
#print axioms case_0245
theorem case_0246 : let xs := coinAtoms 45 91 61 26; valid 4 xs ∧ total xs = 11832 ∧ categoryMasses 4 xs = [2745, 1170, 5551, 2366] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 9087 ∧ mass 0 xs * 3944 = total xs * 915 ∧ Nat.gcd 915 3944 = 1 ∧ mass 1 xs * 1972 = total xs * 195 ∧ Nat.gcd 195 1972 = 1 ∧ mass 2 xs * 11832 = total xs * 5551 ∧ Nat.gcd 5551 11832 = 1 ∧ mass 3 xs * 5916 = total xs * 1183 ∧ Nat.gcd 1183 5916 = 1 ∧ other 0 xs * 3944 = total xs * 3029 ∧ total xs = (45+91) * (61+26) := by decide
#print axioms case_0246
theorem case_0247 : let xs := coinAtoms 37 50 33 71; valid 4 xs ∧ total xs = 9048 ∧ categoryMasses 4 xs = [1221, 2627, 1650, 3550] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 7827 ∧ mass 0 xs * 3016 = total xs * 407 ∧ Nat.gcd 407 3016 = 1 ∧ mass 1 xs * 9048 = total xs * 2627 ∧ Nat.gcd 2627 9048 = 1 ∧ mass 2 xs * 1508 = total xs * 275 ∧ Nat.gcd 275 1508 = 1 ∧ mass 3 xs * 4524 = total xs * 1775 ∧ Nat.gcd 1775 4524 = 1 ∧ other 0 xs * 3016 = total xs * 2609 ∧ total xs = (37+50) * (33+71) := by decide
#print axioms case_0247
theorem case_0248 : let xs := coinAtoms 85 49 28 11; valid 4 xs ∧ total xs = 5226 ∧ categoryMasses 4 xs = [2380, 935, 1372, 539] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2846 ∧ mass 0 xs * 2613 = total xs * 1190 ∧ Nat.gcd 1190 2613 = 1 ∧ mass 1 xs * 5226 = total xs * 935 ∧ Nat.gcd 935 5226 = 1 ∧ mass 2 xs * 2613 = total xs * 686 ∧ Nat.gcd 686 2613 = 1 ∧ mass 3 xs * 5226 = total xs * 539 ∧ Nat.gcd 539 5226 = 1 ∧ other 0 xs * 2613 = total xs * 1423 ∧ total xs = (85+49) * (28+11) := by decide
#print axioms case_0248
theorem case_0249 : let xs := coinAtoms 86 13 58 23; valid 4 xs ∧ total xs = 8019 ∧ categoryMasses 4 xs = [4988, 1978, 754, 299] ∧ (categoryMasses 4 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3031 ∧ mass 0 xs * 8019 = total xs * 4988 ∧ Nat.gcd 4988 8019 = 1 ∧ mass 1 xs * 8019 = total xs * 1978 ∧ Nat.gcd 1978 8019 = 1 ∧ mass 2 xs * 8019 = total xs * 754 ∧ Nat.gcd 754 8019 = 1 ∧ mass 3 xs * 8019 = total xs * 299 ∧ Nat.gcd 299 8019 = 1 ∧ other 0 xs * 8019 = total xs * 3031 ∧ total xs = (86+13) * (58+23) := by decide
#print axioms case_0249
theorem case_0250 : let xs := diceAtoms 12 4; valid 3 xs ∧ total xs = 144 ∧ categoryMasses 3 xs = [141, 2, 1] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3 ∧ mass 0 xs * 48 = total xs * 47 ∧ Nat.gcd 47 48 = 1 ∧ mass 1 xs * 72 = total xs * 1 ∧ Nat.gcd 1 72 = 1 ∧ mass 2 xs * 144 = total xs * 1 ∧ Nat.gcd 1 144 = 1 ∧ other 0 xs * 48 = total xs * 1 ∧ total xs = 12 * 12 := by decide
#print axioms case_0250
theorem case_0251 : let xs := diceAtoms 5 4; valid 3 xs ∧ total xs = 25 ∧ categoryMasses 3 xs = [22, 2, 1] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3 ∧ mass 0 xs * 25 = total xs * 22 ∧ Nat.gcd 22 25 = 1 ∧ mass 1 xs * 25 = total xs * 2 ∧ Nat.gcd 2 25 = 1 ∧ mass 2 xs * 25 = total xs * 1 ∧ Nat.gcd 1 25 = 1 ∧ other 0 xs * 25 = total xs * 3 ∧ total xs = 5 * 5 := by decide
#print axioms case_0251
theorem case_0252 : let xs := diceAtoms 3 7; valid 3 xs ∧ total xs = 9 ∧ categoryMasses 3 xs = [0, 1, 8] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 9 ∧ mass 0 xs * 1 = total xs * 0 ∧ Nat.gcd 0 1 = 1 ∧ mass 1 xs * 9 = total xs * 1 ∧ Nat.gcd 1 9 = 1 ∧ mass 2 xs * 9 = total xs * 8 ∧ Nat.gcd 8 9 = 1 ∧ other 0 xs * 1 = total xs * 1 ∧ total xs = 3 * 3 := by decide
#print axioms case_0252
theorem case_0253 : let xs := diceAtoms 11 21; valid 3 xs ∧ total xs = 121 ∧ categoryMasses 3 xs = [3, 3, 115] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 118 ∧ mass 0 xs * 121 = total xs * 3 ∧ Nat.gcd 3 121 = 1 ∧ mass 1 xs * 121 = total xs * 3 ∧ Nat.gcd 3 121 = 1 ∧ mass 2 xs * 121 = total xs * 115 ∧ Nat.gcd 115 121 = 1 ∧ other 0 xs * 121 = total xs * 118 ∧ total xs = 11 * 11 := by decide
#print axioms case_0253
theorem case_0254 : let xs := diceAtoms 7 5; valid 3 xs ∧ total xs = 49 ∧ categoryMasses 3 xs = [43, 3, 3] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6 ∧ mass 0 xs * 49 = total xs * 43 ∧ Nat.gcd 43 49 = 1 ∧ mass 1 xs * 49 = total xs * 3 ∧ Nat.gcd 3 49 = 1 ∧ mass 2 xs * 49 = total xs * 3 ∧ Nat.gcd 3 49 = 1 ∧ other 0 xs * 49 = total xs * 6 ∧ total xs = 7 * 7 := by decide
#print axioms case_0254
theorem case_0255 : let xs := diceAtoms 4 8; valid 3 xs ∧ total xs = 16 ∧ categoryMasses 3 xs = [1, 2, 13] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 15 ∧ mass 0 xs * 16 = total xs * 1 ∧ Nat.gcd 1 16 = 1 ∧ mass 1 xs * 8 = total xs * 1 ∧ Nat.gcd 1 8 = 1 ∧ mass 2 xs * 16 = total xs * 13 ∧ Nat.gcd 13 16 = 1 ∧ other 0 xs * 16 = total xs * 15 ∧ total xs = 4 * 4 := by decide
#print axioms case_0255
theorem case_0256 : let xs := diceAtoms 4 9; valid 3 xs ∧ total xs = 16 ∧ categoryMasses 3 xs = [0, 1, 15] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 16 ∧ mass 0 xs * 1 = total xs * 0 ∧ Nat.gcd 0 1 = 1 ∧ mass 1 xs * 16 = total xs * 1 ∧ Nat.gcd 1 16 = 1 ∧ mass 2 xs * 16 = total xs * 15 ∧ Nat.gcd 15 16 = 1 ∧ other 0 xs * 1 = total xs * 1 ∧ total xs = 4 * 4 := by decide
#print axioms case_0256
theorem case_0257 : let xs := diceAtoms 3 4; valid 3 xs ∧ total xs = 9 ∧ categoryMasses 3 xs = [6, 2, 1] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3 ∧ mass 0 xs * 3 = total xs * 2 ∧ Nat.gcd 2 3 = 1 ∧ mass 1 xs * 9 = total xs * 2 ∧ Nat.gcd 2 9 = 1 ∧ mass 2 xs * 9 = total xs * 1 ∧ Nat.gcd 1 9 = 1 ∧ other 0 xs * 3 = total xs * 1 ∧ total xs = 3 * 3 := by decide
#print axioms case_0257
theorem case_0258 : let xs := diceAtoms 8 12; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [15, 6, 43] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 49 ∧ mass 0 xs * 64 = total xs * 15 ∧ Nat.gcd 15 64 = 1 ∧ mass 1 xs * 32 = total xs * 3 ∧ Nat.gcd 3 32 = 1 ∧ mass 2 xs * 64 = total xs * 43 ∧ Nat.gcd 43 64 = 1 ∧ other 0 xs * 64 = total xs * 49 ∧ total xs = 8 * 8 := by decide
#print axioms case_0258
theorem case_0259 : let xs := diceAtoms 5 8; valid 3 xs ∧ total xs = 25 ∧ categoryMasses 3 xs = [6, 4, 15] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 19 ∧ mass 0 xs * 25 = total xs * 6 ∧ Nat.gcd 6 25 = 1 ∧ mass 1 xs * 25 = total xs * 4 ∧ Nat.gcd 4 25 = 1 ∧ mass 2 xs * 5 = total xs * 3 ∧ Nat.gcd 3 5 = 1 ∧ other 0 xs * 25 = total xs * 19 ∧ total xs = 5 * 5 := by decide
#print axioms case_0259
theorem case_0260 : let xs := diceAtoms 5 6; valid 3 xs ∧ total xs = 25 ∧ categoryMasses 3 xs = [15, 4, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 5 = total xs * 3 ∧ Nat.gcd 3 5 = 1 ∧ mass 1 xs * 25 = total xs * 4 ∧ Nat.gcd 4 25 = 1 ∧ mass 2 xs * 25 = total xs * 6 ∧ Nat.gcd 6 25 = 1 ∧ other 0 xs * 5 = total xs * 2 ∧ total xs = 5 * 5 := by decide
#print axioms case_0260
theorem case_0261 : let xs := diceAtoms 6 10; valid 3 xs ∧ total xs = 36 ∧ categoryMasses 3 xs = [6, 4, 26] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 30 ∧ mass 0 xs * 6 = total xs * 1 ∧ Nat.gcd 1 6 = 1 ∧ mass 1 xs * 9 = total xs * 1 ∧ Nat.gcd 1 9 = 1 ∧ mass 2 xs * 18 = total xs * 13 ∧ Nat.gcd 13 18 = 1 ∧ other 0 xs * 6 = total xs * 5 ∧ total xs = 6 * 6 := by decide
#print axioms case_0261
theorem case_0262 : let xs := diceAtoms 9 6; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [71, 4, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 81 = total xs * 71 ∧ Nat.gcd 71 81 = 1 ∧ mass 1 xs * 81 = total xs * 4 ∧ Nat.gcd 4 81 = 1 ∧ mass 2 xs * 27 = total xs * 2 ∧ Nat.gcd 2 27 = 1 ∧ other 0 xs * 81 = total xs * 10 ∧ total xs = 9 * 9 := by decide
#print axioms case_0262
theorem case_0263 : let xs := diceAtoms 9 19; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [0, 1, 80] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 81 ∧ mass 0 xs * 1 = total xs * 0 ∧ Nat.gcd 0 1 = 1 ∧ mass 1 xs * 81 = total xs * 1 ∧ Nat.gcd 1 81 = 1 ∧ mass 2 xs * 81 = total xs * 80 ∧ Nat.gcd 80 81 = 1 ∧ other 0 xs * 1 = total xs * 1 ∧ total xs = 9 * 9 := by decide
#print axioms case_0263
theorem case_0264 : let xs := diceAtoms 8 13; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [10, 5, 49] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 54 ∧ mass 0 xs * 32 = total xs * 5 ∧ Nat.gcd 5 32 = 1 ∧ mass 1 xs * 64 = total xs * 5 ∧ Nat.gcd 5 64 = 1 ∧ mass 2 xs * 64 = total xs * 49 ∧ Nat.gcd 49 64 = 1 ∧ other 0 xs * 32 = total xs * 27 ∧ total xs = 8 * 8 := by decide
#print axioms case_0264
theorem case_0265 : let xs := diceAtoms 4 6; valid 3 xs ∧ total xs = 16 ∧ categoryMasses 3 xs = [6, 4, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 8 = total xs * 3 ∧ Nat.gcd 3 8 = 1 ∧ mass 1 xs * 4 = total xs * 1 ∧ Nat.gcd 1 4 = 1 ∧ mass 2 xs * 8 = total xs * 3 ∧ Nat.gcd 3 8 = 1 ∧ other 0 xs * 8 = total xs * 5 ∧ total xs = 4 * 4 := by decide
#print axioms case_0265
theorem case_0266 : let xs := diceAtoms 9 10; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [45, 8, 28] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 36 ∧ mass 0 xs * 9 = total xs * 5 ∧ Nat.gcd 5 9 = 1 ∧ mass 1 xs * 81 = total xs * 8 ∧ Nat.gcd 8 81 = 1 ∧ mass 2 xs * 81 = total xs * 28 ∧ Nat.gcd 28 81 = 1 ∧ other 0 xs * 9 = total xs * 4 ∧ total xs = 9 * 9 := by decide
#print axioms case_0266
theorem case_0267 : let xs := diceAtoms 4 7; valid 3 xs ∧ total xs = 16 ∧ categoryMasses 3 xs = [3, 3, 10] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 13 ∧ mass 0 xs * 16 = total xs * 3 ∧ Nat.gcd 3 16 = 1 ∧ mass 1 xs * 16 = total xs * 3 ∧ Nat.gcd 3 16 = 1 ∧ mass 2 xs * 8 = total xs * 5 ∧ Nat.gcd 5 8 = 1 ∧ other 0 xs * 16 = total xs * 13 ∧ total xs = 4 * 4 := by decide
#print axioms case_0267
theorem case_0268 : let xs := diceAtoms 3 6; valid 3 xs ∧ total xs = 9 ∧ categoryMasses 3 xs = [1, 2, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 8 ∧ mass 0 xs * 9 = total xs * 1 ∧ Nat.gcd 1 9 = 1 ∧ mass 1 xs * 9 = total xs * 2 ∧ Nat.gcd 2 9 = 1 ∧ mass 2 xs * 3 = total xs * 2 ∧ Nat.gcd 2 3 = 1 ∧ other 0 xs * 9 = total xs * 8 ∧ total xs = 3 * 3 := by decide
#print axioms case_0268
theorem case_0269 : let xs := diceAtoms 6 7; valid 3 xs ∧ total xs = 36 ∧ categoryMasses 3 xs = [21, 5, 10] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 15 ∧ mass 0 xs * 12 = total xs * 7 ∧ Nat.gcd 7 12 = 1 ∧ mass 1 xs * 36 = total xs * 5 ∧ Nat.gcd 5 36 = 1 ∧ mass 2 xs * 18 = total xs * 5 ∧ Nat.gcd 5 18 = 1 ∧ other 0 xs * 12 = total xs * 5 ∧ total xs = 6 * 6 := by decide
#print axioms case_0269
theorem case_0270 : let xs := diceAtoms 8 16; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [1, 2, 61] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 63 ∧ mass 0 xs * 64 = total xs * 1 ∧ Nat.gcd 1 64 = 1 ∧ mass 1 xs * 32 = total xs * 1 ∧ Nat.gcd 1 32 = 1 ∧ mass 2 xs * 64 = total xs * 61 ∧ Nat.gcd 61 64 = 1 ∧ other 0 xs * 64 = total xs * 63 ∧ total xs = 8 * 8 := by decide
#print axioms case_0270
theorem case_0271 : let xs := diceAtoms 5 10; valid 3 xs ∧ total xs = 25 ∧ categoryMasses 3 xs = [1, 2, 22] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 24 ∧ mass 0 xs * 25 = total xs * 1 ∧ Nat.gcd 1 25 = 1 ∧ mass 1 xs * 25 = total xs * 2 ∧ Nat.gcd 2 25 = 1 ∧ mass 2 xs * 25 = total xs * 22 ∧ Nat.gcd 22 25 = 1 ∧ other 0 xs * 25 = total xs * 24 ∧ total xs = 5 * 5 := by decide
#print axioms case_0271
theorem case_0272 : let xs := diceAtoms 4 5; valid 3 xs ∧ total xs = 16 ∧ categoryMasses 3 xs = [10, 3, 3] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6 ∧ mass 0 xs * 8 = total xs * 5 ∧ Nat.gcd 5 8 = 1 ∧ mass 1 xs * 16 = total xs * 3 ∧ Nat.gcd 3 16 = 1 ∧ mass 2 xs * 16 = total xs * 3 ∧ Nat.gcd 3 16 = 1 ∧ other 0 xs * 8 = total xs * 3 ∧ total xs = 4 * 4 := by decide
#print axioms case_0272
theorem case_0273 : let xs := diceAtoms 9 14; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [15, 6, 60] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 66 ∧ mass 0 xs * 27 = total xs * 5 ∧ Nat.gcd 5 27 = 1 ∧ mass 1 xs * 27 = total xs * 2 ∧ Nat.gcd 2 27 = 1 ∧ mass 2 xs * 27 = total xs * 20 ∧ Nat.gcd 20 27 = 1 ∧ other 0 xs * 27 = total xs * 22 ∧ total xs = 9 * 9 := by decide
#print axioms case_0273
theorem case_0274 : let xs := diceAtoms 11 4; valid 3 xs ∧ total xs = 121 ∧ categoryMasses 3 xs = [118, 2, 1] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3 ∧ mass 0 xs * 121 = total xs * 118 ∧ Nat.gcd 118 121 = 1 ∧ mass 1 xs * 121 = total xs * 2 ∧ Nat.gcd 2 121 = 1 ∧ mass 2 xs * 121 = total xs * 1 ∧ Nat.gcd 1 121 = 1 ∧ other 0 xs * 121 = total xs * 3 ∧ total xs = 11 * 11 := by decide
#print axioms case_0274
theorem case_0275 : let xs := diceAtoms 9 7; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [66, 5, 10] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 15 ∧ mass 0 xs * 27 = total xs * 22 ∧ Nat.gcd 22 27 = 1 ∧ mass 1 xs * 81 = total xs * 5 ∧ Nat.gcd 5 81 = 1 ∧ mass 2 xs * 81 = total xs * 10 ∧ Nat.gcd 10 81 = 1 ∧ other 0 xs * 27 = total xs * 5 ∧ total xs = 9 * 9 := by decide
#print axioms case_0275
theorem case_0276 : let xs := diceAtoms 5 7; valid 3 xs ∧ total xs = 25 ∧ categoryMasses 3 xs = [10, 5, 10] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 15 ∧ mass 0 xs * 5 = total xs * 2 ∧ Nat.gcd 2 5 = 1 ∧ mass 1 xs * 5 = total xs * 1 ∧ Nat.gcd 1 5 = 1 ∧ mass 2 xs * 5 = total xs * 2 ∧ Nat.gcd 2 5 = 1 ∧ other 0 xs * 5 = total xs * 3 ∧ total xs = 5 * 5 := by decide
#print axioms case_0276
theorem case_0277 : let xs := diceAtoms 11 20; valid 3 xs ∧ total xs = 121 ∧ categoryMasses 3 xs = [6, 4, 111] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 115 ∧ mass 0 xs * 121 = total xs * 6 ∧ Nat.gcd 6 121 = 1 ∧ mass 1 xs * 121 = total xs * 4 ∧ Nat.gcd 4 121 = 1 ∧ mass 2 xs * 121 = total xs * 111 ∧ Nat.gcd 111 121 = 1 ∧ other 0 xs * 121 = total xs * 115 ∧ total xs = 11 * 11 := by decide
#print axioms case_0277
theorem case_0278 : let xs := diceAtoms 6 6; valid 3 xs ∧ total xs = 36 ∧ categoryMasses 3 xs = [26, 4, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 18 = total xs * 13 ∧ Nat.gcd 13 18 = 1 ∧ mass 1 xs * 9 = total xs * 1 ∧ Nat.gcd 1 9 = 1 ∧ mass 2 xs * 6 = total xs * 1 ∧ Nat.gcd 1 6 = 1 ∧ other 0 xs * 18 = total xs * 5 ∧ total xs = 6 * 6 := by decide
#print axioms case_0278
theorem case_0279 : let xs := diceAtoms 5 11; valid 3 xs ∧ total xs = 25 ∧ categoryMasses 3 xs = [0, 1, 24] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 25 ∧ mass 0 xs * 1 = total xs * 0 ∧ Nat.gcd 0 1 = 1 ∧ mass 1 xs * 25 = total xs * 1 ∧ Nat.gcd 1 25 = 1 ∧ mass 2 xs * 25 = total xs * 24 ∧ Nat.gcd 24 25 = 1 ∧ other 0 xs * 1 = total xs * 1 ∧ total xs = 5 * 5 := by decide
#print axioms case_0279
theorem case_0280 : let xs := diceAtoms 9 17; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [3, 3, 75] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 78 ∧ mass 0 xs * 27 = total xs * 1 ∧ Nat.gcd 1 27 = 1 ∧ mass 1 xs * 27 = total xs * 1 ∧ Nat.gcd 1 27 = 1 ∧ mass 2 xs * 27 = total xs * 25 ∧ Nat.gcd 25 27 = 1 ∧ other 0 xs * 27 = total xs * 26 ∧ total xs = 9 * 9 := by decide
#print axioms case_0280
theorem case_0281 : let xs := diceAtoms 7 14; valid 3 xs ∧ total xs = 49 ∧ categoryMasses 3 xs = [1, 2, 46] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 48 ∧ mass 0 xs * 49 = total xs * 1 ∧ Nat.gcd 1 49 = 1 ∧ mass 1 xs * 49 = total xs * 2 ∧ Nat.gcd 2 49 = 1 ∧ mass 2 xs * 49 = total xs * 46 ∧ Nat.gcd 46 49 = 1 ∧ other 0 xs * 49 = total xs * 48 ∧ total xs = 7 * 7 := by decide
#print axioms case_0281
theorem case_0282 : let xs := diceAtoms 11 6; valid 3 xs ∧ total xs = 121 ∧ categoryMasses 3 xs = [111, 4, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 121 = total xs * 111 ∧ Nat.gcd 111 121 = 1 ∧ mass 1 xs * 121 = total xs * 4 ∧ Nat.gcd 4 121 = 1 ∧ mass 2 xs * 121 = total xs * 6 ∧ Nat.gcd 6 121 = 1 ∧ other 0 xs * 121 = total xs * 10 ∧ total xs = 11 * 11 := by decide
#print axioms case_0282
theorem case_0283 : let xs := diceAtoms 9 8; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [60, 6, 15] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 21 ∧ mass 0 xs * 27 = total xs * 20 ∧ Nat.gcd 20 27 = 1 ∧ mass 1 xs * 27 = total xs * 2 ∧ Nat.gcd 2 27 = 1 ∧ mass 2 xs * 27 = total xs * 5 ∧ Nat.gcd 5 27 = 1 ∧ other 0 xs * 27 = total xs * 7 ∧ total xs = 9 * 9 := by decide
#print axioms case_0283
theorem case_0284 : let xs := diceAtoms 10 17; valid 3 xs ∧ total xs = 100 ∧ categoryMasses 3 xs = [10, 5, 85] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 90 ∧ mass 0 xs * 10 = total xs * 1 ∧ Nat.gcd 1 10 = 1 ∧ mass 1 xs * 20 = total xs * 1 ∧ Nat.gcd 1 20 = 1 ∧ mass 2 xs * 20 = total xs * 17 ∧ Nat.gcd 17 20 = 1 ∧ other 0 xs * 10 = total xs * 9 ∧ total xs = 10 * 10 := by decide
#print axioms case_0284
theorem case_0285 : let xs := diceAtoms 6 8; valid 3 xs ∧ total xs = 36 ∧ categoryMasses 3 xs = [15, 6, 15] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 21 ∧ mass 0 xs * 12 = total xs * 5 ∧ Nat.gcd 5 12 = 1 ∧ mass 1 xs * 6 = total xs * 1 ∧ Nat.gcd 1 6 = 1 ∧ mass 2 xs * 12 = total xs * 5 ∧ Nat.gcd 5 12 = 1 ∧ other 0 xs * 12 = total xs * 7 ∧ total xs = 6 * 6 := by decide
#print axioms case_0285
theorem case_0286 : let xs := diceAtoms 6 12; valid 3 xs ∧ total xs = 36 ∧ categoryMasses 3 xs = [1, 2, 33] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 35 ∧ mass 0 xs * 36 = total xs * 1 ∧ Nat.gcd 1 36 = 1 ∧ mass 1 xs * 18 = total xs * 1 ∧ Nat.gcd 1 18 = 1 ∧ mass 2 xs * 12 = total xs * 11 ∧ Nat.gcd 11 12 = 1 ∧ other 0 xs * 36 = total xs * 35 ∧ total xs = 6 * 6 := by decide
#print axioms case_0286
theorem case_0287 : let xs := diceAtoms 10 5; valid 3 xs ∧ total xs = 100 ∧ categoryMasses 3 xs = [94, 3, 3] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6 ∧ mass 0 xs * 50 = total xs * 47 ∧ Nat.gcd 47 50 = 1 ∧ mass 1 xs * 100 = total xs * 3 ∧ Nat.gcd 3 100 = 1 ∧ mass 2 xs * 100 = total xs * 3 ∧ Nat.gcd 3 100 = 1 ∧ other 0 xs * 50 = total xs * 3 ∧ total xs = 10 * 10 := by decide
#print axioms case_0287
theorem case_0288 : let xs := diceAtoms 8 15; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [3, 3, 58] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 61 ∧ mass 0 xs * 64 = total xs * 3 ∧ Nat.gcd 3 64 = 1 ∧ mass 1 xs * 64 = total xs * 3 ∧ Nat.gcd 3 64 = 1 ∧ mass 2 xs * 32 = total xs * 29 ∧ Nat.gcd 29 32 = 1 ∧ other 0 xs * 64 = total xs * 61 ∧ total xs = 8 * 8 := by decide
#print axioms case_0288
theorem case_0289 : let xs := diceAtoms 12 5; valid 3 xs ∧ total xs = 144 ∧ categoryMasses 3 xs = [138, 3, 3] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6 ∧ mass 0 xs * 24 = total xs * 23 ∧ Nat.gcd 23 24 = 1 ∧ mass 1 xs * 48 = total xs * 1 ∧ Nat.gcd 1 48 = 1 ∧ mass 2 xs * 48 = total xs * 1 ∧ Nat.gcd 1 48 = 1 ∧ other 0 xs * 24 = total xs * 1 ∧ total xs = 12 * 12 := by decide
#print axioms case_0289
theorem case_0290 : let xs := diceAtoms 8 14; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [6, 4, 54] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 58 ∧ mass 0 xs * 32 = total xs * 3 ∧ Nat.gcd 3 32 = 1 ∧ mass 1 xs * 16 = total xs * 1 ∧ Nat.gcd 1 16 = 1 ∧ mass 2 xs * 32 = total xs * 27 ∧ Nat.gcd 27 32 = 1 ∧ other 0 xs * 32 = total xs * 29 ∧ total xs = 8 * 8 := by decide
#print axioms case_0290
theorem case_0291 : let xs := diceAtoms 8 4; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [61, 2, 1] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3 ∧ mass 0 xs * 64 = total xs * 61 ∧ Nat.gcd 61 64 = 1 ∧ mass 1 xs * 32 = total xs * 1 ∧ Nat.gcd 1 32 = 1 ∧ mass 2 xs * 64 = total xs * 1 ∧ Nat.gcd 1 64 = 1 ∧ other 0 xs * 64 = total xs * 3 ∧ total xs = 8 * 8 := by decide
#print axioms case_0291
theorem case_0292 : let xs := diceAtoms 4 4; valid 3 xs ∧ total xs = 16 ∧ categoryMasses 3 xs = [13, 2, 1] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 3 ∧ mass 0 xs * 16 = total xs * 13 ∧ Nat.gcd 13 16 = 1 ∧ mass 1 xs * 8 = total xs * 1 ∧ Nat.gcd 1 8 = 1 ∧ mass 2 xs * 16 = total xs * 1 ∧ Nat.gcd 1 16 = 1 ∧ other 0 xs * 16 = total xs * 3 ∧ total xs = 4 * 4 := by decide
#print axioms case_0292
theorem case_0293 : let xs := diceAtoms 8 11; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [21, 7, 36] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 43 ∧ mass 0 xs * 64 = total xs * 21 ∧ Nat.gcd 21 64 = 1 ∧ mass 1 xs * 64 = total xs * 7 ∧ Nat.gcd 7 64 = 1 ∧ mass 2 xs * 16 = total xs * 9 ∧ Nat.gcd 9 16 = 1 ∧ other 0 xs * 64 = total xs * 43 ∧ total xs = 8 * 8 := by decide
#print axioms case_0293
theorem case_0294 : let xs := diceAtoms 9 5; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [75, 3, 3] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 6 ∧ mass 0 xs * 27 = total xs * 25 ∧ Nat.gcd 25 27 = 1 ∧ mass 1 xs * 27 = total xs * 1 ∧ Nat.gcd 1 27 = 1 ∧ mass 2 xs * 27 = total xs * 1 ∧ Nat.gcd 1 27 = 1 ∧ other 0 xs * 27 = total xs * 2 ∧ total xs = 9 * 9 := by decide
#print axioms case_0294
theorem case_0295 : let xs := diceAtoms 7 12; valid 3 xs ∧ total xs = 49 ∧ categoryMasses 3 xs = [6, 4, 39] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 43 ∧ mass 0 xs * 49 = total xs * 6 ∧ Nat.gcd 6 49 = 1 ∧ mass 1 xs * 49 = total xs * 4 ∧ Nat.gcd 4 49 = 1 ∧ mass 2 xs * 49 = total xs * 39 ∧ Nat.gcd 39 49 = 1 ∧ other 0 xs * 49 = total xs * 43 ∧ total xs = 7 * 7 := by decide
#print axioms case_0295
theorem case_0296 : let xs := diceAtoms 8 6; valid 3 xs ∧ total xs = 64 ∧ categoryMasses 3 xs = [54, 4, 6] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 32 = total xs * 27 ∧ Nat.gcd 27 32 = 1 ∧ mass 1 xs * 16 = total xs * 1 ∧ Nat.gcd 1 16 = 1 ∧ mass 2 xs * 32 = total xs * 3 ∧ Nat.gcd 3 32 = 1 ∧ other 0 xs * 32 = total xs * 5 ∧ total xs = 8 * 8 := by decide
#print axioms case_0296
theorem case_0297 : let xs := diceAtoms 12 12; valid 3 xs ∧ total xs = 144 ∧ categoryMasses 3 xs = [89, 10, 45] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 55 ∧ mass 0 xs * 144 = total xs * 89 ∧ Nat.gcd 89 144 = 1 ∧ mass 1 xs * 72 = total xs * 5 ∧ Nat.gcd 5 72 = 1 ∧ mass 2 xs * 16 = total xs * 5 ∧ Nat.gcd 5 16 = 1 ∧ other 0 xs * 144 = total xs * 55 ∧ total xs = 12 * 12 := by decide
#print axioms case_0297
theorem case_0298 : let xs := diceAtoms 9 9; valid 3 xs ∧ total xs = 81 ∧ categoryMasses 3 xs = [53, 7, 21] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 28 ∧ mass 0 xs * 81 = total xs * 53 ∧ Nat.gcd 53 81 = 1 ∧ mass 1 xs * 81 = total xs * 7 ∧ Nat.gcd 7 81 = 1 ∧ mass 2 xs * 27 = total xs * 7 ∧ Nat.gcd 7 27 = 1 ∧ other 0 xs * 81 = total xs * 28 ∧ total xs = 9 * 9 := by decide
#print axioms case_0298
theorem case_0299 : let xs := diceAtoms 10 20; valid 3 xs ∧ total xs = 100 ∧ categoryMasses 3 xs = [1, 2, 97] ∧ (categoryMasses 3 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 99 ∧ mass 0 xs * 100 = total xs * 1 ∧ Nat.gcd 1 100 = 1 ∧ mass 1 xs * 50 = total xs * 1 ∧ Nat.gcd 1 50 = 1 ∧ mass 2 xs * 100 = total xs * 97 ∧ Nat.gcd 97 100 = 1 ∧ other 0 xs * 100 = total xs * 99 ∧ total xs = 10 * 10 := by decide
#print axioms case_0299
theorem case_0300 : let xs := conditionalAtoms [⟨0,447,0⟩, ⟨1,670,1⟩, ⟨2,29,2⟩, ⟨3,185,3⟩]; valid 2 xs ∧ total xs = 1117 ∧ categoryMasses 2 xs = [447, 670] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 670 ∧ mass 0 xs * 1117 = total xs * 447 ∧ Nat.gcd 447 1117 = 1 ∧ mass 1 xs * 1117 = total xs * 670 ∧ Nat.gcd 670 1117 = 1 ∧ other 0 xs * 1117 = total xs * 670 ∧ total xs = 447 + 670 := by decide
#print axioms case_0300
theorem case_0301 : let xs := conditionalAtoms [⟨0,626,0⟩, ⟨1,2,1⟩, ⟨2,412,2⟩, ⟨3,914,3⟩]; valid 2 xs ∧ total xs = 628 ∧ categoryMasses 2 xs = [626, 2] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 2 ∧ mass 0 xs * 314 = total xs * 313 ∧ Nat.gcd 313 314 = 1 ∧ mass 1 xs * 314 = total xs * 1 ∧ Nat.gcd 1 314 = 1 ∧ other 0 xs * 314 = total xs * 1 ∧ total xs = 626 + 2 := by decide
#print axioms case_0301
theorem case_0302 : let xs := conditionalAtoms [⟨0,686,0⟩, ⟨1,644,1⟩, ⟨2,666,2⟩, ⟨3,272,3⟩]; valid 2 xs ∧ total xs = 1330 ∧ categoryMasses 2 xs = [686, 644] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 644 ∧ mass 0 xs * 95 = total xs * 49 ∧ Nat.gcd 49 95 = 1 ∧ mass 1 xs * 95 = total xs * 46 ∧ Nat.gcd 46 95 = 1 ∧ other 0 xs * 95 = total xs * 46 ∧ total xs = 686 + 644 := by decide
#print axioms case_0302
theorem case_0303 : let xs := conditionalAtoms [⟨0,843,0⟩, ⟨1,183,1⟩, ⟨2,497,2⟩, ⟨3,113,3⟩]; valid 2 xs ∧ total xs = 1026 ∧ categoryMasses 2 xs = [843, 183] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 183 ∧ mass 0 xs * 342 = total xs * 281 ∧ Nat.gcd 281 342 = 1 ∧ mass 1 xs * 342 = total xs * 61 ∧ Nat.gcd 61 342 = 1 ∧ other 0 xs * 342 = total xs * 61 ∧ total xs = 843 + 183 := by decide
#print axioms case_0303
theorem case_0304 : let xs := conditionalAtoms [⟨0,985,0⟩, ⟨1,280,1⟩, ⟨2,376,2⟩, ⟨3,400,3⟩]; valid 2 xs ∧ total xs = 1265 ∧ categoryMasses 2 xs = [985, 280] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 280 ∧ mass 0 xs * 253 = total xs * 197 ∧ Nat.gcd 197 253 = 1 ∧ mass 1 xs * 253 = total xs * 56 ∧ Nat.gcd 56 253 = 1 ∧ other 0 xs * 253 = total xs * 56 ∧ total xs = 985 + 280 := by decide
#print axioms case_0304
theorem case_0305 : let xs := conditionalAtoms [⟨0,462,0⟩, ⟨1,85,1⟩, ⟨2,464,2⟩, ⟨3,93,3⟩]; valid 2 xs ∧ total xs = 547 ∧ categoryMasses 2 xs = [462, 85] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 85 ∧ mass 0 xs * 547 = total xs * 462 ∧ Nat.gcd 462 547 = 1 ∧ mass 1 xs * 547 = total xs * 85 ∧ Nat.gcd 85 547 = 1 ∧ other 0 xs * 547 = total xs * 85 ∧ total xs = 462 + 85 := by decide
#print axioms case_0305
theorem case_0306 : let xs := conditionalAtoms [⟨0,646,0⟩, ⟨1,54,1⟩, ⟨2,969,2⟩, ⟨3,418,3⟩]; valid 2 xs ∧ total xs = 700 ∧ categoryMasses 2 xs = [646, 54] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 54 ∧ mass 0 xs * 350 = total xs * 323 ∧ Nat.gcd 323 350 = 1 ∧ mass 1 xs * 350 = total xs * 27 ∧ Nat.gcd 27 350 = 1 ∧ other 0 xs * 350 = total xs * 27 ∧ total xs = 646 + 54 := by decide
#print axioms case_0306
theorem case_0307 : let xs := conditionalAtoms [⟨0,35,0⟩, ⟨1,542,1⟩, ⟨2,899,2⟩, ⟨3,539,3⟩]; valid 2 xs ∧ total xs = 577 ∧ categoryMasses 2 xs = [35, 542] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 542 ∧ mass 0 xs * 577 = total xs * 35 ∧ Nat.gcd 35 577 = 1 ∧ mass 1 xs * 577 = total xs * 542 ∧ Nat.gcd 542 577 = 1 ∧ other 0 xs * 577 = total xs * 542 ∧ total xs = 35 + 542 := by decide
#print axioms case_0307
theorem case_0308 : let xs := conditionalAtoms [⟨0,301,0⟩, ⟨1,557,1⟩, ⟨2,277,2⟩, ⟨3,864,3⟩]; valid 2 xs ∧ total xs = 858 ∧ categoryMasses 2 xs = [301, 557] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 557 ∧ mass 0 xs * 858 = total xs * 301 ∧ Nat.gcd 301 858 = 1 ∧ mass 1 xs * 858 = total xs * 557 ∧ Nat.gcd 557 858 = 1 ∧ other 0 xs * 858 = total xs * 557 ∧ total xs = 301 + 557 := by decide
#print axioms case_0308
theorem case_0309 : let xs := conditionalAtoms [⟨0,748,0⟩, ⟨1,665,1⟩, ⟨2,798,2⟩, ⟨3,505,3⟩]; valid 2 xs ∧ total xs = 1413 ∧ categoryMasses 2 xs = [748, 665] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 665 ∧ mass 0 xs * 1413 = total xs * 748 ∧ Nat.gcd 748 1413 = 1 ∧ mass 1 xs * 1413 = total xs * 665 ∧ Nat.gcd 665 1413 = 1 ∧ other 0 xs * 1413 = total xs * 665 ∧ total xs = 748 + 665 := by decide
#print axioms case_0309
theorem case_0310 : let xs := conditionalAtoms [⟨0,221,0⟩, ⟨1,714,1⟩, ⟨2,435,2⟩, ⟨3,563,3⟩]; valid 2 xs ∧ total xs = 935 ∧ categoryMasses 2 xs = [221, 714] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 714 ∧ mass 0 xs * 55 = total xs * 13 ∧ Nat.gcd 13 55 = 1 ∧ mass 1 xs * 55 = total xs * 42 ∧ Nat.gcd 42 55 = 1 ∧ other 0 xs * 55 = total xs * 42 ∧ total xs = 221 + 714 := by decide
#print axioms case_0310
theorem case_0311 : let xs := conditionalAtoms [⟨0,469,0⟩, ⟨1,131,1⟩, ⟨2,359,2⟩, ⟨3,450,3⟩]; valid 2 xs ∧ total xs = 600 ∧ categoryMasses 2 xs = [469, 131] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 131 ∧ mass 0 xs * 600 = total xs * 469 ∧ Nat.gcd 469 600 = 1 ∧ mass 1 xs * 600 = total xs * 131 ∧ Nat.gcd 131 600 = 1 ∧ other 0 xs * 600 = total xs * 131 ∧ total xs = 469 + 131 := by decide
#print axioms case_0311
theorem case_0312 : let xs := conditionalAtoms [⟨0,539,0⟩, ⟨1,190,1⟩, ⟨2,873,2⟩, ⟨3,519,3⟩]; valid 2 xs ∧ total xs = 729 ∧ categoryMasses 2 xs = [539, 190] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 190 ∧ mass 0 xs * 729 = total xs * 539 ∧ Nat.gcd 539 729 = 1 ∧ mass 1 xs * 729 = total xs * 190 ∧ Nat.gcd 190 729 = 1 ∧ other 0 xs * 729 = total xs * 190 ∧ total xs = 539 + 190 := by decide
#print axioms case_0312
theorem case_0313 : let xs := conditionalAtoms [⟨0,157,0⟩, ⟨1,196,1⟩, ⟨2,413,2⟩, ⟨3,524,3⟩]; valid 2 xs ∧ total xs = 353 ∧ categoryMasses 2 xs = [157, 196] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 196 ∧ mass 0 xs * 353 = total xs * 157 ∧ Nat.gcd 157 353 = 1 ∧ mass 1 xs * 353 = total xs * 196 ∧ Nat.gcd 196 353 = 1 ∧ other 0 xs * 353 = total xs * 196 ∧ total xs = 157 + 196 := by decide
#print axioms case_0313
theorem case_0314 : let xs := conditionalAtoms [⟨0,548,0⟩, ⟨1,157,1⟩, ⟨2,950,2⟩, ⟨3,448,3⟩]; valid 2 xs ∧ total xs = 705 ∧ categoryMasses 2 xs = [548, 157] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 157 ∧ mass 0 xs * 705 = total xs * 548 ∧ Nat.gcd 548 705 = 1 ∧ mass 1 xs * 705 = total xs * 157 ∧ Nat.gcd 157 705 = 1 ∧ other 0 xs * 705 = total xs * 157 ∧ total xs = 548 + 157 := by decide
#print axioms case_0314
theorem case_0315 : let xs := conditionalAtoms [⟨0,252,0⟩, ⟨1,66,1⟩, ⟨2,179,2⟩, ⟨3,978,3⟩]; valid 2 xs ∧ total xs = 318 ∧ categoryMasses 2 xs = [252, 66] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 66 ∧ mass 0 xs * 53 = total xs * 42 ∧ Nat.gcd 42 53 = 1 ∧ mass 1 xs * 53 = total xs * 11 ∧ Nat.gcd 11 53 = 1 ∧ other 0 xs * 53 = total xs * 11 ∧ total xs = 252 + 66 := by decide
#print axioms case_0315
theorem case_0316 : let xs := conditionalAtoms [⟨0,180,0⟩, ⟨1,212,1⟩, ⟨2,796,2⟩, ⟨3,948,3⟩]; valid 2 xs ∧ total xs = 392 ∧ categoryMasses 2 xs = [180, 212] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 212 ∧ mass 0 xs * 98 = total xs * 45 ∧ Nat.gcd 45 98 = 1 ∧ mass 1 xs * 98 = total xs * 53 ∧ Nat.gcd 53 98 = 1 ∧ other 0 xs * 98 = total xs * 53 ∧ total xs = 180 + 212 := by decide
#print axioms case_0316
theorem case_0317 : let xs := conditionalAtoms [⟨0,524,0⟩, ⟨1,517,1⟩, ⟨2,793,2⟩, ⟨3,965,3⟩]; valid 2 xs ∧ total xs = 1041 ∧ categoryMasses 2 xs = [524, 517] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 517 ∧ mass 0 xs * 1041 = total xs * 524 ∧ Nat.gcd 524 1041 = 1 ∧ mass 1 xs * 1041 = total xs * 517 ∧ Nat.gcd 517 1041 = 1 ∧ other 0 xs * 1041 = total xs * 517 ∧ total xs = 524 + 517 := by decide
#print axioms case_0317
theorem case_0318 : let xs := conditionalAtoms [⟨0,694,0⟩, ⟨1,731,1⟩, ⟨2,736,2⟩, ⟨3,757,3⟩]; valid 2 xs ∧ total xs = 1425 ∧ categoryMasses 2 xs = [694, 731] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 731 ∧ mass 0 xs * 1425 = total xs * 694 ∧ Nat.gcd 694 1425 = 1 ∧ mass 1 xs * 1425 = total xs * 731 ∧ Nat.gcd 731 1425 = 1 ∧ other 0 xs * 1425 = total xs * 731 ∧ total xs = 694 + 731 := by decide
#print axioms case_0318
theorem case_0319 : let xs := conditionalAtoms [⟨0,48,0⟩, ⟨1,305,1⟩, ⟨2,733,2⟩, ⟨3,594,3⟩]; valid 2 xs ∧ total xs = 353 ∧ categoryMasses 2 xs = [48, 305] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 305 ∧ mass 0 xs * 353 = total xs * 48 ∧ Nat.gcd 48 353 = 1 ∧ mass 1 xs * 353 = total xs * 305 ∧ Nat.gcd 305 353 = 1 ∧ other 0 xs * 353 = total xs * 305 ∧ total xs = 48 + 305 := by decide
#print axioms case_0319
theorem case_0320 : let xs := conditionalAtoms [⟨0,647,0⟩, ⟨1,963,1⟩, ⟨2,234,2⟩, ⟨3,984,3⟩]; valid 2 xs ∧ total xs = 1610 ∧ categoryMasses 2 xs = [647, 963] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 963 ∧ mass 0 xs * 1610 = total xs * 647 ∧ Nat.gcd 647 1610 = 1 ∧ mass 1 xs * 1610 = total xs * 963 ∧ Nat.gcd 963 1610 = 1 ∧ other 0 xs * 1610 = total xs * 963 ∧ total xs = 647 + 963 := by decide
#print axioms case_0320
theorem case_0321 : let xs := conditionalAtoms [⟨0,809,0⟩, ⟨1,971,1⟩, ⟨2,69,2⟩, ⟨3,179,3⟩]; valid 2 xs ∧ total xs = 1780 ∧ categoryMasses 2 xs = [809, 971] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 971 ∧ mass 0 xs * 1780 = total xs * 809 ∧ Nat.gcd 809 1780 = 1 ∧ mass 1 xs * 1780 = total xs * 971 ∧ Nat.gcd 971 1780 = 1 ∧ other 0 xs * 1780 = total xs * 971 ∧ total xs = 809 + 971 := by decide
#print axioms case_0321
theorem case_0322 : let xs := conditionalAtoms [⟨0,378,0⟩, ⟨1,781,1⟩, ⟨2,357,2⟩, ⟨3,233,3⟩]; valid 2 xs ∧ total xs = 1159 ∧ categoryMasses 2 xs = [378, 781] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 781 ∧ mass 0 xs * 1159 = total xs * 378 ∧ Nat.gcd 378 1159 = 1 ∧ mass 1 xs * 1159 = total xs * 781 ∧ Nat.gcd 781 1159 = 1 ∧ other 0 xs * 1159 = total xs * 781 ∧ total xs = 378 + 781 := by decide
#print axioms case_0322
theorem case_0323 : let xs := conditionalAtoms [⟨0,792,0⟩, ⟨1,962,1⟩, ⟨2,66,2⟩, ⟨3,628,3⟩]; valid 2 xs ∧ total xs = 1754 ∧ categoryMasses 2 xs = [792, 962] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 962 ∧ mass 0 xs * 877 = total xs * 396 ∧ Nat.gcd 396 877 = 1 ∧ mass 1 xs * 877 = total xs * 481 ∧ Nat.gcd 481 877 = 1 ∧ other 0 xs * 877 = total xs * 481 ∧ total xs = 792 + 962 := by decide
#print axioms case_0323
theorem case_0324 : let xs := conditionalAtoms [⟨0,958,0⟩, ⟨1,549,1⟩, ⟨2,672,2⟩, ⟨3,724,3⟩]; valid 2 xs ∧ total xs = 1507 ∧ categoryMasses 2 xs = [958, 549] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 549 ∧ mass 0 xs * 1507 = total xs * 958 ∧ Nat.gcd 958 1507 = 1 ∧ mass 1 xs * 1507 = total xs * 549 ∧ Nat.gcd 549 1507 = 1 ∧ other 0 xs * 1507 = total xs * 549 ∧ total xs = 958 + 549 := by decide
#print axioms case_0324
theorem case_0325 : let xs := conditionalAtoms [⟨0,201,0⟩, ⟨1,163,1⟩, ⟨2,678,2⟩, ⟨3,627,3⟩]; valid 2 xs ∧ total xs = 364 ∧ categoryMasses 2 xs = [201, 163] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 163 ∧ mass 0 xs * 364 = total xs * 201 ∧ Nat.gcd 201 364 = 1 ∧ mass 1 xs * 364 = total xs * 163 ∧ Nat.gcd 163 364 = 1 ∧ other 0 xs * 364 = total xs * 163 ∧ total xs = 201 + 163 := by decide
#print axioms case_0325
theorem case_0326 : let xs := conditionalAtoms [⟨0,355,0⟩, ⟨1,237,1⟩, ⟨2,898,2⟩, ⟨3,934,3⟩]; valid 2 xs ∧ total xs = 592 ∧ categoryMasses 2 xs = [355, 237] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 237 ∧ mass 0 xs * 592 = total xs * 355 ∧ Nat.gcd 355 592 = 1 ∧ mass 1 xs * 592 = total xs * 237 ∧ Nat.gcd 237 592 = 1 ∧ other 0 xs * 592 = total xs * 237 ∧ total xs = 355 + 237 := by decide
#print axioms case_0326
theorem case_0327 : let xs := conditionalAtoms [⟨0,344,0⟩, ⟨1,68,1⟩, ⟨2,742,2⟩, ⟨3,661,3⟩]; valid 2 xs ∧ total xs = 412 ∧ categoryMasses 2 xs = [344, 68] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 68 ∧ mass 0 xs * 103 = total xs * 86 ∧ Nat.gcd 86 103 = 1 ∧ mass 1 xs * 103 = total xs * 17 ∧ Nat.gcd 17 103 = 1 ∧ other 0 xs * 103 = total xs * 17 ∧ total xs = 344 + 68 := by decide
#print axioms case_0327
theorem case_0328 : let xs := conditionalAtoms [⟨0,709,0⟩, ⟨1,916,1⟩, ⟨2,637,2⟩, ⟨3,281,3⟩]; valid 2 xs ∧ total xs = 1625 ∧ categoryMasses 2 xs = [709, 916] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 916 ∧ mass 0 xs * 1625 = total xs * 709 ∧ Nat.gcd 709 1625 = 1 ∧ mass 1 xs * 1625 = total xs * 916 ∧ Nat.gcd 916 1625 = 1 ∧ other 0 xs * 1625 = total xs * 916 ∧ total xs = 709 + 916 := by decide
#print axioms case_0328
theorem case_0329 : let xs := conditionalAtoms [⟨0,473,0⟩, ⟨1,365,1⟩, ⟨2,360,2⟩, ⟨3,704,3⟩]; valid 2 xs ∧ total xs = 838 ∧ categoryMasses 2 xs = [473, 365] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 365 ∧ mass 0 xs * 838 = total xs * 473 ∧ Nat.gcd 473 838 = 1 ∧ mass 1 xs * 838 = total xs * 365 ∧ Nat.gcd 365 838 = 1 ∧ other 0 xs * 838 = total xs * 365 ∧ total xs = 473 + 365 := by decide
#print axioms case_0329
theorem case_0330 : let xs := conditionalAtoms [⟨0,299,0⟩, ⟨1,654,1⟩, ⟨2,317,2⟩, ⟨3,303,3⟩]; valid 2 xs ∧ total xs = 953 ∧ categoryMasses 2 xs = [299, 654] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 654 ∧ mass 0 xs * 953 = total xs * 299 ∧ Nat.gcd 299 953 = 1 ∧ mass 1 xs * 953 = total xs * 654 ∧ Nat.gcd 654 953 = 1 ∧ other 0 xs * 953 = total xs * 654 ∧ total xs = 299 + 654 := by decide
#print axioms case_0330
theorem case_0331 : let xs := conditionalAtoms [⟨0,205,0⟩, ⟨1,717,1⟩, ⟨2,324,2⟩, ⟨3,780,3⟩]; valid 2 xs ∧ total xs = 922 ∧ categoryMasses 2 xs = [205, 717] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 717 ∧ mass 0 xs * 922 = total xs * 205 ∧ Nat.gcd 205 922 = 1 ∧ mass 1 xs * 922 = total xs * 717 ∧ Nat.gcd 717 922 = 1 ∧ other 0 xs * 922 = total xs * 717 ∧ total xs = 205 + 717 := by decide
#print axioms case_0331
theorem case_0332 : let xs := conditionalAtoms [⟨0,721,0⟩, ⟨1,562,1⟩, ⟨2,39,2⟩, ⟨3,274,3⟩]; valid 2 xs ∧ total xs = 1283 ∧ categoryMasses 2 xs = [721, 562] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 562 ∧ mass 0 xs * 1283 = total xs * 721 ∧ Nat.gcd 721 1283 = 1 ∧ mass 1 xs * 1283 = total xs * 562 ∧ Nat.gcd 562 1283 = 1 ∧ other 0 xs * 1283 = total xs * 562 ∧ total xs = 721 + 562 := by decide
#print axioms case_0332
theorem case_0333 : let xs := conditionalAtoms [⟨0,416,0⟩, ⟨1,983,1⟩, ⟨2,963,2⟩, ⟨3,74,3⟩]; valid 2 xs ∧ total xs = 1399 ∧ categoryMasses 2 xs = [416, 983] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 983 ∧ mass 0 xs * 1399 = total xs * 416 ∧ Nat.gcd 416 1399 = 1 ∧ mass 1 xs * 1399 = total xs * 983 ∧ Nat.gcd 983 1399 = 1 ∧ other 0 xs * 1399 = total xs * 983 ∧ total xs = 416 + 983 := by decide
#print axioms case_0333
theorem case_0334 : let xs := conditionalAtoms [⟨0,340,0⟩, ⟨1,835,1⟩, ⟨2,248,2⟩, ⟨3,534,3⟩]; valid 2 xs ∧ total xs = 1175 ∧ categoryMasses 2 xs = [340, 835] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 835 ∧ mass 0 xs * 235 = total xs * 68 ∧ Nat.gcd 68 235 = 1 ∧ mass 1 xs * 235 = total xs * 167 ∧ Nat.gcd 167 235 = 1 ∧ other 0 xs * 235 = total xs * 167 ∧ total xs = 340 + 835 := by decide
#print axioms case_0334
theorem case_0335 : let xs := conditionalAtoms [⟨0,293,0⟩, ⟨1,10,1⟩, ⟨2,421,2⟩, ⟨3,888,3⟩]; valid 2 xs ∧ total xs = 303 ∧ categoryMasses 2 xs = [293, 10] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 10 ∧ mass 0 xs * 303 = total xs * 293 ∧ Nat.gcd 293 303 = 1 ∧ mass 1 xs * 303 = total xs * 10 ∧ Nat.gcd 10 303 = 1 ∧ other 0 xs * 303 = total xs * 10 ∧ total xs = 293 + 10 := by decide
#print axioms case_0335
theorem case_0336 : let xs := conditionalAtoms [⟨0,669,0⟩, ⟨1,937,1⟩, ⟨2,31,2⟩, ⟨3,474,3⟩]; valid 2 xs ∧ total xs = 1606 ∧ categoryMasses 2 xs = [669, 937] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 937 ∧ mass 0 xs * 1606 = total xs * 669 ∧ Nat.gcd 669 1606 = 1 ∧ mass 1 xs * 1606 = total xs * 937 ∧ Nat.gcd 937 1606 = 1 ∧ other 0 xs * 1606 = total xs * 937 ∧ total xs = 669 + 937 := by decide
#print axioms case_0336
theorem case_0337 : let xs := conditionalAtoms [⟨0,756,0⟩, ⟨1,352,1⟩, ⟨2,629,2⟩, ⟨3,148,3⟩]; valid 2 xs ∧ total xs = 1108 ∧ categoryMasses 2 xs = [756, 352] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 352 ∧ mass 0 xs * 277 = total xs * 189 ∧ Nat.gcd 189 277 = 1 ∧ mass 1 xs * 277 = total xs * 88 ∧ Nat.gcd 88 277 = 1 ∧ other 0 xs * 277 = total xs * 88 ∧ total xs = 756 + 352 := by decide
#print axioms case_0337
theorem case_0338 : let xs := conditionalAtoms [⟨0,196,0⟩, ⟨1,923,1⟩, ⟨2,134,2⟩, ⟨3,153,3⟩]; valid 2 xs ∧ total xs = 1119 ∧ categoryMasses 2 xs = [196, 923] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 923 ∧ mass 0 xs * 1119 = total xs * 196 ∧ Nat.gcd 196 1119 = 1 ∧ mass 1 xs * 1119 = total xs * 923 ∧ Nat.gcd 923 1119 = 1 ∧ other 0 xs * 1119 = total xs * 923 ∧ total xs = 196 + 923 := by decide
#print axioms case_0338
theorem case_0339 : let xs := conditionalAtoms [⟨0,287,0⟩, ⟨1,692,1⟩, ⟨2,65,2⟩, ⟨3,67,3⟩]; valid 2 xs ∧ total xs = 979 ∧ categoryMasses 2 xs = [287, 692] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 692 ∧ mass 0 xs * 979 = total xs * 287 ∧ Nat.gcd 287 979 = 1 ∧ mass 1 xs * 979 = total xs * 692 ∧ Nat.gcd 692 979 = 1 ∧ other 0 xs * 979 = total xs * 692 ∧ total xs = 287 + 692 := by decide
#print axioms case_0339
theorem case_0340 : let xs := conditionalAtoms [⟨0,827,0⟩, ⟨1,401,1⟩, ⟨2,441,2⟩, ⟨3,112,3⟩]; valid 2 xs ∧ total xs = 1228 ∧ categoryMasses 2 xs = [827, 401] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 401 ∧ mass 0 xs * 1228 = total xs * 827 ∧ Nat.gcd 827 1228 = 1 ∧ mass 1 xs * 1228 = total xs * 401 ∧ Nat.gcd 401 1228 = 1 ∧ other 0 xs * 1228 = total xs * 401 ∧ total xs = 827 + 401 := by decide
#print axioms case_0340
theorem case_0341 : let xs := conditionalAtoms [⟨0,943,0⟩, ⟨1,901,1⟩, ⟨2,607,2⟩, ⟨3,203,3⟩]; valid 2 xs ∧ total xs = 1844 ∧ categoryMasses 2 xs = [943, 901] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 901 ∧ mass 0 xs * 1844 = total xs * 943 ∧ Nat.gcd 943 1844 = 1 ∧ mass 1 xs * 1844 = total xs * 901 ∧ Nat.gcd 901 1844 = 1 ∧ other 0 xs * 1844 = total xs * 901 ∧ total xs = 943 + 901 := by decide
#print axioms case_0341
theorem case_0342 : let xs := conditionalAtoms [⟨0,932,0⟩, ⟨1,497,1⟩, ⟨2,448,2⟩, ⟨3,998,3⟩]; valid 2 xs ∧ total xs = 1429 ∧ categoryMasses 2 xs = [932, 497] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 497 ∧ mass 0 xs * 1429 = total xs * 932 ∧ Nat.gcd 932 1429 = 1 ∧ mass 1 xs * 1429 = total xs * 497 ∧ Nat.gcd 497 1429 = 1 ∧ other 0 xs * 1429 = total xs * 497 ∧ total xs = 932 + 497 := by decide
#print axioms case_0342
theorem case_0343 : let xs := conditionalAtoms [⟨0,892,0⟩, ⟨1,798,1⟩, ⟨2,440,2⟩, ⟨3,919,3⟩]; valid 2 xs ∧ total xs = 1690 ∧ categoryMasses 2 xs = [892, 798] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 798 ∧ mass 0 xs * 845 = total xs * 446 ∧ Nat.gcd 446 845 = 1 ∧ mass 1 xs * 845 = total xs * 399 ∧ Nat.gcd 399 845 = 1 ∧ other 0 xs * 845 = total xs * 399 ∧ total xs = 892 + 798 := by decide
#print axioms case_0343
theorem case_0344 : let xs := conditionalAtoms [⟨0,588,0⟩, ⟨1,8,1⟩, ⟨2,558,2⟩, ⟨3,534,3⟩]; valid 2 xs ∧ total xs = 596 ∧ categoryMasses 2 xs = [588, 8] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 8 ∧ mass 0 xs * 149 = total xs * 147 ∧ Nat.gcd 147 149 = 1 ∧ mass 1 xs * 149 = total xs * 2 ∧ Nat.gcd 2 149 = 1 ∧ other 0 xs * 149 = total xs * 2 ∧ total xs = 588 + 8 := by decide
#print axioms case_0344
theorem case_0345 : let xs := conditionalAtoms [⟨0,152,0⟩, ⟨1,665,1⟩, ⟨2,581,2⟩, ⟨3,845,3⟩]; valid 2 xs ∧ total xs = 817 ∧ categoryMasses 2 xs = [152, 665] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 665 ∧ mass 0 xs * 43 = total xs * 8 ∧ Nat.gcd 8 43 = 1 ∧ mass 1 xs * 43 = total xs * 35 ∧ Nat.gcd 35 43 = 1 ∧ other 0 xs * 43 = total xs * 35 ∧ total xs = 152 + 665 := by decide
#print axioms case_0345
theorem case_0346 : let xs := conditionalAtoms [⟨0,776,0⟩, ⟨1,565,1⟩, ⟨2,430,2⟩, ⟨3,86,3⟩]; valid 2 xs ∧ total xs = 1341 ∧ categoryMasses 2 xs = [776, 565] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 565 ∧ mass 0 xs * 1341 = total xs * 776 ∧ Nat.gcd 776 1341 = 1 ∧ mass 1 xs * 1341 = total xs * 565 ∧ Nat.gcd 565 1341 = 1 ∧ other 0 xs * 1341 = total xs * 565 ∧ total xs = 776 + 565 := by decide
#print axioms case_0346
theorem case_0347 : let xs := conditionalAtoms [⟨0,198,0⟩, ⟨1,381,1⟩, ⟨2,500,2⟩, ⟨3,721,3⟩]; valid 2 xs ∧ total xs = 579 ∧ categoryMasses 2 xs = [198, 381] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 381 ∧ mass 0 xs * 193 = total xs * 66 ∧ Nat.gcd 66 193 = 1 ∧ mass 1 xs * 193 = total xs * 127 ∧ Nat.gcd 127 193 = 1 ∧ other 0 xs * 193 = total xs * 127 ∧ total xs = 198 + 381 := by decide
#print axioms case_0347
theorem case_0348 : let xs := conditionalAtoms [⟨0,149,0⟩, ⟨1,879,1⟩, ⟨2,501,2⟩, ⟨3,702,3⟩]; valid 2 xs ∧ total xs = 1028 ∧ categoryMasses 2 xs = [149, 879] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 879 ∧ mass 0 xs * 1028 = total xs * 149 ∧ Nat.gcd 149 1028 = 1 ∧ mass 1 xs * 1028 = total xs * 879 ∧ Nat.gcd 879 1028 = 1 ∧ other 0 xs * 1028 = total xs * 879 ∧ total xs = 149 + 879 := by decide
#print axioms case_0348
theorem case_0349 : let xs := conditionalAtoms [⟨0,912,0⟩, ⟨1,438,1⟩, ⟨2,607,2⟩, ⟨3,109,3⟩]; valid 2 xs ∧ total xs = 1350 ∧ categoryMasses 2 xs = [912, 438] ∧ (categoryMasses 2 xs).sum = total xs ∧ mass 0 xs + other 0 xs = total xs ∧ other 0 xs = 438 ∧ mass 0 xs * 225 = total xs * 152 ∧ Nat.gcd 152 225 = 1 ∧ mass 1 xs * 225 = total xs * 73 ∧ Nat.gcd 73 225 = 1 ∧ other 0 xs * 225 = total xs * 73 ∧ total xs = 912 + 438 := by decide
#print axioms case_0349
theorem case_0350 : ¬ (100 * 98^148 ≤ 5 * 100^148) := by decide
#print axioms case_0350
theorem case_0351 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    100 * allGoodMass good 149 ≤ 5 * allPathMass good bad 149 := by
  apply zero_failure_bound good bad 98 100 5 100 149 (by decide) hnull
  decide
#print axioms case_0351
theorem case_0352 (good bad : Nat)
    (hnull : good * 50 ≤ 49 * (good + bad)) :
    100 * allGoodMass good 235 ≤ 1 * allPathMass good bad 235 := by
  apply zero_failure_bound good bad 49 50 1 100 235 (by decide) hnull
  decide
#print axioms case_0352
theorem case_0353 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    20 * allGoodMass good 170 ≤ 1 * allPathMass good bad 170 := by
  apply zero_failure_bound good bad 98 100 1 20 170 (by decide) hnull
  decide
#print axioms case_0353
theorem case_0354 : ¬ (50 * 95^57 ≤ 1 * 100^57) := by decide
#print axioms case_0354
theorem case_0355 (good bad : Nat)
    (hnull : good * 10 ≤ 9 * (good + bad)) :
    100 * allGoodMass good 62 ≤ 1 * allPathMass good bad 62 := by
  apply zero_failure_bound good bad 9 10 1 100 62 (by decide) hnull
  decide
#print axioms case_0355
theorem case_0356 (good bad : Nat)
    (hnull : good * 100 ≤ 99 * (good + bad)) :
    20 * allGoodMass good 304 ≤ 1 * allPathMass good bad 304 := by
  apply zero_failure_bound good bad 99 100 1 20 304 (by decide) hnull
  decide
#print axioms case_0356
theorem case_0357 : ¬ (20 * 98^130 ≤ 1 * 100^130) := by decide
#print axioms case_0357
theorem case_0358 : ¬ (50 * 19^75 ≤ 1 * 20^75) := by decide
#print axioms case_0358
theorem case_0359 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    20 * allGoodMass good 159 ≤ 1 * allPathMass good bad 159 := by
  apply zero_failure_bound good bad 98 100 1 20 159 (by decide) hnull
  decide
#print axioms case_0359
theorem case_0360 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    100 * allGoodMass good 251 ≤ 1 * allPathMass good bad 251 := by
  apply zero_failure_bound good bad 98 100 1 100 251 (by decide) hnull
  decide
#print axioms case_0360
theorem case_0361 (good bad : Nat)
    (hnull : good * 100 ≤ 97 * (good + bad)) :
    20 * allGoodMass good 106 ≤ 1 * allPathMass good bad 106 := by
  apply zero_failure_bound good bad 97 100 1 20 106 (by decide) hnull
  decide
#print axioms case_0361
theorem case_0362 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    20 * allGoodMass good 70 ≤ 1 * allPathMass good bad 70 := by
  apply zero_failure_bound good bad 19 20 1 20 70 (by decide) hnull
  decide
#print axioms case_0362
theorem case_0363 : ¬ (10 * 19^36 ≤ 1 * 20^36) := by decide
#print axioms case_0363
theorem case_0364 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    10 * allGoodMass good 115 ≤ 1 * allPathMass good bad 115 := by
  apply zero_failure_bound good bad 98 100 1 10 115 (by decide) hnull
  decide
#print axioms case_0364
theorem case_0365 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    50 * allGoodMass good 89 ≤ 1 * allPathMass good bad 89 := by
  apply zero_failure_bound good bad 19 20 1 50 89 (by decide) hnull
  decide
#print axioms case_0365
theorem case_0366 : ¬ (20 * 49^132 ≤ 1 * 50^132) := by decide
#print axioms case_0366
theorem case_0367 : ¬ (100 * 19^74 ≤ 1 * 20^74) := by decide
#print axioms case_0367
theorem case_0368 : ¬ (50 * 99^378 ≤ 1 * 100^378) := by decide
#print axioms case_0368
theorem case_0369 (good bad : Nat)
    (hnull : good * 100 ≤ 95 * (good + bad)) :
    50 * allGoodMass good 98 ≤ 1 * allPathMass good bad 98 := by
  apply zero_failure_bound good bad 95 100 1 50 98 (by decide) hnull
  decide
#print axioms case_0369
theorem case_0370 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    10 * allGoodMass good 130 ≤ 1 * allPathMass good bad 130 := by
  apply zero_failure_bound good bad 98 100 1 10 130 (by decide) hnull
  decide
#print axioms case_0370
theorem case_0371 : ¬ (10 * 49^96 ≤ 1 * 50^96) := by decide
#print axioms case_0371
theorem case_0372 : ¬ (100 * 99^451 ≤ 1 * 100^451) := by decide
#print axioms case_0372
theorem case_0373 (good bad : Nat)
    (hnull : good * 100 ≤ 97 * (good + bad)) :
    20 * allGoodMass good 111 ≤ 1 * allPathMass good bad 111 := by
  apply zero_failure_bound good bad 97 100 1 20 111 (by decide) hnull
  decide
#print axioms case_0373
theorem case_0374 (good bad : Nat)
    (hnull : good * 100 ≤ 98 * (good + bad)) :
    10 * allGoodMass good 118 ≤ 1 * allPathMass good bad 118 := by
  apply zero_failure_bound good bad 98 100 1 10 118 (by decide) hnull
  decide
#print axioms case_0374
theorem case_0375 (good bad : Nat)
    (hnull : good * 100 ≤ 97 * (good + bad)) :
    50 * allGoodMass good 135 ≤ 1 * allPathMass good bad 135 := by
  apply zero_failure_bound good bad 97 100 1 50 135 (by decide) hnull
  decide
#print axioms case_0375
theorem case_0376 : ¬ (10 * 95^39 ≤ 1 * 100^39) := by decide
#print axioms case_0376
theorem case_0377 : ¬ (20 * 19^51 ≤ 1 * 20^51) := by decide
#print axioms case_0377
theorem case_0378 : ¬ (100 * 99^439 ≤ 1 * 100^439) := by decide
#print axioms case_0378
theorem case_0379 : ¬ (50 * 98^179 ≤ 1 * 100^179) := by decide
#print axioms case_0379
theorem case_0380 : ¬ (20 * 99^281 ≤ 1 * 100^281) := by decide
#print axioms case_0380
theorem case_0381 : ¬ (10 * 95^34 ≤ 1 * 100^34) := by decide
#print axioms case_0381
theorem case_0382 : ¬ (20 * 9^27 ≤ 1 * 10^27) := by decide
#print axioms case_0382
theorem case_0383 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    100 * allGoodMass good 108 ≤ 1 * allPathMass good bad 108 := by
  apply zero_failure_bound good bad 19 20 1 100 108 (by decide) hnull
  decide
#print axioms case_0383
theorem case_0384 : ¬ (10 * 99^213 ≤ 1 * 100^213) := by decide
#print axioms case_0384
theorem case_0385 (good bad : Nat)
    (hnull : good * 10 ≤ 9 * (good + bad)) :
    20 * allGoodMass good 35 ≤ 1 * allPathMass good bad 35 := by
  apply zero_failure_bound good bad 9 10 1 20 35 (by decide) hnull
  decide
#print axioms case_0385
theorem case_0386 (good bad : Nat)
    (hnull : good * 50 ≤ 49 * (good + bad)) :
    20 * allGoodMass good 159 ≤ 1 * allPathMass good bad 159 := by
  apply zero_failure_bound good bad 49 50 1 20 159 (by decide) hnull
  decide
#print axioms case_0386
theorem case_0387 (good bad : Nat)
    (hnull : good * 100 ≤ 97 * (good + bad)) :
    10 * allGoodMass good 84 ≤ 1 * allPathMass good bad 84 := by
  apply zero_failure_bound good bad 97 100 1 10 84 (by decide) hnull
  decide
#print axioms case_0387
theorem case_0388 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    20 * allGoodMass good 81 ≤ 1 * allPathMass good bad 81 := by
  apply zero_failure_bound good bad 19 20 1 20 81 (by decide) hnull
  decide
#print axioms case_0388
theorem case_0389 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    50 * allGoodMass good 88 ≤ 1 * allPathMass good bad 88 := by
  apply zero_failure_bound good bad 19 20 1 50 88 (by decide) hnull
  decide
#print axioms case_0389
theorem case_0390 : ¬ (50 * 99^373 ≤ 1 * 100^373) := by decide
#print axioms case_0390
theorem case_0391 : ¬ (10 * 98^102 ≤ 1 * 100^102) := by decide
#print axioms case_0391
theorem case_0392 (good bad : Nat)
    (hnull : good * 100 ≤ 95 * (good + bad)) :
    50 * allGoodMass good 88 ≤ 1 * allPathMass good bad 88 := by
  apply zero_failure_bound good bad 95 100 1 50 88 (by decide) hnull
  decide
#print axioms case_0392
theorem case_0393 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    10 * allGoodMass good 50 ≤ 1 * allPathMass good bad 50 := by
  apply zero_failure_bound good bad 19 20 1 10 50 (by decide) hnull
  decide
#print axioms case_0393
theorem case_0394 : ¬ (100 * 99^449 ≤ 1 * 100^449) := by decide
#print axioms case_0394
theorem case_0395 : ¬ (50 * 97^111 ≤ 1 * 100^111) := by decide
#print axioms case_0395
theorem case_0396 : ¬ (100 * 49^224 ≤ 1 * 50^224) := by decide
#print axioms case_0396
theorem case_0397 : ¬ (10 * 19^39 ≤ 1 * 20^39) := by decide
#print axioms case_0397
theorem case_0398 (good bad : Nat)
    (hnull : good * 10 ≤ 9 * (good + bad)) :
    50 * allGoodMass good 61 ≤ 1 * allPathMass good bad 61 := by
  apply zero_failure_bound good bad 9 10 1 50 61 (by decide) hnull
  decide
#print axioms case_0398
theorem case_0399 (good bad : Nat)
    (hnull : good * 100 ≤ 97 * (good + bad)) :
    100 * allGoodMass good 174 ≤ 1 * allPathMass good bad 174 := by
  apply zero_failure_bound good bad 97 100 1 100 174 (by decide) hnull
  decide
#print axioms case_0399
theorem case_0400 : ¬ (20 * 19^52 ≤ 1 * 20^52) := by decide
#print axioms case_0400
theorem case_0401 : ¬ (10 * 99^224 ≤ 1 * 100^224) := by decide
#print axioms case_0401
theorem case_0402 (good bad : Nat)
    (hnull : good * 100 ≤ 95 * (good + bad)) :
    10 * allGoodMass good 58 ≤ 1 * allPathMass good bad 58 := by
  apply zero_failure_bound good bad 95 100 1 10 58 (by decide) hnull
  decide
#print axioms case_0402
theorem case_0403 : ¬ (100 * 98^208 ≤ 1 * 100^208) := by decide
#print axioms case_0403
theorem case_0404 : ¬ (10 * 98^106 ≤ 1 * 100^106) := by decide
#print axioms case_0404
theorem case_0405 : ¬ (20 * 9^24 ≤ 1 * 10^24) := by decide
#print axioms case_0405
theorem case_0406 (good bad : Nat)
    (hnull : good * 50 ≤ 49 * (good + bad)) :
    50 * allGoodMass good 199 ≤ 1 * allPathMass good bad 199 := by
  apply zero_failure_bound good bad 49 50 1 50 199 (by decide) hnull
  decide
#print axioms case_0406
theorem case_0407 : ¬ (50 * 99^389 ≤ 1 * 100^389) := by decide
#print axioms case_0407
theorem case_0408 (good bad : Nat)
    (hnull : good * 100 ≤ 99 * (good + bad)) :
    10 * allGoodMass good 255 ≤ 1 * allPathMass good bad 255 := by
  apply zero_failure_bound good bad 99 100 1 10 255 (by decide) hnull
  decide
#print axioms case_0408
theorem case_0409 (good bad : Nat)
    (hnull : good * 100 ≤ 97 * (good + bad)) :
    20 * allGoodMass good 108 ≤ 1 * allPathMass good bad 108 := by
  apply zero_failure_bound good bad 97 100 1 20 108 (by decide) hnull
  decide
#print axioms case_0409
theorem case_0410 (good bad : Nat)
    (hnull : good * 100 ≤ 95 * (good + bad)) :
    50 * allGoodMass good 78 ≤ 1 * allPathMass good bad 78 := by
  apply zero_failure_bound good bad 95 100 1 50 78 (by decide) hnull
  decide
#print axioms case_0410
theorem case_0411 : ¬ (50 * 19^57 ≤ 1 * 20^57) := by decide
#print axioms case_0411
theorem case_0413 (good bad : Nat)
    (hnull : good * 10 ≤ 9 * (good + bad)) :
    50 * allGoodMass good 56 ≤ 1 * allPathMass good bad 56 := by
  apply zero_failure_bound good bad 9 10 1 50 56 (by decide) hnull
  decide
#print axioms case_0413
theorem case_0415 (good bad : Nat)
    (hnull : good * 10 ≤ 9 * (good + bad)) :
    100 * allGoodMass good 54 ≤ 1 * allPathMass good bad 54 := by
  apply zero_failure_bound good bad 9 10 1 100 54 (by decide) hnull
  decide
#print axioms case_0415
theorem case_0417 (good bad : Nat)
    (hnull : good * 20 ≤ 19 * (good + bad)) :
    50 * allGoodMass good 78 ≤ 1 * allPathMass good bad 78 := by
  apply zero_failure_bound good bad 19 20 1 50 78 (by decide) hnull
  decide
#print axioms case_0417
theorem case_0419 : ¬ (20 * 49^141 ≤ 1 * 50^141) := by decide
#print axioms case_0419
theorem case_0421 (good bad : Nat)
    (hnull : good * 100 ≤ 99 * (good + bad)) :
    50 * allGoodMass good 397 ≤ 1 * allPathMass good bad 397 := by
  apply zero_failure_bound good bad 99 100 1 50 397 (by decide) hnull
  decide
#print axioms case_0421
theorem case_0423 : ¬ (10 * 19^44 ≤ 1 * 20^44) := by decide
#print axioms case_0423
theorem case_0425 : ¬ (10 * 19^30 ≤ 1 * 20^30) := by decide
#print axioms case_0425
theorem case_0427 : ¬ (10 * 9^4 ≤ 1 * 10^4) := by decide
#print axioms case_0427
theorem case_0429 (good bad : Nat)
    (hnull : good * 100 ≤ 95 * (good + bad)) :
    100 * allGoodMass good 108 ≤ 1 * allPathMass good bad 108 := by
  apply zero_failure_bound good bad 95 100 1 100 108 (by decide) hnull
  decide
#print axioms case_0429
end Epistemic
