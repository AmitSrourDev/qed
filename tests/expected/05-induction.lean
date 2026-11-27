import Qed

-- line 3: claim diff_squares: all a b in R: (a - b) * (a + b) == a^2 - b^2
theorem diff_squares : ∀ a b : ℝ, (a - b) * (a + b) = a ^ 2 - b ^ 2 := by
  intro a b
  calc (a - b) * (a + b) = a * a + a * b - b * a - b * b := by ring
      _ = a ^ 2 - b ^ 2 := by ring

-- line 10: claim gauss: all n in N: (sum i in 0..n: i) * 2 == n * (n + 1)
theorem gauss : ∀ n : ℕ, (∑ i ∈ Finset.range (n + 1), i) * 2 = n * (n + 1) := by
  intro n
  induction' n with k ih
  simp
  rw [Finset.sum_range_succ, add_mul, ih]
  ring

-- line 18: claim am_gm: all a b in R: a * b <= (a^2 + b^2) / 2
theorem am_gm : ∀ a b : ℝ, a * b ≤ (a ^ 2 + b ^ 2) / 2 := by
  intro a b
  nlinarith [sq_nonneg (a - b)]

