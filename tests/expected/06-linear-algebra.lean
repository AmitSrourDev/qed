import Qed

-- line 3: let A := [2, 1;
def A : Matrix (Fin 2) (Fin 2) ℚ := !![(2 : ℚ), 1; 1, 3]

-- line 5: let v := [1, 2]
def v : Fin 2 → ℚ := ![(1 : ℚ), 2]

-- line 6: det A
#eval Matrix.det A

-- line 7: A * v
#eval Matrix.mulVec A v

-- line 8: A * A
#eval A * A

-- line 9: transpose A
#eval Matrix.transpose A

-- line 10: det (A * A) == det A * det A
example : Matrix.det (A * A) = Matrix.det A * Matrix.det A := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 11: 3 * v + [1, 1]
#eval (3 : ℚ) • v + ![1, 1]

-- line 13: det I_3
#eval Matrix.det (1 : Matrix (Fin 3) (Fin 3) ℚ)

-- line 14: [1, 2; 3, 4] * [1, 0] == [1, 3]
example : Matrix.mulVec !![(1 : ℚ), 2; 3, 4] ![1, 0] = ![1, 3] := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (group; done) | (module; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 16: claim std_independent: independent [[1, 0], [0, 1]]
theorem std_independent : LinearIndependent ℚ ![![(1 : ℚ), 0], ![0, 1]] := by
  rw [LinearIndependent.pair_iff]
  intro s t
  intro h
  have h₀ : s = 0 := by simpa using congrFun h 0
  have h₁ : t = 0 := by simpa using congrFun h 1
  constructor
  apply h₀
  apply h₁

-- line 27: claim in_span: [3, 5] in span {[1, 1], [1, 2]}
theorem in_span : ![(3 : ℚ), 5] ∈ Submodule.span ℚ ({![1, 1], ![1, 2]} : Set (Fin 2 → ℚ)) := by
  rw [Submodule.mem_span_pair]
  use (discharger := skip) 1, 2
  norm_num

-- line 33: claim det_product: all A B in Mat(2, 2, R): det (A * B) == det A * det B
theorem det_product : ∀ A B : Matrix (Fin 2) (Fin 2) ℝ, Matrix.det (A * B) = Matrix.det A * Matrix.det B := by
  intro A B
  apply Matrix.det_mul

-- line 38: claim vec_comm: all u_1 u_2 in R^3: u_1 + u_2 == u_2 + u_1
theorem vec_comm : ∀ u₁ u₂ : Fin 3 → ℝ, u₁ + u₂ = u₂ + u₁ := by
  intro u₁ u₂
  ring

-- line 44: claim all_nonzero: all n in N, u in N -> R^3: (all i in 1..n: u_i != 0) => all v in {u_1, ..., u_n}: v != 0
theorem all_nonzero : ∀ n : ℕ, ∀ u : ℕ → Fin 3 → ℝ, (∀ i ∈ Set.Icc 1 n, u i ≠ 0) → (∀ v ∈ u '' Set.Icc 1 n, v ≠ 0) := by
  intro n u
  intro h
  intro v hv
  obtain ⟨i, hi, hiv⟩ := hv
  rw [← hiv]
  apply h i hi

