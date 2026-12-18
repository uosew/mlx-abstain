namespace Epistemic

-- Finite-set normalization; no assumptions about sorting of the input.
theorem nodup_length_subset (xs ys : List Nat) (hx : xs.Nodup)
    (hy : ys.Nodup) (h : xs ⊆ ys) : xs.length ≤ ys.length := by
  induction xs generalizing ys with
  | nil => simp
  | cons x xs ih =>
    have hm : x ∈ ys := h (by simp)
    have hnx := List.nodup_cons.mp hx
    have hh : xs ⊆ ys.erase x := by
      intro z hz
      have hne : z ≠ x := by intro he; subst z; exact hnx.1 hz
      exact List.mem_erase_of_ne hne |>.mpr (h (by simp [hz]))
    have hlen := ih (ys.erase x) hnx.2 (hy.erase x) hh
    rw [List.length_erase_of_mem hm] at hlen
    have hpos : 0 < ys.length := by
      cases ys with
      | nil => simp at hm
      | cons a as => simp
    simp
    omega

def canonicalResidues (n : Nat) (xs : List Nat) : List Nat :=
    (List.range n).filter (fun x => xs.contains x)

theorem canonical_mem (n : Nat) (xs : List Nat) (h : ∀ x ∈ xs, x < n) (x : Nat) :
    x ∈ canonicalResidues n xs ↔ x ∈ xs := by
  simp [canonicalResidues, List.mem_range]
  exact fun hx => h x hx

theorem canonical_length (n : Nat) (xs : List Nat) (h : ∀ x ∈ xs, x < n)
    (hd : xs.Nodup) : (canonicalResidues n xs).length = xs.length := by
  have hc : (canonicalResidues n xs).Nodup := List.Nodup.sublist List.filter_sublist List.nodup_range
  have h1 := nodup_length_subset xs (canonicalResidues n xs) hd hc (fun {x} hx => (canonical_mem n xs h x).mpr hx)
  have h2 := nodup_length_subset (canonicalResidues n xs) xs hc hd (fun {x} hx => (canonical_mem n xs h x).mp hx)
  omega

def cyclicInterval (d t l : Nat) : List Nat :=
    (List.range l).map (fun i => (i+t)%d)

theorem interval_nodup (d t l : Nat) (hd : 0 < d) (hl : l ≤ d) :
    (cyclicInterval d t l).Nodup := by
  unfold cyclicInterval List.Nodup
  rw [List.pairwise_map]
  apply List.Pairwise.imp_of_mem (l := List.range l) (R := fun x z => x ≠ z)
  · intro x z hx hz hn he
    exact hn (shift_injective d t x z hd (by have := List.mem_range.mp hx; omega) (by have := List.mem_range.mp hz; omega) he)
  · exact List.nodup_range

theorem interval_bounded (d t l : Nat) (hd : d > 0) :
    ∀ x ∈ cyclicInterval d t l, x < d := by
  intro x hx
  obtain ⟨i,hi,rfl⟩ := List.mem_map.mp hx
  exact Nat.mod_lt _ hd

-- All interval solutions would reduce to i+3*j+l ≡ k (mod d).
-- The left side lies in [l,5*l-4], strictly below d.
theorem k3_interval_free (d t l : Nat) (hd : 0 < d) (hl : 5*l ≤ d+3)
    (ht : (3*t)%d = l) : modularFree d 1 3 0 (cyclicInterval d t l) = true := by
  apply (modular_free_spec _ _ _ _ _).mpr
  intro x hx y hy hz
  obtain ⟨i,hi,rfl⟩ := List.mem_map.mp hx
  obtain ⟨j,hj,rfl⟩ := List.mem_map.mp hy
  obtain ⟨k,hk,he⟩ := List.mem_map.mp hz
  have hi' := List.mem_range.mp hi
  have hj' := List.mem_range.mp hj
  have hk' := List.mem_range.mp hk
  have e : (i+3*j+3*t+t)%d = (k+t)%d := by
    symm at he
    simp only [Nat.one_mul,Nat.add_zero] at he
    rw [Nat.mod_add_mod] at he
    -- Replace 3*((j+t)%d) using multiplication modulo d.
    calc
      (i+3*j+3*t+t)%d = ((i+t)+3*(j+t))%d := by congr 1 <;> omega
      _ = ((i+t)+3*((j+t)%d))%d := by
        have hm : (3*(j+t))%d = (3*((j+t)%d))%d := by
          rw [Nat.mul_mod 3 (j+t) d, Nat.mul_mod 3 ((j+t)%d) d, Nat.mod_mod]
        rw [Nat.add_mod (i+t) (3*(j+t)) d, Nat.add_mod (i+t) (3*((j+t)%d)) d, hm]
      _ = (k+t)%d := he
  have hsmall : i+3*j+l < d := by omega
  have hmod : (i+3*j+3*t)%d = i+3*j+l := by
    rw [Nat.add_mod,ht]
    rw [Nat.mod_eq_of_lt (by omega : i+3*j<d),Nat.mod_eq_of_lt hsmall]
  have e' : ((i+3*j+l)+t)%d = (k+t)%d := by
    rw [← hmod,Nat.mod_add_mod]
    exact e
  have eq := shift_injective d t (i+3*j+l) k hd hsmall (by omega) e'
  omega

