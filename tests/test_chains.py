"""Chained relations: a = b = c means a = b ∧ b = c, for every relation where that's standard."""
import pytest

from qed.lang import ast as A
from qed.lang.lexer import QedSyntaxError
from qed.lang.notation import search
from qed.lang.parser import parse_expr
from qed.lang.pretty import pretty_expr
from qed.lang.symbols import live, to_ascii, to_unicode
from qed.lang.translate import Translator


def lean(src: str) -> str:
    return Translator().expr(parse_expr(src)).text


@pytest.mark.parametrize("src, out", [
    ("1+1 == 2 == 2*1", "(1 : ℤ) + 1 = 2 ∧ (2 : ℤ) = 2 * 1"),
    ("all x in R: 0 < x <= 1 => x^2 <= x", "∀ x : ℝ, 0 < x ∧ x ≤ 1 → x ^ 2 ≤ x"),
    ("all x in Z, A B in Set(Z): x in A sub B => x in B", "∀ x : ℤ, ∀ A B : Set ℤ, x ∈ A ∧ A ⊆ B → x ∈ B"),
    ("2 dvd 4 dvd 12", "(2 : ℤ) ∣ 4 ∧ (4 : ℤ) ∣ 12"),
    ("17 equiv 5 equiv 2 (mod 3)", "(17 : ℤ) ≡ 5 [ZMOD 3] ∧ (5 : ℤ) ≡ 2 [ZMOD 3]"),
    ("all a b in N: a equiv b (mod 4) => b equiv a (mod 4)", "∀ a b : ℕ, a ≡ b [MOD 4] → b ≡ a [MOD 4]"),
    ("all p q r in Z: p == q <=> q == r <=> r == p", "∀ p q r : ℤ, (p = q ↔ q = r) ∧ (q = r ↔ r = p)"),
    ("5 - 7 == -2 == -2*1", "(5 : ℤ) - 7 = -2 ∧ -(2 : ℤ) = -2 * 1"),
    ("a < b", "a < b"),  # one relation is not a chain
])
def test_chains_mean_every_neighbouring_pair(src, out):
    assert lean(src) == out


def test_subspaces_are_ordered_by_inclusion():
    out = lean("all u v in R^2: span {u} sub span {u, v}")
    assert " ≤ Submodule.span ℝ" in out and "⊆ Submodule" not in out


@pytest.mark.parametrize("src, message", [
    ("1 != 2 != 1", "doesn't say all three differ"),
    ("1 < 2 > 0", "goes up and down"),
    ("all A B in Set(Z): A sub B in Set(Z)", "∈ can only start a chain"),
    ("1 < 2 dvd 4", "don't chain together"),
])
def test_misleading_chains_are_explained(src, message):
    with pytest.raises(QedSyntaxError, match=message):
        parse_expr(src)


def test_congruence_needs_a_modulus():
    with pytest.raises(QedSyntaxError, match="needs its modulus"):
        lean("17 equiv 2")
    assert isinstance(parse_expr("x equiv y(mod n)"), A.Chain)  # (mod n) right after a name is not a call


def test_goals_show_chains_back_as_chains():
    assert pretty_expr("∀ (x : ℝ), 0 < x ∧ x ≤ 1 → x ^ 2 ≤ x") == "∀ x ∈ ℝ, 0 < x ≤ 1 → x² ≤ x"
    assert pretty_expr("17 ≡ 5 [ZMOD 3] ∧ 5 ≡ 2 [ZMOD 3]") == "17 ≡ 5 ≡ 2 (mod 3)"
    assert pretty_expr("0 < x ∧ x < 5 ∧ y = 2") == "0 < x < 5 ∧ y = 2"
    assert pretty_expr("a = b ∧ c = d") == "a = b ∧ c = d"  # no shared middle: not a chain
    assert pretty_expr("ℝ ∙ u ≤ Submodule.span ℝ {u, v}") == "span {u} ⊆ span {u, v}"
    assert pretty_expr("1 + 1 = 2 ∧ 2 = 2 * 1", ascii=True) == "1 + 1 == 2 == 2 * 1"


def test_typing_and_catalog():
    line = ""
    for ch in "17 equiv 2 (mod 5) and A ssub B ":
        line += ch
        change = live(line)
        if change:
            line = line[: -change[0]] + change[1]
    assert line == "17 ≡ 2 (mod 5) ∧ A ⊂ B "
    assert to_ascii(to_unicode("a equiv b (mod n)")) == "a equiv b (mod n)"
    assert "≡" in [n.symbol for n in search("congruence")[:2]]
    assert any(n.category == "Chains" for n in search("chain")[:3])
