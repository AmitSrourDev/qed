import Qed

-- line 2: let A := [[2, 1], [1, 3]]
def A : Matrix (Fin 2) (Fin 2) ℚ := !![(2 : ℚ), 1; 1, 3]

-- line 3: let v := [1, 2]
def v : Fin 2 → ℚ := ![(1 : ℚ), 2]

-- line 4: det A
#eval Matrix.det A

-- line 5: A * v
#eval Matrix.mulVec A v

-- line 6: A * A
#eval A * A

-- line 7: transpose A
#eval Matrix.transpose A

-- line 8: det (A * A) == det A * det A
example : Matrix.det (A * A) = Matrix.det A * Matrix.det A := by
  first | (rfl; done) | (decide; done) | (norm_num; done) | (simp; done) | (ring; done) | (linarith; done) | (nlinarith; done) | (positivity; done) | (omega; done) | (tauto; done)

-- line 9: 3 * v + [1, 1]
#eval 3 • v + ![1, 1]

-- line 11: claim std_independent: independent [[1, 0], [0, 1]]
theorem std_independent : LinearIndependent ℚ ![![(1 : ℚ), 0], ![0, 1]] := by
  rw [LinearIndependent.pair_iff]
  intro s t
  intro h
  have h0 : s = 0 := by simpa using congrFun h 0
  have h1 : t = 0 := by simpa using congrFun h 1
  constructor
  apply h0
  apply h1

-- line 22: claim in_span: [3, 5] in span {[1, 1], [1, 2]}
theorem in_span : ![(3 : ℚ), 5] ∈ Submodule.span ℚ ({![1, 1], ![1, 2]} : Set (Fin 2 → ℚ)) := by
  rw [Submodule.mem_span_pair]
  use (discharger := skip) 1, 2
  ext i
  fin_cases i <;> simp <;> norm_num

-- line 29: claim det_product: all A B in Mat(2, 2, R): det (A * B) == det A * det B
theorem det_product : ∀ A B : Matrix (Fin 2) (Fin 2) ℝ, Matrix.det (A * B) = Matrix.det A * Matrix.det B := by
  intro A B
  apply Matrix.det_mul

