"""Check the qed Claude skill against the real tool.

1. Every ```qed block in the skill is a complete file: each claim must reach ∎ and no
   line may be ✘, ⚠, false or unsettled.
2. Every name on a **Facts:** line must be known to Lean.

usage: python scripts/check_skill.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "qed"
sys.path.insert(0, str(ROOT))

from qed.engine.repl import errors_of, infos_of  # noqa: E402
from qed.engine.session import Session  # noqa: E402
from qed.lang import ast as A  # noqa: E402
from qed.lang.parser import parse_document  # noqa: E402

BAD = {"error", "warn", "false", "info", "pending", "blocked"}


def blocks(text: str) -> list[tuple[int, str]]:
    return [(text[: m.start()].count("\n") + 2, m.group(1))
            for m in re.finditer(r"```qed\n(.*?)```", text, re.S)]


def fact_names(text: str) -> list[str]:
    names = []
    for m in re.finditer(r"\*\*Facts:\*\*(.*?)(?:\n\s*\n|\Z)", text, re.S):
        names += re.findall(r"`([A-Za-z_][\w.'₀]*)`", m.group(1))
    return names


def main() -> int:
    session = Session()
    failures = 0
    for md in sorted(SKILL.rglob("*.md")):
        text = md.read_text()
        for line, block in blocks(text):
            report = session.check(block)
            lines = block.splitlines()
            problems = [f"line {r + 1}: {res.status} {res.inline}  [{lines[r].strip()}]"
                        for r, res in sorted(report.results.items()) if res.status in BAD]
            for item in parse_document(block):
                if isinstance(item, (A.Claim, A.PaperClaim)):
                    res = report.results.get(item.lineno)
                    if not res or res.status != "done":
                        problems.append(f"claim {item.name} not ∎" + (f" ({res.inline})" if res else ""))
            status = "ok  " if not problems else "FAIL"
            print(f"{status} {md.relative_to(SKILL)}:{line}  "
                  f"({sum(isinstance(i, (A.Claim, A.PaperClaim)) for i in parse_document(block))} claims)")
            for p in problems:
                print("      " + p)
            failures += bool(problems)
        missing = []
        for name in fact_names(text):
            r = session.repl.command(f"#check @{name}")
            if errors_of(r) or not infos_of(r):
                missing.append(name)
        if fact_names(text):
            print(f"{'ok  ' if not missing else 'FAIL'} {md.relative_to(SKILL)} facts "
                  f"({len(fact_names(text))} names)" + (f": unknown {missing}" if missing else ""))
            failures += bool(missing)
    session.repl.close()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
