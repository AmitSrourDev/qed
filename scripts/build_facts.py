"""Fill in fact statements from Lean itself: facts/starter.txt → facts/starter.json.

Only names Lean actually knows are kept, so the fact list can never drift from Mathlib.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qed.engine.repl import LeanRepl, errors_of, infos_of  # noqa: E402
from qed.lang.pretty import pretty_expr  # noqa: E402


def signature(check: str) -> str:
    """`name.{u} {G : Type} [inst] (a b : G) : stmt` → `(a b : G) : stmt`, minus implicit noise."""
    s = re.sub(r"^\S+?(\.\{[^}]*\})?\s", "", check.replace("\n", " "), count=1)
    depth, cut = 0, None
    for i, ch in enumerate(s):
        if ch in "([{⟨":
            depth += 1
        elif ch in ")]}⟩":
            depth -= 1
        elif depth == 0 and s.startswith(": ", i) and (i == 0 or s[i - 1] == " "):
            cut = i
            break
    binders, stmt = (s[:cut], s[cut + 2:]) if cut is not None else ("", s)
    binders = re.sub(r"\{[^{}]*\}|\[[^\[\]]*\]", "", binders)
    binders = re.sub(r"\s+", " ", binders).strip()
    text = f"{binders} : {stmt}" if binders else stmt
    return " ".join(pretty_expr(text).split())


def main() -> None:
    repl = LeanRepl()
    repl.start()
    facts, missing, topic = [], [], ""
    for line in (ROOT / "facts" / "starter.txt").read_text().splitlines():
        if line.startswith("## "):
            topic = line[3:].strip()
            continue
        if not line.strip() or line.startswith("#"):
            continue
        for name in line.split():
            r = repl.command(f"#check {name}")
            if errors_of(r) or not infos_of(r):
                missing.append(name)
                continue
            facts.append({"name": name, "topic": topic, "statement": signature(infos_of(r)[0])})
    (ROOT / "facts" / "starter.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(facts)} facts written; unknown to Lean (dropped): {', '.join(missing) or 'none'}")
    repl.close()


if __name__ == "__main__":
    main()
