"""`:report` / `qed report FILE --line N`: a pre-filled GitHub issue about one line, so a step qed
gets wrong (a reason it flags, a step it can't see) becomes a test case. Nothing is sent: the
issue opens in the browser, and the person reads it and presses Submit, or doesn't."""

from __future__ import annotations

import re
from importlib.metadata import PackageNotFoundError, version
from urllib.parse import urlencode

ISSUES = "https://github.com/AmitSrourDev/qed/issues/new"
OPENS = re.compile(r"^\s*(Claim|Theorem|Lemma|Proposition|Corollary|Exercise|claim)\b")
CLOSES = re.compile(r"^\s*(∎|□|qed)\s*$")
MAX_PROOF = 4000  # characters of the claim's text; a URL has room for about 8000


def qed_version() -> str:
    try:
        return version("qed-lean")
    except PackageNotFoundError:
        return "from source"


def claim_around(lines: list[str], line: int) -> str:
    """The claim the line belongs to, from `Claim …` to its ∎ (or a few lines around it)."""
    start = next((i for i in range(line, -1, -1) if OPENS.match(lines[i])), max(0, line - 10))
    end = next((i for i in range(line, len(lines)) if CLOSES.match(lines[i])), min(len(lines) - 1, line + 10))
    text = "\n".join(lines[start:end + 1])
    return text if len(text) <= MAX_PROOF else text[:MAX_PROOF] + "\n…"


def issue_url(text: str, line: int, inline: str = "", detail: str = "", strict: bool = False) -> str:
    """The new-issue link for 0-based `line` of `text`, filling the "qed got a line wrong" form
    (.github/ISSUE_TEMPLATE/checker.yml) with the line, what qed said, and the claim."""
    lines = text.splitlines()
    sentence = lines[line].strip() if line < len(lines) else ""
    said = inline.strip() or "(nothing)"
    fields = {
        "template": "checker.yml",
        "title": f"qed: {said[:60]} — {sentence[:60]}",
        "line": f"line {line + 1}:  {sentence}",
        "said": "\n".join([said, *([detail.strip()] if detail.strip() else [])]),
        "claim": claim_around(lines, line),
        "version": qed_version() + (" · # qed: strict" if strict else ""),
    }
    return f"{ISSUES}?{urlencode(fields)}"


def open_issue(url: str) -> bool:
    """Open the link in a browser; False when there is none (the link is then shown instead)."""
    import webbrowser

    try:
        return webbrowser.open(url)
    except webbrowser.Error:
        return False
