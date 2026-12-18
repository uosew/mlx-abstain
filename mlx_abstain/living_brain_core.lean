namespace Epistemic

-- The canonical representation of a subset of Z/nZ is a sublist of range n.
-- Repeated coordinates x=y are allowed in the forbidden equation.
def modularFree (n a b c : Nat) (xs : List Nat) : Bool :=
  xs.all fun x => xs.all fun y => !(xs.contains ((a*x+b*y+c)%n))

theorem modular_free_spec (n a b c : Nat) (xs : List Nat) :
    modularFree n a b c xs = true ↔
      ∀ x ∈ xs, ∀ y ∈ xs, (a*x+b*y+c)%n ∉ xs := by
  simp [modularFree, List.all_eq_true]

def subsets : List Nat → List (List Nat)
  | [] => [[]]
  | x :: xs => subsets xs ++ (subsets xs).map (List.cons x)

theorem subsets_complete {xs ys : List Nat} (h : xs.Sublist ys) :
    xs ∈ subsets ys := by
  induction h with
  | slnil => simp [subsets]
  | cons a _ ih => simp [subsets, ih]
  | cons₂ a _ ih =>
    apply List.mem_append.mpr
    right
    exact List.mem_map.mpr ⟨_, ih, rfl⟩

def upperCheck (n a b c m : Nat) : Bool :=
  (subsets (List.range n)).all fun xs =>
    decide (xs.length ≤ m) || !(modularFree n a b c xs)

theorem modular_upper (n a b c m : Nat) (h : upperCheck n a b c m = true)
    (xs : List Nat) (hs : xs.Sublist (List.range n))
    (hf : modularFree n a b c xs = true) : xs.length ≤ m := by
  have hh := List.all_eq_true.mp h xs (subsets_complete hs)
  simp [hf] at hh
  exact hh

#print axioms modular_free_spec
#print axioms subsets_complete
#print axioms modular_upper
end Epistemic
namespace Epistemic

theorem bounded_nodup_length (n : Nat) (xs : List Nat) (hn : xs.Nodup)
    (hb : ∀ x ∈ xs, x < n) : xs.length ≤ n := by
  induction n generalizing xs with
  | zero =>
    cases xs with
    | nil => simp
    | cons x xs =>
      have := hb x (by simp)
      omega
  | succ n ih =>
    by_cases hm : n ∈ xs
    · have hsmall : ∀ x ∈ xs.erase n, x < n := by
        intro x hx
        have hmem := List.mem_of_mem_erase hx
        have hlt := hb x hmem
        have hne : x ≠ n := by
          intro heq
          subst x
          exact (hn.not_mem_erase) hx
        omega
      have hh := ih (xs.erase n) (hn.erase n) hsmall
      rw [List.length_erase_of_mem hm] at hh
      omega
    · have hh := ih xs hn (by
        intro x hx
        have hlt := hb x hx
        have hne : x ≠ n := by intro h; subst x; exact hm hx
        omega)
      omega

theorem shift_injective (n t x z : Nat) (hn : 0 < n) (hx : x < n) (hz : z < n)
    (he : (x+t)%n = (z+t)%n) : x = z := by
  rw [Nat.add_mod_eq_sub, Nat.add_mod_eq_sub, Nat.mod_eq_of_lt hx, Nat.mod_eq_of_lt hz] at he
  have ht := Nat.mod_lt t hn
  split at he <;> split at he <;> omega

