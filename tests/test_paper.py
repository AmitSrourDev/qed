"""Proofs written as on paper: the grammar (no Lean needed) and the checking (Lean)."""
from pathlib import Path

import pytest

from qed.lang import ast as A
from qed.lang.lexer import QedSyntaxError
from qed.lang.paper import align, line_context, outline, outline_edit, parse_sentence
from qed.lang.parser import parse_document, parse_expr
from qed.lang.symbols import finish_word, live
from qed.lang.translate import Translator

ROOT = Path(__file__).resolve().parents[1]


def lean(src: str) -> str:
    return Translator().expr(parse_expr(src)).text


# ── formulas as you would say them ───────────────────────────────────────────

@pytest.mark.parametrize("said, written", [
    ("for all t in R there exists s in R such that s > t", "∀ t : ℝ, ∃ s : ℝ, s > t"),
    ("∀ t ∈ ℝ ∃ s ∈ ℝ: s > t.", "∀ t : ℝ, ∃ s : ℝ, s > t"),
    ("for every n in Z, if n is even then n^2 is even", "∀ n : ℤ, Even n → Even (n ^ 2)"),
    ("there is no e in R with e > e", "¬(∃ e : ℝ, e > e)"),
    ("∀ ε > 0 ∃ N ∈ ℕ ∀ n ≥ N: 1/(n + 1) < ε",  # Lean spells ε as epsilon
     "∀ epsilon : ℝ, epsilon > 0 → ∃ N : ℕ, ∀ n : ℕ, n ≥ N → 1 / (n + 1) < epsilon"),
    ("for all x in R, x is positive iff -x is negative", "∀ x : ℝ, x > 0 ↔ -x < 0"),
    ("for all x in R, x^2 >= 0 whenever x > 1", "∀ x : ℝ, x > 1 → x ^ 2 ≥ 0"),
    ("for all n in Z, n is divisible by 4 implies n is even", "∀ n : ℤ, 4 ∣ n → Even n"),
])
def test_statements_read_like_speech(said, written):
    assert lean(said) == written


def test_are_spreads_over_a_list():
    e = parse_expr("v1, v2, v3 are independent")
    assert isinstance(e, A.Call) and e.func == "independent" and [x.id for x in e.args[0].items] == ["v₁", "v₂", "v₃"]
    assert parse_expr("u, v are distinct") == parse_expr("u != v")
    assert parse_expr("a, b are positive") == parse_expr("(a is positive and b is positive)")


def test_writing_side_by_side_multiplies():
    assert parse_expr("2k") == parse_expr("2 * k")
    assert parse_expr("s v₁ + t v₂") == parse_expr("s * v₁ + t * v₂")
    assert parse_expr("t₁u₁") == parse_expr("t₁ * u₁")  # a subscript ends a name
    assert parse_expr("3(x + 1)") == parse_expr("3 * (x + 1)")
    assert parse_expr("2k²") == parse_expr("2 * k^2")
    assert parse_expr("17 equiv 5 (mod 3)").modulus is not None  # (mod n) is not a product


def test_absolute_value_and_own_operations():
    assert parse_expr("|−1 + e| ≥ 0") == parse_expr("abs(-1 + e) >= 0")
    with pytest.raises(QedSyntaxError, match="isn't defined yet"):
        lean("a ⊕ b == b ⊕ a")


def test_sum_takes_the_product_after_it():
    e = parse_expr("∑ i in 0..n: (2i + 1) = (n + 1)^2")
    assert isinstance(e, A.BinOp) and e.op == "==" and isinstance(e.left, A.Sum)


