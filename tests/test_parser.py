import pytest

from qed.lang import ast as A
from qed.lang.lexer import QedSyntaxError, tokenize
from qed.lang.parser import parse_document, parse_expr


def test_unicode_and_ascii_tokens_agree():
    ascii_toks = [t.text for t in tokenize("all x in R: x >= 0 => x != -1")]
    uni_toks = [t.text for t in tokenize("∀ x ∈ ℝ: x ≥ 0 → x ≠ -1")]
    assert ascii_toks == [{"ℝ": "R"}.get(t, t) for t in uni_toks]  # ℝ stays its own token: it can't be shadowed


def test_precedence_and_associativity():
    e = parse_expr("1 + 2 * 3 ^ 2 ^ 2")
    assert isinstance(e, A.BinOp) and e.op == "+"
    power = e.right.right
    assert power.op == "^" and isinstance(power.right, A.BinOp)  # right associative


def test_binder_groups():
    e = parse_expr("all x y in R, n in N: x + n > y")
    assert isinstance(e, A.Binder)
    assert [g.names for g in e.groups] == [["x", "y"], ["n"]]


def test_prefix_functions_and_calls():
    assert parse_expr("even n") == A.Call("even", [A.Name("n")])
    assert parse_expr("gcd(12, 18)") == A.Call("gcd", [A.Num("12"), A.Num("18")])
    assert parse_expr("A^T") == A.Postfix("T", A.Name("A"))
    assert parse_expr("5!") == A.Postfix("!", A.Num("5"))


def test_literals():
    assert isinstance(parse_expr("[[1,2],[3,4]]"), A.MatLit)
    assert isinstance(parse_expr("{x in Z | x > 0}"), A.SetBuilder)
    assert isinstance(parse_expr("sum i in 0..n: i"), A.Sum)


def test_document_shapes():
    doc = parse_document("""
let a := 5
f(x) := x + 1
a + 1
claim c: all x in R: x == x
  take x
  calc x
     == x  by rfl
qed
claim one: 1 == 1 by norm
""")
    kinds = [type(i).__name__ for i in doc]
    assert kinds == ["Let", "Let", "Evaluate", "Claim", "Claim"]
    claim = doc[3]
    assert [s.verb for s in claim.steps] == ["take", "calc"]
    assert len(claim.steps[1].args["links"]) == 1 and claim.qed_line == 8
    assert doc[4].inline_by.verb == "norm"


def test_errors_are_reported_per_line():
    doc = parse_document("2 +\nclaim x: all\n3 * 3")
    assert isinstance(doc[0], A.Problem) and isinstance(doc[1], A.Problem)
    assert isinstance(doc[2], A.Evaluate)


def test_syntax_error_message():
    with pytest.raises(QedSyntaxError):
        parse_expr("(1 + 2")