theorem modular_half_upper (n b c : Nat) (hn : 0 < n)
    (xs : List Nat) (hs : xs.Sublist (List.range n))
    (hf : modularFree n 1 b c xs = true) : xs.length ≤ n/2 := by
  cases xs with
  | nil => simp
  | cons y ys =>
    let xs := y :: ys
    let t := b*y+c
    let shifted := xs.map (fun x => (x+t)%n)
    have hnd : xs.Nodup := List.Nodup.sublist hs List.nodup_range
    have hb : ∀ x ∈ xs, x < n := fun x hx => List.mem_range.mp (hs.subset hx)
    have hshift : shifted.Nodup := by
      unfold shifted List.Nodup
      rw [List.pairwise_map]
      -- Pairwise relation on original elements with membership bounds.
      apply List.Pairwise.imp_of_mem (l := xs) (R := fun x z => x ≠ z)
      intro x z hx hz hne he
      exact hne (shift_injective n t x z hn (hb x hx) (hb z hz) he)
      exact hnd
    have hdis : ∀ x ∈ xs, ∀ z ∈ shifted, x ≠ z := by
      intro x hx z hz he
      obtain ⟨v,hv,hvz⟩ := List.mem_map.mp hz
      have h := (modular_free_spec n 1 b c xs).mp hf v hv y (by simp [xs])
      apply h
      simpa [t, Nat.add_assoc, hvz, ← he] using hx
    have htotal : (xs ++ shifted).Nodup := by
      unfold List.Nodup
      exact List.pairwise_append.mpr ⟨hnd,hshift,hdis⟩
    have hlen := bounded_nodup_length n (xs ++ shifted) htotal (by
      intro x hx
      rcases List.mem_append.mp hx with hx | hx
      · exact hb x hx
      · obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hx
        exact Nat.mod_lt _ hn)
    simp [shifted] at hlen
    change xs.length ≤ n/2
    omega

#print axioms bounded_nodup_length
#print axioms shift_injective
#print axioms modular_half_upper
end Epistemic
namespace Epistemic

def oddResidues (r : Nat) : List Nat :=
    (List.range (2*r)).filter (fun x => x%2 == 1)

theorem odd_residues_length (r : Nat) : (oddResidues r).length = r := by
  induction r with
  | zero => rfl
  | succ r ih =>
    have he : 2*(r+1) = 2*r+1+1 := by omega
    unfold oddResidues at *
    rw [he, List.range_succ, List.range_succ, List.filter_append, List.filter_append]
    simp [show (2*r)%2=0 by omega, show (2*r+1)%2=1 by omega, ih]

theorem odd_residues_free (r b c : Nat) (hb : b%2=1) (hc : c%2=0) :
    modularFree (2*r) 1 b c (oddResidues r) = true := by
  apply (modular_free_spec _ _ _ _ _).mpr
  intro x hx y hy hz
  have hx' : x%2=1 := by simpa [oddResidues] using (List.mem_filter.mp hx).2
  have hy' : y%2=1 := by simpa [oddResidues] using (List.mem_filter.mp hy).2
  have hz' : ((1*x+b*y+c)%(2*r))%2=1 := by
    simpa [oddResidues] using (List.mem_filter.mp hz).2
  have hd : 2 ∣ 2*r := ⟨r,rfl⟩
  rw [Nat.mod_mod_of_dvd _ hd] at hz'
  have hxy : (x+b*y)%2=0 := by
    rw [Nat.add_mod, Nat.mul_mod, hx', hb, hy']
  rw [Nat.one_mul, Nat.add_mod, hxy, hc] at hz'
  contradiction

theorem modular_even_odd_exact (r b c : Nat) (hr : 0 < r)
    (hb : b%2=1) (hc : c%2=0) :
    (oddResidues r).Sublist (List.range (2*r)) ∧
    modularFree (2*r) 1 b c (oddResidues r) = true ∧
    (oddResidues r).length = r ∧
    (∀ xs : List Nat, xs.Sublist (List.range (2*r)) →
      modularFree (2*r) 1 b c xs = true → xs.length ≤ r) := by
  refine ⟨List.filter_sublist, odd_residues_free r b c hb hc, odd_residues_length r, ?_⟩
  intro xs hs hf
  have h := modular_half_upper (2*r) b c (by omega) xs hs hf
  omega

#print axioms odd_residues_length
#print axioms odd_residues_free
#print axioms modular_even_odd_exact
end Epistemic
