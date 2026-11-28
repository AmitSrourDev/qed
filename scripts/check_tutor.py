"""Check the tutor the way a student would finish it.

For each chapter in tutor/ (or tutor-paper/ with --paper):
  1. as shipped: worked examples are ∎, exercises are unfinished (⚠ todo or a false line), nothing ✘
  2. with the answer key applied (`# @answer NAME` blocks and `# @fix` lines): everything ✔ / ∎
  3. it only uses words taught in this chapter or earlier (`# @teaches:` lines)
  1 and 2 also hold as the editor shows the chapter: with its symbols drawn (H2 → H₂, iff → ⇔)

In the paper tutor an exercise is a claim with … gaps; its `# @answer NAME` block (NAME is the
name in `Claim (NAME).`, as qed spells it) replaces the gaps. Sentence kinds count as words:
Let, Suppose, Take, Then, There-is, … (see PAPER_WORDS).

usage: python scripts/check_tutor.py [--paper] [chapter-number ...]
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
from qed.lang.symbols import to_unicode  # noqa: E402

TUTOR = ROOT / "tutor"
TUTOR_PAPER = ROOT / "tutor-paper"
# sentence kinds of a paper proof → the word a chapter must teach first
PAPER_WORDS = {"let": "Let", "suppose": "Suppose", "contra": "Suppose-for-contradiction", "take": "Take",
               "obtain": "There-is", "fact": "Then", "block": "First", "case": "Case", "otherwise": "Case",
               "induction": "induction", "base": "induction", "step": "induction", "contradiction": "Contradiction",
               "done": "Done", "show": "show", "suffices": "suffices", "that_is": "That-is", "gap": "…",
               "define": "Let=", "contrapositive": "contrapositive", "similarly": "Similarly"}
PARAM_WORDS = {"space": "VectorSpace", "group": "Group", "subgroup": "Subgroup", "subspace": "Subspace",
               "linmap": "Lin", "sets": "Set", "var": "Let", "hyp": "Suppose"}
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
    gaps = paper_gaps(text)
    for name in set(gaps.values()):
        if name not in ch.answers:
            raise SystemExit(f"{ch.path.name}: paper claim {name} has a … gap but no @answer")
    out, claim_name, filled = [], None, set()
    for row, line in enumerate(text.splitlines()):
        m = re.match(r"claim\s+(\w+)\s*:", line)
        if m:
            claim_name = m.group(1)
        if line.strip() == "todo" and claim_name in ch.answers:
            out += ch.answers[claim_name]
            continue
        if row in gaps:  # a … gap: the answer goes in place of the first one
            name = gaps[row]
            if name not in filled:
                out += ch.answers[name]
                filled.add(name)
            continue
        out.append(line)
    return "\n".join(out) + "\n"


def paper_gaps(text: str) -> dict[int, str]:
    """Line of each … gap (and `Take x = …`) in a paper claim → the claim's name."""
    out: dict[int, str] = {}

    def walk(sentences, name):
        for s in sentences:
            if s.kind == "gap":
                out[s.lineno] = name
            walk(s.children, name)
            if s.then is not None:
                walk([s.then], name)

    for item in parse_document(text):
        if isinstance(item, A.PaperClaim):
            walk(item.sentences, item.name)
    return out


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
        if isinstance(item, A.Define):
            words.add("define")
        if isinstance(item, A.PaperClaim):
            words.add("Claim")
            for prm in item.params:
                words.add(PARAM_WORDS[prm.kind] if not (prm.kind == "group" and prm.field == "comm") else "CommGroup")
                if prm.label:
                    words.add("label")
            words.update(paper_words(item.sentences))
    for line in text.splitlines():
        code = strip_comment(line)
        if not code.strip() or code.lstrip().startswith("lean:"):
            continue
        code = re.sub(r"(?<!\.)\.(?=\s|$)", " ", code)  # sentences' full stops (not 0..n)
        code = re.sub(r"(?i)\bit is not (?:true|the case) that\b", "not", code)  # the phrase, not the word true
        code = re.sub(r"^(\s*(?:Claim|Theorem|Lemma|Proposition|Corollary|Exercise|Example))\s*\([^)]*\)", r"\1",
                      code)  # a claim's name is prose
        try:
            toks = [{"ℕ": "N", "ℤ": "Z", "ℚ": "Q", "ℝ": "R", "ℂ": "C"}.get(t.text, t.text) for t in tokenize(code)]
            words.update(t for t in toks if t in WATCHED)
        except Exception:
            pass
    return verbs, words


def paper_words(sentences) -> set[str]:
    out: set[str] = set()
    for s in sentences:
        if s.kind in PAPER_WORDS:
            out.add(PAPER_WORDS[s.kind])
        if s.args.get("opener") and s.args["opener"] not in ("Then", "First"):
            out.add(s.args["opener"].replace(" ", "-"))  # So, Hence, Next, In particular … are words to teach too
        if s.args.get("strong"):
            out.add("strong")
        if s.kind == "otherwise":
            out.add("Otherwise")
        if s.label:
            out.add("label")
        r = s.reason
        if r is not None:
            if r.refs:
                out.add("by")
            if any(b for _, b in r.refs):
                out.add("with")
            if r.since:
                out.add("since")
            if r.terms:
                out.add("fact")
            if r.definitions:
                out.add("definition")
        out |= paper_words(s.children)
        if s.then is not None:
            out |= paper_words([s.then])
    return out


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
        gap_claims = set(paper_gaps(ch.text).values())
        for item in parse_document(ch.text):
            if isinstance(item, A.PaperClaim):
                end = item.end_line if item.end_line is not None else item.lineno
                block = set(range(item.lineno, end + 1))
                if block & heads:
                    exercise_rows |= block
                    continue
                r = rep.results.get(item.lineno)
                if item.name not in gap_claims and (not r or r.status != "done"):
                    problems.append(f"line {item.lineno + 1}: worked example not ∎ ({r.inline if r else 'no result'})")
                continue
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
        # 1b. as the editor shows it: the same results with its symbols drawn
        drawn = to_unicode(ch.text)
        rep_drawn = session.check(drawn)
        for row, r in sorted(rep.results.items()):
            d = rep_drawn.results.get(row)
            if d is None or d.status != r.status:
                problems.append(f"line {row + 1}: {r.status} on disk, {d.status if d else 'nothing'} in the editor "
                                f"{d.inline if d else ''}  [{drawn.splitlines()[row].strip()}]")
        # 2. solved, as typed and as the editor draws it while typing
        solved = solve(ch)
        for text in dict.fromkeys((solved, to_unicode(solved))):
            rep2 = session.check(text)
            slines = text.splitlines()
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
    args = sys.argv[1:]
    folder = TUTOR_PAPER if "--paper" in args else TUTOR
    chs = [load(p) for p in sorted(folder.glob("*.qed"))]
    only = {int(a) for a in args if a.isdigit()} or None
    sys.exit(1 if check(chs, only) else 0)