# ── sentences ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("line, kind, label, reason", [
    ("Let t ∈ ℝ.", "let", None, None),
    ("Let ε > 0.", "let", None, None),
    ("Let s, t ∈ ℝ with s v₁ + t v₂ = 0.  (1)", "let", "1", None),
    ("Suppose n is even.  (H)", "suppose", "H", None),
    ("Suppose, for contradiction, t₃ = 0.", "contra", None, None),
    ("Suppose not.", "contra", None, None),
    ("Take s = t + 1.", "take", None, None),
    ("Take m = … .", "gap", None, None),
    ("There is k ∈ ℤ with n = 2k, by (H).", "obtain", None, "by (H)"),
    ("Choose N ∈ ℕ with N > 1/ε, by exists_nat_gt(1/ε).", "obtain", None, "by exists_nat_gt(1/ε)"),
    ("In particular, (−1) ⊕ e = −1.          by (*)", "fact", None, "by (*)"),
    ("Then x = 2 by (1) with a = 3   (2)", "fact", "2", "by (1) with a = 3"),
    ("Since |x| ≥ 0, x + 1 > 0.", "fact", None, "since |x| ≥ 0"),
    ("By (*), s = 0 and t = 0.", "fact", None, "by (*)"),
    ("n is divisible by 3.", "fact", None, None),  # `by 3` is not a reason
    ("Contradiction.", "contradiction", None, None),
    ("This contradicts (*).", "contradiction", None, "by (*)"),
    ("We must show s = 0 and t = 0.", "show", None, None),
    ("It suffices to show x > 0.", "suffices", None, None),
    ("First, t₃ ≠ 0.", "block", None, None),
    ("Case 1: n is even.", "case", None, None),
    ("Otherwise:", "otherwise", None, None),
    ("By induction on n.", "induction", None, None),
    ("Base case (n = 0): ∑ i in 0..0: (2i + 1) = 1.", "base", None, None),
    ("Induction step: Let k ∈ ℕ and suppose P(k).  (IH)", "step", None, None),
    ("That is, ∀ s ∈ ℝ: s > 0.", "that_is", None, None),
    ("Done.", "done", None, None),
    ("…", "gap", None, None),
    ("Let m = n! + 1.", "define", None, None),
    ("We prove the contrapositive: if x ≥ 2 then 3x ≠ 3.", "contrapositive", None, None),
    ("By contraposition, suppose x ≥ 2.", "contrapositive", None, None),
    ("By strong induction on n.", "induction", None, None),
    ("Similarly, b² > 0.", "fact", None, None),
    ("Similarly.", "similarly", None, None),
    ("Then |a + b| ≤ |a| + |b|, by the triangle inequality.", "fact", None, "by the triangle inequality"),
])
def test_every_sentence_has_one_reading(line, kind, label, reason):
    s = parse_sentence(0, "  " + line)
    assert s.kind == kind and s.label == label and (s.reason.text if s.reason else None) == reason


def test_compound_let_and_suppose():
    s = parse_sentence(0, "  Let k ∈ ℕ and suppose k > 2.  (IH)")
    assert s.kind == "let" and s.then.kind == "suppose" and s.then.label == "IH"


def test_compound_suppose_then():
    s = parse_sentence(0, "  Suppose x > 3, then 2·x > 6.  (A)")
    assert s.kind == "suppose" and s.then.kind == "fact" and s.then.label == "A"


def test_unknown_sentences_say_how_to_start():
    with pytest.raises(QedSyntaxError, match="starts with one of"):
        parse_sentence(0, "  Obviously we win here.")


def test_claim_givens_become_parameters():
    [claim] = parse_document("Claim (swap). Let V be a vector space. Let u, w ∈ V and t ∈ ℝ. Suppose w = t u. (*) "
                             "Then w = t u.\nProof.\n  Done.\n∎\n")
    kinds = [p.kind for p in claim.params]
    assert kinds == ["space", "var", "var", "hyp"] and claim.params[-1].label == "*" and claim.name == "swap"


def test_indentation_and_sections_make_blocks():
    [claim] = parse_document("Claim. ∀ x ∈ ℝ: |x| ≥ x.\nProof.\n  Let x ∈ ℝ.\n  Case x ≥ 0:\n    Then |x| = x.\n"
                             "  Otherwise:\n  Then x < 0 ≤ |x|.\n∎\n")
    kinds = [(s.kind, [c.kind for c in s.children]) for s in claim.sentences]
    assert kinds == [("let", []), ("case", ["fact"]), ("otherwise", ["fact"])]


