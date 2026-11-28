"""Notation: the catalog, matrices, subscripts and sequences, reserved letters, aliases."""
import pytest

from qed import config
from qed.lang import symbols
from qed.lang.lexer import QedSyntaxError, tokenize
from qed.lang.notation import CATALOG, search
from qed.lang.parser import parse_document, parse_expr
from qed.lang.pretty import matrix_rows, matrix_spans, pretty_expr, render_matrix
from qed.lang.symbols import live, to_ascii, to_unicode
from qed.lang.translate import Translator, translate_document


def lean(src: str) -> str:
    return Translator().expr(parse_expr(src)).text


def type_keys(text: str, ascii: bool = False) -> str:
    line = ""
    for ch in text:
        line += ch
        change = live(line, ascii)
        if change:
            line = line[: -change[0]] + change[1]
    return line


@pytest.mark.parametrize("entry", [n for n in CATALOG if n.typed in symbols.WORDS], ids=lambda n: n.typed)
def test_every_word_in_the_catalog_types_its_symbol(entry):
    assert type_keys("(" + entry.typed + " ") == "(" + entry.symbol + " "  # mid-line: verbs keep line starts
    same = {"ℕ": "N", "ℤ": "Z", "ℚ": "Q", "ℝ": "R", "ℂ": "C"}  # ℝ is always the reals; R unless a variable is called R
    assert [same.get(t.text, t.text) for t in tokenize(entry.symbol)] == [t.text for t in tokenize(entry.typed)]


@pytest.mark.parametrize("query, symbol", [
    ("subset", "⊆"), ("for all", "∀"), ("exists", "∃"), ("sigma", "∑ᵢ₌₀ⁿ"), ("matrix", "[1, 2; 3, 4]"),
    ("subscript", "x₁"), ("identity", "I₃"), ("epsilon", "ε"), ("empty", "∅"), ("<=", "≤"),
])
def test_palette_search_finds_by_name_meaning_or_typing(query, symbol):
    assert symbol in [n.symbol for n in search(query)[:3]]


def test_matrices_rows_with_semicolons_and_several_lines():
    assert lean("[1, 2; 3, 4]") == lean("[[1, 2], [3, 4]]") == "!![(1 : ℚ), 2; 3, 4]"
    doc = parse_document("let A := [1, 2;\n          3, 4]\ndet A\n")
    assert [type(i).__name__ for i in doc] == ["Let", "Evaluate"]
    with pytest.raises(QedSyntaxError):
        parse_expr("[1, 2; 3]")
    assert lean("det I_3") == "Matrix.det (1 : Matrix (Fin 3) (Fin 3) ℚ)"


def test_matrix_drawing():
    assert matrix_spans("let A := [1, 2; 3, 4] * [1, 1]") == ["[1, 2; 3, 4]"]  # vectors aren't drawn
    assert render_matrix(matrix_rows("!![1, -2; 30, 4]")) == ["⎡ 1  -2⎤", "⎣30   4⎦"]
    assert pretty_expr("Matrix (Fin 2) (Fin 2) ℚ") == "Mat(2, 2, ℚ)"


def test_subscripts_and_sequences():
    assert [t.text for t in tokenize("u_1 + u₁")] == ["u₁", "+", "u₁", ""]
    assert type_keys("find_n sq_nonneg u_1 ") == "find_n sq_nonneg u₁ "  # only one-letter (or Greek) bases
    assert lean("all u_1 u_2 in R^2: u_1 + u_2 == u_2 + u_1") == "∀ u₁ u₂ : Fin 2 → ℝ, u₁ + u₂ = u₂ + u₁"
    seq = lean("all n in N, u in N -> R: (all i in 1..n: u_i >= 0) => all v in {u_1, ..., u_n}: v >= 0")
    assert "u i ≥ 0" in seq and "∀ i ∈ Set.Icc 1 n" in seq and "u '' Set.Icc 1 n" in seq
    with pytest.raises(QedSyntaxError, match="needs a sequence"):
        lean("all v in {u_1, ..., u_n}: v >= 0")
    assert pretty_expr("∀ v ∈ u '' Set.Icc 1 n, v ≠ 0") == "∀ v ∈ {u₁, …, uₙ}, v ≠ 0"


@pytest.mark.parametrize("src", ["let R := 2", "let N := 5", "claim c: all x in R: x == x\n  take C"])
def test_reserved_letters_explain_themselves(src):
    items = parse_document(src)
    problems = [i for i in items if type(i).__name__ == "Problem"]
    assert problems and "always means" in problems[0].message


def test_greek_names_are_lean_safe():
    assert lean("all lambda alpha_1 in R: lambda + alpha_1 == alpha_1 + lambda") == \
        "∀ lambda alpha₁ : ℝ, lambda + alpha₁ = alpha₁ + lambda"
    assert pretty_expr("lambda + alpha₁") == "λ + α₁"
    assert to_ascii(to_unicode("all alpha_1 in R: alpha_1 > 0")) == "all alpha_1 in R: alpha_1 > 0"
    assert type_keys("  omega") == "  omega" and type_keys("x + omega ") == "x + ω "  # the verb stays a verb


def test_aliases_and_config(tmp_path):
    try:
        symbols.configure({"fa": "∀", "<<": "≤"})
        assert type_keys("fa x in R: x << 1 ") == "∀ x ∈ ℝ: x ≤ 1 "
        assert type_keys("fa x in R: x << 1 ", ascii=True) == "all x in R: x <= 1 "  # files stay standard
    finally:
        symbols.configure({})
    path = tmp_path / "config.toml"
    path.write_text('symbols = false\n[aliases]\nfa = "∀"\nstar = "★"\n')
    cfg = config.load(path)
    assert cfg.symbols is False and cfg.aliases == {"fa": "∀"} and "★" in cfg.problems[0]


def test_paper_notation_round_trips_everything_new():
    src = "let A := [1, 2;\n          3, 4]\nclaim c: all n in N, u in N -> R: (all i in 1..n: u_i != 0) => empty sub {u_1, ..., u_n}\n"
    strip = lambda t: [l for l in translate_document(parse_document(t)).splitlines() if not l.startswith("--")]
    assert strip(src) == strip(to_unicode(src)) == strip(to_ascii(to_unicode(src)))
