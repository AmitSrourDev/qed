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
    for phrase, sym in {**PAPER_PHRASES, **CLAIM_PHRASES}.items():
        code = re.sub(rf"(?<![\w'])({phrase})(?![\w'])", sym, code, flags=re.I)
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
    return _by_context(text, _code_to_unicode, _paper_to_unicode)


def to_ascii(text: str) -> str:
    return _by_context(text, _code_to_ascii, _paper_to_ascii)


def _by_context(text: str, plain, paper) -> str:
    """Lines of a proof written as on paper convert by its rules (words stay words)."""
    from .paper import line_context

    lines = text.split("\n")
    out = []
    for i, line in enumerate(lines):
        ctx = line_context(lines, i)
        if ctx is None:
            out.append("".join(plain(t) if code else t for t, code in _segments(line)))
        else:
            out.append("".join(paper(t, ctx) if code else t for t, code in _segments(line)))
    return "\n".join(out)


def _paper_to_unicode(code: str, context: str) -> str:
    """Exactly what typing the line would show."""
    out = ""
    for ch in code:
        out += ch
        change = live(out, False, context)
        if change:
            out = out[: len(out) - change[0]] + change[1]
    change = finish_word(out, False, context)
    return out[: len(out) - change[0]] + change[1] if change else out


_PAPER_BACK = {"∀": "for all", "∃": "there exists", "⇒": "=>", "⇔": "<=>", "⊕": "(+)"}


def _paper_to_ascii(code: str, context: str) -> str:
    code = code.replace("¬∃", "there is no")
    for sym, word in _PAPER_BACK.items():
        code = code.replace(sym, word if not word[0].isalpha() else f"{word} ".replace("  ", " "))
    code = re.sub(r"  +", " ", code) if "for all" in code or "there" in code else code
    return _code_to_ascii(code)


# ── live typing ──────────────────────────────────────────────────────────────

_CLAIM_NAME = re.compile(r"^\s*(?:Claim|Theorem|Lemma|Proposition|Corollary|Exercise|Example)\s*\([^)]*\)?$")


def _in_claim_name(before: str, context: str | None) -> bool:
    """Claim (iff again): the name is yours, words and all; nothing in it becomes a symbol."""
    return context == "claim" and bool(_CLAIM_NAME.match(before))


def _in_code(line: str) -> bool:
    """Is the end of this line (where the cursor is) code, not a comment or raw Lean?"""
    segs = _segments(line)
    return bool(segs) and segs[-1][1]


# ── proofs written as on paper (Claim. … Proof. … ∎) ─────────────────────────
# There the words of the sentence stay words (Let, and, there is, In particular); what you
# say for the mathematics becomes its symbol: for all → ∀, x in R → x ∈ ℝ, implies → ⇒.

PAPER_PHRASES = {"for all": "∀", "for every": "∀", "for each": "∀", "for any": "∀"}
CLAIM_PHRASES = {"there exists": "∃", "there exist": "∃", "there is": "∃", "there are": "∃"}
PAPER_WORDS = {"implies": "⇒", "iff": "⇔", "notin": "∉", "oplus": "⊕", "otimes": "⊗", "odot": "⊙",
               "setminus": "∖", "circ": "∘", "compose": "∘",
               "sqrt": "√", "pi": "π"}
AFTER_MATH = {"in": "∈", "subset": "⊆", "sub": "⊆", "union": "∪", "cup": "∪", "cap": "∩", "intersect": "∩",
              "divides": "∣", "dvd": "∣", "equiv": "≡"}
_MATH_BEFORE = re.compile(rf"(?:(?<![\w'])[A-Za-z{GREEK_CHARS}][{SUB_NAME_CHARS}]*'?|[)\]}}|⁰¹²³⁴⁵⁶⁷⁸⁹\d])\s*$")
_TYPE_BEFORE = re.compile(r"(?:[∈→×:(]|\bin)\s*$")


def _paper_finished(text: str, context: str) -> tuple[int, str] | None:
    """In a claim or a proof sentence: a finished phrase or word ending `text`."""
    m = re.search(r"∃ no$", text)
    if m:  # there is no … = not there is …
        return 4, "¬∃"
    phrases = {**PAPER_PHRASES, **(CLAIM_PHRASES if context == "claim" else {})}
    for phrase, sym in phrases.items():
        m = re.search(rf"(?<![\w'])({phrase})$", text, re.I)
        if m and (m.group(1)[0].islower() or context == "claim"):
            return len(m.group(1)), sym
    m = re.search(r"(?<![\w'])not in$", text)
    if m and _MATH_BEFORE.search(text[: m.start()]):
        return 6, "∉"
    m = re.search(rf"(?<![\w.'])({SUB_BASE})_({SUB_INDEX})$", text) or re.search(r"(?<![\w.'])([A-Za-z])(\d+)$", text)
    if m:  # u_1, v1 → u₁, v₁
        return len(m.group(0)), subscript_name(m.group(1), m.group(2))
    m = re.search(r"(?<![\w.'])([A-Za-z]+)$", text)
    if not m:
        return None
    word, head = m.group(1), text[: m.start()]
    if word in PAPER_WORDS or word in GREEK_WORDS:
        return len(word), PAPER_WORDS.get(word) or GREEK_WORDS[word]
    if word in AFTER_MATH and _MATH_BEFORE.search(head) and not re.search(r"(?:^|\s)[A-Z][a-z]+,?\s*$", head):
        return len(word), AFTER_MATH[word]
    if word in TYPE_LETTERS - {"C"} and _TYPE_BEFORE.search(head):  # C is often a set: type CC for ℂ
        return len(word), BASE_WORDS[word]
    if word in ("NN", "ZZ", "QQ", "RR", "CC"):
        return len(word), BASE_WORDS[word[0]]
    return None