# ── the outline (Space o) ────────────────────────────────────────────────────

@pytest.mark.parametrize("claim, lines", [
    ("Claim. There is no e ∈ ℝ with e + e = e + 1 for every a ∈ ℝ.",
     ["Suppose, for contradiction, there is e ∈ ℝ with e + e = e + 1 for every a ∈ ℝ.  (*)", "…", "Contradiction."]),
    ("Claim. Let v1, v2, v3 ∈ ℝ^n. If v1, v2, v3 are independent, then v1, v2 are independent.",
     ["Suppose v₁, v₂, v₃ are independent.  (H)",
      "That is, ∀ s, t, r ∈ ℝ: s·v₁ + t·v₂ + r·v₃ = 0 ⇒ s = 0 and t = 0 and r = 0.",
      "Let s, t ∈ ℝ with s·v₁ + t·v₂ = 0.", "We must show s = 0 and t = 0.", "…"]),
    ("Claim. For every n ∈ ℤ, if n is even then n² is even.",
     ["Let n ∈ ℤ.", "Suppose n is even.  (H)", "There is k ∈ ℤ with n = 2k, by (H).", "Take m = … .",
      "# then show: n² = 2m"]),
    ("Claim. Let A, B, C be sets. If A ⊆ B then A ∩ C ⊆ B ∩ C.",
     ["Suppose A ⊆ B.  (H)", "That is, ∀ x ∈ A: x ∈ B.", "Let x ∈ A ∩ C.", "We must show x ∈ B ∩ C.", "…"]),
])
def test_outline_spreads_the_claim(claim, lines):
    [c] = parse_document(claim + "\n")
    assert outline(c) == lines


def test_outline_goes_into_an_empty_proof():
    text = "Claim. ∀ x ∈ ℝ: x = x.\n"
    new, row = outline_edit(text, 0)
    assert new.splitlines() == ["Claim. ∀ x ∈ ℝ: x = x.", "Proof.", "  Let x ∈ ℝ.", "  …", "∎"] and row == 3
    with pytest.raises(QedSyntaxError, match="already has sentences"):
        outline_edit("Claim. ∀ x ∈ ℝ: x = x.\nProof.\n  Let x ∈ ℝ.\n∎\n", 0)


# ── two columns ──────────────────────────────────────────────────────────────

def test_align_lines_up_reasons():
    text = ("Claim. P.\nProof.\n  Suppose x > 1.  (*)\n  In particular, x > 0 by (*).\n"
            "  Then x² > 0, since x > 0.   (1)\n  Contradiction.\n∎\n")
    out = align(text).splitlines()
    assert out[3].index("by (*)") == out[4].index("since x > 0")
    assert out[4].startswith("  Then x² > 0.  (1)")


# ── typing as you speak ──────────────────────────────────────────────────────

def typed(text: str, context: str | None) -> str:
    out = ""
    for ch in text:
        out += ch
        c = live(out, False, context)
        if c:
            out = out[: len(out) - c[0]] + c[1]
    c = finish_word(out, False, context)
    return out[: len(out) - c[0]] + c[1] if c else out


@pytest.mark.parametrize("said, shown, context", [
    ("Claim. for all t in R there exists s in R such that s > t", "Claim. ∀ t ∈ ℝ ∃ s ∈ ℝ such that s > t", "claim"),
    ("Claim. there is no e in R with a (+) e = a for every a in R.", "Claim. ¬∃ e ∈ ℝ with a ⊕ e = a ∀ a ∈ ℝ.", "claim"),
    ("Claim. Let v1, v2 in R^3.", "Claim. Let v₁, v₂ ∈ ℝ³.", "claim"),
    ("  There is k in Z with n = 2k, by (H).", "  There is k ∈ ℤ with n = 2k, by (H).", "sentence"),
    ("  Then, in particular, x in A and x not in B.", "  Then, in particular, x ∈ A and x ∉ B.", "sentence"),
    ("  Suppose x >= 0 => x^2 >= 0 iff x != 1.", "  Suppose x ≥ 0 ⇒ x² ≥ 0 ⇔ x ≠ 1.", "sentence"),
    ("  Then sum i in 0..n: (2i + 1) = (n+1)^2.", "  Then ∑ᵢ₌₀ⁿ (2i + 1) = (n+1)².", "sentence"),
    ("  Let epsilon > 0 and suppose A subset B.", "  Let ε > 0 and suppose A ⊆ B.", "sentence"),
])
def test_typing_reads_like_speech(said, shown, context):
    assert typed(said, context) == shown


