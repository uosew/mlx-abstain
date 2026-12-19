-- Generated from the frozen rule archive, not manually authored.
import Std
set_option maxHeartbeats 0

theorem rule_6bc38d72f02bea380ff8 (x0 x1 x2 x3 x4 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x4 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> decide
#print axioms rule_6bc38d72f02bea380ff8

theorem rule_e81bc45eb48f3a1c70d4 (x0 x1 x2 x3 x4 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x0 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x3 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x3 = true ∧ x4 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) ≤ 2 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> decide
#print axioms rule_e81bc45eb48f3a1c70d4

theorem rule_8a9dd19bdea77d7f3249 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x1 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x3 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_8a9dd19bdea77d7f3249

theorem rule_9327fd977f1a61475783 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x4 = true) ∧ ¬ (x1 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_9327fd977f1a61475783

theorem rule_176d6053f0744e9cd240 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x0 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x4 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_176d6053f0744e9cd240

theorem rule_45cbdb0c69af8519f40b (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x0 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_45cbdb0c69af8519f40b

theorem rule_520882eb92f58f488932 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x0 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x3 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_520882eb92f58f488932

theorem rule_7451fe8c3c8e11a7a982 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x5 = true) ∧ ¬ (x0 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x4 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_7451fe8c3c8e11a7a982

theorem rule_b83d844b386ca7f960dc (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x4 = true) ∧ ¬ (x1 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_b83d844b386ca7f960dc

theorem rule_655a60b8eaf2988b0156 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x0 = true ∧ x2 = true) ∧ ¬ (x1 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_655a60b8eaf2988b0156

theorem rule_d1ac6d5d5a1352d32f39 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x2 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x0 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x3 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_d1ac6d5d5a1352d32f39

theorem rule_51176b9ec29d25f73bde (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x1 = true ∧ x4 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x5 = true) ∧ ¬ (x1 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_51176b9ec29d25f73bde

theorem rule_a1f13a02814689a3cae7 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x2 = true) ∧ ¬ (x0 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_a1f13a02814689a3cae7

theorem rule_eb075c325d59e234ec9a (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x2 = true) ∧ ¬ (x0 = true ∧ x1 = true ∧ x6 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x1 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 4 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_eb075c325d59e234ec9a

theorem rule_f850acfee56c759e8e85 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x2 = true) ∧ ¬ (x0 = true ∧ x1 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x4 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x6 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x0 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x1 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x5 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_f850acfee56c759e8e85

theorem rule_5a6c418bd0d30e124d91 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true) ∧ ¬ (x0 = true ∧ x1 = true ∧ x6 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x5 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x1 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x4 = true) ∧ ¬ (x3 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_5a6c418bd0d30e124d91

theorem rule_854b4410a22954ccf6f2 (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x0 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x0 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x1 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x4 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_854b4410a22954ccf6f2

theorem rule_fca4271d3c9e8ad70eaf (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x5 = true) ∧ ¬ (x0 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x6 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x4 = true) ∧ ¬ (x2 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x5 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_fca4271d3c9e8ad70eaf

theorem rule_63235edacce84950681d (x0 x1 x2 x3 x4 x5 x6 : Bool) :
    (¬ (x0 = true ∧ x1 = true ∧ x2 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x3 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x4 = true) ∧ ¬ (x0 = true ∧ x2 = true ∧ x5 = true) ∧ ¬ (x0 = true ∧ x3 = true ∧ x5 = true) ∧ ¬ (x0 = true ∧ x4 = true ∧ x6 = true) ∧ ¬ (x0 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x1 = true ∧ x2 = true ∧ x3 = true) ∧ ¬ (x1 = true ∧ x3 = true ∧ x4 = true) ∧ ¬ (x1 = true ∧ x5 = true) ∧ ¬ (x2 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x5 = true ∧ x6 = true) ∧ ¬ (x3 = true ∧ x6 = true) ∧ ¬ (x4 = true ∧ x5 = true) ∧ ¬ (x4 = true ∧ x6 = true)) → (if x0 then (1 : Nat) else 0) + (if x1 then (1 : Nat) else 0) + (if x2 then (1 : Nat) else 0) + (if x3 then (1 : Nat) else 0) + (if x4 then (1 : Nat) else 0) + (if x5 then (1 : Nat) else 0) + (if x6 then (1 : Nat) else 0) ≤ 3 := by
  cases x0 <;> cases x1 <;> cases x2 <;> cases x3 <;> cases x4 <;> cases x5 <;> cases x6 <;> decide
#print axioms rule_63235edacce84950681d
