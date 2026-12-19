import Std

-- Arbitrary universe, not a finite test. Deleting a superset constraint
-- preserves the complete Boolean feasible region.
theorem edge_delete {V : Type} (A B X : V → Prop)
    (h : ∀ i, A i → B i) :
    (¬ (∀ i, A i → X i) ∧ ¬ (∀ i, B i → X i)) ↔
    ¬ (∀ i, A i → X i) := by
  constructor
  · exact And.left
  · intro ha
    exact ⟨ha, fun hb => ha (fun i hi => hb i (h i hi))⟩
#print axioms edge_delete

-- Graph exchange. X is independent, contains u, and u conflicts with v.
-- Every neighbor of v other than u is a neighbor of u.
theorem exchange_feasible {V : Type} [DecidableEq V]
    (adj : V → V → Prop) (X : V → Prop) (u v : V)
    (hne : u ≠ v) (hsym : ∀ a b, adj a b → adj b a)
    (hloop : ∀ a, ¬ adj a a)
    (hconf : adj u v) (hu : X u)
    (hind : ∀ a b, X a → X b → ¬ adj a b)
    (hcover : ∀ j, j ≠ u → adj v j → adj u j) :
    ∀ a b, ((X a ∧ a ≠ u) ∨ a = v) →
      ((X b ∧ b ≠ u) ∨ b = v) → ¬ adj a b := by
  intro a b ha hb hab
  rcases ha with ha | ha <;> rcases hb with hb | hb
  · exact hind a b ha.1 hb.1 hab
  · subst b
    exact hind u a hu ha.1 (hcover a ha.2 (hsym a v hab))
  · subst a
    exact hind u b hu hb.1 (hcover b hb.2 hab)
  · subst a; subst b
    exact hloop v hab
#print axioms exchange_feasible

theorem exchange_weight (base wu wv : Nat) (h : wu ≤ wv) :
    base + wu ≤ base + wv := Nat.add_le_add_left h base
#print axioms exchange_weight

-- Every constraint belongs to at least one of the two independent blocks.
-- The conjunction is equivalent to independent local feasibility checks.
theorem factor_feasible {E : Type} (F L R ok : E → Prop)
    (hcover : ∀ e, F e → L e ∨ R e) :
    (∀ e, F e → ok e) ↔
    ((∀ e, F e → L e → ok e) ∧ (∀ e, F e → R e → ok e)) := by
  constructor
  · intro h
    exact ⟨fun e he _ => h e he, fun e he _ => h e he⟩
  · intro h e he
    rcases hcover e he with hl | hr
    · exact h.1 e he hl
    · exact h.2 e he hr
#print axioms factor_feasible

theorem factor_bound (v1 v2 b1 b2 : Nat) (h1 : v1 ≤ b1) (h2 : v2 ≤ b2) :
    v1 + v2 ≤ b1 + b2 := Nat.add_le_add h1 h2
#print axioms factor_bound

theorem exchange_cannot_both {V : Type} (adj : V → V → Prop)
    (X : V → Prop) (u v : V) (hu : X u) (hconf : adj u v)
    (hind : ∀ a b, X a → X b → ¬ adj a b) : ¬ X v :=
  fun hv => hind u v hu hv hconf
#print axioms exchange_cannot_both

theorem factor_local {V : Type} (e block X : V → Prop)
    (h : ∀ i, e i → block i) :
    (∀ i, e i → X i) ↔ (∀ i, e i → X i ∧ block i) := by
  constructor
  · intro hx i hi
    exact ⟨hx i hi,h i hi⟩
  · intro hx i hi
    exact (hx i hi).1
#print axioms factor_local
