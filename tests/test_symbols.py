"""Paper notation ⇄ typed ASCII: same meaning, same Lean, comments untouched."""
from pathlib import Path

import pytest

from qed.lang.parser import parse_document, parse_expr
from qed.lang.symbols import live, to_ascii, to_unicode
from qed.lang.translate import Translator, translate_document

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "examples").rglob("*.qed")) + sorted((ROOT / "tutor").glob("*.qed"))


def lean(text: str) -> str:
    return "\n".join(l for l in translate_document(parse_document(text)).splitlines() if not l.lstrip().startswith("--"))  # comments echo the source


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_all_spellings_mean_the_same(path):
    src = path.read_text()
    assert lean(src) == lean(to_unicode(src)) == lean(to_ascii(to_unicode(src)))


def type_keys(text: str) -> str:
    line = ""
    for ch in text:
        line += ch
        change = live(line)
        if change:
            line = line[: -change[0]] + change[1]
    return line


@pytest.mark.parametrize("typed, shown", [
    ("all x in R: x^2 >= 0 ", "∀ x ∈ ℝ: x² ≥ 0 "),
    ("some n in N: n*n == 49 ", "∃ n ∈ ℕ: n·n = 49 "),
    ("p => q <=> r ", "p → q ↔ r "),            # (N Z Q R C are reserved for ℕ ℤ ℚ ℝ ℂ)
    ("(sum i in 0..n: i)", "(∑ᵢ₌₀ⁿ i)"),
    ("2^10 != 1000 ", "2¹⁰ ≠ 1000 "),
    ("A^T * A^-1 ", "Aᵀ · A⁻¹ "),
    ("  rw <-h, add_mul", "  rw ←h, add_mul"),
    ("x<-1 ", "x<-1 "),                       # x < -1, not an arrow
    ("let f(x) := x + 1 # all in comments stays", "let f(x) := x + 1 # all in comments stays"),
    ("smallest allowed ", "smallest allowed "),  # only whole words
    ("rw Finset.sum_range_succ, ih", "rw Finset.sum_range_succ, ih"),
])
def test_live_typing(typed, shown):
    assert type_keys(typed) == shown


def test_lexer_reads_paper_notation():
    tr = Translator()
    assert tr.expr(parse_expr("∀ x ∈ ℝ: x² ≥ 0")).text == "∀ x : ℝ, x ^ 2 ≥ 0"
    assert tr.expr(parse_expr("(∑ᵢ₌₀ⁿ i)")).text == "∑ i ∈ Finset.range (n + 1), i"
    assert tr.expr(parse_expr("∑ₖ₌₁ⁿ⁺¹ k")).text == "∑ k ∈ Finset.Icc 1 (n + 1), k"
    assert tr.expr(parse_expr("√2 · π")).text == "Real.sqrt (2 : ℤ) * Real.pi"
