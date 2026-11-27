"""Check the tutor the way a student would finish it.

For each chapter in tutor/:
  1. as shipped: worked examples are ∎, exercises are unfinished (⚠ todo or a false line), nothing ✘
  2. with the answer key applied (`# @answer NAME` blocks and `# @fix` lines): everything ✔ / ∎
  3. it only uses words taught in this chapter or earlier (`# @teaches:` lines)

usage: python scripts/check_tutor.py [chapter-number ...]
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qed.lang import ast as A  # noqa: E402
from qed.lang.lexer import tokenize  # noqa: E402
from qed.lang.parser import parse_document, strip_comment  # noqa: E402

TUTOR = ROOT / "tutor"
# words whose first use must be taught (proof verbs are checked separately, from the parse)
WATCHED = {"all", "some", "in", "and", "or", "not", "=>", "<=>", "==", "!=", "<", "<=", ">", ">=",
           "even", "odd", "dvd", "sub", "cap", "cup", "sum", "injective", "mod", "gcd", "!", "^",
           "let", "Set", "prime", "notin", "true", "false", "N", "Z", "Q", "R", "equiv", "ssub",
           "Group", "CommGroup", "Subgroup", "VectorSpace", "Subspace", "Lin", "ker", "im", "closure",
           "normal", "order", "center", "top", "bot"}


@dataclass
class Chapter:
    path: Path
    text: str
    teaches: set[str] = field(default_factory=set)
    answers: dict[str, list[str]] = field(default_factory=dict)
    fixes: list[str] = field(default_factory=list)

    @property
    def number(self) -> int:
        return int(self.path.name[:2])


def load(path: Path) -> Chapter:
    text = path.read_text()
    ch = Chapter(path, text)
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"#\s*@teaches:\s*(.*)$", line)
        if m:
            ch.teaches |= set(m.group(1).split())
        m = re.match(r"#\s*@fix\s+(.*)$", line)
        if m:
            ch.fixes.append(m.group(1).rstrip())
        m = re.match(r"#\s*@answer\s+(\w+)\s*$", line)
        if m:
            body = []
            for nxt in lines[i + 1 :]:  # each answer line is the proof line itself, after "# "
                mm = re.match(r"# (\s+\S.*)$", nxt)
                if not mm:
                    break
                body.append(mm.group(1).rstrip())
            ch.answers[m.group(1)] = body
    return ch


def exercise_lines(text: str) -> list[int]:
    """Code lines right after a `# ✎` note: the lines a student must fix."""
    lines, out = text.splitlines(), []
    for i, line in enumerate(lines):
        if line.lstrip().startswith("# ✎"):
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or lines[j].lstrip().startswith("#")):
                j += 1
            if j < len(lines):
                out.append(j)
    return out


def solve(ch: Chapter) -> str:
    """The chapter with every exercise answered."""
    lines = ch.text.splitlines()
    targets = exercise_lines(ch.text)
    if len(targets) != len(ch.fixes):
        raise SystemExit(f"{ch.path.name}: {len(targets)} ✎ exercises but {len(ch.fixes)} @fix answers")
    for row, fix in zip(targets, ch.fixes):
        indent = lines[row][: len(lines[row]) - len(lines[row].lstrip())]
        lines[row] = indent + fix
    text = "\n".join(lines) + "\n"
    for item in parse_document(text):
        if isinstance(item, A.Claim) and any(s.verb == "todo" for s in item.steps):
            if item.name not in ch.answers:
                raise SystemExit(f"{ch.path.name}: claim {item.name} has a todo but no @answer")
    out, claim_name = [], None
    for line in text.splitlines():
        m = re.match(r"claim\s+(\w+)\s*:", line)
        if m:
            claim_name = m.group(1)
        if line.strip() == "todo" and claim_name in ch.answers:
            out += ch.answers[claim_name]
            continue
        out.append(line)
    return "\n".join(out) + "\n"


def words_used(text: str) -> tuple[set[str], set[str]]:
    verbs, words = set(), set()
    for item in parse_document(text):
        if isinstance(item, A.Claim):
            words.add("claim")
            for s in item.steps + ([item.inline_by] if item.inline_by else []):
                verbs.add(s.verb)
                if s.verb == "have" and s.args.get("by"):
                    verbs.add(s.args["by"].verb)
                if s.verb == "calc":
                    verbs.update(by.verb for _, _, by in s.args["links"] if by)
        if isinstance(item, A.Let):
            words.add("let")
    for line in text.splitlines():
        code = strip_comment(line)
        if not code.strip() or code.lstrip().startswith("lean:"):
            continue
        try:
            words.update(t.text for t in tokenize(code) if t.text in WATCHED)
        except Exception:
            pass
    return verbs, words


def check(chapters: list[Chapter], only: set[int] | None = None) -> int:
    from qed.engine.session import Session

    session = Session()
    taught: set[str] = set()
    failures = 0
    for ch in chapters:
        taught |= ch.teaches
        if only and ch.number not in only:
            continue
        problems = []
        # 1. as shipped
        rep = session.check(ch.text)
        lines = ch.text.splitlines()
        heads = set(exercise_lines(ch.text))
        exercise_rows = set(heads)
        for item in parse_document(ch.text):
            if not isinstance(item, A.Claim):
                continue
            block = {item.lineno, item.qed_line} | {ln for s in item.steps for ln in s.lines}
            if block & heads:  # a ✎ inside a claim: the whole proof may be ✘ until fixed
                exercise_rows |= block
                continue
            r = rep.results.get(item.lineno)
            if not any(s.verb == "todo" for s in item.steps) and (not r or r.status != "done"):
                problems.append(f"line {item.lineno + 1}: worked example not ∎ ({r.inline if r else 'no result'})")
        for row in heads:
            r = rep.results.get(row)
            block = [rep.results[x] for x in exercise_rows if x in rep.results]
            if r and r.status in ("ok", "done") and all(b.status in ("ok", "done") for b in block):
                problems.append(f"line {row + 1}: ✎ exercise is already correct as shipped")
        for row, r in rep.results.items():
            if r.status == "error" and row not in exercise_rows:
                problems.append(f"line {row + 1}: ✘ as shipped: {r.detail}  [{lines[row].strip()}]")
        # 2. solved
        solved = solve(ch)
        rep2 = session.check(solved)
        slines = solved.splitlines()
        for row, r in sorted(rep2.results.items()):
            if r.status not in ("ok", "done"):
                problems.append(f"solved line {row + 1}: {r.status} {r.inline}  [{slines[row].strip()}]")
        # 3. only taught words
        verbs, words = words_used(solved)
        verbs -= {"raw"}
        unknown = sorted((verbs | words) - taught)
        if unknown:
            problems.append(f"uses words not taught yet: {' '.join(unknown)}")
        status = "ok" if not problems else "FAIL"
        print(f"{status:4} {ch.path.name}  ({len(ch.answers)} answers, {len(ch.fixes)} fixes)")
        for p in problems:
            print("     ", p)
        failures += bool(problems)
    session.repl.close()
    return failures


if __name__ == "__main__":
    chs = [load(p) for p in sorted(TUTOR.glob("*.qed"))]
    only = {int(a) for a in sys.argv[1:]} or None
    sys.exit(1 if check(chs, only) else 0)