def test_where_the_cursor_is():
    lines = ["define f(x) = x", "Claim. ∀ x ∈ ℝ: f(x) = x.", "Proof.", "  Let x ∈ ℝ.", "∎", "all x in R: x == x"]
    assert [line_context(lines, i) for i in range(6)] == ["claim", "claim", "sentence", "sentence", "sentence", None]


# ── checked by Lean ──────────────────────────────────────────────────────────

@pytest.mark.lean
def test_paper_examples_are_verified(session):
    text = (ROOT / "examples" / "09-paper-proofs.qed").read_text()
    report = session.check(text)
    claims = [i for i in parse_document(text) if isinstance(i, A.PaperClaim)]
    assert claims and all(report.results[c.lineno].status == "done" for c in claims)


@pytest.mark.lean
@pytest.mark.parametrize("path", sorted((ROOT / "proofs").rglob("*.qed")),
                         ids=lambda p: str(p.relative_to(ROOT / "proofs")))
def test_proofs_are_verified(session, path):
    """proofs/ holds finished theorems: every claim ∎, nothing ✘, ⚠ or false."""
    text = path.read_text()
    report = session.check(text)
    bad = {k: v for k, v in report.counts().items() if k in ("error", "false", "warn")}
    assert not bad, bad
    claims = [i for i in parse_document(text) if isinstance(i, A.PaperClaim)]
    assert claims and all(report.results[c.lineno].status == "done" for c in claims)


@pytest.mark.lean
@pytest.mark.parametrize("proof, line, message", [
    ("Claim. ∀ x ∈ ℝ: x > 2 ⇒ x > 1.\nProof.\n  Let x ∈ ℝ.\n  Suppose x > 2.\n  Then x < 1.\n∎",
     4, "This is false here"),
    ("Claim. There is no e ∈ ℝ with |a + e| = a for every a ∈ ℝ.\nProof.\n"
     "  Suppose, for contradiction, there is e ∈ ℝ with |a + e| = a for every a ∈ ℝ.\n  Contradiction.\n∎",
     3, "I don't see the contradiction"),
    ("Claim. ∀ x ∈ ℝ: x = x.\nProof.\n  Suppose x > 0.\n∎", 2, "write  Let"),
    ("Claim. ∀ x ∈ ℝ: x = x.\nProof.\n  Let x ∈ ℝ.\n  Then x = x by (7).\n∎", 3, "no line is labelled (7)"),
])
def test_wrong_or_too_big_steps_are_refused(session, proof, line, message):
    report = session.check(proof)
    res = report.results[line]
    assert res.status == "error" and message in res.inline + res.detail


@pytest.mark.lean
def test_outlines_are_checked_with_open_gaps(session):
    text = ("Claim. Let v1, v2, v3 ∈ ℝ^n. If v1, v2, v3 are independent, then v1, v2 are independent.\n"
            "Claim. For every n ∈ ℤ, if n is even then n² is even.\n")
    for row in (1, 0):
        text, _ = outline_edit(text, row if row == 0 else len(text.splitlines()) - 1)
    report = session.check(text)
    assert not [r for r in report.results.values() if r.status == "error"]
    assert sum(r.status == "warn" for r in report.results.values()) >= 4


@pytest.mark.lean
def test_the_language_spec_examples_are_verified(session):
    import re

    text = (ROOT / "docs" / "proof-language.md").read_text()
    blocks = re.findall(r"```qed\n(.*?)```", text, re.S)
    assert len(blocks) >= 2
    for block in blocks:
        report = session.check(block)
        claims = [i for i in parse_document(block) if isinstance(i, A.PaperClaim)]
        assert claims and all(report.results[c.lineno].status == "done" for c in claims), block[:60]


