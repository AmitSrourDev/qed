"""Groups, subgroups and abstract linear algebra: translation, take, display."""
import pytest

from qed.engine.insights import classify
from qed.lang.parser import parse_document, parse_expr
from qed.lang.pretty import pretty_expr, pretty_goal
from qed.lang.translate import Translator


def lean(src: str) -> str:
    return Translator().expr(parse_expr(src)).text


@pytest.mark.parametrize("src, out", [
    ("all G in Group, a b in G: a * b * b^-1 == a", "∀ (G : Type) [Group G], ∀ a b : G, a * b * b⁻¹ = a"),
    ("all G in CommGroup, a b in G: a * b == b * a", "∀ (G : Type) [CommGroup G], ∀ a b : G, a * b = b * a"),
    ("all G H in Group: true", "∀ (G : Type) [Group G] (H : Type) [Group H], True"),
    ("all G in Group, H K in Subgroup(G): H <= K => {1} <= H <= K <= G",
     "∀ (G : Type) [Group G], ∀ H K : Subgroup G, H ≤ K → ⊥ ≤ H ∧ H ≤ K ∧ K ≤ ⊤"),
    ("all G in Group, H K in Subgroup(G): H cap K sub H", "∀ (G : Type) [Group G], ∀ H K : Subgroup G, H ⊓ K ≤ H"),
    ("all G in Group, a in G: a in closure {a}", "∀ (G : Type) [Group G], ∀ a : G, a ∈ Subgroup.closure ({a} : Set G)"),
    ("all V in VectorSpace(R), U W in Subspace(V): {0} <= U cap W <= U + W <= V",
     "∀ (V : Type) [AddCommGroup V] [Module ℝ V], ∀ U W : Submodule ℝ V, ⊥ ≤ U ⊓ W ∧ U ⊓ W ≤ U ⊔ W ∧ U ⊔ W ≤ ⊤"),
    ("all V in VectorSpace(R), a in R, u v in V: a * (u + v) == a*u + a*v",
     "∀ (V : Type) [AddCommGroup V] [Module ℝ V], ∀ a : ℝ, ∀ u v : V, a • (u + v) = a • u + a • v"),
    ("all V W in VectorSpace(R), T in Lin(V, W), a in R, u in V: T(a*u) == a*T(u)",
     "∀ (V : Type) [AddCommGroup V] [Module ℝ V] (W : Type) [AddCommGroup W] [Module ℝ W], "
     "∀ T : V →ₗ[ℝ] W, ∀ a : ℝ, ∀ u : V, T (a • u) = a • T u"),
    ("all V W in VectorSpace(R), T in Lin(V, W): ker T == {0} => injective T",
     "∀ (V : Type) [AddCommGroup V] [Module ℝ V] (W : Type) [AddCommGroup W] [Module ℝ W], "
     "∀ T : V →ₗ[ℝ] W, LinearMap.ker T = ⊥ → Function.Injective T"),
])
def test_algebra_translates(src, out):
    assert lean(src) == out


def test_take_also_introduces_the_structure():
    tr = Translator()
    claim = parse_document("claim c: all V W in VectorSpace(R), G in Group, T in Lin(V, W): true\n  take V W G T\n")[0]
    _, env = tr.claim_statement(claim)
    assert tr.step(claim.steps[0], env) == "intro V _ _ W _ _ G _ T"


def test_nested_fact_arguments_are_bracketed():
    tr = Translator()
    claim = parse_document("claim c: all G in Group, H in Subgroup(G), a b in G: a in H => b in H => a * b^-1 in H\n"
                           "  use H.mul_mem(ha, H.inv_mem(hb))\n")[0]
    _, env = tr.claim_statement(claim)
    assert tr.step(claim.steps[0], env) == "apply H.mul_mem ha (H.inv_mem hb)"


def test_goals_read_like_what_was_typed():
    goal = "G : Type\ninst✝ : Group G\nH K : Subgroup G\nh : H ≤ K\n⊢ ⊥ ≤ H ∧ H ≤ K ∧ K ≤ ⊤"
    hyps, target = pretty_goal(goal)
    assert hyps == ["G : Group", "H K : Subgroup(G)", "h : H ≤ K"] and target == "{1} ≤ H ≤ K ≤ G"
    assert pretty_expr("∀ (V : Type) [inst : AddCommGroup V] [inst_1 : Module ℝ V] (U : Submodule ℝ V), ⊥ ≤ U") \
        == "∀ V ∈ VectorSpace(ℝ), U ∈ Subspace(V), ⊥ ≤ U"
    assert pretty_expr("u ∈ T.ker → T u ∈ LinearMap.range T") == "u ∈ ker T → T u ∈ im T"
    assert pretty_expr("(T : V →ₗ[ℝ] W)") == "(T : Lin(V, W))"
    # a sum's range is not a linear map's image
    assert pretty_expr("∀ (n : ℕ), ∑ i ∈ Finset.range (n + 1), (2 * i + 1) = (n + 1) ^ 2") == \
        "∀ n ∈ ℕ, ∑ᵢ₌₀ⁿ (2 · i + 1) = (n + 1)²"


def test_goal_shapes_for_algebra():
    group = "G : Type\ninst✝ : Group G\na b : G\n"
    assert classify(group + "⊢ a * b * b⁻¹ = a").key == "group_eq"
    assert classify("G : Type\ninst✝ : Group G\nH : Subgroup G\n⊢ ⊥ ≤ H").key == "lattice"
    assert classify("G : Type\ninst✝ : Group G\nH : Subgroup G\na : G\n⊢ a * a ∈ H").key == "membership"
