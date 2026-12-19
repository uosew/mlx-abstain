import Std
set_option autoImplicit false
namespace K3Search

-- Independent verifier. A candidate may be proposed by any search algorithm;
-- only this small checker and its soundness proof are trusted.
inductive Cert where
  | bound
  | conflict (x y : Int)
  | force (v x y : Int) (rest : Cert)
  | split (v : Int) (inside outside : Cert)
deriving Repr

def mass (w : List (Int × Nat)) (f : Int → Bool) : Nat :=
  (w.map (fun c => if f c.1 then c.2 else 0)).sum

def covered (ys : List Int) (f : Int → Bool) : Prop :=
  ∀ x ∈ ys, f x = true

def absent (ns : List Int) (f : Int → Bool) : Prop :=
  ∀ x ∈ ns, f x = false

def eqFree (f : Int → Bool) : Prop :=
  ∀ x y, f x = true → f y = true → f (x+3*y) = false

def cap (w : List (Int × Nat)) (ns : List Int) : Nat :=
  mass w (fun x => !(ns.contains x))

def check (w : List (Int × Nat)) (m : Nat) (ys ns : List Int) : Cert → Bool
  | .bound => decide (cap w ns ≤ m)
  | .conflict x y => ys.contains x && ys.contains y && ys.contains (x+3*y)
  | .force v x y t =>
      (ys.contains x || x == v) &&
      (ys.contains y || y == v) &&
      (ys.contains (x+3*y) || x+3*y == v) &&
      check w m ys (v::ns) t
  | .split v a b =>
      check w m (v::ys) ns a && check w m ys (v::ns) b

theorem mass_mono (w : List (Int × Nat)) (f g : Int → Bool)
    (h : ∀ x, f x = true → g x = true) : mass w f ≤ mass w g := by
  induction w with
  | nil => simp [mass]
  | cons a w ih =>
    have hh : (if f a.1 then a.2 else 0) ≤ (if g a.1 then a.2 else 0) := by
      cases hf : f a.1
      · simp
      · simp [hf,h _ hf]
    simpa [mass] using Nat.add_le_add hh ih

theorem check_sound (w : List (Int × Nat)) (m : Nat) (t : Cert)
    (ys ns : List Int) (f : Int → Bool)
    (hc : check w m ys ns t = true) (hy : covered ys f) (hn : absent ns f)
    (hf : eqFree f) : mass w f ≤ m := by
  induction t generalizing ys ns with
  | bound =>
    have hcap : cap w ns ≤ m := by simpa [check] using hc
    apply Nat.le_trans (mass_mono w f (fun x => !(ns.contains x)) ?_) hcap
    intro x hfx
    cases hx : ns.contains x
    · simpa using hx
    · have hnx : x∈ns := by simpa using hx
      have := hn _ hnx
      simp_all
  | conflict x y =>
    simp [check] at hc
    obtain ⟨⟨hx,hy'⟩,hz⟩ := hc
    have e := hf x y (hy x hx) (hy y hy')
    have he := hy (x+3*y) hz
    simp_all
  | force v x y t ih =>
    simp [check] at hc
    obtain ⟨⟨⟨hx,hy'⟩,hz⟩,ht⟩ := hc
    have hfv : f v = false := by
      cases hv : f v
      · rfl
      · have H : ∀ a : Int, a ∈ ys ∨ a = v → f a = true := by
          intro a ha
          rcases ha with h|h
          · exact hy a h
          · simpa [h] using hv
        have h1 := hf x y (H x hx) (H y hy')
        have h2 := H (x+3*y) hz
        simp_all
    apply ih ys (v::ns) ht hy ?_
    intro a ha
    rcases List.mem_cons.mp ha with h|h
    · simpa [h] using hfv
    · exact hn a h
  | split v a b ia ib =>
    simp [check] at hc
    cases hv : f v
    · apply ib ys (v::ns) hc.2 hy ?_
      intro x hx
      rcases List.mem_cons.mp hx with h|h
      · simpa [h] using hv
      · exact hn x h
    · apply ia (v::ys) ns hc.1 ?_ hn
      intro x hx
      rcases List.mem_cons.mp hx with h|h
      · simpa [h] using hv
      · exact hy x h

theorem certified (w : List (Int × Nat)) (m : Nat) (t : Cert)
    (hc : check w m [] [] t = true) (f : Int → Bool)
    (hf : eqFree f) : mass w f ≤ m :=
  check_sound w m t [] [] f hc (by simp [covered]) (by simp [absent]) hf

-- Generic double-counting transfer, independent of the way columns are obtained.
theorem sum_add_map (xs : List Nat) (f g : Nat → Nat) :
    (xs.map (fun x => f x + g x)).sum = (xs.map f).sum + (xs.map g).sum := by
  induction xs with
  | nil => simp
  | cons a xs ih => simp only [List.map_cons,List.sum_cons,ih]; omega

theorem indicator_sum (xs : List Nat) (f : Nat → Bool) (w : Nat) :
    (xs.map (fun x => if f x then w else 0)).sum = w*(xs.filter f).length := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    cases h : f a <;> simp [h,ih,Nat.mul_succ,Nat.add_comm]

theorem mass_swap (w : List (Int × Nat)) (xs : List Nat) (f : Int → Nat → Bool) :
    (xs.map (fun x => mass w (fun c => f c x))).sum =
      (w.map (fun c => c.2*(xs.filter (f c.1)).length)).sum := by
  induction w with
  | nil =>
    induction xs with
    | nil => simp [mass]
    | cons a xs ih => simp [mass] at *; exact ih
  | cons a w ih =>
    simp only [mass,List.map_cons,List.sum_cons]
    rw [sum_add_map,indicator_sum]
    simp only [mass] at ih
    rw [ih]

theorem rows_bound (xs : List Nat) (f : Nat → Nat) (m : Nat)
    (h : ∀ x∈xs,f x≤m) : (xs.map f).sum ≤ m*xs.length := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have hx := h x (by simp)
    have hrest := ih (fun y hy => h y (by simp [hy]))
    simp only [List.map_cons,List.sum_cons,List.length_cons,Nat.mul_succ]
    omega

theorem col_sum (w : List (Int × Nat)) (xs : List Nat) (f : Int → Nat → Bool) (a : Nat)
    (h : ∀ c∈w,(xs.filter (f c.1)).length=a) :
    (w.map (fun c => c.2*(xs.filter (f c.1)).length)).sum =
      (w.map Prod.snd).sum*a := by
  induction w with
  | nil => simp
  | cons c w ih =>
    have hc := h c (by simp)
    have hw := ih (fun d hd => h d (by simp [hd]))
    simp [hc,hw,Nat.add_mul]

theorem transfer (w : List (Int × Nat)) (m a : Nat) (t : Cert) (xs : List Nat)
    (hc : check w m [] [] t = true) (f : Int → Nat → Bool)
    (hr : ∀ x∈xs,eqFree (fun c => f c x))
    (hcol : ∀ c∈w,(xs.filter (f c.1)).length=a) :
    (w.map Prod.snd).sum*a ≤ m*xs.length := by
  have hh := rows_bound xs (fun x => mass w (fun c => f c x)) m
    (fun x hx => certified w m t hc _ (hr x hx))
  rw [mass_swap w xs f,col_sum w xs f a hcol] at hh
  exact hh

#print axioms transfer

#print axioms certified
end K3Search