@pytest.mark.lean
def test_what_a_first_reader_of_the_skill_wrote(session):
    """Found by an agent using only the skill: a 'There is' from half of an 'and', and a label
    on a plain Let. Both read naturally on paper, so both must check."""
    text = """Claim (even plus odd). For all m, n ∈ ℤ, if m is even and n is odd then m + n is odd.
Proof.
  Let m, n ∈ ℤ.
  Suppose m is even and n is odd.  (H)
  There is a ∈ ℤ with m = 2a, by (H).  (A)
  There is b ∈ ℤ with n = 2b + 1, by (H).  (B)
  Take k = a + b.
  Then m + n = 2a + (2b + 1) = 2(a + b) + 1, by (A) and (B).
∎

Claim (subset transitive). Let A, B, C be sets. If A ⊆ B and B ⊆ C, then A ⊆ C.
Proof.
  Suppose A ⊆ B and B ⊆ C.  (H)
  Let x ∈ A.  (1)
  Then x ∈ B, by (H) and (1).
  So x ∈ C, by (H).
∎
"""
    report = session.check(text)
    assert report.results[0].status == "done" and report.results[10].status == "done"


MORE_WAYS = """Claim (define). For every n ∈ ℕ, n! + 1 > n!.
Proof.
  Let n ∈ ℕ.
  Let m = n! + 1.
  Then m > n!.
∎

Claim (three cases). For all x ∈ ℝ, x² ≥ 0.
Proof.
  Let x ∈ ℝ.
  Case x > 0:
    Then x² > 0.
    So x² ≥ 0.
  Case x = 0:
    Then x² = 0.
    So x² ≥ 0.
  Otherwise:
    Then x < 0.
    So x² > 0.
    Hence x² ≥ 0.
∎

Claim (tri). For all a, b ∈ ℝ, |a + b| ≤ |a| + |b|.
Proof.
  Let a, b ∈ ℝ.
  Then |a + b| ≤ |a| + |b|, by the triangle inequality.
∎

Claim (unique identity). Let G be a group. Let e, f ∈ G. If e·f = f and e·f = e, then e = f.
Proof.
  Suppose e·f = f and e·f = e.  (H)
  Then e = e·f = f, by (H).
∎

Claim (dvd chain). For all a, b, c ∈ ℤ, if a ∣ b and b ∣ c then a ∣ c.
Proof.
  Let a, b, c ∈ ℤ.
  Suppose a ∣ b and b ∣ c.  (H)
  Then a ∣ b ∣ c, by (H).
∎

Claim (sq odd). For every n ∈ ℤ, if n² is even then n is even.
Proof.
  Let n ∈ ℤ.
  Suppose n² is even.  (H)
  Suppose, for contradiction, n is odd.  (*)
  Then n² is odd, by (*).
  This contradicts (H).
∎

Claim (contra). For every x ∈ ℝ, if 3x = 3 then x < 2.
Proof.
  Let x ∈ ℝ.
  We prove the contrapositive: if x ≥ 2 then 3x ≠ 3.
  Suppose x ≥ 2.
  Then 3x ≥ 6.
  So 3x ≠ 3.
∎

Claim (contra short). For every x ∈ ℝ, if 3x = 3 then x < 2.
Proof.
  Let x ∈ ℝ.
  By contraposition, suppose x ≥ 2.
  Then 3x ≥ 6.
  So 3x ≠ 3.
∎

Claim (similarly). For all a, b ∈ ℝ, if a > 0 and b > 0 then a² > 0 and b² > 0.
Proof.
  Let a, b ∈ ℝ.
  Suppose a > 0 and b > 0.  (H)
  Then a² > 0, by (H).
  Similarly, b² > 0.
  Hence a² > 0 and b² > 0.
∎

Claim (similar case). For all x ∈ ℝ, if x ≠ 0 then x² > 0.
Proof.
  Let x ∈ ℝ.
  Suppose x ≠ 0.
  Case x > 0:
    Then x·x > 0.
    So x² > 0.
  Otherwise:
    Similarly.
∎

Claim (halves). For every n ∈ ℕ, there are a, b ∈ ℕ with n = 2a + b and b < 2.
Proof.
  Let n ∈ ℕ.
  By strong induction on n.
  Suppose for every m < n, there are a, b ∈ ℕ with m = 2a + b and b < 2.  (IH)
  Case n < 2:
    Take a = 0 and b = n.
    Then n = 2·0 + n and n < 2.
  Otherwise:
    There are c, d ∈ ℕ with n − 2 = 2c + d and d < 2, by (IH) with m = n − 2.
    Take a = c + 1 and b = d.
    Then n = 2(c + 1) + d and d < 2.
∎
"""


