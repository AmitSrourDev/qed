import pytest

from qed.engine.errors import friendly
from qed.engine.insights import classify, rank, tactic_to_qed
from qed.lang.pretty import pretty_expr, pretty_goal


@pytest.mark.parametrize("target, key", [
    ("∀ (x : ℝ), x ^ 2 ≥ 0", "forall"), ("∃ n, n * n = 49", "exists"), ("x > 0 → x ^ 2 > 0", "implies"),
    ("P ∧ Q", "and"), ("P ↔ Q", "iff"), ("n = 0 ∨ n ≥ 1", "or"), ("Even (n ^ 2)", "hidden_exists"),
    ("(a + b) ^ 2 = a ^ 2 + b ^ 2", "eq"), ("a * b ≤ c", "ineq"), ("False", "false"), ("A ∩ B ⊆ A", "subset"),
])
def test_goal_shapes(target, key):
    assert classify(f"x : ℝ\n⊢ {target}").key == key


def test_pretty_printing():
    assert pretty_expr("∀ (x y : ℝ), x ^ 2 ≥ y") == "∀ x y ∈ ℝ, x² ≥ y"
    assert pretty_expr("Nat.Prime p ∧ Even n") == "prime p ∧ even n"
    assert pretty_expr("!![1, 2; 3, 4] *ᵥ ![1, 1]") == "[1, 2; 3, 4] *ᵥ [1, 1]"
    assert pretty_expr("∀ (x : ℝ), x ≥ 0", ascii=True) == "all x in R, x >= 0"
    hyps, target = pretty_goal("case h\nn k : ℤ\nhk : n = k + k\n⊢ n ^ 2 = 2 * k ^ 2")
    assert hyps == ["n k : ℤ", "hk : n = k + k"] and target == "n² = 2 · k²"


def test_friendly_errors():
    assert "GIVEN" in friendly("numerals are data", "pick", "⊢ ∀ (x : ℝ), x ≥ 0")
    assert "never" not in friendly("linarith failed to find a contradiction")
    assert "`foo` isn't known" in friendly("Unknown identifier `foo`")


def test_suggestions():
    assert rank(["grind", "positivity", "nlinarith"]) == ["positivity", "nlinarith", "grind"]
    assert tactic_to_qed("exact sq_nonneg x") == "use sq_nonneg(x)"


def test_suggested_sentences_cite_the_lines_they_use():
    from qed.engine.insights import library_sentence, then_sentence
    goal = "x y : ℝ\n(H1) : 0 ≤ x\n(H2) : 0 ≤ y\n⊢ 0 ≤ x * y"
    assert then_sentence("0 ≤ x · y", goal, strict=True) == "Then 0 ≤ x · y, by (H1) and (H2)."
    assert then_sentence("0 ≤ x · y", goal, strict=False) == "Then 0 ≤ x · y."
    sentence, name = library_sentence("0 ≤ x · y", "exact Left.mul_nonneg L_H1 L_H2")
    assert name == "Left.mul_nonneg" and sentence == "Then 0 ≤ x · y, by Left.mul_nonneg, (H1) and (H2)."
