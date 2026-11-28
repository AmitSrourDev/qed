"""Tokenizer for qed lines.

Users type ASCII (`all`, `>=`, `R`); Unicode input (`∀`, `≥`, `ℝ`) is accepted too
and normalised to the same tokens, so both muscle memories work.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .symbols import GREEK_WORDS, SUB_BASE, SUB_CHARS, SUB_INDEX, SUB_NAME_CHARS, SUP_CHARS, UNSUB, UNSUP, subscript_name


class QedSyntaxError(Exception):
    def __init__(self, message: str, col: int = 0):
        super().__init__(message)
        self.message = message
        self.col = col


@dataclass(frozen=True)
class Token:
    kind: str  # "num" | "name" | "op" | "raw" | "end"
    text: str
    col: int


# Unicode spellings → canonical ASCII token text.
UNICODE = {
    "∀": "all", "∃": "some", "→": "=>", "↔": "<=>", "∧": "and", "∨": "or", "¬": "not",
    "≤": "<=", "≥": ">=", "≠": "!=", "∈": "in", "∉": "notin", "⊆": "sub", "∩": "cap",
    "∪": "cup", "∣": "dvd", "ℕ": "ℕ", "ℤ": "ℤ", "ℚ": "ℚ", "ℝ": "ℝ", "ℂ": "ℂ", "·": "*",
    "×": "*", "∑": "sum", "(+)": "⊕", "∖": "diff", "\\": "diff", "⇒": "=>", "⇔": "<=>", "⟹": "=>", "⟺": "<=>", "−": "-", "√": "sqrt", "π": "pi", "∅": "empty", "…": "...", "≡": "equiv", "⊂": "ssub", "⊤": "top", "⊥": "bot",
}

OPERATORS = sorted(
    [":=", "<=>", "=>", "->", "==", "!=", "<=", ">=", "&&", "||", "..<", "...", "..", "<-",
     "+", "-", "*", "/", "^", "!", "<", ">", "(", ")", "[", "]", "{", "}", ",", ":", ";", "|", "=",
     *"⊕⊗⊙⋆∘△"],  # the last ones are free for your own operations: define a ⊕ b = …
    key=len,
    reverse=True,
)

_GREEK = "\u0391-\u03a9\u03b1-\u03c9"
_NAME = re.compile(  # x, x', u₁, α, Nat.succ, hx.1   (never superscripts: x² is x ^ 2)
    # a subscript ends a name, so t₁u₁ is t₁ times u₁, as on paper
    rf"[A-Za-z_{_GREEK}][A-Za-z0-9_'{_GREEK}]*[{SUB_NAME_CHARS}]*'*(?:\.(?:[A-Za-z_][A-Za-z0-9_']*|\d+))*")
_ASCII_SUB = re.compile(rf"^({SUB_BASE})_({SUB_INDEX})$")
_DIGIT_SUB = re.compile(r"^([A-Za-z])(\d+)$")  # v1 → v₁, as on paper


def canonical_name(text: str) -> str:
    """One spelling per name: u_1 → u₁, alpha → α, alpha_2 → α₂."""
    m = _ASCII_SUB.match(text) or _DIGIT_SUB.match(text)
    if m:
        return subscript_name(m.group(1), m.group(2))
    return GREEK_WORDS.get(text, text)
_NUM = re.compile(r"\d+(?:\.\d+)?")


def _sub_tokens(text: str, col: int) -> list[Token]:
    """Tokens of a bound or exponent written in sub/superscript; grouped if more than one."""
    inner = [Token(t.kind, t.text, col) for t in tokenize(text)[:-1]]
    if len(inner) == 1:
        return inner
    return [Token("op", "(", col), *inner, Token("op", ")", col)]


def tokenize(src: str) -> list[Token]:
    tokens: list[Token] = []
    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "#":  # comment to end of line
            break
        if ch == "`":  # raw Lean escape hatch: `...`
            j = src.find("`", i + 1)
            if j < 0:
                raise QedSyntaxError("unclosed ` (raw Lean)", i)
            tokens.append(Token("raw", src[i + 1 : j], i))
            i = j + 1
            continue
        if ch == "∑" and i + 1 < n and src[i + 1] in SUB_CHARS:  # ∑ᵢ₌₀ⁿ: index and bounds on the sigma
            j = i + 1
            while j < n and src[j] in SUB_CHARS:
                j += 1
            k = j
            while k < n and src[k] in SUP_CHARS:
                k += 1
            var, eq, lo = "".join(UNSUB[c] for c in src[i + 1 : j]).partition("=")
            hi = "".join(UNSUP[c] for c in src[j:k])
            if not (eq and var and lo and hi):
                raise QedSyntaxError("write a sum as ∑ᵢ₌₀ⁿ (type: sum i in 0..n:)", i)
            tokens += [Token("name", "sum", i), Token("name", var, i), Token("name", "in", i)]
            tokens += _sub_tokens(lo, i) + [Token("op", "..", i)] + _sub_tokens(hi, i) + [Token("op", ":", i)]
            i = k
            continue
        if ch in SUP_CHARS:  # x² → x ^ 2, xⁿ⁺¹ → x ^ (n + 1), Aᵀ → transpose, A⁻¹ → inverse
            j = i
            while j < n and src[j] in SUP_CHARS:
                j += 1
            text = "".join(UNSUP[c] for c in src[i:j])
            if text == "T":
                tokens += [Token("op", "^", i), Token("name", "T", i)]
            elif text == "c":  # Aᶜ: the complement
                tokens += [Token("op", "^", i), Token("name", "compl", i)]
            elif text == "-1":
                tokens += [Token("op", "^", i), Token("op", "-", i), Token("num", "1", i)]
            else:
                tokens += [Token("op", "^", i)] + _sub_tokens(text, i)
            i = j
            continue
        uni = next((u for u in UNICODE if src.startswith(u, i)), None)
        if uni:
            canon = UNICODE[uni]
            tokens.append(Token("op" if canon in OPERATORS else "name", canon, i))
            i += len(uni)
            continue
        m = _NUM.match(src, i)  # "0..n" lexes as 0, .., n since a decimal needs a digit after the dot
        if m:
            tokens.append(Token("num", m.group(), i))
            i = m.end()
            continue
        m = _NAME.match(src, i)
        if m:
            tokens.append(Token("name", canonical_name(m.group()), i))
            i = m.end()
            continue
        op = next((o for o in OPERATORS if src.startswith(o, i)), None)
        if op:
            tokens.append(Token("op", op, i))
            i += len(op)
            continue
        raise QedSyntaxError(f"unexpected character {ch!r}", i)
    tokens.append(Token("end", "", n))
    return tokens
