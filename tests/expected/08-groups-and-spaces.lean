import Qed

-- line 4: claim cancel: all G in Group, a b in G: a * b * b^-1 == a
theorem cancel : ∀ (G : Type) [Group G], ∀ a b : G, a * b * b⁻¹ = a := by
  intro G _ a b
  group

-- line 8: claim cancel_calc: all G in Group, a b in G: a * b * b^-1 == a
theorem cancel_calc : ∀ (G : Type) [Group G], ∀ a b : G, a * b * b⁻¹ = a := by
  intro G _ a b
  calc a * b * b⁻¹ = a * (b * b⁻¹) := by rw [mul_assoc]
      _ = a * 1 := by rw [mul_inv_cancel]
      _ = a := by rw [mul_one]

-- line 15: claim solve_x: all G in Group, a x b in G: a * x == b => x == a^-1 * b
theorem solve_x : ∀ (G : Type) [Group G], ∀ a x b : G, a * x = b → x = a⁻¹ * b := by
  intro G _ a x b
  intro h
  calc x = a⁻¹ * (a * x) := by group
      _ = a⁻¹ * b := by rw [h]

-- line 22: claim abelian_inv: all G in CommGroup, a b in G: (a * b)^-1 == a^-1 * b^-1
theorem abelian_inv : ∀ (G : Type) [CommGroup G], ∀ a b : G, (a * b)⁻¹ = a⁻¹ * b⁻¹ := by
  intro G _ a b
  rw [mul_comm a b]
  group

-- line 27: claim sub_closed: all G in Group, H in Subgroup(G), a b in G: a in H => b in H => a * b^-1 in H
theorem sub_closed : ∀ (G : Type) [Group G], ∀ H : Subgroup G, ∀ a b : G, a ∈ H → b ∈ H → a * b⁻¹ ∈ H := by
  intro G _ H a b
  intro ha hb
  apply H.mul_mem ha (H.inv_mem hb)

-- line 32: claim chain: all G in Group, H K in Subgroup(G): H <= K => {1} <= H <= K <= G
theorem chain : ∀ (G : Type) [Group G], ∀ H K : Subgroup G, H ≤ K → ⊥ ≤ H ∧ H ≤ K ∧ K ≤ ⊤ := by
  intro G _ H K
  intro h
  constructor
  apply bot_le
  constructor
  apply h
  apply le_top

-- line 41: claim sub_trans: all G in Group, H K L in Subgroup(G): H <= K => K <= L => H <= L
theorem sub_trans : ∀ (G : Type) [Group G], ∀ H K L : Subgroup G, H ≤ K → K ≤ L → H ≤ L := by
  intro G _ H K L
  intro h₁ h₂
  intro x hx
  apply h₂ (h₁ hx)

-- line 47: claim ker_add: all V W in VectorSpace(R), T in Lin(V, W), u v in V: u in ker T => v in ker T => u + v in ker T
theorem ker_add : ∀ (V : Type) [AddCommGroup V] [Module ℝ V] (W : Type) [AddCommGroup W] [Module ℝ W], ∀ T : V →ₗ[ℝ] W, ∀ u v : V, u ∈ LinearMap.ker T → v ∈ LinearMap.ker T → u + v ∈ LinearMap.ker T := by
  intro V _ _ W _ _ T u v
  intro hu hv
  rw [LinearMap.mem_ker] at hu
  rw [LinearMap.mem_ker] at hv
  rw [LinearMap.mem_ker]
  rw [map_add, hu, hv]
  simp

-- line 56: claim smul_add_v: all V in VectorSpace(R), a in R, u v in V: a * (u + v) == a*u + a*v
theorem smul_add_v : ∀ (V : Type) [AddCommGroup V] [Module ℝ V], ∀ a : ℝ, ∀ u v : V, a • (u + v) = a • u + a • v := by
  intro V _ _ a u v
  module

-- line 60: claim lattice: all V in VectorSpace(R), U W in Subspace(V): {0} <= U cap W <= U <= U + W <= V
theorem lattice : ∀ (V : Type) [AddCommGroup V] [Module ℝ V], ∀ U W : Submodule ℝ V, ⊥ ≤ U ⊓ W ∧ U ⊓ W ≤ U ∧ U ≤ U ⊔ W ∧ U ⊔ W ≤ ⊤ := by
  intro V _ _ U W
  constructor
  apply bot_le
  constructor
  apply inf_le_left
  constructor
  apply le_sup_left
  apply le_top

-- line 70: claim injective_of_ker: all V W in VectorSpace(R), T in Lin(V, W): ker T == {0} => injective T
theorem injective_of_ker : ∀ (V : Type) [AddCommGroup V] [Module ℝ V] (W : Type) [AddCommGroup W] [Module ℝ W], ∀ T : V →ₗ[ℝ] W, LinearMap.ker T = ⊥ → Function.Injective T := by
  intro V _ _ W _ _ T
  intro h
  apply LinearMap.ker_eq_bot.mp
  apply h