end Epistemic
namespace Epistemic

theorem solve_three_aux (d l j : Nat) (hld : l<d) (hdiv : (l+j*d)%3=0) :
    ∃ t : Nat, (3*t)%d=l := by
  refine ⟨(l+j*d)/3, ?_⟩
  have he : 3*((l+j*d)/3)=l+j*d := by omega
  rw [he, Nat.add_mul_mod_self_right, Nat.mod_eq_of_lt hld]

theorem solve_three (d l : Nat) (hld : l<d) (hd3 : d%3≠0) :
    ∃ t : Nat, (3*t)%d=l := by
  by_cases hl0 : l%3=0
  · exact solve_three_aux d l 0 hld (by simp [hl0])
  by_cases hd1 : d%3=1
  · by_cases hl1 : l%3=1
    · exact solve_three_aux d l 2 hld (by omega)
    · exact solve_three_aux d l 1 hld (by omega)
  · by_cases hl1 : l%3=1
    · exact solve_three_aux d l 1 hld (by omega)
    · exact solve_three_aux d l 2 hld (by omega)

theorem k3_base_lower (d : Nat) (hd : 0<d) (hd3 : d%3≠0) :
    ∃ xs : List Nat, xs.Sublist (List.range d) ∧
      modularFree d 1 3 0 xs = true ∧ xs.length = (d+3)/5 := by
  let l := (d+3)/5
  have hld : l<d := by dsimp [l]; omega
  obtain ⟨t,ht⟩ := solve_three d l hld hd3
  let raw := cyclicInterval d t l
  let xs := canonicalResidues d raw
  have hb : ∀ x ∈ raw, x<d := interval_bounded d t l hd
  have hf : modularFree d 1 3 0 raw = true := k3_interval_free d t l hd (by dsimp [l]; omega) ht
  refine ⟨xs,List.filter_sublist,?_,?_⟩
  · apply (modular_free_spec _ _ _ _ _).mpr
    intro x hx y hy hz
    exact (modular_free_spec _ _ _ _ _).mp hf x ((canonical_mem d raw hb x).mp hx)
      y ((canonical_mem d raw hb y).mp hy) ((canonical_mem d raw hb _).mp hz)
  · rw [canonical_length d raw hb (interval_nodup d t l hd (by omega))]
    simp [raw,cyclicInterval,l]

def liftResidues (d h : Nat) (xs : List Nat) : List Nat :=
    (List.range (d*h)).filter (fun x => xs.contains (x%d))

theorem lift_length (d h : Nat) (xs : List Nat) (_hd : 0<d)
    (hs : xs.Sublist (List.range d)) :
    (liftResidues d h xs).length = h*xs.length := by
  induction h with
  | zero => simp [liftResidues]
  | succ h ih =>
    have he : d*(h+1)=d*h+d := by rw [Nat.mul_succ]
    unfold liftResidues at *
    rw [he,List.range_add,List.filter_append,List.length_append,ih,List.filter_map,List.length_map]
    have hh : (List.range d).filter (fun x => xs.contains ((d*h+x)%d)) = canonicalResidues d xs := by
      apply List.filter_congr
      intro x hx
      rw [Nat.mul_add_mod, Nat.mod_eq_of_lt (List.mem_range.mp hx)]
    change h*xs.length + ((List.range d).filter (fun x => xs.contains ((d*h+x)%d))).length =
      (h+1)*xs.length
    rw [hh,canonical_length d xs (fun x hx => List.mem_range.mp (hs.subset hx))
          (List.Nodup.sublist hs List.nodup_range),Nat.succ_mul]

