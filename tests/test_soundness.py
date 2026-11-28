"""What you read is what Lean checked, and nothing unproved shows ∎.

Each case here was a way to get ∎ (or ✔) for something Lean did not prove as written, found
by an outside review. They must stay closed. (Real Lean; skipped if not built.)"""
import pytest

pytestmark = pytest.mark.lean


def statuses(session, text):
    rep = session.check(text)
    return {i: (r.status, r.inline) for i, r in rep.results.items()}


def test_sorry_in_a_definition_or_lean_line_is_never_verified(session):
    for text in ["define my_fact = `(sorry : (1 : ℤ) = 2)`\nClaim (one is two). 1 = 2.\nProof.\n  Then 1 = 2, by my_fact.\n∎\n",
                 "lean: theorem helper_fact : (2 : ℤ) + 2 = 5 := by sorry\nClaim (four). 2 + 2 = 5.\nProof.\n"
                 "  Then 2 + 2 = 5, by helper_fact.\n∎\n",
                 "lean: axiom bad_axiom : (1 : ℤ) = 2\nClaim (ax). 1 = 2.\nProof.\n  Then 1 = 2, by bad_axiom.\n∎\n"]:
        st = statuses(session, text)
        assert all(s != "done" for s, _ in st.values()), text
        assert st[0][0] == "warn"  # the definition itself is flagged


def test_short_move_claims_check_their_axioms_too(session):
    st = statuses(session, "lean: theorem h1 : (1 : ℤ) = 2 := by sorry\nclaim c: 1 == 2\n  `exact h1`\nqed\n")
    assert all(s != "done" for s, _ in st.values())


def test_are_not_equal_keeps_its_not(session):
    st = statuses(session, "Claim (not equal). Let x, y ∈ ℝ. If x, y are not equal, then x = y.\nProof.\n"
                           "  Suppose x, y are not equal.  (H)\n  Then x = y, by (H).\n∎\n")
    assert st[0][0] != "done"


def test_a_set_called_c_stays_a_set(session):
    st = statuses(session, "Claim (set C). Let C be a subset of ℝ. Then there is x ∈ C with x * x = -1.\nProof.\n"
                           "  Take x = `Complex.I`.\n  Then x * x = -1, by Complex.I_mul_I.\n∎\n")
    assert st[0][0] != "done"


def test_undeclared_names_are_errors_not_hidden_variables(session):
    st = statuses(session, "Claim (typo). Let x ∈ ℝ. Then x + y ≥ x.\nProof.\n  …\n∎\n")
    assert st[0][0] == "error" and "y" in st[0][1]


def test_a_restatement_after_cases_is_not_checked_inside_the_last_case(session):
    st = statuses(session, "Claim (restate). ∀ x ∈ ℝ: |x| ≥ 0.\nProof.\n  Let x ∈ ℝ.\n  Case x > 0:\n"
                           "    Then |x| ≥ 0.\n  Otherwise:\n    Then |x| ≥ 0.\n  Hence x ≤ 0.\n∎\n")
    assert st[7][0] == "error"


def test_names_already_in_use_cannot_be_redefined(session):
    st = statuses(session, "Claim (aliasing). For all a ∈ ℝ, a² ≥ 0.\nProof.\n  Let a ∈ ℝ.\n  Let a = 1.\n"
                           "  Then a² = 1.\n∎\n")
    assert st[3][0] == "error"
    st = statuses(session, "Claim (even square). For every n ∈ ℤ, if n is even then n² is even.\nProof.\n"
                           "  Let n ∈ ℤ.\n  Suppose n is even.  (H)\n  There is k ∈ ℤ with n = 2k, by (H).\n"
                           "  Take k = 2k².\n∎\n")
    assert st[5][0] == "error"  # used to recurse forever


def test_names_from_a_block_stay_in_the_block(session):
    st = statuses(session, "Claim (scoped). ∀ x ∈ ℝ: x + 1 > x.\nProof.\n  Let x ∈ ℝ.\n  First, 1 > 0.\n"
                           "    Let y = 5.\n    Then 1 > 0.\n  Then y > 4.\n∎\n")
    assert st[6][0] == "error"


def test_declared_types_are_checked(session):
    st = statuses(session, "Claim (domain). For every n ∈ ℤ, if n is even then n + n is even.\nProof.\n"
                           "  Let n ∈ ℤ.\n  Suppose n is even.  (H)\n  There is k ∈ ℕ with n = 2k, by (H).\n∎\n")
    assert st[4][0] == "error"
    st = statuses(session, "Claim (ind). For every n ∈ ℕ, n ≥ 0.\nProof.\n  Let n ∈ ℕ.\n  By induction on n.\n"
                           "  Base case (n = 0): 0 ≥ 0.\n  Induction step: Let n ∈ ℝ and suppose n ≥ 0.  (IH)\n"
                           "    Then n + 1 ≥ 0.\n∎\n")
    assert st[5][0] == "error"  # the step line itself


def test_for_contradiction_needs_the_real_opposite(session):
    st = statuses(session, "Claim (c). For every x ∈ ℝ, if 3x = 3 then x ≤ 1.\nProof.\n  Let x ∈ ℝ.\n"
                           "  Suppose 3x = 3.  (H)\n  Suppose, for contradiction, x ≥ 1.  (*)\n  Contradiction.\n∎\n")
    assert st[4][0] == "error" and "opposite" in st[4][1]


def test_number_sentences_are_not_read_as_natural_numbers(session):
    st = statuses(session, "Claim (lits). ∀ x ∈ ℝ: x = x.\nProof.\n  Let x ∈ ℝ.\n  Then 2 - 3 = 0.\n∎\n")
    assert st[3][0] == "error"
    st = statuses(session, "Claim (lits). ∀ x ∈ ℝ: x = x.\nProof.\n  Let x ∈ ℝ.\n  Then 7/2 = 3.\n∎\n")
    assert st[3][0] == "error"


def test_lean_conventions_that_would_mislead_are_refused(session):
    assert statuses(session, "Claim (div zero). 1/0 = 0.\nProof.\n  Done.\n∎\n")[0][0] == "error"
    assert statuses(session, "Claim (real even). Let x ∈ ℝ. Then x is even.\nProof.\n  Done.\n∎\n")[0][0] == "error"
    st = statuses(session, "Claim (floor). For every n ∈ ℕ, (2n + 1)/2 = n.\nProof.\n  Let n ∈ ℕ.\n  Done.\n∎\n")
    assert "note" in st[0][1]  # verified, but the ℕ rounding is said out loud


def test_odd_input_never_crashes(session):
    for line in [".", "…", "Then", "Let", "(*)", "by (H).", "Suppose, for contradiction,", "Take = 3.", "∎∎"]:
        rep = session.check(f"Claim. ∀ x ∈ ℝ: x = x.\nProof.\n  {line}\n  Let x ∈ ℝ.\n∎\n")
        assert rep.results  # a verdict per line, no exception


def test_keyword_names_and_labels_do_not_collide(session):
    assert statuses(session, "Claim (show). ∀ x ∈ ℝ: x = x.\nProof.\n  Let x ∈ ℝ.\n  Then x = x.\n∎\n")[0][0] == "done"
    st = statuses(session, "Claim (sq). Let G be a group. Let H be a subgroup of G. Let a ∈ G. If a ∈ H, then a·a ∈ H.\n"
                           "Proof.\n  Suppose a ∈ H.  (H)\n  Then a·a ∈ H, by (H).\n∎\n")
    assert st[0][0] == "done"
