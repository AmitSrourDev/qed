"""Translate qed syntax trees to Lean 4 + Mathlib text.

Each qed construct maps to one Lean construct; nothing is searched or guessed except the
literal type of pure-number expressions (ℤ by default, ℚ with division, ℕ for primes and
factorials) and the meaning of `*` (scalar · vector → `•`, matrix · vector → `mulVec`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import ast as A
from .lexer import QedSyntaxError, canonical_name
from .parser import CUSTOM_OPS, parse_expr
from .symbols import GREEK_WORDS, SUB_NAME_CHARS, UNSUB

TYPES = {"N": "ℕ", "Z": "ℤ", "Q": "ℚ", "R": "ℝ", "C": "ℂ", "ℕ": "ℕ", "ℤ": "ℤ", "ℚ": "ℚ", "ℝ": "ℝ", "ℂ": "ℂ"}
# The symbol ℝ always means the reals. The typed letter R does too, unless the proof declared
# something called R (a set R, a bound N): then the letter is that thing.


def _declared(name: str, env: dict | None) -> bool:
    k = (env or {}).get(name)
    return name.isascii() and isinstance(k, Kind) and k.sort != "type"
NONCOMPUTABLE_TYPES = {"ℝ", "ℂ"}

# Lean operator, precedence, associativity ("l", "r", "n").
OPS = {
    "<=>": ("↔", 20, "n"), "=>": ("→", 25, "r"), "or": ("∨", 30, "r"), "and": ("∧", 35, "r"),
    "==": ("=", 50, "n"), "!=": ("≠", 50, "n"), "<": ("<", 50, "n"), "<=": ("≤", 50, "n"),
    ">": (">", 50, "n"), ">=": ("≥", 50, "n"), "in": ("∈", 50, "n"), "notin": ("∉", 50, "n"),
    "sub": ("⊆", 50, "n"), "ssub": ("⊂", 50, "n"), "dvd": ("∣", 50, "n"),
    "+": ("+", 65, "l"), "-": ("-", 65, "l"), "cup": ("∪", 65, "l"),
    "*": ("*", 70, "l"), "/": ("/", 70, "l"), "mod": ("%", 70, "l"), "cap": ("∩", 70, "l"), "diff": ("\\", 70, "l"),
    "•": ("•", 73, "r"), "^": ("^", 75, "r"),
}
LOGIC = {"<=>", "=>", "or", "and"}
COMPARE = {"==", "!=", "<", "<=", ">", ">=", "in", "notin", "sub", "ssub", "dvd"}
ATOM = 1024

# qed word → (Lean head, result sort)
BUILTINS = {
    "even": ("Even", "prop"), "odd": ("Odd", "prop"), "prime": ("Nat.Prime", "prop"),
    "gcd": ("gcd", "num"), "lcm": ("lcm", "num"), "sqrt": ("Real.sqrt", "num"),
    "det": ("Matrix.det", "num"), "trace": ("Matrix.trace", "num"), "rank": ("Matrix.rank", "num"),
    "transpose": ("Matrix.transpose", "mat"), "injective": ("Function.Injective", "prop"),
    "surjective": ("Function.Surjective", "prop"), "bijective": ("Function.Bijective", "prop"),
    "max": ("max", "num"), "min": ("min", "num"), "choose": ("Nat.choose", "num"),
    "factorial": ("Nat.factorial", "num"), "fib": ("Nat.fib", "num"),
}
NAT_ONLY = {"prime", "choose", "factorial", "fib"}
GROUP_WORDS = {"ker", "im", "closure", "normal", "order", "center"}
CONSTANTS = {"true": ("True", "prop"), "false": ("False", "prop"), "pi": ("Real.pi", "num"),
             "empty": ("∅", "set"), "top": ("⊤", "lattice"), "bot": ("⊥", "lattice")}
STRUCTURES = {"Group": "Group", "CommGroup": "CommGroup"}  # all G in Group  →  ∀ (G : Type) [Group G]
LATTICES = ("subgroup", "subspace")  # ordered by ≤, with ⊤ (everything) and ⊥ ({1} or {0})
GREEK_LEAN = {v: k for k, v in GREEK_WORDS.items()}
_SUBSCRIPTED = re.compile(rf"^(.+?)([{SUB_NAME_CHARS}]+)$")


def lean_name(name: str) -> str:
    """A qed name as a Lean identifier: Greek letters become words (λ is a Lean keyword)."""
    return "".join(GREEK_LEAN.get(c, c) for c in canonical_name(name))


def split_subscript(name: str) -> tuple[str, str] | None:
    """u₁ → (u, 1);  αₙ → (α, n);  plain names → None."""
    m = _SUBSCRIPTED.match(name)
    return (m.group(1), "".join(UNSUB[c] for c in m.group(2))) if m else None
# Names `unfold` should see by their Lean spelling.
UNFOLD_NAMES = {k: v[0] for k, v in BUILTINS.items() if v[1] == "prop"}

AUTO_CHAIN = ["rfl", "decide", "norm_num", "simp", "ring", "group", "module", "linarith", "nlinarith",
              "positivity", "omega", "tauto"]
AUTO_TACTIC = "first | " + " | ".join(f"({t}; done)" for t in AUTO_CHAIN)  # each must close the goal
VERB_TACTIC = {"norm": "norm_num", "split": "constructor", "left": "left", "right": "right",
               "todo": "sorry", "exfalso": "exfalso"}


@dataclass(frozen=True)
class Kind:
    sort: str = "unknown"  # num | vec | mat | set | prop | fun | type | unknown
    ty: str | None = None  # number / element type, e.g. "ℝ"
    dims: tuple = ()


UNKNOWN, PROP = Kind(), Kind("prop")


@dataclass
class T:
    text: str
    prec: int
    kind: Kind


@dataclass
class Definition:
    kind: Kind
    params: list[tuple[str, Kind]] = field(default_factory=list)
    lean_type: str | None = None


def paren(t: T, need: int) -> str:
    """Bracket a sub-term when its precedence demands it, and always when it is an argument
    (need ≥ ATOM) with a space at its top level: f (g x), never f g x."""
    if t.prec < need or (need >= ATOM and _top_space(t.text)):
        return f"({t.text})"
    return t.text


def _top_space(text: str) -> bool:
    depth = 0
    for ch in text:
        if ch in "([{⟨":
            depth += 1
        elif ch in ")]}⟩":
            depth -= 1
        elif ch == " " and depth == 0:
            return True
    return False


class Translator:
    """Stateful: remembers `let` definitions so later lines get their kinds right."""

    def __init__(self) -> None:
        self.defs: dict[str, Definition] = {}
        self.operators: dict[str, str] = {}  # ⊕ → the Lean name of its definition
        self.notes: list[str] = []  # things worth saying about the statement (ℕ subtraction …)
        self._ascribe: str | None = None  # consumed by the first number literal
        self._default_ty: str | None = None  # literal type for the whole expression
        self._vec_depth = 0
        self._container_typed = False

    # ── public entry points ──────────────────────────────────────────────────

    def expr(self, e: A.Expr, env: dict[str, Kind] | None = None, ascribe: bool = True) -> T:
        """Translate an expression. Top-level lines get a literal type (`ascribe`); proof steps
        don't, because there the goal already fixes every type."""
        env = dict(env or {})
        self._ascribe = self._default_ty = self._literal_type(e, env) if ascribe else None
        self._container_typed = False
        try:
            return self._t(e, env)
        finally:
            self._ascribe = self._default_ty = None

    def type_term(self, e: A.Expr, env: dict) -> T:
        """A domain after ∈: ℕ ℤ ℚ ℝ ℂ mean the number systems even where a variable is called N."""
        if isinstance(e, A.Name) and e.id in TYPES and not _declared(e.id, env):
            return T(TYPES[e.id], ATOM, Kind("type", TYPES[e.id]))
        return self._t(e, env)

    def term(self, e: A.Expr, env: dict[str, Kind]) -> str:
        return self.expr(e, env, ascribe=False).text

    def let(self, item: A.Let) -> str:
        env: dict[str, Kind] = {}
        params_lean, params = [], []
        for p in item.params:
            name, _, dom = re.sub(r"\s*∈\s*", " in ", p).partition(" in ")  # x in R  or  x ∈ ℝ
            name = name.strip()
            ty_src = dom.strip() or "Q"
            ty_expr = parse_expr(ty_src)
            ty = self._t(ty_expr, {})
            if ty.kind.sort != "type":
                raise QedSyntaxError(f"{ty_src!r} is not a type (try R, Z, Q, N)")
            k = self._kind_of_type(ty_expr, env)
            env[name] = k
            params.append((name, k))
            params_lean.append(f"({lean_name(name)} : {ty.text})")
        body = self.expr(item.value, env)
        kind = body.kind if not params else Kind("fun", body.kind.ty)
        self.defs[item.name] = Definition(kind, params)
        noncomp = any(k.ty in NONCOMPUTABLE_TYPES for _, k in params) or body.kind.ty in NONCOMPUTABLE_TYPES \
            or "Real." in body.text
        head = "noncomputable def" if noncomp else "def"
        sig = " ".join([lean_name(item.name), *params_lean])
        k = body.kind
        if not params and k.sort == "vec" and k.dims and k.ty:
            sig += f" : Fin {k.dims[0]} → {k.ty}"
        elif not params and k.sort == "mat" and len(k.dims) == 2 and k.ty:
            sig += f" : Matrix (Fin {k.dims[0]}) (Fin {k.dims[1]}) {k.ty}"
        return f"{head} {sig} := {body.text}"

    def define(self, item: A.Define) -> str:
        """define a ⊕ b = |a + b| for a, b ∈ ℝ   |   define f(x) = x² + 1   (parameters are real by default)."""
        dom = item.domain_src or "R"
        code = self.let(A.Let(item.lineno, item.text, item.name, [f"{p} in {dom}" for p in item.params], item.value))
        if item.symbol:
            self.operators[item.symbol] = item.name
        return code

    def claim_statement(self, claim: A.Claim) -> tuple[str, dict[str, Kind]]:
        env = self._binder_env(claim.statement)
        return self.expr(claim.statement).text, env

    def claim(self, claim: A.Claim) -> str:
        stmt, env = self.claim_statement(claim)
        steps = [claim.inline_by] if claim.inline_by else claim.steps
        body = "\n".join(indent(self.step(s, env), 2) for s in steps) or "  sorry"
        return f"theorem {lean_name(claim.name)} : {stmt} := by\n{body}"

    def step(self, s: A.Step, env: dict[str, Kind]) -> str:
        a, v = s.args, s.verb
        L = lean_name
        if v == "take":
            return "intro " + " ".join(self._take(a["names"], env))
        if v == "assume":
            if a["prop"] is not None:
                return f"intro ({L(a['names'][0])} : {self.term(a['prop'], env)})"
            return "intro " + " ".join(map(L, a["names"]))
        if v == "pick":
            # no discharger: Lean must not finish the goal behind the learner's back
            return "use (discharger := skip) " + ", ".join(self.term(x, env) for x in a["exprs"])
        if v == "get":
            return f"obtain ⟨{', '.join(map(L, a['names']))}⟩ := {self._source(a['source'], env)}"
        if v == "cases":
            return f"rcases {self._source(a['source'], env)} with {' | '.join(map(L, a['alts']))}"
        if v == "contra":
            return f"by_contra {L(a['name'])}"
        if v == "have":
            head = f"have {L(a['name'])} : {self.term(a['prop'], env)}"
            return head + (f" := by {self.step(a['by'], env)}" if a["by"] else "")
        if v == "use":
            return "apply " + self.term(a["expr"], env)
        if v == "rw":
            rules = []
            for r in a["rules"]:
                back = r.startswith("<-") or r.startswith("←")
                r = r.lstrip("<-←").strip()
                rules.append(("← " if back else "") + self.term(parse_expr(r), env))
            return f"rw [{', '.join(rules)}]" + (f" at {L(a['at'])}" if a["at"] else "")
        if v == "unfold":
            names = [UNFOLD_NAMES.get(n, L(n)) for n in a["names"]]
            return "unfold " + " ".join(names) + (f" at {L(a['at'])}" if a["at"] else "")
        if v == "calc":
            return self._calc(a, env)
        if v == "induct":
            k, ih = (a["names"] + ["ih"])[:2]
            return f"induction' {L(a['var'])} with {L(k)} {L(ih)}"
        if v == "show":
            return "show " + self.term(a["prop"], env)
        if v == "ext":
            return "ext " + " ".join(map(L, a["names"])) if a["names"] else "ext"
        if v == "raw":
            return a["lean"]
        if v == "auto":
            return AUTO_TACTIC
        if v in VERB_TACTIC:
            return VERB_TACTIC[v]
        # automation: simp, ring, linarith, ...  [with facts] [at h]
        tac = v
        if a.get("with"):
            tac += " [" + ", ".join(self.term(x, env) for x in a["with"]) + "]"
        if a.get("at"):
            tac += f" at {L(a['at'])}"
        return tac

    # ── steps helpers ────────────────────────────────────────────────────────

    def _source(self, src: str, env: dict[str, Kind]) -> str:
        """What get / cases unpack: a given (h) or a fact applied to arguments (exists_nat_gt(1/eps))."""
        return lean_name(src) if re.fullmatch(r"[\w.']+", src) else self.term(parse_expr(src), env)

    def _take(self, names: list[str], env: dict[str, Kind]) -> list[str]:
        """`take x` names the next ∀-variable (reusing its kind). A group or vector space also
        brings its structure (Lean's instance arguments), introduced as _."""
        pending = env.setdefault("__binders__", [])  # type: ignore[arg-type]
        out = []
        for n in names:
            kind = pending.pop(0)[1] if pending else None
            if kind is not None:
                env[n] = kind
            out.append(lean_name(n))
            if kind is not None and kind.sort == "group":
                out.append("_")
            elif kind is not None and kind.sort == "vspace":
                out += ["_", "_"]
        return out

    def _calc(self, a: dict, env: dict[str, Kind]) -> str:
        if not a["links"]:
            raise QedSyntaxError("calc needs at least one line like:  == b  by ring")
        start = self.term(a["start"], env)
        lines = []
        for i, (rel, rhs, by) in enumerate(a["links"]):
            op = OPS[rel][0]
            proof = self.step(by, env) if by else AUTO_TACTIC
            lhs = start if i == 0 else "_"
            lines.append(f"{lhs} {op} {self.term(rhs, env)} := by {proof}")
        return "calc " + "\n    ".join(lines)

    def _binder_env(self, e: A.Expr) -> dict[str, Kind]:
        env: dict = {"__binders__": []}
        while isinstance(e, A.Binder) and e.quant == "all":
            for g in e.groups:
                if g.domain is None:
                    k = self._pred_kind(g, env)
                else:
                    k = self._kind_of_type(g.domain, env) if self._is_type(g.domain, env) else UNKNOWN
                for n in g.names:
                    env[n] = k
                    env["__binders__"].append((n, k))
            e = e.body
        return env

    # ── literal typing ───────────────────────────────────────────────────────

    def _literal_type(self, e: A.Expr, env: dict) -> str | None:
        """Type to give the first number literal in a variable-free expression."""
        names: set[str] = set()
        has_num = [False]
        flags: set[str] = set()

        def walk(x: A.Expr, bound: frozenset) -> None:
            if isinstance(x, A.Num):
                has_num[0] = True
                if "." in x.text:
                    flags.add("Q")
            elif isinstance(x, A.Name):
                if x.id not in TYPES and x.id not in CONSTANTS:  # any variable, bound or free
                    names.add(x.id)
            elif isinstance(x, A.BinOp):
                if x.op == "/":
                    flags.add("Q")
                walk(x.left, bound)
                walk(x.right, bound)
            elif isinstance(x, (A.UnOp, A.Postfix)):
                if isinstance(x, A.Postfix) and x.op == "!":
                    flags.add("N")
                walk(x.operand, bound)
            elif isinstance(x, A.Call):
                if x.func in NAT_ONLY:
                    flags.add("N")
                if x.func in ("det", "span", "independent", "transpose", "trace", "rank") \
                        or x.func == "abs" and x.args and isinstance(x.args[0], A.MatLit):  # |[1, 2; 3, 4]|
                    flags.add("Q")
                if x.func not in BUILTINS and x.func not in ("span", "independent", "abs", "floor", "ceil"):
                    names.add(x.func)
                for y in x.args:
                    walk(y, bound)
            elif isinstance(x, A.Binder):
                for g in x.groups:
                    if g.domain is not None:
                        walk(g.domain, bound)
                    if g.pred is not None:
                        walk(g.pred[1], bound)
                walk(x.body, bound | {n for g in x.groups for n in g.names})
            elif isinstance(x, A.Sum):
                walk(x.lo, bound)
                walk(x.hi, bound)
                walk(x.body, bound | {x.var})
            elif isinstance(x, (A.VecLit, A.SetLit)):
                if isinstance(x, A.VecLit):
                    flags.add("Q")
                for y in x.items:
                    walk(y, bound)
            elif isinstance(x, A.MatLit):
                flags.add("Q")
                for row in x.rows:
                    for y in row:
                        walk(y, bound)
            elif isinstance(x, A.SetBuilder):
                walk(x.domain, bound)
                walk(x.cond, bound | {x.var})
            elif isinstance(x, A.Range):
                walk(x.lo, bound)
                walk(x.hi, bound)
            elif isinstance(x, A.Chain):
                for y in x.terms + ([x.modulus] if x.modulus else []):
                    walk(y, bound)
            elif isinstance(x, A.Raw):
                names.add("`raw`")

        walk(e, frozenset(env))
        if names or not has_num[0]:
            return None
        if "N" in flags:
            return "ℕ"
        if "Q" in flags:
            return "ℚ"
        return "ℤ"

    # ── core expression translation ──────────────────────────────────────────

    def _t(self, e: A.Expr, env: dict) -> T:
        if isinstance(e, A.Num):
            if self._ascribe:
                ty, self._ascribe = self._ascribe, None
                return T(f"({e.text} : {ty})", ATOM, Kind("num", ty))
            return T(e.text, ATOM, Kind("num"))
        if isinstance(e, A.Raw):
            return T(e.text if re.fullmatch(r"[\w.']+", e.text) else f"({e.text})", ATOM, UNKNOWN)
        if isinstance(e, A.Name):
            return self._name(e.id, env)
        if isinstance(e, A.UnOp):
            if e.op == "not":
                inner = self._t(e.operand, env)
                return T(f"¬{paren(inner, 40)}", ATOM, PROP)
            inner = self._t(e.operand, env)
            return T(f"-{paren(inner, ATOM)}", 75, inner.kind)
        if isinstance(e, A.Postfix):
            inner = self._t(e.operand, env)
            if e.op == "!":
                return T(f"Nat.factorial {paren(inner, ATOM)}", ATOM, Kind("num", "ℕ"))
            if e.op == "T":
                return T(f"Matrix.transpose {paren(inner, ATOM)}", ATOM, inner.kind)
            if e.op == "compl":
                return T(f"{paren(inner, ATOM)}ᶜ", ATOM, inner.kind)
            return T(f"{paren(inner, ATOM)}⁻¹", ATOM, inner.kind)
        if isinstance(e, A.BinOp):
            return self._binop(e, env)
        if isinstance(e, A.Chain):
            return self._chain(e, env)
        if isinstance(e, A.Call):
            return self._call(e, env)
        if isinstance(e, A.Binder):
            return self._binder(e, env)
        if isinstance(e, A.Sum):
            lo, hi = self._t(e.lo, env), self._t(e.hi, env)
            if isinstance(e.lo, A.Num) and e.lo.text == "0":
                rng = f"Finset.range ({hi.text} + 1)" if e.inclusive else f"Finset.range {paren(hi, ATOM)}"
            else:
                fn = "Finset.Icc" if e.inclusive else "Finset.Ico"
                rng = f"{fn} {paren(lo, ATOM)} {paren(hi, ATOM)}"
            body = self._t(e.body, {**env, e.var: Kind("num", lo.kind.ty or "ℕ")})
            return T(f"∑ {e.var} ∈ {rng}, {paren(body, ATOM)}", 67, body.kind)
        outer = isinstance(e, (A.VecLit, A.MatLit)) and self._vec_depth == 0
        if outer and self._default_ty and not self._ascribe and not self._container_typed:
            self._ascribe = self._default_ty  # 2 * [1, 2]: the vector needs the type too, not just the 2
        if outer:
            self._container_typed = True
        if isinstance(e, A.VecLit):
            self._vec_depth += 1
            try:
                items = [self._t(x, env) for x in e.items]
            finally:
                self._vec_depth -= 1
            ty = next((i.kind.ty for i in items if i.kind.ty), None)
            return T("![" + ", ".join(i.text for i in items) + "]", ATOM, Kind("vec", ty, (len(items),)))
        if isinstance(e, A.MatLit):
            self._vec_depth += 1
            try:
                rows = [[self._t(x, env) for x in r] for r in e.rows]
            finally:
                self._vec_depth -= 1
            ty = next((c.kind.ty for r in rows for c in r if c.kind.ty), None)
            text = "!![" + "; ".join(", ".join(c.text for c in r) for r in rows) + "]"
            return T(text, ATOM, Kind("mat", ty, (len(rows), len(rows[0]))))
        if isinstance(e, A.SetLit) and any(isinstance(x, A.Dots) for x in e.items):
            return self._dots(e, env)
        if isinstance(e, A.SetLit):
            items = [self._t(x, env) for x in e.items]
            ty = next((i.kind.ty for i in items if i.kind.ty), None)
            inner = "{" + ", ".join(i.text for i in items) + "}"
            if ty and all(i.kind.sort == "num" for i in items):
                return T(f"({inner} : Set {ty})", ATOM, Kind("set", ty))
            if items and all(i.kind.sort in ("gelem", "velem") and i.kind.dims for i in items):
                return T(f"({inner} : Set {lean_name(items[0].kind.dims[0])})", ATOM,
                         Kind("set", items[0].kind.ty, items[0].kind.dims))
            if items and all(i.kind.sort == "vec" and i.kind.dims for i in items):
                vty = ty or self._default_ty or "ℝ"
                return T(f"({inner} : Set (Fin {items[0].kind.dims[0]} → {vty}))", ATOM, Kind("set", vty))
            return T(inner, ATOM, Kind("set", ty))
        if isinstance(e, A.SetImage):  # {f(x) | x ∈ A}
            dom = self._t(e.domain, env)
            body = self._t(e.body, {**env, e.var: Kind("num", dom.kind.ty)})
            return T(f"(fun {lean_name(e.var)} => {body.text}) '' {paren(dom, ATOM)}", 80, Kind("set", None))
        if isinstance(e, A.SetBuilder):
            if self._is_type(e.domain, env):
                k = self._kind_of_type(e.domain, env)
                cond = self._t(e.cond, {**env, e.var: k})
                return T(f"{{{e.var} : {self._t(e.domain, env).text} | {cond.text}}}", ATOM, Kind("set", k.ty))
            dom = self._t(e.domain, env)
            cond = self._t(e.cond, {**env, e.var: Kind("num", dom.kind.ty)})
            return T(f"{{{e.var} ∈ {dom.text} | {cond.text}}}", ATOM, Kind("set", dom.kind.ty))
        raise QedSyntaxError(f"cannot translate {type(e).__name__}")

    def _dots(self, e: A.SetLit, env: dict) -> T:
        """{u₁, …, uₙ} → the image of 1..n under the sequence u."""
        first, dots, last = (e.items + [None, None, None])[:3]
        a = split_subscript(first.id) if isinstance(first, A.Name) else None
        b = split_subscript(last.id) if isinstance(last, A.Name) else None
        if len(e.items) == 3 and isinstance(dots, A.Dots) and a and b and a[0] == b[0]:
            k = env.get(a[0]) or (self.defs[a[0]].kind if a[0] in self.defs else None)
            if k is not None and k.sort == "fun":
                lo, hi = (x if x.isdigit() else lean_name(x) for x in (a[1], b[1]))
                cod = k.dims[0] if k.dims else UNKNOWN
                return T(f"{lean_name(a[0])} '' Set.Icc {lo} {hi}", 80, Kind("set", cod.ty))
        raise QedSyntaxError("{u₁, …, uₙ} needs a sequence u: declare it as  all u in N -> R  (or N -> R^3)")

    def _name(self, n: str, env: dict) -> T:
        aliases = env.get("__aliases__")
        if aliases and n in aliases:  # Take s = t + 1: from then on s means t + 1
            t = self._t(aliases[n], env)
            return T(t.text if t.prec >= ATOM else f"({t.text})", ATOM, t.kind)
        if n in env:
            return T(lean_name(n), ATOM, env[n])
        parts = split_subscript(n)
        if parts:
            base, idx = parts
            k = env.get(base) or (self.defs[base].kind if base in self.defs else None)
            if k is not None and k.sort == "fun":  # uᵢ: the i-th term of the sequence u
                cod = k.dims[0] if k.dims else UNKNOWN
                return T(f"{lean_name(base)} {idx if idx.isdigit() else lean_name(idx)}", 1000, cod)
            if base == "I" and idx.isdigit():  # I₃: the 3×3 identity matrix
                ty = self._default_ty or "ℚ"
                return T(f"(1 : Matrix (Fin {idx}) (Fin {idx}) {ty})", ATOM, Kind("mat", ty, (int(idx), int(idx))))
        if n not in TYPES and n not in self.defs and len(n) > 1 and n.isalpha() and n.isascii() \
                and all(c in env for c in n):  # 2ab: a, b are variables, so ab is a·b, as on paper
            prod: A.Expr = A.Name(n[0])
            for c in n[1:]:
                prod = A.BinOp("*", prod, A.Name(c))
            t = self._t(prod, env)
            return T(f"({t.text})", ATOM, t.kind)
        if n in TYPES:
            return T(TYPES[n], ATOM, Kind("type", TYPES[n]))
        if n in CONSTANTS:
            text, sort = CONSTANTS[n]
            return T(text, ATOM, Kind(sort, "ℝ" if sort == "num" else None))
        if n in STRUCTURES:
            return T(n, ATOM, Kind("type"))
        if n in self.defs:
            return T(lean_name(n), ATOM, self.defs[n].kind)
        return T(lean_name(n), ATOM, UNKNOWN)

    def _read_as(self, e: A.Expr, ty: str, env: dict) -> T:
        """Translate e again with its numbers in ty (a literal vector or matrix has no type of its own)."""
        saved = self._ascribe, self._default_ty, self._container_typed
        self._ascribe, self._default_ty, self._container_typed = None, ty, False
        try:
            return self._t(e, env)
        finally:
            self._ascribe, self._default_ty, self._container_typed = saved

    def _chain(self, e: A.Chain, env: dict) -> T:
        """a R b S c  →  a R b ∧ b S c  (each neighbouring pair)."""
        links = []
        for left, op, right in zip(e.terms, e.ops, e.terms[1:]):
            if self._default_ty:  # number-only chains: every link gets the number type
                self._ascribe = self._default_ty
            if op == "equiv":
                if e.modulus is None:
                    raise QedSyntaxError("≡ needs its modulus:  a ≡ b (mod n)   (type: a equiv b (mod n))")
                l, r, n = self._t(left, env), self._t(right, env), self._t(e.modulus, env)
                word = "MOD" if "ℕ" in (l.kind.ty, r.kind.ty, n.kind.ty) else "ZMOD"
                links.append(T(f"{paren(l, 51)} ≡ {paren(r, 51)} [{word} {n.text}]", 50, PROP))
            else:
                links.append(self._binop(A.BinOp(op, left, right), env))
        if len(links) == 1:
            return links[0]
        joined = " ∧ ".join(paren(t, 36) for t in links)
        return T(joined, 35, PROP)

    def _binop(self, e: A.BinOp, env: dict) -> T:
        if e.op == "*" and isinstance(e.right, A.Call) and len(e.right.args) == 1 and self._value(e.right.func, env):
            # a₂a₁(a₃ + x) is (a₂·a₁)·(a₃ + x), as products group from the left (matrices care)
            e = A.BinOp("*", A.BinOp("*", e.left, A.Name(e.right.func)), e.right.args[0])
        if e.op in ("in", "notin") and isinstance(e.right, A.Range):  # i ∈ 1..n
            l, lo, hi = self._t(e.left, env), self._t(e.right.lo, env), self._t(e.right.hi, env)
            fn = "Set.Icc" if e.right.inclusive else "Set.Ico"
            return T(f"{paren(l, 51)} {OPS[e.op][0]} {fn} {paren(lo, ATOM)} {paren(hi, ATOM)}", 50, PROP)
        l = self._t(e.left, env)
        if e.op in LOGIC and self._default_ty:  # 0 = 0 ∧ 5 − 4 = 1: each part needs the number type
            self._ascribe = self._default_ty
        r = self._t(e.right, env)
        op = e.op
        if op == "∘" and op not in self.operators:  # g ∘ f: composition, unless you defined ∘ yourself
            return T(f"{paren(l, 91)} ∘ {paren(r, 91)}", 90, Kind("fun", None, l.kind.dims))
        if op == "*" and l.kind.sort == "fun":  # (g ∘ f)(a), f⁻¹(B), f(A) written with a space
            if isinstance(e.left, A.Postfix) and e.left.op == "inv":
                f = self._t(e.left.operand, env)
                return T(f"{paren(f, ATOM)} ⁻¹' {paren(r, ATOM)}", 80, Kind("set", None))
            if r.kind.sort == "set":
                return T(f"{paren(l, ATOM)} '' {paren(r, ATOM)}", 80, Kind("set", None))
            return T(f"{paren(l, ATOM)} {paren(r, ATOM)}", 1000, l.kind.dims[0] if l.kind.dims else UNKNOWN)
        if op in CUSTOM_OPS:  # a ⊕ b: your own operation
            name = self.operators.get(op)
            if name is None:
                raise QedSyntaxError(f"{op} isn't defined yet. Define it first, e.g.  define a {op} b = |a + b| for a, b ∈ ℝ")
            d = self.defs.get(name)
            return T(f"{lean_name(name)} {paren(l, ATOM)} {paren(r, ATOM)}", 1000,
                     Kind("num", d.kind.ty if d else None))
        if op in ("<=", "<", ">=", ">", "==", "!=", "sub", "ssub", "cap"):
            l, r = self._lattice_side(e.left, l, r.kind), self._lattice_side(e.right, r, l.kind)
        if op in ("sub", "ssub", "cap") and (l.kind.sort in LATTICES or r.kind.sort in LATTICES):
            # subgroups and subspaces are ordered by ≤ in Lean (H ⊆ K is written H ≤ K), meet with ⊓
            sym = {"sub": "≤", "ssub": "<", "cap": "⊓"}[op]
            prec = 69 if op == "cap" else 50
            kind = l.kind if op == "cap" else PROP
            return T(f"{paren(l, prec + 1)} {sym} {paren(r, prec + 1)}", prec, kind)
        if op == "+" and "subspace" in (l.kind.sort, r.kind.sort):  # U + W, the sum of subspaces
            return T(f"{paren(l, 69)} ⊔ {paren(r, 69)}", 68, l.kind)
        if op == "=>" and l.kind.sort == "type" and r.kind.sort == "type":
            return T(f"{paren(l, 26)} → {paren(r, 25)}", 25, Kind("type", "fun"))
        if op == "^" and isinstance(e.left, A.Name) and e.left.id not in env and e.left.id not in self.defs \
                and len(e.left.id) > 1 and e.left.id.isalpha() and e.left.id.isascii() and all(c in env for c in e.left.id):
            *head, last = e.left.id  # kx² is k·x², as on paper (the power belongs to the last letter)
            prod: A.Expr = A.Name(head[0])
            for c in head[1:]:
                prod = A.BinOp("*", prod, A.Name(c))
            return self._binop(A.BinOp("*", prod, A.BinOp("^", A.Name(last), e.right)), env)
        if op == "^" and l.kind.sort == "type" and isinstance(e.right, (A.Num, A.Name)):  # ℝ³, ℝⁿ
            n = e.right.text if isinstance(e.right, A.Num) else lean_name(e.right.id)
            return T(f"Fin {n} → {l.text}", 25, Kind("type", l.kind.ty, ("vec", int(n) if n.isdigit() else n)))
        if op == "*" and l.kind.sort == "num" and l.kind.ty and r.kind.sort in ("vec", "mat") and not r.kind.ty:
            r = self._read_as(e.right, l.kind.ty, env)  # t·[1, −1]: the vector is real like t
        # A·B and t·v + 0·[1, 2]: Lean can't guess the number type of the second part (a bare [1, 2] in
        # A·v, v + [1, 2] or v = [1, 2] it can), so it is read in the type of the first
        bare = lambda x: isinstance(x, (A.VecLit, A.MatLit))  # noqa: E731
        if op == "*" and l.kind.sort == r.kind.sort == "mat" or op in ("+", "-", "==", "!=") \
                and l.kind.sort == r.kind.sort and l.kind.sort in ("vec", "mat"):
            if l.kind.ty and not r.kind.ty and not (op != "*" and bare(e.right)):
                r = self._read_as(e.right, l.kind.ty, env)
            elif r.kind.ty and not l.kind.ty and not (op != "*" and bare(e.left)):
                l = self._read_as(e.left, r.kind.ty, env)
        if op == "*":
            if l.kind.sort == "mat" and r.kind.sort == "vec":
                return T(f"Matrix.mulVec {paren(l, ATOM)} {paren(r, ATOM)}", ATOM, Kind("vec", l.kind.ty or r.kind.ty))
            if l.kind.sort == "num" and r.kind.sort in ("vec", "mat", "velem"):
                op = "•"
                lit = e.left.operand if isinstance(e.left, A.UnOp) and e.left.op == "-" else e.left
                if isinstance(lit, A.Num) and r.kind.ty and ":" not in l.text:  # 0·v: the 0 is a real, not a natural number
                    l = T(f"({l.text} : {r.kind.ty})", ATOM, Kind("num", r.kind.ty))
        if op == "/" and isinstance(e.right, A.Num) and e.right.text in ("0", "0.0"):
            raise QedSyntaxError("division by 0: Lean defines x/0 = 0, so this would say nothing. Divide by something nonzero.")
        tys = {l.kind.ty, r.kind.ty}
        if op in ("-", "/") and "ℕ" in tys and tys <= {"ℕ", None}:  # natural numbers stop at 0 and round down
            self.notes.append("− and / on ℕ round down (5 − 7 = 0, 7/2 = 3)")
        sym, prec, assoc = OPS[op]
        need_l = prec if assoc == "l" else prec + 1
        need_r = prec if assoc == "r" else prec + 1
        if op in LOGIC or op in COMPARE:
            kind = PROP
        elif op in ("cup", "cap"):
            kind = l.kind if l.kind.sort == "set" else r.kind
        elif op == "^":
            kind = l.kind
        else:
            kind = self._merge(l.kind, r.kind)
        return T(f"{paren(l, need_l)} {sym} {paren(r, need_r)}", prec, kind)

    @staticmethod
    def _merge(a: Kind, b: Kind) -> Kind:
        for sort in ("mat", "vec"):
            if a.sort == sort or b.sort == sort:
                pick = a if a.sort == sort else b
                return Kind(sort, pick.ty or a.ty or b.ty, pick.dims)
        if a.sort == "num" or b.sort == "num":
            return Kind("num", a.ty or b.ty)
        return a if a.sort != "unknown" else b

    def _value(self, name: str, env: dict) -> bool:
        """Is `name` a number, vector or matrix (so name(…) multiplies), not a function?"""
        k = env.get(name)
        return isinstance(k, Kind) and k.sort in ("num", "vec", "mat", "gelem", "velem") \
            or name in env.get("__aliases__", {})

    def _call(self, e: A.Call, env: dict) -> T:
        f, args = e.func, e.args
        if len(args) == 1 and self._value(f, env):  # A(1 + B), x(y + 1): a product, not a function applied
            return self._binop(A.BinOp("*", A.Name(f), args[0]), env)
        if f == "Mat" and len(args) == 3:
            m, n, ty = (self._t(x, env) for x in args)
            return T(f"Matrix (Fin {paren(m, ATOM)}) (Fin {paren(n, ATOM)}) {ty.text}", ATOM,  # Fin (n + 1)
                     Kind("type", ty.kind.ty, ("mat",)))
        if f == "Set" and len(args) == 1:
            ty = self._t(args[0], env)
            return T(f"Set {paren(ty, ATOM)}", ATOM, Kind("type", ty.kind.ty, ("set",)))
        if f == "Subgroup" and len(args) == 1:
            return T(f"Subgroup {self._t(args[0], env).text}", ATOM, Kind("type"))
        if f == "Subspace" and len(args) == 1:
            space = self._t(args[0], env)
            return T(f"Submodule {space.kind.ty or 'ℝ'} {space.text}", ATOM, Kind("type"))
        if f == "Lin" and len(args) == 2:
            v, w = self._t(args[0], env), self._t(args[1], env)
            return T(f"{v.text} →ₗ[{v.kind.ty or 'ℝ'}] {w.text}", 25, Kind("type"))
        if f in env and env[f].sort == "num" and len(args) == 1:  # a(u + v): a number times a bracket
            return self._binop(A.BinOp("*", A.Name(f), args[0]), env)
        if f not in env and f not in self.defs and len(f) > 1 and f.isalpha() and f[-1] in env \
                and env[f[-1]].sort in ("linmap", "fun") and all(c in env for c in f[:-1]):
            return self._t(A.BinOp("*", A.Name(f[:-1]), A.Call(f[-1], args)), env)  # aT(u) is a·T(u)
        if f in env and env[f].sort in ("linmap", "fun"):  # T(v): apply a linear map / function
            k = env[f]
            ts = [self._t(x, env) for x in args]
            if k.sort == "fun" and len(ts) == 1 and ts[0].kind.sort == "set":  # f(A): the image of a set
                return T(f"{lean_name(f)} '' {paren(ts[0], ATOM)}", 80, Kind("set", None))
            cod = Kind("velem", k.ty, (k.dims[1],)) if k.sort == "linmap" and len(k.dims) > 1 else (
                k.dims[0] if k.dims else UNKNOWN)
            return T(" ".join([lean_name(f), *(paren(t, ATOM) for t in ts)]), 1000, cod)
        if f in GROUP_WORDS:
            return self._group_word(f, [self._t(x, env) for x in args], env)
        if f in ("independent", "span") and args and isinstance(args[0], A.MatLit):
            args = [A.VecLit([A.VecLit(r) for r in args[0].rows])]  # a list of vectors
        ts = [self._t(x, env) for x in args]
        if f == "abs" and ts[0].kind.sort == "mat":  # |A|: the determinant, as many books write it
            return T(f"Matrix.det {paren(ts[0], ATOM)}", ATOM, Kind("num", ts[0].kind.ty))
        if f == "abs":
            return T(f"|{ts[0].text}|", ATOM, ts[0].kind)
        if f in ("floor", "ceil"):
            l, r = ("⌊", "⌋") if f == "floor" else ("⌈", "⌉")
            return T(f"{l}{ts[0].text}{r}", ATOM, Kind("num", "ℤ"))
        if f == "span":
            ty = self._field_of(args[0], ts[0], env) if ts else "ℝ"
            return T(f"Submodule.span {ty} {paren(ts[0], ATOM)}", ATOM, Kind("subspace", ty))
        if f == "independent":
            ty = self._field_of(args[0], ts[0], env) if ts else "ℝ"
            fam = ts[0].text if isinstance(args[0], A.VecLit) else paren(ts[0], ATOM)
            return T(f"LinearIndependent {ty} {fam}", ATOM, PROP)
        if f in ("even", "odd") and ts and ts[0].kind.sort == "num" and ts[0].kind.ty in ("ℝ", "ℚ", "ℂ"):
            raise QedSyntaxError(f"{f} is about whole numbers, but this is in {ts[0].kind.ty}: there every number would "
                                 f"count as {f}. Use ℤ or ℕ.")
        if f in BUILTINS:
            head, sort = BUILTINS[f]
            ty = None
            if sort == "num":
                ty = "ℕ" if f in NAT_ONLY else next((t.kind.ty for t in ts if t.kind.ty), None)
            kind = Kind(sort, ty) if sort != "mat" else (ts[0].kind if ts else Kind("mat"))
            return T(" ".join([head, *(paren(t, ATOM) for t in ts)]), ATOM, kind)
        kind = UNKNOWN
        if f in self.defs:
            d = self.defs[f]
            kind = Kind("num", d.kind.ty) if d.kind.sort == "fun" else d.kind
        return T(" ".join([f, *(paren(t, ATOM) for t in ts)]), ATOM, kind)

    def _group_word(self, f: str, ts: list[T], env: dict) -> T:
        x = ts[0] if ts else T("", ATOM, UNKNOWN)
        arg = paren(x, ATOM)
        if f == "ker":
            return T(f"LinearMap.ker {arg}", ATOM, Kind("subspace", x.kind.ty, x.kind.dims[:1]))
        if f == "im":
            return T(f"LinearMap.range {arg}", ATOM, Kind("subspace", x.kind.ty, x.kind.dims[1:2]))
        if f == "closure":
            group = x.kind.dims[:1] if x.kind.sort == "set" else ()
            return T(f"Subgroup.closure {arg}", ATOM, Kind("subgroup", None, group))
        if f == "normal":
            return T(f"Subgroup.Normal {arg}", ATOM, PROP)
        if f == "order":
            return T(f"orderOf {arg}", ATOM, Kind("num", "ℕ"))
        if f == "center":
            return T(f"Subgroup.center {arg}", ATOM, Kind("subgroup", None, (x.text,)))
        raise QedSyntaxError(f"unknown word {f}")

    def _lattice_side(self, ast: A.Expr, t: T, other: Kind) -> T:
        """Next to a subgroup / subspace: the group itself means ⊤, {1} or {0} means ⊥."""
        if other.sort not in LATTICES:
            return t
        if t.kind.sort in ("group", "vspace") or t.text == "⊤":
            return T("⊤", ATOM, other)
        if t.text == "⊥" or (isinstance(ast, A.SetLit) and len(ast.items) == 1
                             and isinstance(ast.items[0], A.Num) and ast.items[0].text in ("0", "1")):
            return T("⊥", ATOM, other)
        return t

    def _field_of(self, src: A.Expr, t: T, env: dict) -> str:
        # field of a span / independent family: element type of its vectors, ℝ by default
        items = getattr(src, "items", None) or []
        for it in items:
            k = self._t(it, env).kind
            if k.ty:
                return k.ty
        return t.kind.ty or self._default_ty or "ℝ"

    def _binder(self, e: A.Binder, env: dict) -> T:
        env = dict(env)
        parts = []
        for g in e.groups:
            if g.domain is None:  # ∀ ε > 0, ∃ n ≥ N
                op, bound = g.pred
                b = self._t(bound, env)
                k = self._pred_kind(g, env)
                sym, join = ("∀", "→") if e.quant == "all" else ("∃", "∧")
                for n in g.names:
                    env[n] = k
                    parts.append(f"{sym} {lean_name(n)} : {k.ty}, {lean_name(n)} {OPS[op][0]} {paren(b, 51)} {join}")
                continue
            structure = self._structure(g.domain)
            if structure:  # all G in Group  →  ∀ (G : Type) [Group G],
                if e.quant != "all":
                    raise QedSyntaxError("say  all G in Group  (∃ over groups or spaces isn't supported)")
                k = self._kind_of_type(g.domain, env)
                names = [lean_name(n) for n in g.names]
                for n in g.names:
                    env[n] = k
                # one name at a time, so the order matches `take G H` → intro G _ H _
                parts.append("∀ " + " ".join(f"({n} : Type) " + " ".join(self._instances(structure, n))
                                             for n in names) + ",")
            elif self._is_type(g.domain, env):
                ty = self.type_term(g.domain, env)
                k = self._kind_of_type(g.domain, env)
                for n in g.names:
                    env[n] = k
                sym = "∀" if e.quant == "all" else "∃"
                parts.append(f"{sym} {' '.join(map(lean_name, g.names))} : {ty.text},")
            elif isinstance(g.domain, A.Range):  # ∀ i ∈ 1..n
                lo, hi = self._t(g.domain.lo, env), self._t(g.domain.hi, env)
                fn = "Set.Icc" if g.domain.inclusive else "Set.Ico"
                sym = "∀" if e.quant == "all" else "∃"
                for n in g.names:
                    env[n] = Kind("num", "ℕ")
                    parts.append(f"{sym} {lean_name(n)} ∈ {fn} {paren(lo, ATOM)} {paren(hi, ATOM)},")
            else:
                dom = self._t(g.domain, env)
                for n in g.names:
                    env[n] = Kind("num", dom.kind.ty)
                    sym = "∀" if e.quant == "all" else "∃"
                    parts.append(f"{sym} {lean_name(n)} ∈ {paren(dom, 51)},")
        body = self._t(e.body, env)
        return T(" ".join(parts) + " " + body.text, 0, PROP)

    def _pred_kind(self, g: A.BinderGroup, env: dict) -> Kind:
        """∀ n ≥ N takes N's number type; ∀ ε > 0 is real."""
        b = self._t(g.pred[1], env)
        return Kind("num", b.kind.ty if b.kind.sort == "num" and b.kind.ty else "ℝ")

    # ── types ────────────────────────────────────────────────────────────────

    @staticmethod
    def _structure(e: A.Expr) -> tuple[str, str | None] | None:
        """Group / CommGroup / VectorSpace(R) as the domain of ∀: (kind, field)."""
        if isinstance(e, A.Name) and e.id in STRUCTURES:
            return (STRUCTURES[e.id], None)
        if isinstance(e, A.Call) and e.func == "VectorSpace" and len(e.args) == 1:
            return ("VectorSpace", TYPES.get(getattr(e.args[0], "id", ""), "ℝ"))
        return None

    @staticmethod
    def _instances(structure: tuple[str, str | None], name: str) -> list[str]:
        kind, field = structure
        if kind == "VectorSpace":
            return [f"[AddCommGroup {name}]", f"[Module {field} {name}]"]
        return [f"[{kind} {name}]"]

    def _is_type(self, e: A.Expr, env: dict | None = None) -> bool:
        env = env or {}
        if isinstance(e, A.Name):
            if _declared(e.id, env):  # a set called C is a set
                return env[e.id].sort in ("group", "vspace")
            return e.id in TYPES or e.id in STRUCTURES
        if isinstance(e, A.BinOp):
            if e.op == "^":
                return self._is_type(e.left, env) and isinstance(e.right, (A.Num, A.Name))
            if e.op == "=>":
                return self._is_type(e.left, env) and self._is_type(e.right, env)
        if isinstance(e, A.Call):
            return e.func in ("Mat", "Set", "Subgroup", "Subspace", "Lin", "VectorSpace")
        return False

    def _kind_of_type(self, e: A.Expr, env: dict | None = None) -> Kind:
        env = env or {}
        if isinstance(e, A.Name):
            if e.id in STRUCTURES:
                return Kind("group", None, ("comm",) if e.id == "CommGroup" else ())
            if e.id in env and env[e.id].sort == "group":
                return Kind("gelem", None, (e.id,))  # an element of the group
            if e.id in env and env[e.id].sort == "vspace":
                return Kind("velem", env[e.id].ty, (e.id,))  # a vector of the space
            return Kind("num", TYPES[e.id])
        if isinstance(e, A.BinOp) and e.op == "^":
            n = e.right.text if isinstance(e.right, A.Num) else e.right.id
            return Kind("vec", TYPES.get(getattr(e.left, "id", ""), None), (int(n) if n.isdigit() else n,))
        if isinstance(e, A.BinOp) and e.op == "=>":
            return Kind("fun", None, (self._kind_of_type(e.right, env),))
        if isinstance(e, A.Call):
            arg = lambda i: getattr(e.args[i], "id", "") if len(e.args) > i else ""  # noqa: E731
            if e.func == "Mat":
                return Kind("mat", TYPES.get(arg(2), None))
            if e.func == "Set":
                return Kind("set", TYPES.get(arg(0), None))
            if e.func == "Subgroup":
                return Kind("subgroup", None, (arg(0),))
            if e.func == "Subspace":
                return Kind("subspace", env.get(arg(0), Kind()).ty or "ℝ", (arg(0),))
            if e.func == "Lin":
                return Kind("linmap", env.get(arg(0), Kind()).ty or "ℝ", (arg(0), arg(1)))
            if e.func == "VectorSpace":
                return Kind("vspace", TYPES.get(arg(0), "ℝ"))
        return UNKNOWN