theorem lift_free (d h : Nat) (xs : List Nat) (hf : modularFree d 1 3 0 xs=true) :
    modularFree (d*h) 1 3 0 (liftResidues d h xs)=true := by
  apply (modular_free_spec _ _ _ _ _).mpr
  intro x hx y hy hz
  have hx' : x%d ∈ xs := by simpa [liftResidues] using (List.mem_filter.mp hx).2
  have hy' : y%d ∈ xs := by simpa [liftResidues] using (List.mem_filter.mp hy).2
  have hz' : ((1*x+3*y+0)%(d*h))%d ∈ xs := by simpa [liftResidues] using (List.mem_filter.mp hz).2
  rw [Nat.mod_mul_right_mod] at hz'
  have he : (1*(x%d)+3*(y%d)+0)%d=(1*x+3*y+0)%d := by
    simp only [Nat.one_mul,Nat.add_zero]
    rw [Nat.mod_add_mod]
    have hm : (3*(y%d))%d=(3*y)%d := by
      rw [Nat.mul_mod 3 (y%d) d,Nat.mul_mod 3 y d,Nat.mod_mod]
    rw [Nat.add_mod x (3*(y%d)) d,Nat.add_mod x (3*y) d,hm]
  exact (modular_free_spec _ _ _ _ _).mp hf _ hx' _ hy' (he.symm ▸ hz')

end Epistemic
namespace Epistemic

theorem k3_lift_lower (d h : Nat) (hd : 0<d) (hd3 : d%3≠0) :
    ∃ ys : List Nat, ys.Sublist (List.range (d*h)) ∧
      modularFree (d*h) 1 3 0 ys=true ∧ ys.length=h*((d+3)/5) := by
  obtain ⟨xs,hs,hf,hlen⟩ := k3_base_lower d hd hd3
  exact ⟨liftResidues d h xs,List.filter_sublist,lift_free d h xs hf,
    (lift_length d h xs hd hs).trans (congrArg (fun m => h*m) hlen)⟩

theorem k3_nine_lower (h : Nat) :
    ∃ ys : List Nat, ys.Sublist (List.range (9*h)) ∧
      modularFree (9*h) 1 3 0 ys=true ∧ ys.length=2*h := by
  have hs : ([1,2] : List Nat).Sublist (List.range 9) := by decide
  have hf : modularFree 9 1 3 0 [1,2]=true := by decide
  refine ⟨liftResidues 9 h [1,2],List.filter_sublist,lift_free 9 h [1,2] hf,?_⟩
  rw [lift_length 9 h [1,2] (by decide) hs]
  simp [Nat.mul_comm]

-- Arithmetic CRT for a modulus with exactly one factor of 3.
theorem mod3_mul_inj_small (a q r u : Nat) (ha : 0<a ∧ a<3) (hq : q<3) (hr : r<3)
    (he : (u+(a*q)%3)%3=(u+(a*r)%3)%3) : q=r := by
  have ha' : a=1 ∨ a=2 := by omega
  have hq' : q=0 ∨ q=1 ∨ q=2 := by omega
  have hr' : r=0 ∨ r=1 ∨ r=2 := by omega
  rcases ha' with h|h <;> rcases hq' with h'|h'|h' <;> rcases hr' with h''|h''|h'' <;>
    subst a <;> subst q <;> subst r <;> omega

theorem equal_mod_three_d (d x y : Nat) (hd : d>0) (hd3 : d%3≠0)
    (hx : x<3*d) (hy : y<3*d)
    (h1 : x%d=y%d) (h2 : x%3=y%3) : x=y := by
  have hqx : x/d<3 := (Nat.div_lt_iff_lt_mul hd).mpr (by simpa [Nat.mul_comm] using hx)
  have hqy : y/d<3 := (Nat.div_lt_iff_lt_mul hd).mpr (by simpa [Nat.mul_comm] using hy)
  have ex := Nat.mod_add_div x d
  have ey := Nat.mod_add_div y d
  have xx : x = x%d + d*(x/d) := ex.symm
  have yy : y = y%d + d*(y/d) := ey.symm
  have he : (x%d+d*(x/d))%3 = (y%d+d*(y/d))%3 := by
    exact (congrArg (·%3) ex).trans (h2.trans (congrArg (·%3) ey).symm)
  rw [Nat.add_mod (x%d) (d*(x/d)) 3, Nat.add_mod (y%d) (d*(y/d)) 3,
      Nat.mul_mod d (x/d) 3, Nat.mul_mod d (y/d) 3,h1] at he
  have hdle : d%3<3 := Nat.mod_lt d (by decide)
  rw [Nat.mod_eq_of_lt hqx,Nat.mod_eq_of_lt hqy] at he
  have ha : 0<d%3 := Nat.pos_of_ne_zero hd3
  have hsame : x/d=y/d := mod3_mul_inj_small (d%3) (x/d) (y/d) (y%d%3) ⟨ha,hdle⟩ hqx hqy he
  rw [hsame,h1] at xx
  exact xx.trans yy.symm

def fibre3 (r : Nat) (xs : List Nat) : List Nat :=
    xs.filter (fun x => x%3 == r)

theorem fibre3_total (xs : List Nat) :
    (fibre3 0 xs).length+(fibre3 1 xs).length+(fibre3 2 xs).length=xs.length := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    have hx : x%3<3 := Nat.mod_lt x (by decide)
    have h : x%3=0 ∨ x%3=1 ∨ x%3=2 := by omega
    rcases h with h | h | h <;> simp [fibre3,h] at * <;> omega

theorem k3_project_fibre (d r : Nat) (xs : List Nat) (hd : 0<d) (hd3 : d%3≠0)
    (hs : xs.Sublist (List.range (3*d))) (hf : modularFree (3*d) 1 3 0 xs=true) :
    ∃ ys : List Nat, ys.Sublist (List.range d) ∧ modularFree d 1 3 0 ys=true ∧
      ys.length=(fibre3 r xs).length := by
  let f := fibre3 r xs
  let raw := f.map (·%d)
  have hmem : ∀ x ∈ f, x∈xs ∧ x%3=r := by
    intro x hx
    simpa [f,fibre3] using (List.mem_filter.mp hx)
  have hbound : ∀ x∈xs, x<3*d := fun x hx => List.mem_range.mp (hs.subset hx)
  have hnd : f.Nodup := List.Nodup.sublist List.filter_sublist (List.Nodup.sublist hs List.nodup_range)
  have hraw : raw.Nodup := by
    unfold raw List.Nodup
    rw [List.pairwise_map]
    apply List.Pairwise.imp_of_mem (l:=f) (R:=fun x y => x≠y)
    · intro x y hx hy hne he
      exact hne (equal_mod_three_d d x y hd hd3 (hbound x (hmem x hx).1)
        (hbound y (hmem y hy).1) he ((hmem x hx).2.trans (hmem y hy).2.symm))
    · exact hnd
  have hb : ∀ x∈raw,x<d := by
    intro x hx
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hx
    exact Nat.mod_lt _ hd
  let ys := canonicalResidues d raw
  refine ⟨ys,List.filter_sublist,?_,?_⟩
  · apply (modular_free_spec _ _ _ _ _).mpr
    intro a ha b hb' hc
    obtain ⟨x,hx,rfl⟩ := List.mem_map.mp ((canonical_mem d raw hb a).mp ha)
    obtain ⟨y,hy,rfl⟩ := List.mem_map.mp ((canonical_mem d raw hb b).mp hb')
    obtain ⟨z,hz,he⟩ := List.mem_map.mp ((canonical_mem d raw hb _).mp hc)
    simp only [Nat.one_mul,Nat.add_zero] at he
    have hm : (3*(y%d))%d=(3*y)%d := by
      rw [Nat.mul_mod 3 (y%d) d,Nat.mul_mod 3 y d,Nat.mod_mod]
    have hmod : z%d=(x+3*y)%d := by
      rw [he,Nat.mod_add_mod,Nat.add_mod x (3*(y%d)) d,Nat.add_mod x (3*y) d,hm]
    have e1 : ((x+3*y)%(3*d))%d=z%d := by
      rw [Nat.mod_mod_of_dvd _ ⟨3, Nat.mul_comm 3 d⟩]
      exact hmod.symm
    have e2 : ((x+3*y)%(3*d))%3=z%3 := by
      rw [Nat.mod_mul_right_mod,Nat.add_mul_mod_self_left,(hmem x hx).2,(hmem z hz).2]
    have eq := equal_mod_three_d d ((x+3*y)%(3*d)) z hd hd3
      (Nat.mod_lt _ (by omega)) (hbound z (hmem z hz).1) e1 e2
    exact (modular_free_spec _ _ _ _ _).mp hf x (hmem x hx).1 y (hmem y hy).1
      (by simpa [eq] using (hmem z hz).1)
  · rw [canonical_length d raw hb hraw]
    simp [raw,f]

theorem k3_crt_upper (d m : Nat) (hd : 0<d) (hd3 : d%3≠0)
    (upper : ∀ ys : List Nat, ys.Sublist (List.range d) → modularFree d 1 3 0 ys=true → ys.length≤m)
    (xs : List Nat) (hs : xs.Sublist (List.range (3*d))) (hf : modularFree (3*d) 1 3 0 xs=true) :
    xs.length≤3*m := by
  have hb : ∀ r : Nat, (fibre3 r xs).length≤m := by
    intro r
    obtain ⟨ys,hy,hfree,hlen⟩ := k3_project_fibre d r xs hd hd3 hs hf
    exact hlen ▸ upper ys hy hfree
  have h0 := hb 0
  have h1 := hb 1
  have h2 := hb 2
  have ht := fibre3_total xs
  omega

end Epistemic
namespace Epistemic

def K3HasSize (n m : Nat) : Prop :=
  ∃ xs : List Nat, xs.Sublist (List.range n) ∧ modularFree n 1 3 0 xs=true ∧ xs.length=m

def K3Maximum (n m : Nat) : Prop :=
  K3HasSize n m ∧ ∀ xs : List Nat, xs.Sublist (List.range n) → modularFree n 1 3 0 xs=true → xs.length≤m

theorem k3_crt_exact (d m : Nat) (hd : 0<d) (hd3 : d%3≠0)
    (base : K3Maximum d m) : K3Maximum (3*d) (3*m) := by
  obtain ⟨⟨xs,hs,hf,hlen⟩,upper⟩ := base
  constructor
  · rw [Nat.mul_comm 3 d]
    exact ⟨liftResidues d 3 xs,List.filter_sublist,lift_free d 3 xs hf,
      (lift_length d 3 xs hd hs).trans (congrArg (fun m => 3*m) hlen)⟩
  · exact k3_crt_upper d m hd hd3 upper

def k3Candidate (n d : Nat) : Nat :=
  if d>0 ∧ n%d=0 ∧ d%3≠0 then (n/d)*((d+3)/5) else 0

def k3NineCandidate (n : Nat) : Nat :=
  if n%9=0 then 2*(n/9) else 0

def k3OddFormula (n : Nat) : Nat :=
  ((List.range (n+1)).map (k3Candidate n)).foldr max (k3NineCandidate n)

def k3Formula (n : Nat) : Nat :=
  if n%2=0 then n/2 else k3OddFormula n

theorem k3_zero (n : Nat) : K3HasSize n 0 :=
  ⟨[],List.nil_sublist _,rfl,rfl⟩

theorem k3_max_has_size (n u v : Nat) (hu : K3HasSize n u) (hv : K3HasSize n v) :
    K3HasSize n (max u v) := by
  by_cases h : u≤v
  · rwa [Nat.max_eq_right h]
  · rwa [Nat.max_eq_left (by omega)]

theorem k3_candidate_lower (n d : Nat) : K3HasSize n (k3Candidate n d) := by
  unfold k3Candidate
  split
  next h =>
    obtain ⟨hd,hdiv,hd3⟩ := h
    have e : d*(n/d)=n := by have := Nat.mod_add_div n d; omega
    have hh := k3_lift_lower d (n/d) hd hd3
    rw [e] at hh
    exact hh
  next h => exact k3_zero n

theorem k3_nine_candidate_lower (n : Nat) : K3HasSize n (k3NineCandidate n) := by
  unfold k3NineCandidate
  split
  next h =>
    have e : 9*(n/9)=n := by omega
    have hh := k3_nine_lower (n/9)
    rw [e] at hh
    exact hh
  next h => exact k3_zero n

theorem k3_fold_lower (n : Nat) (ds : List Nat) :
    K3HasSize n ((ds.map (k3Candidate n)).foldr max (k3NineCandidate n)) := by
  induction ds with
  | nil => exact k3_nine_candidate_lower n
  | cons d ds ih =>
    exact k3_max_has_size n _ _ (k3_candidate_lower n d) ih

theorem k3_formula_lower (n : Nat) (hn : 0<n) : K3HasSize n (k3Formula n) := by
  unfold k3Formula
  split
  next h =>
    have e : 2*(n/2)=n := by omega
    have hh := modular_even_odd_exact (n/2) 3 0 (by omega) (by decide) (by decide)
    rw [e] at hh
    exact ⟨oddResidues (n/2),hh.1,hh.2.1,hh.2.2.1⟩
  next h => exact k3_fold_lower n (List.range (n+1))

end Epistemic
namespace Epistemic

def negTwo (n x : Nat) : Nat :=
  if x=0 then 0 else if 2*x<n then n-2*x else 2*n-2*x

theorem negTwo_bounded (n x : Nat) (hn : n%2=1) (hx : x<n) :
    negTwo n x<n := by
  unfold negTwo
  split <;> try omega
  split <;> omega

theorem negTwo_injective (n x y : Nat) (hn : n%2=1) (hx : x<n) (hy : y<n)
    (he : negTwo n x=negTwo n y) : x=y := by
  by_cases hx0 : x=0 <;> by_cases hy0 : y=0 <;>
    by_cases h1 : 2*x<n <;> by_cases h2 : 2*y<n <;>
      simp [negTwo,hx0,hy0,h1,h2] at he <;> omega

theorem negTwo_sum (n x : Nat) (hx : x<n) :
    ∃ q : Nat, negTwo n x+2*x=q*n := by
  by_cases hx0 : x=0
  · exact ⟨0,by simp [negTwo,hx0]⟩
  by_cases h : 2*x<n
  · exact ⟨1,by simp [negTwo,hx0,h]; omega⟩
  · exact ⟨2,by simp [negTwo,hx0,h]; omega⟩

theorem negTwo_relation (n x : Nat) (hx : x<n) :
    (negTwo n x+3*x)%n=x := by
  obtain ⟨q,hq⟩ := negTwo_sum n x hx
  have he : negTwo n x+3*x=x+q*n := by omega
  rw [he,Nat.add_mul_mod_self_right,Nat.mod_eq_of_lt hx]

theorem negTwo_twice (n x : Nat) (hn : n%2=1) (hx : x<n) :
    negTwo n (negTwo n x) = (4*x)%n := by
  obtain ⟨q,hq⟩ := negTwo_sum n x hx
  have hb := negTwo_bounded n x hn hx
  obtain ⟨r,hr⟩ := negTwo_sum n (negTwo n x) hb
  have he : negTwo n (negTwo n x)+(q+q)*n=4*x+r*n := by
    rw [Nat.add_mul]
    omega
  have hm := congrArg (·%n) he
  change (negTwo n (negTwo n x)+(q+q)*n)%n=(4*x+r*n)%n at hm
  rw [Nat.add_mul_mod_self_right,Nat.add_mul_mod_self_right,
      Nat.mod_eq_of_lt (negTwo_bounded n _ hn hb)] at hm
  exact hm

def k3Triple (n : Nat) (xs : List Nat) : List Nat :=
    xs ++ xs.map (negTwo n) ++ (xs.map (negTwo n)).map (negTwo n)

theorem k3_triple_valid (n : Nat) (hn : n%2=1)
    (xs : List Nat) (hs : xs.Sublist (List.range n)) (hf : modularFree n 1 3 0 xs=true) :
    (k3Triple n xs).Nodup ∧ (∀ x∈k3Triple n xs, x<n) ∧ 0∉k3Triple n xs := by
  let ys := xs.map (negTwo n)
  let zs := ys.map (negTwo n)
  have hb : ∀ x∈xs,x<n := fun x hx => List.mem_range.mp (hs.subset hx)
  have hb' : ∀ x∈ys,x<n := by
    intro x hx
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hx
    exact negTwo_bounded n v hn (hb v hv)
  have hb'' : ∀ x∈zs,x<n := by
    intro x hx
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hx
    exact negTwo_bounded n v hn (hb' v hv)
  have map_nd : ∀ ws : List Nat, ws.Nodup → (∀ x∈ws,x<n) → (ws.map (negTwo n)).Nodup := by
    intro ws wnd wb
    unfold List.Nodup
    rw [List.pairwise_map]
    apply List.Pairwise.imp_of_mem (l:=ws) (R:=fun x y => x≠y)
    · intro x y hx hy hne he
      exact hne (negTwo_injective n x y hn (wb x hx) (wb y hy) he)
    · exact wnd
  have nd0 := List.Nodup.sublist hs List.nodup_range
  have nd1 : ys.Nodup := map_nd xs nd0 hb
  have nd2 : zs.Nodup := map_nd ys nd1 hb'
  have d01 : ∀ x∈xs, ∀ y∈ys, x≠y := by
    intro x hx y hy he
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hy
    have hh := (modular_free_spec _ _ _ _ _).mp hf x hx v hv
    apply hh
    rw [he,Nat.one_mul,Nat.add_zero,negTwo_relation n v (hb v hv)]
    exact hv
  have d02 : ∀ x∈xs, ∀ z∈zs, x≠z := by
    intro x hx z hz he
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hz
    obtain ⟨w,hw,rfl⟩ := List.mem_map.mp hv
    have hh := (modular_free_spec _ _ _ _ _).mp hf w hw w hw
    apply hh
    rw [Nat.one_mul,Nat.add_zero,show w+3*w=4*w by omega,← negTwo_twice n w hn (hb w hw),← he]
    exact hx
  have d12 : ∀ y∈ys, ∀ z∈zs, y≠z := by
    intro y hy z hz he
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hy
    obtain ⟨w,hw,rfl⟩ := List.mem_map.mp hz
    exact d01 v hv w hw (negTwo_injective n v w hn (hb v hv) (hb' w hw) he)
  let all := xs++ys++zs
  have nd : all.Nodup := by
    unfold all List.Nodup
    apply List.pairwise_append.mpr
    refine ⟨List.pairwise_append.mpr ⟨nd0,nd1,d01⟩,nd2,?_⟩
    intro x hx z hz
    rcases List.mem_append.mp hx with hx|hx
    · exact d02 x hx z hz
    · exact d12 x hx z hz
  have no0 : 0∉xs := by
    intro h
    exact (modular_free_spec _ _ _ _ _).mp hf 0 h 0 h (by simpa using h)
  have no0map : ∀ ws : List Nat, (∀ x∈ws,x<n) → 0∉ws → 0∉ws.map (negTwo n) := by
    intro ws wb h0 hz
    obtain ⟨v,hv,he⟩ := List.mem_map.mp hz
    have e : negTwo n v=negTwo n 0 := by simpa [negTwo] using he
    exact h0 (negTwo_injective n v 0 hn (wb v hv) (by omega) e ▸ hv)
  have no1 : 0∉ys := no0map xs hb no0
  have no2 : 0∉zs := no0map ys hb' no1
  have noall : 0∉all := by simp [all,no0,no1,no2]
  refine ⟨nd,?_,noall⟩
  intro x h
  rcases List.mem_append.mp h with h|h
  · rcases List.mem_append.mp h with h|h
    · exact hb x h
    · exact hb' x h
  · exact hb'' x h

theorem k3_odd_upper (n : Nat) (hn : n%2=1)
    (xs : List Nat) (hs : xs.Sublist (List.range n)) (hf : modularFree n 1 3 0 xs=true) :
    3*xs.length+1≤n := by
  obtain ⟨nd,hb,h0⟩ := k3_triple_valid n hn xs hs hf
  have hh := bounded_nodup_length n (0::k3Triple n xs) (List.nodup_cons.mpr ⟨h0,nd⟩) (by
    intro x hx
    rcases List.mem_cons.mp hx with h|h
    · omega
    · exact hb x h)
  simp [k3Triple] at hh
  omega

end Epistemic
namespace Epistemic

theorem negTwo_mod3 (d x : Nat) (hx : x<3*d) :
    negTwo (3*d) x%3=x%3 := by
  obtain ⟨q,hq⟩ := negTwo_sum (3*d) x hx
  have h : (negTwo (3*d) x+2*x)%3=0 := by rw [hq,Nat.mul_comm 3 d,← Nat.mul_assoc,Nat.mul_mod]; simp
  rw [Nat.add_mod (negTwo (3*d) x) (2*x) 3,Nat.mul_mod 2 x 3] at h
  have h1 := Nat.mod_lt (negTwo (3*d) x) (by decide : 0<3)
  have h2 := Nat.mod_lt x (by decide : 0<3)
  omega

theorem k3_free_sublist (n : Nat) (xs ys : List Nat) (hs : ys.Sublist xs)
    (hf : modularFree n 1 3 0 xs=true) : modularFree n 1 3 0 ys=true := by
  apply (modular_free_spec _ _ _ _ _).mpr
  intro x hx y hy hz
  exact (modular_free_spec _ _ _ _ _).mp hf x (hs.subset hx) y (hs.subset hy) (hs.subset hz)

theorem k3_fibre_upper (d r : Nat) (hn : (3*d)%2=1) (hr : r<3)
    (xs : List Nat) (hs : xs.Sublist (List.range (3*d))) (hf : modularFree (3*d) 1 3 0 xs=true) :
    3*(fibre3 r xs).length≤d := by
  let f := fibre3 r xs
  have hsub : f.Sublist xs := List.filter_sublist
  have hfr : ∀ x∈f,x%3=r := by
    intro x hx
    simpa [f,fibre3] using (List.mem_filter.mp hx).2
  obtain ⟨hnd,hb,_⟩ := k3_triple_valid (3*d) hn f (hsub.trans hs) (k3_free_sublist _ _ _ hsub hf)
  have hrall : ∀ x∈k3Triple (3*d) f,x%3=r := by
    intro x hx
    rcases List.mem_append.mp hx with hx|hx
    · rcases List.mem_append.mp hx with hx|hx
      · exact hfr x hx
      · obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hx
        rw [negTwo_mod3 d v (List.mem_range.mp (hs.subset (hsub.subset hv))),hfr v hv]
    · obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hx
      obtain ⟨w,hw,rfl⟩ := List.mem_map.mp hv
      have hw' := List.mem_range.mp (hs.subset (hsub.subset hw))
      rw [negTwo_mod3 d _ (negTwo_bounded _ _ hn hw'),negTwo_mod3 d w hw',hfr w hw]
  let target := liftResidues 3 d [r]
  have htarget : target.Sublist (List.range (3*d)) := List.filter_sublist
  have hlen := nodup_length_subset (k3Triple (3*d) f) target hnd
    (List.Nodup.sublist htarget List.nodup_range) (by
      intro x hx
      apply List.mem_filter.mpr
      exact ⟨List.mem_range.mpr (hb x hx),by simp [hrall x hx]⟩)
  have hs1 : ([r] : List Nat).Sublist (List.range 3) := by
    have hh := List.mem_range.mpr hr
    exact List.singleton_sublist.mpr hh
  change (k3Triple (3*d) f).length≤(liftResidues 3 d [r]).length at hlen
  rw [lift_length 3 d [r] (by decide) hs1] at hlen
  simp [k3Triple] at hlen
  change 3*f.length≤d
  omega

def k3NoMultiples3 (xs : List Nat) : Prop := ∀ x∈xs,x%3≠0

theorem k3_restricted_nine_upper (h : Nat) (hn : (9*h)%2=1)
    (xs : List Nat) (hs : xs.Sublist (List.range (9*h))) (hf : modularFree (9*h) 1 3 0 xs=true)
    (hno : k3NoMultiples3 xs) : xs.length≤2*h := by
  have he : 3*(3*h)=9*h := by omega
  have h1 := k3_fibre_upper (3*h) 1 (by rwa [he]) (by decide) xs (by rwa [he]) (by rwa [he])
  have h2 := k3_fibre_upper (3*h) 2 (by rwa [he]) (by decide) xs (by rwa [he]) (by rwa [he])
  have h0 : fibre3 0 xs=[] := by
    apply List.eq_nil_iff_forall_not_mem.mpr
    intro x hx
    have hh : x∈xs ∧ x%3=0 := by simpa [fibre3] using (List.mem_filter.mp hx)
    exact hno x hh.1 hh.2
  have ht := fibre3_total xs
  rw [h0] at ht
  simp at ht
  omega

theorem k3_restricted_nine_exact (h : Nat) (hn : (9*h)%2=1) :
    (∃ xs : List Nat, xs.Sublist (List.range (9*h)) ∧ modularFree (9*h) 1 3 0 xs=true ∧
      k3NoMultiples3 xs ∧ xs.length=2*h) ∧
    (∀ xs : List Nat, xs.Sublist (List.range (9*h)) → modularFree (9*h) 1 3 0 xs=true →
      k3NoMultiples3 xs → xs.length≤2*h) := by
  have hs : ([1,2]:List Nat).Sublist (List.range 9) := by decide
  have hf : modularFree 9 1 3 0 [1,2]=true := by decide
  refine ⟨⟨liftResidues 9 h [1,2],List.filter_sublist,lift_free 9 h [1,2] hf,?_,?_⟩,
    k3_restricted_nine_upper h hn⟩
  · intro x hx
    have hh : x%9∈([1,2]:List Nat) := by simpa [liftResidues] using (List.mem_filter.mp hx).2
    have hh' : x%9=1 ∨ x%9=2 := by simpa using hh
    have he := Nat.mod_mod_of_dvd x (by decide : 3∣9)
    rcases hh' with e|e <;> rw [e] at he <;> omega
  · rw [lift_length 9 h [1,2] (by decide) hs]
    simp [Nat.mul_comm]

end Epistemic
namespace Epistemic

theorem k3_odd_floor (n : Nat) (hn : n%2=1)
    (xs : List Nat) (hs : xs.Sublist (List.range n)) (hf : modularFree n 1 3 0 xs=true) :
    xs.length≤(n-1)/3 := by
  have hh := k3_odd_upper n hn xs hs hf
  omega

theorem k3_even_exact (r : Nat) (hr : 0<r) : K3Maximum (2*r) r := by
  have hh := modular_even_odd_exact r 3 0 hr (by decide) (by decide)
  exact ⟨⟨oddResidues r,hh.1,hh.2.1,hh.2.2.1⟩,hh.2.2.2⟩

theorem k3_counterexample_has_multiple3 (h : Nat) (hn : (9*h)%2=1)
    (xs : List Nat) (hs : xs.Sublist (List.range (9*h))) (hf : modularFree (9*h) 1 3 0 xs=true)
    (hbig : 2*h<xs.length) : ∃ x∈xs,x%3=0 := by
  apply Classical.byContradiction
  intro hnoth
  have hn' : k3NoMultiples3 xs := by
    intro x hx he
    exact hnoth ⟨x,hx,he⟩
  have he := k3_restricted_nine_upper h hn xs hs hf hn'
  omega

end Epistemic

namespace Epistemic
#print axioms nodup_length_subset
#print axioms canonical_mem
#print axioms canonical_length
#print axioms interval_nodup
#print axioms interval_bounded
#print axioms k3_interval_free
#print axioms solve_three_aux
#print axioms solve_three
#print axioms k3_base_lower
#print axioms lift_length
#print axioms lift_free
#print axioms k3_lift_lower
#print axioms k3_nine_lower
#print axioms mod3_mul_inj_small
#print axioms equal_mod_three_d
#print axioms fibre3_total
#print axioms k3_project_fibre
#print axioms k3_crt_upper
#print axioms k3_crt_exact
#print axioms k3_zero
#print axioms k3_max_has_size
#print axioms k3_candidate_lower
#print axioms k3_nine_candidate_lower
#print axioms k3_fold_lower
#print axioms k3_formula_lower
#print axioms negTwo_bounded
#print axioms negTwo_injective
#print axioms negTwo_sum
#print axioms negTwo_relation
#print axioms negTwo_twice
#print axioms k3_triple_valid
#print axioms k3_odd_upper
#print axioms negTwo_mod3
#print axioms k3_free_sublist
#print axioms k3_fibre_upper
#print axioms k3_restricted_nine_upper
#print axioms k3_restricted_nine_exact
#print axioms k3_odd_floor
#print axioms k3_even_exact
#print axioms k3_counterexample_has_multiple3
end Epistemic
