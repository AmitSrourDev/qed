import Qed

-- line 3: claim even_sq: all n in Z: even n => even (n^2)
theorem even_sq : ∀ n : ℤ, Even n → Even (n ^ 2) := by
  intro n
  intro h
  obtain ⟨k, hk⟩ := h
  use (discharger := skip) 2 * k ^ 2
  rw [hk]
  ring

-- line 12: claim odd_sq: all n in Z: odd n => odd (n^2)
theorem odd_sq : ∀ n : ℤ, Odd n → Odd (n ^ 2) := by
  intro n
  intro h
  obtain ⟨k, hk⟩ := h
  use (discharger := skip) 2 * k ^ 2 + 2 * k
  rw [hk]
  ring

-- line 21: claim seven_divides: 7 dvd 21
theorem seven_divides : (7 : ℤ) ∣ 21 := by
  use (discharger := skip) 3
  norm_num

-- line 26: claim dvd_sum: all a b c in Z: a dvd b => a dvd c => a dvd (b + c)
theorem dvd_sum : ∀ a b c : ℤ, a ∣ b → a ∣ c → a ∣ b + c := by
  intro a b c
  intro hb hc
  obtain ⟨x, hx⟩ := hb
  obtain ⟨y, hy⟩ := hc
  use (discharger := skip) x + y
  rw [hx, hy]
  ring

