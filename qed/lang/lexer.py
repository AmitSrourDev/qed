"""Tokenizer for qed lines.

Users type ASCII (`all`, `>=`, `R`); Unicode input (`∀`, `≥`, `ℝ`) is accepted too
and normalised to the same tokens, so both muscle memories work.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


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
    "∪": "cup", "∣": "dvd", "ℕ": "N", "ℤ": "Z", "ℚ": "Q", "ℝ": "R", "ℂ": "C", "·": "*",
    "×": "*", "⁻¹": "^-1", "ᵀ": "^T",
}

OPERATORS = sorted(
    [":=", "<=>", "=>", "->", "==", "!=", "<=", ">=", "&&", "||", "..<", "..", "<-",
     "+", "-", "*", "/", "^", "!", "<", ">", "(", ")", "[", "]", "{", "}", ",", ":", "|", "="],
    key=len,
    reverse=True,
)

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_']*(?:\.(?:[A-Za-z_][A-Za-z0-9_']*|\d+))*")  # Nat.succ, hx.1
_NUM = re.compile(r"\d+(?:\.\d+)?")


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
        uni = next((u for u in UNICODE if src.startswith(u, i)), None)
        if uni:
            canon = UNICODE[uni]
            if canon == "^T":
                tokens += [Token("op", "^", i), Token("name", "T", i)]
            elif canon == "^-1":
                tokens += [Token("op", "^", i), Token("op", "-", i), Token("num", "1", i)]
            else:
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
            tokens.append(Token("name", m.group(), i))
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