def live(before: str, ascii: bool = False, context: str | None = None) -> tuple[int, str] | None:
    """After a keystroke: (characters to delete before the cursor, text to insert), or None.

    `before` is the line up to the cursor, including the character just typed. In ASCII
    mode only your aliases convert, and they become qed's standard spelling (fa → all).
    `context` is "claim" or "sentence" inside a proof written as on paper (see above).
    """
    if not before or not _in_code(before) or _in_claim_name(before, context):
        return None
    last = before[-1]
    if ascii:
        return _alias_to_canonical(before, last)
    if last == ":":  # ∑ i ∈ 0..n:  →  ∑ᵢ₌₀ⁿ
        m = re.search(r"(?:∑|(?<![\w])sum) ?([a-z]) ?(?:∈|in) ?([\w+\-]+)\.\.([\w+\-]+) ?:$", before)
        if m and sigma(*m.groups()):
            return len(m.group(0)), sigma(*m.groups())
    if before.endswith("^-1"):  # powers
        return 3, "⁻¹"
    if before[-2:-1] == "^" and (last.isdigit() or last in "Tc"):  # x^2 → x², Aᵀ, A^c → Aᶜ (complement)
        return 2, SUP[last]
    if last.isdigit() and before[-2:-1] and before[-2] in "⁰¹²³⁴⁵⁶⁷⁸⁹" and before[-3:-1] != "⁻¹":
        return 1, SUP[last]
    if context in ("claim", "sentence"):
        if before.endswith("=>") or before.endswith("≥>"):
            return 2, "⇒"
        if before.endswith("≤>") or before.endswith("<=>"):
            return len("≤>") if before.endswith("≤>") else 3, "⇔"
        if before.endswith("(+)"):
            return 3, "⊕"
        if last in DELIMITERS or (last == "." and before[-2:-1].isalnum()):  # `… ∈ R.` ends a word too
            done = _paper_finished(before[:-1], context)
            if done:
                return done[0] + 1, done[1] + ("·" if last == "*" else last)
            if last == "*" and before[-2:-1] in ("(", "*"):  # a label: (*), (**)
                return None
            return (1, "·") if last == "*" else _symbol_sequence(before)
        return _symbol_sequence(before)
    if last in DELIMITERS:  # a finished word or name: convert it, keep what finished it
        done = _finished(before[:-1])
        if done:
            return done[0] + 1, done[1] + ("·" if last == "*" else last)
    return _symbol_sequence(before)


def _symbol_sequence(before: str) -> tuple[int, str] | None:
    for typed, symbol in SYMBOLS:  # character sequences: >= → ≥ …
        if before.endswith(typed):
            if typed == "<-" and not _is_rw(before):
                continue  # x<-1 means x < -1; only `rw <-h` gets an arrow
            return len(typed), symbol
    return None


def _finished(text: str) -> tuple[int, str] | None:
    """A word or subscripted name ending `text`: (its length, what it becomes)."""
    for phrase, sym in {**PAPER_PHRASES, **CLAIM_PHRASES}.items():  # for all → ∀, there is → ∃
        m = re.search(rf"(?<![\w'])({phrase})$", text, re.I)
        if m:
            return len(m.group(1)), sym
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


def finish_word(before: str, ascii: bool = False, context: str | None = None) -> tuple[int, str] | None:
    """At Enter / Esc: a word or name at the very end of the line is complete too."""
    if not before or not _in_code(before) or _in_claim_name(before, context):
        return None
    if context == "sentence" and not ascii and before.strip() in ("qed", "QED"):  # the end of a paper proof
        word = before.strip()
        return len(word), "∎"
    if context in ("claim", "sentence") and not ascii:
        return _paper_finished(before, context)
    if ascii:
        m = re.search(r"(?<![\w.'])([A-Za-z]+)$", before)
        if m and m.group(1) in ALIASES:
            return len(m.group(1)), canonical(ALIASES[m.group(1)])
        return None
    return _finished(before)
