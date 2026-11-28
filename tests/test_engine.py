"""End-to-end against the real Lean (marked `lean`; skipped if the toolchain isn't built)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.lean


@pytest.mark.parametrize("path", sorted((ROOT / "examples").glob("0*.qed")), ids=lambda p: p.name)
def test_examples_have_no_errors(session, path):
    report = session.check(path.read_text())
    errors = {i + 1: r.detail for i, r in report.results.items() if r.status == "error"}
    assert not errors


@pytest.mark.parametrize("path", sorted((ROOT / "examples" / "broken").glob("*.qed")), ids=lambda p: p.name)
def test_broken_examples_explain_themselves(session, path):
    text = path.read_text()
    expected = text.splitlines()[0].removeprefix("# expect:").strip()
    report = session.check(text)
    messages = " | ".join(r.inline + " " + r.detail for r in report.results.values())
    assert expected in messages


def test_calculator_values_are_verified(session):
    report = session.check("2 + 3*4\ndet [[1,2],[3,4]]\n2^10 > 1000\nall n in N: n^2 >= n + 1\n")
    r = report.results
    assert r[0].inline.startswith("= 14") and r[0].status == "ok"
    assert r[1].inline.startswith("= -2")
    assert r[2].inline.startswith("true")
    assert r[3].status == "false" and "n = 0" in r[3].inline


def test_defined_statements_are_unfolded_both_ways(session):
    report = session.check("define h = ¬(4 = 5)\nh\n¬h\ndefine p = (2 + 2 = 5)\np\n")
    assert [report.results[i].status for i in (1, 2, 4)] == ["ok", "false", "false"]


def test_goals_follow_each_step(session):
    report = session.check("claim c: all x in R: x > 0 => x^2 > 0\n  take x\n  assume h\n  positivity\nqed\n")
    assert "⊢ x > 0 → x ^ 2 > 0" in report.results[1].goals[0]
    assert "h : x > 0" in report.results[2].goals[0]
    assert report.results[0].status == "done"


def test_edits_reuse_cached_lean_answers(session):
    text = "claim c: all a b in R: (a+b)^2 == a^2 + 2*a*b + b^2\n  take a b\n  ring\nqed\n"
    session.check(text)
    cached = len(session._cache)
    session.check(text + "1 + 1\n")
    assert len(session._cache) - cached <= 3  # only the new line hit Lean


def test_hint_and_search(session):
    report = session.check("claim c: all x in R: x^2 >= 0\n  take x\n  todo\nqed\n")
    ps = report.results[1].proof_state
    assert any(closes for _, closes, _ in session.hint(ps))
    assert any("sq_nonneg" in s for s in session.search(ps))


def test_lean_check_of_an_unknown_name_is_an_error(session):
    report = session.check("lean: #check @Nat.no_such_fact\nlean: #check Nat.add_comm\n")
    assert report.results[0].status == "error" and report.results[1].status == "ok"
