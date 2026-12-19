import Std
set_option maxHeartbeats 0
set_option maxRecDepth 8192

local instance fin3forall (p : Fin 3 → Prop) [∀ i, Decidable (p i)] : Decidable (∀ i, p i) :=
  decidable_of_iff (p 0 ∧ p 1 ∧ p 2) (by
    constructor
    · intro h i
      have hi := i.isLt
      have hv : i.val = 0 ∨ i.val = 1 ∨ i.val = 2 := by omega
      rcases hv with a|a|a
      · have : i = 0 := Fin.ext a
        simpa [this] using h.1
      · have : i = 1 := Fin.ext a
        simpa [this] using h.2.1
      · have : i = 2 := Fin.ext a
        simpa [this] using h.2.2
    · intro h
      exact ⟨h 0,h 1,h 2⟩)

set_option synthInstance.maxSize 100000 in
theorem obstruction : ∀ m13 m7 m3 m1 p3 p5 p9 p11 : Fin 3,
  ¬ (¬ (((m1.val + 2) % 3) = m3.val ∧ ((m1.val + 2) % 3) = p9.val) ∧
    ¬ (m13.val = m7.val ∧ m13.val = m1.val) ∧
    ¬ (((p5.val + 1) % 3) = m7.val ∧ ((p5.val + 1) % 3) = p11.val) ∧
    ¬ (m3.val = ((m1.val + 1) % 3) ∧ m3.val = p3.val) ∧
    ¬ (m13.val = ((m1.val + 1) % 3) ∧ m13.val = p5.val) ∧
    ¬ (m1.val = p5.val ∧ m1.val = m1.val) ∧
    ¬ (m1.val = p3.val ∧ m1.val = m1.val) ∧
    ¬ (m3.val = m1.val ∧ m3.val = m1.val) ∧
    ¬ (m1.val = ((m3.val + 1) % 3) ∧ m1.val = p9.val) ∧
    ¬ (((m1.val + 1) % 3) = p5.val ∧ ((m1.val + 1) % 3) = p11.val) ∧
    ¬ (((m1.val + 2) % 3) = p3.val ∧ ((m1.val + 2) % 3) = p5.val) ∧
    ¬ (m1.val = m1.val ∧ m1.val = p11.val) ∧
    ¬ (((m3.val + 2) % 3) = m7.val ∧ ((m3.val + 2) % 3) = p9.val) ∧
    ¬ (m7.val = m3.val ∧ m7.val = ((m1.val + 1) % 3)) ∧
    ¬ (((m1.val + 1) % 3) = p3.val ∧ ((m1.val + 1) % 3) = p9.val) ∧
    ¬ (m13.val = ((m1.val + 2) % 3) ∧ m13.val = p3.val)) := by decide
#print axioms obstruction
