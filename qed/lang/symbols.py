"""Paper notation ⇄ typed ASCII.

Type `all x in R: x^2 >= 0` and see `∀ x ∈ ℝ: x² ≥ 0`. Both spellings are the same qed:
the lexer reads either. Three entry points:

  to_unicode(text)   whole document → paper notation (on open, and the Space u toggle)
  to_ascii(text)     whole document → typed spelling
  live(line, typed)  what to replace right after a keystroke in the editor

Comments (`# …`), raw Lean (`…`) and `lean:` lines are never touched.
"""

from __future__ import annotations

import re

WORDS = {  # typed word → symbol (converted when the word is complete)
    "all": "∀", "some": "∃", "in": "∈", "notin": "∉", "and": "∧", "or": "∨", "not": "¬",
    "sub": "⊆", "cap": "∩", "cup": "∪", "dvd": "∣", "sum": "∑", "sqrt": "√", "pi": "π",
    "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "R": "ℝ", "C": "ℂ",
}
SYMBOLS = [  # typed character pairs → symbol, longest first
    ("<=>", "↔"), ("≤>", "↔"), ("=>", "→"), ("->", "→"), ("<-", "←"), (">=", "≥"), ("<=", "≤"),
    ("!=", "≠"), ("==", "="), ("*", "·"),
]
SUP = dict(zip("0123456789+-()=nimkjabcdextprslhT", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾⁼ⁿⁱᵐᵏʲᵃᵇᶜᵈᵉˣᵗᵖʳˢˡʰᵀ"))
SUB = dict(zip("0123456789+-=()aeoxhklmnpstijruv", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ"))
UNSUP = {v: k for k, v in SUP.items()}
UNSUB = {v: k for k, v in SUB.items()}
SUP_CHARS = "".join(SUP.values())
SUB_CHARS = "".join(SUB.values())

DELIMITERS = set(" ()[]{},:^|=<>+-*/·\t")
BACK = {v: k for k, v in WORDS.items()}
BACK.update({"↔": "<=>", "→": "=>", "←": "<-", "≥": ">=", "≤": "<=", "≠": "!=", "·": "*"})
SIGMA_BLOCK = re.compile(rf"∑[{SUB_CHARS}]+[{SUP_CHARS}]*")


def sup(s: str) -> str | None:
    return "".join(SUP[c] for c in s) if all(c in SUP for c in s) else None


def sub(s: str) -> str | None:
    return "".join(SUB[c] for c in s) if all(c in SUB for c in s) else None


def sigma(var: str, lo: str, hi: str) -> str | None:
    """∑ with index and bounds written on it, when the characters exist in Unicode."""
    low, high = sub(f"{var}={lo}"), sup(hi)
    return f"∑{low}{high}" if low and high else None


# ── splitting a line into code and the parts we must not touch ──────────────

def _segments(line: str) -> list[tuple[str, bool]]:
    """[(text, is_code)]: comments and `raw` parts are not code."""
    if line.lstrip().startswith("lean:"):
        return [(line, False)]
    out, buf, i = [], "", 0
    while i < len(line):
        ch = line[i]
        if ch == "#":
            out += [(buf, True), (line[i:], False)]
            return out
        if ch == "`":
            j = line.find("`", i + 1)
            j = len(line) if j < 0 else j + 1
            out += [(buf, True), (line[i:j], False)]
            buf, i = "", j
            continue
        buf += ch
        i += 1
    out.append((buf, True))
    return out


def _map_code(text: str, fn) -> str:
    return "\n".join("".join(fn(t) if code else t for t, code in _segments(line)) for line in text.split("\n"))


# ── whole-document conversion ────────────────────────────────────────────────

_WORD = re.compile(r"(?<![\w.'])[A-Za-z]+(?![\w'])")
_POW = re.compile(r"\^(-1|T|\d+)")
_SUM = re.compile(r"∑ ?([a-z]) ?∈ ?([\w+\-]+)\.\.([\w+\-]+) ?: ?")


def _is_rw(code: str) -> bool:
    return code.lstrip().startswith("rw ")


def _code_to_unicode(code: str) -> str:
    rw = _is_rw(code)
    code = _WORD.sub(lambda m: WORDS.get(m.group(0), m.group(0)), code)
    code = code.replace("<=>", "↔").replace("=>", "→").replace("->", "→")
    if rw:
        code = code.replace("<-", "←")
    code = code.replace(">=", "≥").replace("<=", "≤").replace("!=", "≠").replace("*", "·")
    code = re.sub(r"(?<![:<>!=])==(?!=)", "=", code)
    code = _POW.sub(lambda m: "⁻¹" if m.group(1) == "-1" else sup(m.group(1)) or m.group(0), code)
    return _SUM.sub(lambda m: (sigma(*m.groups()) + " ") if sigma(*m.groups()) else m.group(0), code)


def _spaced(word: str, text: str, i: int, j: int) -> str:
    """A word replacing a symbol needs spaces where it would glue onto a name."""
    left = " " if i > 0 and (text[i - 1].isalnum() or text[i - 1] in "_')") else ""
    right = " " if j < len(text) and (text[j].isalnum() or text[j] in "_(") else ""
    return f"{left}{word}{right}"


def _expand_sigma(m: re.Match) -> str:
    block = m.group(0)[1:]
    var, _, lo = "".join(UNSUB[c] for c in block if c in UNSUB).partition("=")
    hi = "".join(UNSUP[c] for c in block if c in UNSUP)
    return f"sum {var} in {lo}..{hi}:"


def _expand_power(m: re.Match) -> str:
    run = m.group(0)
    if run == "ᵀ":
        return "^T"
    text = "".join(UNSUP[c] for c in run)
    return f"^{text}" if text == "-1" or text.isdigit() or len(text) == 1 else f"^({text})"


def _code_to_ascii(code: str) -> str:
    code = SIGMA_BLOCK.sub(_expand_sigma, code)
    code = re.sub(rf"[{SUP_CHARS}]+", _expand_power, code)
    code = re.sub(r"(?<![:<>!=])=(?!=)", "==", code)
    out = []
    for i, ch in enumerate(code):
        word = BACK.get(ch)
        out.append(word if word is None or not word[0].isalpha() else _spaced(word, code, i, i + 1))
        if word is None:
            out[-1] = ch
    return "".join(out)


def to_unicode(text: str) -> str:
    return _map_code(text, _code_to_unicode)


def to_ascii(text: str) -> str:
    return _map_code(text, _code_to_ascii)


# ── live typing ──────────────────────────────────────────────────────────────

def _in_code(line: str) -> bool:
    """Is the end of this line (where the cursor is) code, not a comment or raw Lean?"""
    segs = _segments(line)
    return bool(segs) and segs[-1][1]


def live(before: str) -> tuple[int, str] | None:
    """After a keystroke: (characters to delete before the cursor, text to insert), or None.

    `before` is the line up to the cursor, including the character just typed.
    """
    if not before or not _in_code(before):
        return None
    last = before[-1]
    if last == ":":  # ∑ i ∈ 0..n:  →  ∑ᵢ₌₀ⁿ
        m = re.search(r"∑ ?([a-z]) ?∈ ?([\w+\-]+)\.\.([\w+\-]+) ?:$", before)
        if m and sigma(*m.groups()):
            return len(m.group(0)), sigma(*m.groups())
    if before.endswith("^-1"):  # powers
        return 3, "⁻¹"
    if before[-2:-1] == "^" and (last.isdigit() or last == "T"):
        return 2, SUP[last]
    if last.isdigit() and before[-2:-1] and before[-2] in "⁰¹²³⁴⁵⁶⁷⁸⁹" and before[-3:-1] != "⁻¹":
        return 1, SUP[last]
    if last in DELIMITERS:  # a finished word: convert it, keep what finished it
        m = re.search(r"(?<![\w.'])([A-Za-z]+)$", before[:-1])
        if m and m.group(1) in WORDS:
            return len(m.group(1)) + 1, WORDS[m.group(1)] + ("·" if last == "*" else last)
    for typed, symbol in SYMBOLS:  # character pairs: >= → ≥ …
        if before.endswith(typed):
            if typed == "<-" and not _is_rw(before):
                continue  # x<-1 means x < -1; only `rw <-h` gets an arrow
            return len(typed), symbol
    return None


def finish_word(before: str) -> tuple[int, str] | None:
    """At Enter / Esc: a trigger word at the very end of the line is complete too."""
    if not before or not _in_code(before):
        return None
    m = re.search(r"(?<![\w.'])([A-Za-z]+)$", before)
    if m and m.group(1) in WORDS:
        return len(m.group(1)), WORDS[m.group(1)]
    return None
