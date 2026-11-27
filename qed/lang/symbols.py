"""Paper notation ⇄ typed ASCII.

Type `all x in R: x^2 >= 0` and see `∀ x ∈ ℝ: x² ≥ 0`. Both spellings are the same qed:
the lexer reads either. Entry points:

  to_unicode(text)   whole document → paper notation (on open, and the Space u toggle)
  to_ascii(text)     whole document → typed spelling
  live(line)         what to replace right after a keystroke in the editor
  configure(aliases) add your own shortcuts (from ~/.qed/config.toml)

Comments (`# …`), raw Lean (`…`) and `lean:` lines are never touched.
"""

from __future__ import annotations

import re

from .notation import GREEK

BASE_WORDS = {  # typed word → symbol (converted when the word is complete)
    "all": "∀", "some": "∃", "in": "∈", "notin": "∉", "and": "∧", "or": "∨", "not": "¬",
    "sub": "⊆", "cap": "∩", "cup": "∪", "dvd": "∣", "sum": "∑", "sqrt": "√", "pi": "π",
    "empty": "∅", "equiv": "≡", "ssub": "⊂", "top": "⊤", "bot": "⊥", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "R": "ℝ", "C": "ℂ",
}
GREEK_WORDS = dict(GREEK)
TYPE_LETTERS = {"N", "Z", "Q", "R", "C"}
BASE_SYMBOLS = [  # typed character sequences → symbol, longest first
    ("<=>", "↔"), ("≤>", "↔"), ("=>", "→"), ("->", "→"), ("<-", "←"), (">=", "≥"), ("<=", "≤"),
    ("!=", "≠"), ("==", "="), ("...", "…"), ("*", "·"),
]
WORDS = {**BASE_WORDS, **GREEK_WORDS}
SYMBOLS = list(BASE_SYMBOLS)
ALIASES: dict[str, str] = {}  # your shortcuts: typed → symbol