@pytest.mark.lean
def test_more_ways_of_arguing(session):
    """Definitions, three or more cases, plain fact names, chains, contrapositive, Similarly,
    strong induction: each as written on paper, each verified."""
    report = session.check(MORE_WAYS)
    claims = [i for i in parse_document(MORE_WAYS) if isinstance(i, A.PaperClaim)]
    assert len(claims) == 11
    for c in claims:
        assert report.results[c.lineno].status == "done", c.raw if hasattr(c, "raw") else c.lineno


@pytest.mark.lean
def test_a_wrong_contrapositive_is_refused(session):
    text = ("Claim (bad). For every x ∈ ℝ, if 3x = 3 then x < 2.\nProof.\n  Let x ∈ ℝ.\n"
            "  We prove the contrapositive: if x < 2 then 3x = 3.\n  …\n∎\n")
    rep = session.check(text)
    assert rep.results[3].status == "error" and "contrapositive" in rep.results[3].inline


STRICT_CLAIM = "# qed: strict\nClaim (c). ∀ x ∈ ℝ, if x > 3 then 2x > 6.\nProof.\n  Let x ∈ ℝ\n"


@pytest.mark.lean
@pytest.mark.parametrize("proof, done", [
    ("  Suppose x > 3.\n  Then 2·3 < 2·x\n∎", True),  # the goal, with its numbers worked out differently
    ("  Suppose x > 3, then 2·x > 6.\n∎", True),
    ("  Suppose x > 3.\n  Then x > 3\n∎", False),  # strict: the step to 2x > 6 is still unsaid
])
def test_the_last_line_may_state_the_goal_in_other_numbers(session, proof, done):
    report = session.check(STRICT_CLAIM + proof)
    assert (report.results[1].status == "done") == done


@pytest.mark.lean
def test_then_for_all_letters_proves_and_finishes(session):
    text = ("Claim (sq). ∀ a, b ∈ ℝ, (a + b)² = a² + 2ab + b².\nProof.\n  Let a, b ∈ ℝ\n"
            "  Then ∀ a b ∈ ℝ, (a + b)² = a² + 2·(a·b) + b².\n∎\n\n"
            "Claim (flips). ∀ x ∈ ℝ, if x < 1 then 3 - x > 2.\nProof.\n  Then ∀ x < 1, 3 - x > 2.\n∎\n")
    report = session.check(text)
    assert report.results[0].status == "done" and report.results[6].status == "done"


@pytest.mark.lean
def test_an_empty_proof_is_not_verified(session):
    report = session.check("Claim (find n). ∃ n ∈ ℕ such that n + 5 = 12.\nProof.\n\n∎\n")
    assert report.results[0].status == "pending" and "empty" in report.results[0].inline
    assert report.results[3].status == "pending"


@pytest.mark.lean
def test_reported_linear_algebra_proofs_are_verified(session):
    text = (ROOT / "tests" / "paper" / "reported.qed").read_text()
    report = session.check(text)
    claims = [i for i in parse_document(text) if isinstance(i, A.PaperClaim)]
    assert len(claims) == 31
    assert not [c.name for c in claims if report.results[c.lineno].status != "done"]


