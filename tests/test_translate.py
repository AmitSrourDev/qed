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
    ("2 * [1, 2]", "(2 : ℚ) • ![(1 : ℚ), 2]"),                    # scalar · vector
    ("independent [[1,0],[0,1]]", "LinearIndependent ℚ ![![(1 : ℚ), 0], ![0, 1]]"),
    ("not (a and b)", "¬(a ∧ b)"),
    ("(sum i in 0..n: i)", "∑ i ∈ Finset.range (n + 1), i"),
    ("|[1, 2; 3, 4]|", "Matrix.det !![(1 : ℚ), 2; 3, 4]"),                     # |A| is det A
    ("[[1,0]] * [[0],[1]] == [[0]]", "!![(1 : ℚ), 0] * !![(0 : ℚ); 1] = !![0]"),  # A·B: one number type
    ("0 = 0 and 5 - 4 = 1", "(0 : ℤ) = 0 ∧ (5 : ℤ) - 4 = 1"),                            # every part typed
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


def kinds(names: dict) -> dict:
    from qed.lang.translate import Kind
    shapes = {"num": Kind("num", "ℝ"), "mat": Kind("mat", "ℝ", (2, 2)), "vec": Kind("vec", "ℝ", (2,))}
    return {n: shapes[k] for n, k in names.items()}


@pytest.mark.parametrize("src, lean", [
    ("A(1 + B)", "A * (1 + B)"),                    # a matrix next to a bracket multiplies
    ("a₂a₁(a₃ + t)", "a₂ * a₁ * (a₃ + t)"),         # products group from the left
    ("t[1, 1]", "t • ![(1 : ℝ), 1]"),               # a number next to a vector, in the number's type
    ("A [t; t]", "A * !![t; t]"),
    ("C A", "C * A"),                                # C may be a matrix
    ("t·[1, -1] + 0·[1, 1]", "t • ![(1 : ℝ), -1] + (0 : ℝ) • ![(1 : ℝ), 1]"),
])
def test_side_by_side_multiplies(src, lean):
    env = kinds({"A": "mat", "B": "mat", "C": "mat", "t": "num", "a₁": "num", "a₂": "num", "a₃": "num"})
    assert Translator().expr(parse_expr(src), env, ascribe=False).text == lean


def test_mat_sizes_keep_their_brackets():
    env = kinds({"n": "num"})
    assert Translator().expr(parse_expr("Mat(n + 1, n + 1, R)"), env).text == "Matrix (Fin (n + 1)) (Fin (n + 1)) ℝ"


def test_lean_lines_keep_their_hash():
    item = parse_document("lean: #check Nat.add_comm  -- a fact\n")[0]
    assert item.lean.startswith("#check Nat.add_comm")