SUP = dict(zip("0123456789+-()=nimkjabcdextprslhT", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾⁼ⁿⁱᵐᵏʲᵃᵇᶜᵈᵉˣᵗᵖʳˢˡʰᵀ"))
SUB = dict(zip("0123456789+-=()aeoxhklmnpstijruv", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ"))
UNSUP = {v: k for k, v in SUP.items()}
UNSUB = {v: k for k, v in SUB.items()}
SUP_CHARS = "".join(SUP.values())
SUB_CHARS = "".join(SUB.values())
SUB_NAME_CHARS = "₀₁₂₃₄₅₆₇₈₉ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ"  # subscripts allowed at the end of a name
GREEK_CHARS = "".join(GREEK_WORDS.values())

DELIMITERS = set(" ()[]{},:;^|=<>+-*/·\t")
BACK = {v: k for k, v in WORDS.items()}
BACK.update({"↔": "<=>", "→": "=>", "←": "<-", "≥": ">=", "≤": "<=", "≠": "!=", "·": "*", "…": "..."})
SIGMA_BLOCK = re.compile(rf"∑[{SUB_CHARS}]+[{SUP_CHARS}]*")
# u_1, x_n, alpha_2: one letter (or a Greek letter's name), then _ and a digit run or one letter.
# Longer names like find_n or sq_nonneg are left alone.
SUB_BASE = "[A-Za-z]|" + "|".join(sorted(GREEK_WORDS, key=len, reverse=True))
SUB_INDEX = r"\d+|[aehijklmnoprstuvx]"
SUBSCRIPTED = re.compile(rf"(?<![\w.'])({SUB_BASE})_({SUB_INDEX})(?![\w'])")


# Proof-step verbs keep their spelling at the start of a line: `omega` the finisher is
# not ω the Greek letter.
STEP_VERBS = {"omega", "take", "assume", "pick", "get", "split", "cases", "left", "right", "contra",
              "have", "use", "rw", "unfold", "calc", "induct", "show", "ext", "todo", "simp", "ring",
              "linarith", "nlinarith", "positivity", "norm", "decide", "tauto", "auto", "trivial", "rfl"}


def _verb_position(code: str, start: int) -> bool:
    return not code[:start].strip()


def configure(aliases: dict[str, str]) -> None:
    """Install your shortcuts: words convert when finished, other sequences as typed."""
    ALIASES.clear()
    ALIASES.update(aliases)
    WORDS.clear()
    WORDS.update(BASE_WORDS, **GREEK_WORDS)
    WORDS.update({k: v for k, v in aliases.items() if k.isalpha()})
    SYMBOLS[:] = sorted(BASE_SYMBOLS + [(k, v) for k, v in aliases.items() if not k.isalpha()],
                        key=lambda kv: -len(kv[0]))


def known_symbol(text: str) -> bool:
    from .notation import catalog

    return text in BACK or text in GREEK_CHARS or any(text == n.symbol for n in catalog())


def canonical(symbol: str) -> str:
    """The standard typed spelling of a symbol (what files are saved with in ASCII mode)."""
    return BACK.get(symbol, symbol)


def sup(s: str) -> str | None:
    return "".join(SUP[c] for c in s) if all(c in SUP for c in s) else None


def sub(s: str) -> str | None:
    return "".join(SUB[c] for c in s) if all(c in SUB for c in s) else None


def subscript_name(base: str, index: str) -> str:
    """u, 1 → u₁ ;  alpha, n → αₙ ;  R, 1 → R₁ (a name, not ℝ)."""
    return GREEK_WORDS.get(base, base) + "".join(SUB[c] for c in index)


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
_NAME_WITH_SUB = re.compile(rf"(?<![\w.'])([A-Za-z{GREEK_CHARS}]+)([{SUB_NAME_CHARS}]+)(?![\w'])")
_POW = re.compile(r"\^(-1|T|\d+)")
_SUM = re.compile(r"∑ ?([a-z]) ?∈ ?([\w+\-]+)\.\.([\w+\-]+) ?: ?")


def _is_rw(code: str) -> bool:
    return code.lstrip().startswith("rw ")


def _code_to_unicode(code: str) -> str:
    rw = _is_rw(code)
    code = SUBSCRIPTED.sub(lambda m: subscript_name(m.group(1), m.group(2)), code)
    code = _WORD.sub(lambda m: m.group(0) if m.group(0) in STEP_VERBS and _verb_position(code, m.start())
                     else BASE_WORDS.get(m.group(0), GREEK_WORDS.get(m.group(0), m.group(0))), code)
    code = code.replace("...", "…")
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


def _ascii_name(m: re.Match) -> str:
    base = "".join(BACK.get(c, c) if c in GREEK_CHARS else c for c in m.group(1))
    return f"{base}_{''.join(UNSUB[c] for c in m.group(2))}"


def _code_to_ascii(code: str) -> str:
    code = SIGMA_BLOCK.sub(_expand_sigma, code)
    code = _NAME_WITH_SUB.sub(_ascii_name, code)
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


def live(before: str, ascii: bool = False) -> tuple[int, str] | None:
    """After a keystroke: (characters to delete before the cursor, text to insert), or None.

    `before` is the line up to the cursor, including the character just typed. In ASCII
    mode only your aliases convert, and they become qed's standard spelling (fa → all).
    """
    if not before or not _in_code(before):
        return None
    last = before[-1]
    if ascii:
        return _alias_to_canonical(before, last)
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
    if last in DELIMITERS:  # a finished word or name: convert it, keep what finished it
        done = _finished(before[:-1])
        if done:
            return done[0] + 1, done[1] + ("·" if last == "*" else last)
    for typed, symbol in SYMBOLS:  # character sequences: >= → ≥ …
        if before.endswith(typed):
            if typed == "<-" and not _is_rw(before):
                continue  # x<-1 means x < -1; only `rw <-h` gets an arrow
            return len(typed), symbol
    return None


def _finished(text: str) -> tuple[int, str] | None:
    """A word or subscripted name ending `text`: (its length, what it becomes)."""
    m = re.search(rf"(?<![\w.'])({SUB_BASE})_({SUB_INDEX})$", text)
    if m:
        return len(m.group(0)), subscript_name(m.group(1), m.group(2))
    m = re.search(r"(?<![\w.'])([A-Za-z]+)$", text)
    if m and m.group(1) in WORDS and not (m.group(1) in STEP_VERBS and _verb_position(text, m.start())):
        return len(m.group(1)), WORDS[m.group(1)]
    return None


def _alias_to_canonical(before: str, last: str) -> tuple[int, str] | None:
    if last in DELIMITERS:
        m = re.search(r"(?<![\w.'])([A-Za-z]+)$", before[:-1])
        if m and m.group(1) in ALIASES and m.group(1).isalpha():
            return len(m.group(1)) + 1, canonical(ALIASES[m.group(1)]) + last
    for typed, symbol in ALIASES.items():
        if not typed.isalpha() and before.endswith(typed):
            return len(typed), canonical(symbol)
    return None


def finish_word(before: str, ascii: bool = False) -> tuple[int, str] | None:
    """At Enter / Esc: a word or name at the very end of the line is complete too."""
    if not before or not _in_code(before):
        return None
    if ascii:
        m = re.search(r"(?<![\w.'])([A-Za-z]+)$", before)
        if m and m.group(1) in ALIASES:
            return len(m.group(1)), canonical(ALIASES[m.group(1)])
        return None
    return _finished(before)