@pytest.mark.lean
def test_a_sentence_that_cant_be_read_is_not_an_empty_proof(session):
    report = session.check("Claim (c). 1 = 1.\nProof.\n  Then 1 = 1 by (,).\n∎\n")
    assert "fix the line" in report.results[0].inline


def test_a_label_drawn_with_a_subscript_is_the_same_label():
    s = parse_sentence(0, "  Suppose x > 2.  (H₂)")
    assert s.kind == "suppose" and s.label == "H2"
    t = parse_sentence(0, "  Then x + 1 > 3, by (H₂).")
    assert t.reason.refs == [("H2", [])]


def test_a_claim_name_stays_as_written():
    from qed.lang.symbols import to_unicode
    assert to_unicode("Claim (iff again). For every x in R, x > 1 iff x > 1.").startswith("Claim (iff again). ∀")


# A reason a sentence gives is the reason Lean used: `by (1)`, `by add_pow`, `since …`, and the
# "from the line above" that So / Hence / Thus / Therefore promise. Then promises only "true now".
REASONS = """\
Claim (fact). ∀ x ∈ ℝ: x + 0 = x.
Proof.
  Let x ∈ ℝ.
  Then x + 0 = x, by add_pow.
∎
Claim (line). ∀ x, y ∈ ℝ, if x > 1 and y = 3 then y > 0.
Proof.
  Let x, y ∈ ℝ.
  Suppose x > 1 and y = 3.  (H)
  Then x > 1.  (1)
  Then y = 3.  (2)
  Then y > 0, by (1).
∎
Claim (so). ∀ a, b ∈ ℝ: (a + b)² = a² + 2ab + b².
Proof.
  Let a, b ∈ ℝ.
  Then a² ≥ 0.
  So (a + b)² = a² + 2ab + b².
∎
Claim (passing). ∀ x, y ∈ ℝ, if x > 1 and y = 3 then x > 0.
Proof.
  Let x, y ∈ ℝ.
  Suppose x > 1 and y = 3.  (H)
  Then y = 3.  (1)
  So x > 0.
∎
Claim (vacuous). ∀ x ∈ ℝ: 2x = x + x.
Proof.
  Let x ∈ ℝ.
  Then x = x.  (V)
  Then 2x = x + x, by (V).
∎
Claim (inverse). Let G be a group. Let a, b ∈ G. If a·b = 1, then b = a⁻¹.
Proof.
  Suppose a·b = 1.  (G1)
  Then b = a⁻¹, by (G1).
∎
Claim (then). ∀ a, b ∈ ℝ: (a + b)² = a² + 2ab + b².
Proof.
  Let a, b ∈ ℝ.
  Then a² ≥ 0.
  Then (a + b)² = a² + 2ab + b².
∎
Claim (honest so). ∀ x ∈ ℝ, if 2x + 1 = 7 then x = 3.
Proof.
  Let x ∈ ℝ.
  Suppose 2x + 1 = 7.  (H)
  Then 2x = 6, by (H).
  So x = 3.
∎
Claim (so chain). ∀ x ∈ ℝ, if 2x + 1 = 7 then x = 3.
Proof.
  Let x ∈ ℝ.
  Suppose 2x + 1 = 7.  (H)
  Then 2x = 6, by (H).
  So x = 6/2 = 3.
∎
Claim (since). ∀ x ∈ ℝ, if 2x + 1 = 7 then x = 3.
Proof.
  Let x ∈ ℝ.
  Suppose 2x + 1 = 7.  (H)
  First, 2x = 6.
    Then 2x = (2x + 1) − 1 = 7 − 1 = 6, by (H).
  So x = 3, since 2x = 6.
∎
Claim (binomial theorem). ∀ n ∈ ℕ, ∀ a, b ∈ ℝ: (a + b)ⁿ = ∑ k in 0..n: choose(n, k)·aᵏ·b^(n − k).
Proof.
  Let n ∈ ℕ.
  Let a, b ∈ ℝ.
  Then (a + b)ⁿ = ∑ k in 0..n: choose(n, k)·aᵏ·b^(n − k), by add_pow.
∎
Claim (row 4). ∀ a, b ∈ ℝ: (a + b)⁴ = b⁴ + 4ab³ + 6a²b² + 4a³b + a⁴.
Proof.
  Let a, b ∈ ℝ.
  Then (a + b)⁴ = ∑ k in 0..4: choose(4, k)·aᵏ·b^(4 − k), by binomial_theorem.
  So (a + b)⁴ = b⁴ + 4ab³ + 6a²b² + 4a³b + a⁴.
∎
"""


