"""Lean → qed display: make Lean's goals read like what the user typed.

Unicode mode keeps math symbols (∀, ≤, ℝ, x²); ASCII mode spells them the way they are
typed in qed (all, <=, R, x^2).
"""

from __future__ import annotations

import re

from .symbols import GREEK_WORDS, SUB_NAME_CHARS, UNSUB, sigma, sub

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
    ("⊆", "sub"), ("⊂", "ssub"), ("≡", "equiv"), ("∩", "cap"), ("∪", "cup"), ("∣", "dvd"), ("ℕ", "N"), ("ℤ", "Z"),
    ("ℚ", "Q"), ("ℝ", "R"), ("ℂ", "C"), ("⊢", "|-"), ("•", "*"), ("√", "sqrt "),
]


def _vectors(s: str) -> str:
    s = re.sub(r"!!\[([^\]]*)\]", r"[\1]", s)  # matrices keep their ; rows: [1, 2; 3, 4]
    return s.replace("![", "[")


def _names(s: str, ascii: bool) -> str:
    """Lean-safe names back to how they were typed: alpha₁ → α₁ (or alpha_1 in ASCII)."""
    def greek(m: re.Match) -> str:
        word, subs = m.group(1), m.group(2)
        if ascii:
            return word + ("_" + "".join(UNSUB[c] for c in subs) if subs else "")
        return GREEK_WORDS[word] + subs
    s = re.sub(rf"(?<![\w.])({'|'.join(GREEK_WORDS)})([{SUB_NAME_CHARS}]*)(?![\w])", greek, s)
    if ascii:
        s = re.sub(rf"(?<![\w.])([A-Za-z]+)([{SUB_NAME_CHARS}]+)(?![\w])",
                   lambda m: m.group(1) + "_" + "".join(UNSUB[c] for c in m.group(2)), s)
    return s


def _ranges(s: str, ascii: bool) -> str:
    """u '' Set.Icc 1 n → {u₁, …, uₙ};  ∀ i ∈ Set.Icc 1 n → ∀ i ∈ 1..n."""
    def image(m: re.Match) -> str:
        u, lo, hi = m.groups()
        if ascii:
            return f"{{{u}_{lo}, ..., {u}_{hi}}}"
        a, b = sub(lo), sub(hi)
        return f"{{{u}{a}, …, {u}{b}}}" if a and b else m.group(0)
    s = re.sub(r"(\w+) '' Set\.Icc (\w+) (\w+)", image, s)
    s = re.sub(r"Set\.Icc (\w+) (\w+)", r"\1..\2", s)
    return re.sub(r"Set\.Ico (\w+) (\w+)", r"\1..<\2", s)


_RELATIONS = [" = ", " ≠ ", " ≤ ", " ≥ ", " < ", " > ", " ⊆ ", " ⊂ ", " ∣ ", " ∈ ", " ≡ ", " ↔ ", " ≤ "]
_OPEN, _CLOSE = "([{⟨", ")]}⟩"


def _top_split(s: str, sep: str) -> list[str]:
    parts, depth, start, i = [], 0, 0, 0
    while i < len(s):
        ch = s[i]
        if ch in _OPEN:
            depth += 1
        elif ch in _CLOSE:
            depth -= 1
        elif depth == 0 and s.startswith(sep, i):
            parts.append(s[start:i])
            start = i + len(sep)
            i += len(sep)
            continue
        i += 1
    return parts + [s[start:]]


def _relation(part: str) -> tuple[str, str, str, str] | None:
    """`a ≤ b` → (a, ≤, b, modulus suffix); the relation must be at the top level."""
    mod = ""
    m = re.search(r" \[Z?MOD ([^\]]+)\]$", part)
    if m:
        mod, part = f" (mod {m.group(1)})", part[: m.start()]
    for rel in _RELATIONS:
        pieces = _top_split(part, rel)
        if len(pieces) == 2:
            return pieces[0].strip(), rel.strip(), pieces[1].strip(), mod
    return None


def fold_chains(s: str) -> str:
    """a = b ∧ b = c → a = b = c  (also 0 < x ∧ x ≤ 1 → 0 < x ≤ 1, congruences, ⊆ …),
    anywhere in a goal: inside binders, implications and brackets."""
    s = s.strip()
    if s[:1] in "∀∃" and ", " in s:  # ∀ x ∈ ℝ, BODY
        head, *rest = _top_split(s, ", ")
        if rest:
            return head + ", " + fold_chains(", ".join(rest))
    for sep in (" → ", " ↔ ", " ∨ "):
        parts = _top_split(s, sep)
        if len(parts) > 1:
            return sep.join(fold_chains(p) for p in parts)
    parts = _top_split(s, " ∧ ")
    if len(parts) > 1:
        groups: list[list[tuple[str, tuple | None]]] = []  # runs of links that share a middle term
        for part in parts:
            rel = _relation(_unwrap(part))
            prev = groups[-1][-1][1] if groups else None
            if rel and prev and prev[2] == rel[0] and prev[3] == rel[3]:
                groups[-1].append((part, rel))
            else:
                groups.append([(part, rel)])
        out = []
        for g in groups:
            if len(g) > 1:
                rels = [r for _, r in g]
                out.append(rels[0][0] + "".join(f" {r[1]} {r[2]}" for r in rels) + rels[0][3])
            else:
                out.append(fold_chains(g[0][0]))
        return " ∧ ".join(out)
    if s.startswith("(") and s.endswith(")") and len(_top_split(s[1:-1], " ∧ ")) >= 1 and _balanced(s[1:-1]):
        return "(" + fold_chains(s[1:-1]) + ")"
    m = re.search(r" \[Z?MOD ([^\]]+)\]$", s)
    return s[: m.start()] + f" (mod {m.group(1)})" if m else s


