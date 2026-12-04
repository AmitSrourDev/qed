"""`:report` / `qed report`: a pre-filled GitHub issue about one line, holding what qed said."""
from urllib.parse import parse_qs, urlparse

from qed.report import claim_around, issue_url

PROOF = """\
# notes above
Claim (c). ∀ x ∈ ℝ: x + 0 = x.
Proof.
  Let x ∈ ℝ.
  Then x + 0 = x, by add_pow.
∎

Claim (next). 1 = 1.
"""


def _fields(url: str) -> dict:
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


def test_the_issue_holds_the_line_the_verdict_and_its_claim():
    q = _fields(issue_url(PROOF, 4, "⚠ true, but Lean's proof doesn't rest on add_pow", "Why ⚠: …", strict=True))
    assert q["title"].startswith("qed: ⚠ true") and "Then x + 0 = x, by add_pow." in q["title"]
    body = q["body"]
    assert "(line 5)" in body and "Why ⚠: …" in body and "`# qed: strict`" in body
    assert "Claim (c)." in body and "Claim (next)" not in body and "notes above" not in body


def test_the_claim_is_found_around_the_line_and_kept_short():
    lines = PROOF.splitlines()
    assert claim_around(lines, 3).splitlines()[0] == "Claim (c). ∀ x ∈ ℝ: x + 0 = x."
    long = ["Claim (big). 1 = 1.", "Proof."] + ["  Then 1 = 1."] * 2000 + ["∎"]
    assert len(claim_around(long, 5)) < 4100


def test_a_line_without_a_verdict_still_makes_an_issue():
    assert "(nothing)" in _fields(issue_url(PROOF, 0))["body"]