def indent(text: str, n: int) -> str:
    pad = " " * n
    return "\n".join(pad + line for line in text.splitlines())


def translate_document(items: list[A.Line]) -> str:
    """Whole-file translation (used by `qed translate` and `:export`)."""
    tr = Translator()
    out = ["import Qed", ""]
    for item in items:
        out.append(f"-- line {item.lineno + 1}: {item.text.strip()}")
        try:
            if isinstance(item, A.Let):
                out.append(tr.let(item))
            elif isinstance(item, A.Claim):
                out.append(tr.claim(item))
            elif isinstance(item, A.Evaluate):
                t = tr.expr(item.expr)
                if t.kind.sort == "prop":
                    out.append(f"example : {t.text} := by\n  {AUTO_TACTIC}")
                else:
                    out.append(f"#eval {t.text}")
            elif isinstance(item, A.Define):
                out.append(tr.define(item))
            elif isinstance(item, A.PaperClaim):
                out.append(_paper_skeleton(tr, item))
            elif isinstance(item, A.RawCommand):
                out.append(item.lean)
            elif isinstance(item, A.Problem):
                out.append(f"-- ✘ {item.message}")
        except QedSyntaxError as e:
            out.append(f"-- ✘ {e.message}")
        out.append("")
    return "\n".join(out)


def _paper_skeleton(tr: Translator, claim: A.PaperClaim) -> str:
    """A proof written as on paper: its statement, and its sentences as comments. Which standard
    step proves each sentence is found by Lean, so the exact proof comes from `qed check --lean OUT`."""
    from ..engine.paper import PaperProver  # the givens become Lean binders the same way there

    env: dict = {"__aliases__": {}}
    binders = PaperProver(None, tr, None, [])._params(claim.params, env, {}, {})
    stmt = tr.expr(claim.statement, env).text
    lines = [f"theorem «{lean_name(claim.name)}»{binders} : {stmt} := by"]

    def walk(sentences: list[A.Sentence]) -> None:
        for s in sentences:
            lines.append("  -- " + s.text.strip())
            walk(s.children)

    walk(claim.sentences)
    lines.append("  sorry  -- the Lean of each sentence: qed check FILE --lean OUT")
    return "\n".join(lines)