def _unwrap(part: str) -> str:
    part = part.strip()
    return part[1:-1] if part.startswith("(") and part.endswith(")") and _balanced(part[1:-1]) else part


def _balanced(s: str) -> bool:
    depth = 0
    for ch in s:
        depth += ch in _OPEN
        depth -= ch in _CLOSE
        if depth < 0:
            return False
    return depth == 0


def render_matrix(rows: list[list[str]]) -> list[str]:
    """Rows of entries → lines of a matrix drawn with brackets, columns right-aligned.

        ⎡1  2⎤
        ⎣3  4⎦
    """
    if not rows:
        return []
    widths = [max(len(r[j]) for r in rows) for j in range(len(rows[0]))]
    body = ["  ".join(e.rjust(w) for e, w in zip(r, widths)) for r in rows]
    if len(rows) == 1:
        return [f"[{body[0]}]"]
    out = []
    for i, line in enumerate(body):
        left, right = ("⎡", "⎤") if i == 0 else ("⎣", "⎦") if i == len(body) - 1 else ("⎢", "⎥")
        out.append(f"{left}{line}{right}")
    return out


def matrix_spans(code: str) -> list[str]:
    """The matrix literals written in a line: [1, 2; 3, 4] and [[1, 2], [3, 4]]."""
    spans, depth, start = [], 0, None
    for i, ch in enumerate(code):
        if ch == "[":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "]" and depth:
            depth -= 1
            if depth == 0 and start is not None:
                span = code[start : i + 1]
                if ";" in span or span.startswith("[["):
                    spans.append(span)
    return spans


def _split_top(text: str, sep: str) -> list[str]:
    parts, depth, buf = [], 0, ""
    for ch in text:
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == sep and depth == 0:
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    return parts + [buf]


def matrix_rows(text: str) -> list[list[str]] | None:
    """`!![1, 2; 3, 4]` or `[1, 2; 3, 4]` or `[[1, 2], [3, 4]]` → [["1", "2"], ["3", "4"]]."""
    t = text.strip()
    m = re.fullmatch(r"!?!?\[(.*)\]", t, re.S)
    if not m:
        return None
    inner = m.group(1)
    if inner.startswith("[") and inner.endswith("]"):
        rows = re.findall(r"\[([^\[\]]*)\]", inner)
    elif ";" in inner:
        rows = _split_top(inner, ";")
    else:
        return None
    out = [[e.strip() for e in _split_top(r, ",")] for r in rows]
    return out if len({len(r) for r in out}) == 1 else None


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
    s = re.sub(r"Matrix \(Fin (\w+)\) \(Fin (\w+)\) ([ℕℤℚℝℂ])", r"Mat(\1, \2, \3)", s)
    s = re.sub(r"Fin (\d+) → ([ℕℤℚℝℂ])", lambda m: f"{m.group(2)}^{m.group(1)}" if ascii
               else m.group(2) + "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(d)] for d in m.group(1)), s)  # ℝ³
    s = fold_chains(s)
    s = _sums(s, ascii)
    s = _ranges(s, ascii)
    s = _names(s, ascii)
    s = re.sub(r"∀ \(([^()]*?) : ([^()]*?)\),", r"∀ \1 ∈ \2,", s)
    s = re.sub(r"∃ \(([^()]*?) : ([^()]*?)\),", r"∃ \1 ∈ \2,", s)
    for lean, qed in LEAN_NAMES:
        s = re.sub(rf"(?<![\w.]){re.escape(lean)}(?![\w.])", qed, s)
    s = _vectors(s)
    s = s.replace("Finset.range", "range")
    s = re.sub(r"[ℕℤℚℝℂ] ∙ (\w+)", r"span {\1}", s)  # Lean writes the span of one vector as ℝ ∙ u
    s = re.sub(r"\bspan [ℕℤℚℝℂ] ", "span ", s)
    s = re.sub(r"(span \{[^{}]*\}) ≤ ", r"\1 ⊆ " if not ascii else r"\1 sub ", s)  # as typed: span {u} ⊆ span {u, v}
    if ascii:
        for uni, asc in ASCII:
            s = s.replace(uni, asc)
        s = re.sub(r"(?<![:<>!=])=(?![=>])", "==", s)
        s = s.replace("…", "...").replace("∅", "empty")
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
