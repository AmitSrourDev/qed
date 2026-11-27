"""Syntax trees for qed expressions and lines."""

from __future__ import annotations

from dataclasses import dataclass, field


# ── expressions ──────────────────────────────────────────────────────────────

class Expr:
    pass


@dataclass
class Num(Expr):
    text: str


@dataclass
class Name(Expr):
    id: str


@dataclass
class Raw(Expr):
    """`lean text` passed through untouched."""
    text: str


@dataclass
class BinOp(Expr):
    op: str  # canonical ASCII operator, e.g. "+", "==", "=>", "and", "in"
    left: Expr
    right: Expr


@dataclass
class UnOp(Expr):
    op: str  # "-" | "not"
    operand: Expr


@dataclass
class Postfix(Expr):
    op: str  # "!" (factorial) | "T" (transpose) | "inv"
    operand: Expr


@dataclass
class Call(Expr):
    func: str
    args: list[Expr]


@dataclass
class BinderGroup:
    names: list[str]
    domain: Expr  # a type (R, Z, R^3, R -> R) or a set


@dataclass
class Binder(Expr):
    quant: str  # "all" | "some"
    groups: list[BinderGroup]
    body: Expr


@dataclass
class Sum(Expr):
    var: str
    lo: Expr
    hi: Expr
    inclusive: bool
    body: Expr


@dataclass
class VecLit(Expr):
    items: list[Expr]


@dataclass
class MatLit(Expr):
    rows: list[list[Expr]]


@dataclass
class SetLit(Expr):
    items: list[Expr]


@dataclass
class Chain(Expr):
    """a = b = c, 0 < x ≤ 1, x ∈ A ⊆ B, a ≡ b ≡ c (mod n): every neighbouring pair holds."""
    terms: list[Expr]
    ops: list[str]
    modulus: Expr | None = None


@dataclass
class Dots(Expr):
    """The … in {u₁, …, uₙ}."""


@dataclass
class Range(Expr):
    """1..n used as the domain of ∀ / ∃."""
    lo: Expr
    hi: Expr
    inclusive: bool = True


@dataclass
class SetBuilder(Expr):
    var: str
    domain: Expr
    cond: Expr


# ── lines ────────────────────────────────────────────────────────────────────

@dataclass
class Line:
    lineno: int  # 0-based index into the document
    text: str


@dataclass
class Let(Line):
    name: str
    params: list[str]
    value: Expr


@dataclass
class Evaluate(Line):
    """A bare expression or statement at top level: compute it or decide it."""
    expr: Expr


@dataclass
class RawCommand(Line):
    lean: str


@dataclass
class Step(Line):
    verb: str
    args: dict = field(default_factory=dict)
    lines: list[int] = field(default_factory=list)  # every source line the step spans (calc)


@dataclass
class Claim(Line):
    name: str
    statement: Expr
    steps: list[Step] = field(default_factory=list)
    qed_line: int | None = None
    inline_by: Step | None = None  # `claim ...: P by ring`


@dataclass
class Problem(Line):
    """A line that failed to parse; carries the message for the UI."""
    message: str
    col: int = 0
