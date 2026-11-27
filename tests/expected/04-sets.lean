import Qed

-- line 3: claim inter_sub: all A B in Set(Z): A cap B sub A
theorem inter_sub : ∀ A B : Set ℤ, A ∩ B ⊆ A := by
  intro A B x hx
  apply hx.1

-- line 8: claim sub_union: all A B in Set(Z): A sub A cup B
theorem sub_union : ∀ A B : Set ℤ, A ⊆ A ∪ B := by
  intro A B x hx
  left
  apply hx

-- line 14: claim double_injective: injective(`fun (x : ℝ) => 2 * x`)
theorem double_injective : Function.Injective (fun (x : ℝ) => 2 * x) := by
  intro a b
  intro h
  simp at h
  apply h

-- line 21: claim one_or_two: {n in Z | n > 0 and n < 3} == {1, 2}
theorem one_or_two : {n : ℤ | n > 0 ∧ n < 3} = {1, 2} := by
  ext x
  simp
  omega

