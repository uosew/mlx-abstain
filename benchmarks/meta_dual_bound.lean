import Std
set_option autoImplicit false
namespace MetaDual

def mass (xs : List Nat) (cap : Nat → Nat) : Nat :=
  (xs.map cap).sum

def debit (cap : Nat → Nat) (v a x : Nat) : Nat :=
  if x=v then cap x-a else cap x

theorem untouched (xs : List Nat) (cap : Nat → Nat) (v a : Nat)
    (h : v∉xs) : mass xs (debit cap v a) = mass xs cap := by
  induction xs with
  | nil => simp [mass]
  | cons x xs ih =>
    have hv : x≠v := by intro e; subst x; exact h (by simp)
    have hrest : v∉xs := by intro e; exact h (by simp [e])
    simp [mass,debit,hv] at *
    exact ih hrest

theorem debit_mass (xs : List Nat) (cap : Nat → Nat) (v a : Nat)
    (hd : xs.Nodup) (hv : v∈xs) (ha : a≤cap v) :
    mass xs (debit cap v a)+a = mass xs cap := by
  induction xs with
  | nil => simp at hv
  | cons x xs ih =>
    have hnd := List.nodup_cons.mp hd
    by_cases h : x=v
    · subst x
      have hh := untouched xs cap v a hnd.1
      simp only [mass,List.map_cons,List.sum_cons,debit,if_pos rfl]
      change cap v-a+(mass xs (debit cap v a))+a=cap v+mass xs cap
      rw [hh]
      omega
    · have hrest : v∈xs := by
        rcases List.mem_cons.mp hv with e|e
        · exact False.elim (h e.symm)
        · exact e
      have hh := ih hnd.2 hrest
      simp only [mass,List.map_cons,List.sum_cons]
      rw [show debit cap v a x=cap x by simp [debit,h]]
      change cap x+mass xs (debit cap v a)+a=cap x+mass xs cap
      omega

def chargeOK (xs : List Nat) (cap : Nat → Nat) : List (Nat×Nat) → Prop
  | [] => True
  | (v,a)::rs => v∈xs ∧ a≤cap v ∧ chargeOK xs (debit cap v a) rs

-- Each demand is charged to one missing vertex of its forbidden edge.
-- Sequential capacities account for all overlapping edge allocations.
theorem allocation_bound (xs : List Nat) (cap : Nat → Nat)
    (rs : List (Nat×Nat)) (hd : xs.Nodup) (h : chargeOK xs cap rs) :
    (rs.map Prod.snd).sum≤mass xs cap := by
  induction rs generalizing cap with
  | nil => simp
  | cons r rs ih =>
    obtain ⟨v,a⟩ := r
    obtain ⟨hv,ha,hr⟩ := h
    have hh := ih (debit cap v a) hr
    have hm := debit_mass xs cap v a hd hv ha
    simp only [List.map_cons,List.sum_cons]
    omega

#print axioms allocation_bound
end MetaDual
