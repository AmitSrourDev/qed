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


def test_the_issue_fills_the_form_with_the_line_the_verdict_and_its_claim():
    q = _fields(issue_url(PROOF, 4, "⚠ true, but Lean's proof doesn't rest on add_pow", "Why ⚠: …", strict=True))
    assert q["template"] == "checker.yml"
    assert q["title"].startswith("qed: ⚠ true") and "Then x + 0 = x, by add_pow." in q["title"]
    assert q["line"] == "line 5:  Then x + 0 = x, by add_pow."
    assert q["said"].endswith("Why ⚠: …") and q["version"].endswith("# qed: strict")
    assert q["claim"].startswith("Claim (c).") and "Claim (next)" not in q["claim"] and "notes" not in q["claim"]


def test_every_field_is_one_the_form_has():
    import re
    from pathlib import Path
    form = (Path(__file__).resolve().parents[1] / ".github" / "ISSUE_TEMPLATE" / "checker.yml").read_text()
    ids = set(re.findall(r"^\s+id: (\w+)", form, re.M))
    assert set(_fields(issue_url(PROOF, 4))) - {"template", "title"} <= ids


def test_the_claim_is_found_around_the_line_and_kept_short():
    lines = PROOF.splitlines()
    assert claim_around(lines, 3).splitlines()[0] == "Claim (c). ∀ x ∈ ℝ: x + 0 = x."
    long = ["Claim (big). 1 = 1.", "Proof."] + ["  Then 1 = 1."] * 2000 + ["∎"]
    assert len(claim_around(long, 5)) < 4100


def test_a_line_without_a_verdict_still_makes_an_issue():
    assert _fields(issue_url(PROOF, 0))["said"] == "(nothing)"
