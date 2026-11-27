import Qed

-- line 2: 1+1 == 2 == 2*1
example : (1 : ℤ) + 1 = 2 ∧ (2 : ℤ) = 2 * 1 := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 3: 0 < 1 <= 1 < 2
example : (0 : ℤ) < 1 ∧ (1 : ℤ) ≤ 1 ∧ (1 : ℤ) < 2 := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 4: 2 dvd 4 dvd 12
example : (2 : ℤ) ∣ 4 ∧ (4 : ℤ) ∣ 12 := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 5: 17 equiv 5 equiv 2 (mod 3)
example : (17 : ℤ) ≡ 5 [ZMOD 3] ∧ (5 : ℤ) ≡ 2 [ZMOD 3] := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 8: claim between: all x in R: x >= 5 => 0 < x <= 2*x
theorem between : ∀ x : ℝ, x ≥ 5 → 0 < x ∧ x ≤ 2 * x := by
  intro x
  intro h
  constructor
  linarith
  linarith

-- line 17: claim cong_one: all k in Z: 3*k + 1 equiv 1 (mod 3)
theorem cong_one : ∀ k : ℤ, 3 * k + 1 ≡ 1 [ZMOD 3] := by
  intro k
  rw [Int.modEq_iff_dvd]
  use (discharger := skip) -k
  ring

-- line 24: claim sandwich: all A B in Set(Z): A cap B sub A sub A cup B
theorem sandwich : ∀ A B : Set ℤ, A ∩ B ⊆ A ∧ A ⊆ A ∪ B := by
  intro A B
  constructor
  intro x hx
  obtain ⟨h₁, h₂⟩ := hx
  apply h₁
  intro x hx
  left
  apply hx

-- line 36: claim span_chain: all u v w in R^3: span {u} sub span {u, v} sub span {u, v, w}
theorem span_chain : ∀ u v w : Fin 3 → ℝ, Submodule.span ℝ ({u} : Set (Fin 3 → ℝ)) ≤ Submodule.span ℝ ({u, v} : Set (Fin 3 → ℝ)) ∧ Submodule.span ℝ ({u, v} : Set (Fin 3 → ℝ)) ≤ Submodule.span ℝ ({u, v, w} : Set (Fin 3 → ℝ)) := by
  intro u v w
  constructor
  apply Submodule.span_mono
  simp
  apply Submodule.span_mono
  intro x hx
  simp at hx
  simp
  rcases hx with h₁ | h₂
  left
  apply h₁
  right
  left
  apply h₂

