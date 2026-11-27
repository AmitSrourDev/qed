import Qed

-- line 4: claim square_of_sum: all a b in R: (a + b)^2 == a^2 + 2*a*b + b^2
theorem square_of_sum : ∀ a b : ℝ, (a + b) ^ 2 = a ^ 2 + 2 * a * b + b ^ 2 := by
  intro a b
  ring

-- line 10: claim exists_square: some n in N: n * n == 49
theorem exists_square : ∃ n : ℕ, n * n = 49 := by
  use (discharger := skip) 7
  norm_num

-- line 16: claim no_largest: all n in Z: some m in Z: m > n
theorem no_largest : ∀ n : ℤ, ∃ m : ℤ, m > n := by
  intro n
  use (discharger := skip) n + 1
  linarith

-- line 23: claim square_gt: all x in R: x > 2 => x^2 > 4
theorem square_gt : ∀ x : ℝ, x > 2 → x ^ 2 > 4 := by
  intro x
  intro h
  nlinarith

-- line 30: claim both: all x in R: x > 1 => (x > 0 and x^2 > 1)
theorem both : ∀ x : ℝ, x > 1 → x > 0 ∧ x ^ 2 > 1 := by
  intro x
  intro h
  constructor
  linarith
  nlinarith

-- line 38: claim one_side: all n in N: n == 0 or n >= 1
theorem one_side : ∀ n : ℕ, n = 0 ∨ n ≥ 1 := by
  intro n
  omega

-- line 44: all n in N: n^2 >= n
example : ∀ n : ℕ, n ^ 2 ≥ n := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 45: all n in N: n^2 >= n + 1       # false — Lean finds a counterexample
example : ∀ n : ℕ, n ^ 2 ≥ n + 1 := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

