/-
Definitions in the form a proof on paper uses them. Each is proved equivalent to
Mathlib's own definition, so a proof that uses the paper form proves the real thing.
-/
import Qed.Prelude

/-- u, v, w are independent: s·u + t·v + r·w = 0 only when s = t = r = 0. -/
theorem independent3_iff {K V : Type*} [Field K] [AddCommGroup V] [Module K V] (u v w : V) :
    LinearIndependent K ![u, v, w] ↔
      ∀ s t r : K, s • u + t • v + r • w = 0 → s = 0 ∧ t = 0 ∧ r = 0 := by
  rw [Fintype.linearIndependent_iff]
  constructor
  · intro h s t r hs
    have := h ![s, t, r] (by simpa [Fin.sum_univ_three] using hs)
    exact ⟨this 0, this 1, this 2⟩
  · intro h g hg
    rw [Fin.sum_univ_three] at hg
    obtain ⟨h0, h1, h2⟩ := h _ _ _ (by simpa using hg)
    intro i; fin_cases i <;> assumption
