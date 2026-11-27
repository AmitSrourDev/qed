import Qed

-- line 2: 2 + 3*4
#eval (2 : ℤ) + 3 * 4

-- line 3: 7/2 + 1/3                      # division gives exact fractions
#eval (7 : ℚ) / 2 + 1 / 3

-- line 4: 2^10 > 1000                    # statements are decided: true / false
example : (2 : ℤ) ^ 10 > 1000 := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 5: 17 mod 5
#eval (17 : ℤ) % 5

-- line 6: gcd(84, 36)
#eval gcd (84 : ℤ) 36

-- line 7: 10!
#eval Nat.factorial (10 : ℕ)

-- line 8: prime 97
example : Nat.Prime (97 : ℕ) := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 9: prime 91                       # false: Lean proves 91 = 7 * 13 is not prime
example : Nat.Prime (91 : ℕ) := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 10: choose(10, 3)
#eval Nat.choose (10 : ℕ) 3

-- line 11: let price := 120
def price := (120 : ℤ)

-- line 12: price * 3 / 4
#eval price * 3 / 4

-- line 13: f(x) := x^2 - 2*x + 1
def f (x : ℚ) := x ^ 2 - 2 * x + 1

-- line 14: f(5)
#eval f 5

-- line 15: f(1) == 0
example : f 1 = 0 := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

