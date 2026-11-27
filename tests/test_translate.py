from pathlib import Path

import pytest

from qed.lang.parser import parse_document, parse_expr
from qed.lang.translate import Translator, translate_document

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = sorted((ROOT / "examples").glob("0*.qed"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_golden_translation(path):
    expected = (ROOT / "tests" / "expected" / f"{path.stem}.lean").read_text()
    assert translate_document(parse_document(path.read_text())) + "\n" == expected


@pytest.mark.parametrize("src, lean", [
    ("2^10 > 1000", "(2 : ℤ) ^ 10 > 1000"),                       # integer by default
    ("7/2", "(7 : ℚ) / 2"),                                       # exact fractions
    ("prime 7", "Nat.Prime (7 : ℕ)"),
    ("all x in R: x^2 >= 0", "∀ x : ℝ, x ^ 2 ≥ 0"),               # no literal typing under binders
    ("some n in N: n * n == 49", "∃ n : ℕ, n * n = 49"),
    ("all x in S: x in T", "∀ x ∈ S, x ∈ T"),
    ("det [[1,2],[3,4]]", "Matrix.det !![(1 : ℚ), 2; 3, 4]"),
    ("[[1,2],[3,4]] * [1,1]", "Matrix.mulVec !![(1 : ℚ), 2; 3, 4] ![1, 1]"),
    ("2 * [1, 2]", "(2 : ℚ) • ![1, 2]"),                           # scalar · vector
    ("independent [[1,0],[0,1]]", "LinearIndependent ℚ ![![(1 : ℚ), 0], ![0, 1]]"),
    ("not (a and b)", "¬(a ∧ b)"),
    ("(sum i in 0..n: i)", "∑ i ∈ Finset.range (n + 1), i"),
])
def test_expression_translation(src, lean):
    assert Translator().expr(parse_expr(src)).text == lean


def test_pick_is_untyped_inside_proofs():
    tr = Translator()
    claim = parse_document("claim c: some n in N: n == 7\n  pick 7\nqed")[0]
    _, env = tr.claim_statement(claim)
    assert tr.step(claim.steps[0], env) == "use (discharger := skip) 7"


def test_let_records_kinds():
    tr = Translator()
    let = parse_document("let A := [[1,2],[3,4]]")[0]
    assert tr.let(let) == "def A : Matrix (Fin 2) (Fin 2) ℚ := !![(1 : ℚ), 2; 3, 4]"
    assert tr.expr(parse_expr("A * [1, 1]")).text == "Matrix.mulVec A ![1, 1]"