def _line(text: str, start: str) -> int:
    return next(i for i, line in enumerate(text.splitlines()) if line.strip().startswith(start))


@pytest.mark.lean
@pytest.mark.parametrize("sentence, flagged", [
    ("Then x + 0 = x, by add_pow.", "doesn't rest on add_pow: it holds on its own"),
    ("Then y > 0, by (1).", "doesn't rest on (1): it follows from (H)"),
    ("So (a + b)² = a² + 2ab + b².", "doesn't rest on the line above"),
    ("So x > 0.", "doesn't rest on the line above: it follows from (H)"),
    ("Then 2x = x + x, by (V).", "doesn't rest on (V)"),  # x = x says nothing
    ("Then b = a⁻¹, by (G1).", None),  # no step of qed's own: a library lemma, applied to (G1)  # y = 3 only substituted in passing
    ("Then (a + b)² = a² + 2ab + b².", None),  # Then claims no source
    ("So x = 3.", None),  # rests on 2x = 6, though (H) would do too
    ("So x = 6/2 = 3.", None),
    ("So x = 3, since 2x = 6.", None),  # the block above says 2x = 6: that's the reason
    ("Then (a + b)ⁿ", None),
    ("Then (a + b)⁴", None),  # by the claim above
    ("So (a + b)⁴", None),  # the line above, with the sum worked out
])
def test_a_reason_is_what_the_line_rests_on(session, sentence, flagged):
    report = session.check(REASONS)
    res = report.results[_line(REASONS, sentence)]
    if flagged:
        assert res.status == "warn" and flagged in res.inline, res.inline
        assert res.detail.startswith("Why ⚠") and "still proved" in res.detail  # says why, and that the maths holds
    else:
        assert res.status == "ok", res.inline
    assert all(report.results[_line(REASONS, f"Claim ({n})")].status == "done"
               for n in ("fact", "line", "so", "then"))  # a misused reason doesn't make the claim false


@pytest.mark.lean
def test_strict_mode_refuses_a_reason_lean_didnt_use(session):
    text = "# qed: strict\n" + REASONS
    report = session.check(text)
    for sentence in ("Then x + 0 = x, by add_pow.", "So (a + b)² = a² + 2ab + b²."):
        res = report.results[_line(text, sentence)]
        assert res.status == "error" and "doesn't rest on" in res.inline
    for name in ("honest so", "so chain", "since", "binomial theorem", "row 4"):
        assert report.results[_line(text, f"Claim ({name})")].status == "done", name


@pytest.mark.lean
def test_the_goal_of_an_induction_step_shows_the_label_not_lean_names(session):
    text = ("Claim (odd). For every n ∈ ℕ, ∑ i in 0..n: (2i + 1) = (n + 1)².\nProof.\n  Let n ∈ ℕ.\n"
            "  By induction on n.\n  Base case (n = 0): ∑ i in 0..0: (2i + 1) = (0 + 1)².\n"
            "  Induction step: Let k ∈ ℕ and suppose ∑ i in 0..k: (2i + 1) = (k + 1)².  (IH)\n∎\n")
    res = session.check(text).results[5]
    assert res.status == "error" and "∑ᵢ₌₀ᵏ⁺¹" in res.inline  # what's left, as the proof writes it
    goal = "\n".join(res.goals or [])
    assert "(IH)" in goal and "✝" not in goal and "L_IH" not in goal
    assert "Finset" not in res.detail  # the insight pane says what to do; the goal pane shows the goal
