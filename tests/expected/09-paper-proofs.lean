import Qed

-- line 5: Claim (no largest real). ∀ t ∈ ℝ ∃ s ∈ ℝ: s > t.
theorem «no_largest_real» : ∀ t : ℝ, ∃ s : ℝ, s > t := by
  -- Let t ∈ ℝ.
  -- Take s = t + 1.
  -- Then s > t.
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 12: Claim (square of an even number). For every n ∈ ℤ, if n is even then n² is even.
theorem «square_of_an_even_number» : ∀ n : ℤ, Even n → Even (n ^ 2) := by
  -- Let n ∈ ℤ.
  -- Suppose n is even.  (H)
  -- There is k ∈ ℤ with n = 2k, by (H).
  -- Take m = 2k².
  -- Then n² = (2k)² = 2(2k²).
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 21: define a ⊕ b = |a + b| for a, b ∈ ℝ
noncomputable def oplus (a : ℝ) (b : ℝ) := |a + b|

-- line 23: Claim (no neutral element). There is no e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.
theorem «no_neutral_element» : ¬(∃ e : ℝ, ∀ a : ℝ, oplus a e = a) := by
  -- Suppose, for contradiction, there is e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.  (*)
  -- In particular, (−1) ⊕ e = −1.            by (*)
  -- But (−1) ⊕ e = |−1 + e| ≥ 0.
  -- Contradiction.
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 31: Claim (odd numbers add up to a square). For every n ∈ ℕ, ∑ i in 0..n: (2i + 1) = (n + 1)².
theorem «odd_numbers_add_up_to_a_square» : ∀ n : ℕ, ∑ i ∈ Finset.range (n + 1), (2 * i + 1) = (n + 1) ^ 2 := by
  -- Let n ∈ ℕ.
  -- By induction on n.
  -- Base case (n = 0): ∑ i in 0..0: (2i + 1) = (0 + 1)².
  -- ∑ i in 0..0: (2i + 1) = (0 + 1)²
  -- Induction step: Let k ∈ ℕ and suppose ∑ i in 0..k: (2i + 1) = (k + 1)².  (IH)
  -- Let k ∈ ℕ and suppose ∑ i in 0..k: (2i + 1) = (k + 1)²  (IH)
  -- Then ∑ i in 0..k+1: (2i + 1) = (k + 1)² + (2(k + 1) + 1) = (k + 2)²,   by (IH)
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 40: Claim (absolute value). For every x ∈ ℝ, |x| ≥ x.
theorem «absolute_value» : ∀ x : ℝ, |x| ≥ x := by
  -- Let x ∈ ℝ.
  -- Case x ≥ 0:
  -- Then |x| = x.
  -- Otherwise:
  -- Then x < 0 ≤ |x|.
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 49: Claim (intersections keep inclusion). Let A, B, C be sets. If A ⊆ B, then A ∩ C ⊆ B ∩ C.
theorem «intersections_keep_inclusion» {α : Type} (A B C : Set α) : A ⊆ B → A ∩ C ⊆ B ∩ C := by
  -- Suppose A ⊆ B.  (H)
  -- Let x ∈ A ∩ C.
  -- Then x ∈ A and x ∈ C.
  -- So x ∈ B, by (H).
  -- Hence x ∈ B ∩ C.
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 58: Claim (part of an independent family). Let v1, v2, v3 ∈ ℝ^n. If v1, v2, v3 are independent, then v1, v2 are independent.
theorem «part_of_an_independent_family» {n : ℕ} (v₁ v₂ v₃ : Fin n → ℝ) : LinearIndependent ℝ ![v₁, v₂, v₃] → LinearIndependent ℝ ![v₁, v₂] := by
  -- Suppose v₁, v₂, v₃ are independent.  (H)
  -- Let s, t ∈ ℝ with s v₁ + t v₂ = 0.
  -- Then s v₁ + t v₂ + 0 v₃ = 0.
  -- By (H), s = 0 and t = 0.
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

-- line 66: Claim (exchanging a vector). Let V be a vector space. Let u1, u2, u3, w ∈ V and t1, t2, t3 ∈ ℝ. Suppose w = t1 u1 + t2 u2 + t3 u3. (*) If u1, u2, w are independent, then t3 ≠ 0.
theorem «exchanging_a_vector» (V : Type) [AddCommGroup V] [Module ℝ V] (u₁ u₂ u₃ w : V) (t₁ t₂ t₃ : ℝ) (L_star : w = t₁ • u₁ + t₂ • u₂ + t₃ • u₃) : LinearIndependent ℝ ![u₁, u₂, w] → t₃ ≠ 0 := by
  -- Suppose u₁, u₂, w are independent.  (H)
  -- Suppose, for contradiction, t₃ = 0.
  -- Then t₁u₁ + t₂u₂ + (−1)w = 0,             by (*)
  -- By (H), −1 = 0.
  -- Contradiction.
  sorry  -- the Lean of each sentence: qed check FILE --lean OUT

