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
    domain: Expr | None  # a type (R, Z, R^3, R -> R) or a set; None for ∀ ε > 0
    pred: tuple[str, Expr] | None = None  # ∀ ε > 0  →  (">", 0)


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
class SetImage(Expr):
    """{f(x) | x ∈ A}: the values of f on A."""
    body: Expr
    var: str
    domain: Expr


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


# ── proofs written as on paper ───────────────────────────────────────────────

@dataclass
class Define(Line):
    """define a ⊕ b = |a + b| for a, b ∈ ℝ   |   define f(x) = x² + 1 for x ∈ ℝ"""
    name: str  # Lean name (oplus for ⊕)
    symbol: str | None  # the operator, if it is one
    params: list[str]
    domain_src: str | None
    value: Expr


@dataclass
class Reason:
    """What a sentence says it follows from: by (*), by (1) with a = −1, since |x| ≥ 0, by abs_nonneg(x)."""
    text: str
    refs: list[tuple[str, list[tuple[str, Expr]]]] = field(default_factory=list)  # (label, bindings)
    terms: list[Expr] = field(default_factory=list)  # library facts by name
    since: list[Expr] = field(default_factory=list)  # formulas Lean proves first, then uses
    definitions: list[str] = field(default_factory=list)  # by definition (of ⊕)
    plain: list[tuple[str, list[str]]] = field(default_factory=list)  # by linearity → the facts it names


@dataclass
class Sentence:
    lineno: int
    text: str
    kind: str  # let suppose contra take obtain fact block contradiction show suffices case otherwise
    #           induction base step done that_is gap raw
    indent: int = 0
    args: dict = field(default_factory=dict)
    label: str | None = None
    reason: Reason | None = None
    children: list["Sentence"] = field(default_factory=list)
    then: "Sentence | None" = None  # Let k ∈ ℕ and suppose …: the second half


@dataclass
class Param:
    """Before the claim: Let v₁, v₂ ∈ ℝ³.  Let V be a vector space.  Suppose w = … (*)."""
    kind: str  # var | space | group | hyp
    names: list[str] = field(default_factory=list)
    domain: Expr | None = None
    pred: tuple[str, Expr] | None = None
    prop: Expr | None = None
    label: str | None = None
    field: str = "R"


@dataclass
class PaperClaim(Line):
    name: str
    params: list[Param]
    statement: Expr
    sentences: list[Sentence] = field(default_factory=list)
    proof_line: int | None = None
    end_line: int | None = None
    header_lines: list[int] = field(default_factory=list)
    unread: int = 0  # sentences that couldn't be read (each is a Problem of its own)
