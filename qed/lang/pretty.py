"""Lean → qed display: make Lean's goals read like what the user typed.

Unicode mode keeps math symbols (∀, ≤, ℝ, x²); ASCII mode spells them the way they are
typed in qed (all, <=, R, x^2).
"""

from __future__ import annotations

import re

from .symbols import sigma

SUPERSCRIPT = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")

LEAN_NAMES = [
    ("Nat.Prime", "prime"), ("Function.Injective", "injective"),
    ("Function.Surjective", "surjective"), ("Function.Bijective", "bijective"),
    ("Matrix.det", "det"), ("Matrix.transpose", "transpose"), ("Matrix.trace", "trace"),
    ("Matrix.mulVec", "mulVec"), ("Nat.factorial", "factorial"), ("Nat.choose", "choose"),
    ("Real.sqrt", "sqrt"), ("Real.pi", "π"), ("Even", "even"), ("Odd", "odd"),
    ("Submodule.span", "span"), ("LinearIndependent", "independent"),
]

ASCII = [
    ("∀", "all "), ("∃", "some "), ("↔", "<=>"), ("→", "=>"), ("∧", "and"), ("∨", "or"),
    ("¬", "not "), ("≤", "<="), ("≥", ">="), ("≠", "!="), ("∉", "notin"), ("∈", "in"),
    ("⊆", "sub"), ("∩", "cap"), ("∪", "cup"), ("∣", "dvd"), ("ℕ", "N"), ("ℤ", "Z"),
    ("ℚ", "Q"), ("ℝ", "R"), ("ℂ", "C"), ("⊢", "|-"), ("•", "*"), ("√", "sqrt "),
]


def _vectors(s: str) -> str:
    s = re.sub(r"!!\[([^\]]*)\]", lambda m: "[[" + m.group(1).replace("; ", "], [") + "]]", s)
    return s.replace("![", "[")


def _sums(s: str, ascii: bool) -> str:
    """∑ i ∈ Finset.range (n + 1), f  →  ∑ᵢ₌₀ⁿ f   (or `sum i in 0..n:` in ASCII)."""
    def inclusive(m: re.Match) -> str:
        var, hi = m.group(1), m.group(2)
        if ascii:
            return f"sum {var} in 0..{hi}: "
        return (sigma(var, "0", hi.replace(" ", "")) or f"∑ {var} ∈ 0..{hi},") + " "

    def exclusive(m: re.Match) -> str:
        var, hi = m.group(1), m.group(2).strip("()")
        return f"sum {var} in 0..<{hi}: " if ascii else f"∑ {var} ∈ 0..<{hi}, "

    s = re.sub(r"∑ (\w+) ∈ Finset\.range \(([^()]+) \+ 1\), ", inclusive, s)
    return re.sub(r"∑ (\w+) ∈ Finset\.range (\w+|\([^()]+\)), ", exclusive, s)


def pretty_expr(s: str, ascii: bool = False) -> str:
    s = _sums(s, ascii)
    s = re.sub(r"∀ \(([^()]*?) : ([^()]*?)\),", r"∀ \1 ∈ \2,", s)
    s = re.sub(r"∃ \(([^()]*?) : ([^()]*?)\),", r"∃ \1 ∈ \2,", s)
    for lean, qed in LEAN_NAMES:
        s = re.sub(rf"(?<![\w.]){re.escape(lean)}(?![\w.])", qed, s)
    s = _vectors(s)
    s = s.replace("Finset.range", "range")
    if ascii:
        for uni, asc in ASCII:
            s = s.replace(uni, asc)
        s = re.sub(r"(?<![:<>!=])=(?!=)", "==", s)
        return re.sub(r"  +", " ", s)
    s = s.replace(" * ", " · ")
    return re.sub(r" \^ (\d+)\b", lambda m: m.group(1).translate(SUPERSCRIPT), s)


def split_goal(goal: str) -> tuple[list[str], str, str | None]:
    """Lean goal text → (hypothesis lines, target, case name)."""
    lines = goal.splitlines()
    case = None
    if lines and lines[0].startswith("case "):
        case = lines.pop(0)[5:]
    hyps, target, seen_turnstile = [], [], False
    for line in lines:
        if line.startswith("⊢"):
            seen_turnstile = True
            target.append(line[1:].strip())
        elif seen_turnstile:
            target.append(line.strip())
        elif line.startswith(" ") and hyps:
            hyps[-1] += " " + line.strip()
        else:
            hyps.append(line)
    return hyps, " ".join(target), case


def pretty_goal(goal: str, ascii: bool = False) -> tuple[list[str], str]:
    hyps, target, _ = split_goal(goal)
    return [pretty_expr(h, ascii) for h in hyps], pretty_expr(target, ascii)
