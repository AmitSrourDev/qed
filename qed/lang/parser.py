"""Parser: expressions (Pratt) and documents (indentation-based lines).

Document shape:

    let a := 5                     # definition
    f(x) := x^2 + 1                # function definition
    2 + 3*4                        # evaluate
    claim sq: all x in R: x^2 >= 0 # start a proof
      take x                       # proof steps (indented)
      positivity
    qed
"""

from __future__ import annotations

import re

from . import ast as A
from .lexer import QedSyntaxError, Token, canonical_name, tokenize

# Binding powers (higher binds tighter).
INFIX = {
    "<=>": 10, "=>": 20, "->": 20,
    "or": 30, "||": 30,
    "and": 40, "&&": 40,
    "==": 50, "=": 50, "!=": 50, "<": 50, "<=": 50, ">": 50, ">=": 50,
    "in": 50, "notin": 50, "sub": 50, "ssub": 50, "dvd": 50, "equiv": 50,
    "+": 60, "-": 60, "cup": 60,
    "*": 70, "/": 70, "mod": 70, "cap": 70,
    "^": 85,
}
RIGHT_ASSOC = {"=>", "->", "^", "and", "&&", "or", "||"}
CANON = {"||": "or", "&&": "and", "->": "=>", "=": "=="}
NOT_BP, NEG_BP, APP_BP, POSTFIX_BP = 45, 75, 80, 90

# Words that apply to one operand without parentheses: `even n`, `det A`.
PREFIX_FUNS = {
    "even", "odd", "prime", "abs", "sqrt", "det", "trace", "rank", "transpose",
    "injective", "surjective", "bijective", "span", "independent", "floor", "ceil", "fib",
    "ker", "im", "closure", "normal", "order", "center",
}

KEYWORDS = {"all", "some", "sum", "in", "notin", "and", "or", "not", "sub", "ssub", "cap", "cup",
            "dvd", "equiv", "mod", "by", "claim", "let", "qed"}
# Relations that chain: a = b = c means a = b ∧ b = c (as on paper, and as in Python).
CHAINABLE = {"==", "!=", "<", "<=", ">", ">=", "in", "notin", "sub", "ssub", "dvd", "equiv", "<=>"}
FAMILIES = [  # a chain stays inside one family (= fits everywhere except ↔ and ≡)
    ("order", {"<", "<=", ">", ">=", "==", "!="}),
    ("sets", {"in", "notin", "sub", "ssub", "=="}),
    ("divides", {"dvd", "=="}),
    ("congruence", {"equiv"}),
    ("iff", {"<=>"}),
]
SHOWN = {"==": "=", "!=": "≠", "<=": "≤", ">=": "≥", "in": "∈", "notin": "∉", "sub": "⊆", "ssub": "⊂",
         "dvd": "∣", "equiv": "≡", "<=>": "↔"}


def check_chain(ops: list[str], col: int) -> None:
    """Refuse chains that don't say what they seem to say."""
    shown = " ".join(SHOWN.get(o, o) for o in ops)
    if len(ops) > 1 and "!=" in ops:
        raise QedSyntaxError("a ≠ b ≠ c doesn't say all three differ (a could equal c). "
                             "Write the pairs you mean: a != b and b != c and a != c", col)
    if any(o in ("in", "notin") for o in ops[1:]):
        raise QedSyntaxError(f"∈ can only start a chain, as in x ∈ A ⊆ B (here: {shown})", col)
    if {"<", "<="} & set(ops) and {">", ">="} & set(ops):
        raise QedSyntaxError(f"this chain goes up and down ({shown}). Keep one direction: a < b ≤ c, or c ≥ b > a", col)
    if not any(set(ops) <= members for _, members in FAMILIES):
        raise QedSyntaxError(f"these relations don't chain together ({shown}). Write the parts with and", col)
# Letters with a fixed meaning. Using one as a variable name would silently change the math.
RESERVED = {"N": "ℕ (natural numbers)", "Z": "ℤ (integers)", "Q": "ℚ (fractions)",
            "R": "ℝ (real numbers)", "C": "ℂ (complex numbers)", "pi": "π (3.14159…)",
            "empty": "∅ (the empty set)", "top": "⊤ (the whole group or space)",
            "bot": "⊥ (the trivial subgroup {1} or the zero subspace {0})"}


def reserved_message(name: str) -> str:
    return (f"`{name}` always means {RESERVED[name]} in qed, so it can't name a variable. "
            f"Try {name.lower() if len(name) == 1 else name + '0'} or {name}_1 (shows as {name}₁).")


class ExprParser:
    def __init__(self, src: str):
        self.src = src
        self.toks = tokenize(src)
        self.i = 0

    # ── token helpers ──
    def peek(self, k: int = 0) -> Token:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def next(self) -> Token:
        t = self.peek()
        self.i += 1
        return t

    def at(self, text: str) -> bool:
        t = self.peek()
        return t.kind in ("op", "name") and t.text == text

    def expect(self, text: str) -> Token:
        if not self.at(text):
            t = self.peek()
            got = repr(t.text) if t.kind != "end" else "end of line"
            raise QedSyntaxError(f"expected {text!r} but found {got}", t.col)
        return self.next()

    def done(self) -> bool:
        return self.peek().kind == "end"

    def ident(self) -> str:
        t = self.peek()
        if t.kind == "name" and t.text in RESERVED:
            raise QedSyntaxError(reserved_message(t.text), t.col)
        if t.kind != "name" or t.text in KEYWORDS:
            raise QedSyntaxError(f"expected a name, found {t.text!r}", t.col)
        return self.next().text

    # ── grammar ──
    def parse(self) -> A.Expr:
        e = self.expr(0)
        if not self.done():
            t = self.peek()
            raise QedSyntaxError(f"unexpected {t.text!r}", t.col)
        return e

    def expr(self, min_bp: int) -> A.Expr:
        left = self.prefix()
        chain: A.Chain | None = None  # relations at one level collect into a chain
        while True:
            t = self.peek()
            if t.kind not in ("op", "name"):
                break
            if t.text == "!" and POSTFIX_BP > min_bp:  # factorial
                self.next()
                left = A.Postfix("!", left)
                continue
            bp = INFIX.get(t.text)
            if bp is None or bp <= min_bp:
                break
            self.next()
            op = CANON.get(t.text, t.text)
            if op == "^":
                left = self.power(left)
                continue
            if op in CHAINABLE:
                right = self.expr(bp)
                if chain is not None and INFIX.get(chain.ops[-1], 0) == bp:
                    chain.terms.append(right)
                    chain.ops.append(op)
                else:
                    chain = A.Chain([left, right], [op])
                if self.at("(") and self.peek(1).text == "mod":  # a ≡ b (mod n)
                    self.i += 2
                    chain.modulus = self.expr(0)
                    self.expect(")")
                left = self._finish_chain(chain, t.col)
                continue
            rbp = bp - 1 if op in RIGHT_ASSOC else bp
            left = A.BinOp(op, left, self.expr(rbp))
        return left

    @staticmethod
    def _finish_chain(chain: A.Chain, col: int) -> A.Expr:
        check_chain(chain.ops, col)
        if "equiv" in chain.ops:
            return chain  # a congruence needs its modulus, so it stays a Chain
        if len(chain.ops) == 1:
            return A.BinOp(chain.ops[0], chain.terms[0], chain.terms[1])
        return chain

    def power(self, base: A.Expr) -> A.Expr:
        if self.at("T"):
            self.next()
            return A.Postfix("T", base)
        if self.at("-") and self.peek(1).kind == "num" and self.peek(1).text == "1":
            self.i += 2
            return A.Postfix("inv", base)
        return A.BinOp("^", base, self.expr(INFIX["^"] - 1))

    def prefix(self) -> A.Expr:
        t = self.next()
        if t.kind == "num":
            return A.Num(t.text)
        if t.kind == "raw":
            return A.Raw(t.text)
        if t.kind == "end":
            raise QedSyntaxError("expression expected", t.col)
        if t.text in ("all", "some"):
            return self.binder(t.text)
        if t.text == "sum":
            return self.sum()
        if t.text in ("not", "!"):
            return A.UnOp("not", self.expr(NOT_BP))
        if t.text == "-":
            return A.UnOp("-", self.expr(NEG_BP))
        if t.text == "(":
            e = self.expr(0)
            self.expect(")")
            return e
        if t.text == "[":
            return self.bracket()
        if t.text == "{":
            return self.brace()
        if t.kind == "name" and t.text not in KEYWORDS:
            nxt = self.peek()
            if nxt.text == "(" and nxt.col == t.col + len(t.text) and self.peek(1).text != "mod":  # f(x, y)
                self.next()
                return A.Call(t.text, self.args(")"))
            if t.text in PREFIX_FUNS and self.starts_operand():
                return A.Call(t.text, [self.expr(APP_BP)])
            return A.Name(t.text)
        raise QedSyntaxError(f"unexpected {t.text!r}", t.col)

    def starts_operand(self) -> bool:
        t = self.peek()
        if t.kind in ("num", "raw"):
            return True
        if t.kind == "name":
            return t.text not in KEYWORDS or t.text in ("all", "some", "sum")
        return t.text in ("(", "[", "{", "-")

    def args(self, close: str) -> list[A.Expr]:
        items: list[A.Expr] = []
        if self.at(close):
            self.next()
            return items
        while True:
            items.append(self.expr(0))
            if self.at(","):
                self.next()
                continue
            self.expect(close)
            return items

    def bracket(self) -> A.Expr:
        if self.at("["):  # matrix: [[1,2],[3,4]]
            rows = []
            while True:
                self.expect("[")
                rows.append(self.args("]"))
                if self.at(","):
                    self.next()
                    continue
                self.expect("]")
                break
            widths = {len(r) for r in rows}
            if len(widths) != 1:
                raise QedSyntaxError("matrix rows must have the same length", self.peek().col)
            return A.MatLit(rows)
        rows: list[list[A.Expr]] = [[]]  # [1, 2, 3] is a vector; [1, 2; 3, 4] a matrix
        if self.at("]"):
            self.next()
            return A.VecLit([])
        while True:
            rows[-1].append(self.expr(0))
            if self.at(","):
                self.next()
            elif self.at(";"):
                self.next()
                rows.append([])
            else:
                self.expect("]")
                break
        if len(rows) == 1:
            return A.VecLit(rows[0])
        if len({len(r) for r in rows}) != 1:
            raise QedSyntaxError("every row of a matrix needs the same number of entries", self.peek().col)
        return A.MatLit(rows)

    def brace(self) -> A.Expr:
        # set builder {x in S | P}  vs  set literal {1, 2, 3}
        if self.peek().kind == "name" and self.peek(1).text == "in":
            save = self.i
            var = self.ident()
            self.expect("in")
            domain = self.expr(INFIX["in"])
            if self.at("|"):
                self.next()
                cond = self.expr(0)
                self.expect("}")
                return A.SetBuilder(var, domain, cond)
            self.i = save
        items: list[A.Expr] = []
        if self.at("}"):
            self.next()
            return A.SetLit(items)
        while True:
            if self.at("..."):
                self.next()
                items.append(A.Dots())
            else:
                items.append(self.expr(0))
            if self.at(","):
                self.next()
                continue
            self.expect("}")
            return A.SetLit(items)

    def binder(self, quant: str) -> A.Expr:
        groups: list[A.BinderGroup] = []
        while True:
            names = [self.ident()]
            while not self.at("in"):
                if self.at(","):
                    self.next()
                names.append(self.ident())
            self.expect("in")
            domain = self.expr(INFIX["=>"] - 1)  # allow R -> R as a domain
            if self.at("..") or self.at("..<"):  # all i in 1..n
                inclusive = self.next().text == ".."
                domain = A.Range(domain, self.expr(INFIX["=>"] - 1), inclusive)
            groups.append(A.BinderGroup(names, domain))
            if self.at(","):
                self.next()
                continue
            self.expect(":")
            return A.Binder(quant, groups, self.expr(0))

    def sum(self) -> A.Expr:
        var = self.ident()
        self.expect("in")
        lo = self.expr(INFIX["+"] - 1)
        if self.at("..<"):
            inclusive = False
        elif self.at(".."):
            inclusive = True
        else:
            raise QedSyntaxError("expected a range like 0..n", self.peek().col)
        self.next()
        hi = self.expr(INFIX["+"] - 1)
        self.expect(":")
        return A.Sum(var, lo, hi, inclusive, self.expr(0))


def parse_expr(src: str) -> A.Expr:
    return ExprParser(src).parse()


# ── documents ────────────────────────────────────────────────────────────────

AUTOMATION = {"simp", "ring", "linarith", "nlinarith", "positivity", "norm", "decide",
              "omega", "tauto", "trivial", "rfl", "auto", "exfalso", "assumption", "field_simp",
              "group", "abel", "module"}
RELATIONS = ("==", "=", "!=", "<=", ">=", "<", ">")

_LET = re.compile(r"^(?:let\s+)?([A-Za-z_][A-Za-z0-9_']*)\s*(\(([^)]*)\))?\s*:=\s*(.+)$")
_CLAIM = re.compile(r"^claim\b\s*(?:([A-Za-z_][A-Za-z0-9_']*)\s*:(?!=))?\s*(.*)$")


def strip_comment(line: str) -> str:
    out, in_raw = [], False
    for ch in line:
        if ch == "`":
            in_raw = not in_raw
        if ch == "#" and not in_raw:
            break
        out.append(ch)
    return "".join(out).rstrip()


def split_by(src: str) -> tuple[str, str | None]:
    """Split `P by ring` at the last top-level ` by `."""
    depth, cut = 0, None
    for m in re.finditer(r"[()\[\]{}]|\bby\b", src):
        tok = m.group()
        if tok in "([{":
            depth += 1
        elif tok in ")]}":
            depth -= 1
        elif depth == 0:
            cut = m.start()
    if cut is None:
        return src, None
    return src[:cut].rstrip(), src[cut + 2 :].strip()


def _logical_lines(text: str) -> list[tuple[int, str, str, list[int]]]:
    """(first line number, raw first line, code, continuation line numbers).

    A line with an unclosed ( [ { continues on the next lines, so a matrix can be laid out
    row by row:   let A := [1, 2;
                            3, 4]
    """
    out, pending = [], None
    for lineno, raw in enumerate(text.splitlines()):
        code = strip_comment(raw)
        if pending is None:
            if not code.strip():
                continue
            pending = [lineno, raw, code, []]
        else:
            if code.strip():
                pending[2] += " " + code.strip()
            pending[3].append(lineno)
        depth = sum(pending[2].count(c) for c in "([{") - sum(pending[2].count(c) for c in ")]}")
        if depth <= 0:
            out.append(tuple(pending))
            pending = None
    if pending is not None:
        out.append(tuple(pending))
    return out


def parse_document(text: str) -> list[A.Line]:
    items: list[A.Line] = []
    claim: A.Claim | None = None
    broken = False  # a claim whose statement didn't parse: skip its proof quietly
    for lineno, raw, code, extra in _logical_lines(text):
        indented = code[0].isspace()
        body = code.strip()
        if broken and (indented or body == "qed"):
            broken = body != "qed"
            continue
        broken = False
        if claim is not None and (indented or body == "qed"):
            if body == "qed":
                claim.qed_line = lineno
                claim = None
                continue
            try:
                step = parse_step(lineno, body, claim.steps[-1] if claim.steps else None)
            except QedSyntaxError as e:
                items.append(A.Problem(lineno, raw, e.message, e.col))
                continue
            if step is not None:  # None: a calc continuation merged into the previous step
                step.lines += extra
                claim.steps.append(step)
            continue
        claim = None  # dedent ends an unfinished claim
        try:
            item = parse_top(lineno, body, raw)
        except QedSyntaxError as e:
            items.append(A.Problem(lineno, raw, e.message, e.col + (len(raw) - len(raw.lstrip()))))
            broken = body.startswith("claim")
            continue
        items.append(item)
        if isinstance(item, A.Claim) and item.inline_by is None:
            claim = item
    return items


def parse_top(lineno: int, body: str, raw: str) -> A.Line:
    if body == "qed":
        raise QedSyntaxError("qed without an open claim")
    if body.startswith("lean:"):
        return A.RawCommand(lineno, raw, body[5:].strip())
    m = _CLAIM.match(body)
    if m:
        name = m.group(1) or f"claim_{lineno + 1}"
        stmt_src, by_src = split_by(m.group(2))
        if not stmt_src:
            raise QedSyntaxError("claim needs a statement, e.g.  claim sq: all x in R: x^2 >= 0")
        claim = A.Claim(lineno, raw, name, parse_expr(stmt_src))
        if by_src is not None:
            claim.inline_by = parse_step(lineno, by_src, None)
        return claim
    m = _LET.match(body)
    if m and m.group(1) in RESERVED:
        raise QedSyntaxError(reserved_message(m.group(1)))
    if m and m.group(1) not in KEYWORDS:
        params = [p.strip() for p in (m.group(3) or "").split(",") if p.strip()]
        return A.Let(lineno, raw, m.group(1), params, parse_expr(m.group(4)))
    return A.Evaluate(lineno, raw, parse_expr(body))


def _names(src: str) -> list[str]:
    names = [canonical_name(n) for n in re.split(r"[\s,]+", src.strip()) if n]
    for n in names:
        if n in RESERVED:
            raise QedSyntaxError(reserved_message(n))
        if not re.fullmatch(rf"[A-Za-z_\u0391-\u03a9\u03b1-\u03c9][\w']*", n):
            raise QedSyntaxError(f"{n!r} is not a name")
    return names


def parse_step(lineno: int, body: str, prev: A.Step | None) -> A.Step | None:
    body = re.sub(r"^[-·*]\s+", "", body)  # optional bullets
    body = re.sub(r"^(_\s*)?([≤≥≠])", lambda m: (m.group(1) or "") + {"≤": "<=", "≥": ">=", "≠": "!="}[m.group(2)], body)
    if len(body) > 1 and body.startswith("`") and body.endswith("`"):  # a raw Lean tactic
        return A.Step(lineno, body, "raw", {"lean": body[1:-1]}, [lineno])
    rel = next((r for r in RELATIONS if body.startswith(r) and not body.startswith(r + "=")), None)
    if body.startswith("_"):
        rel = "_"
    if rel and prev is not None and prev.verb == "calc":
        rest = body[len(rel):].strip() if rel != "_" else body[1:].strip()
        if rel == "_":
            rel = next(r for r in RELATIONS if rest.startswith(r))
            rest = rest[len(rel):].strip()
        expr_src, by_src = split_by(rest)
        prev.args["links"].append((CANON.get(rel, rel), parse_expr(expr_src),
                                   parse_step(lineno, by_src, None) if by_src else None))
        prev.lines.append(lineno)
        return None

    verb, _, rest = body.partition(" ")
    rest = rest.strip()
    step = A.Step(lineno, body, verb, {}, [lineno])
    a = step.args
    if verb == "take":
        a["names"] = _names(rest)
    elif verb == "assume":
        names, _, prop = rest.partition(":")
        a["names"] = _names(names) if names.strip() else ["h"]
        a["prop"] = parse_expr(prop) if prop.strip() else None
    elif verb == "pick":
        a["exprs"] = _expr_list(rest)
    elif verb == "get":
        pats, sep, src = rest.rpartition(" from ")
        if not sep:
            raise QedSyntaxError("write it as:  get x, hx from h")
        a["names"], a["source"] = _names(pats), src.strip()
    elif verb in ("split", "left", "right"):
        pass
    elif verb == "cases":
        h, _, alts = rest.partition(" as ")
        a["source"] = h.strip() or "h"
        a["alts"] = [x.strip() for x in alts.split("|")] if alts else [a["source"], a["source"]]
    elif verb == "contra":
        a["name"] = rest or "h"
    elif verb == "have":
        head, by_src = split_by(rest)
        name, sep, prop = head.partition(":")
        if not sep:
            raise QedSyntaxError("write it as:  have h: x > 0 by linarith")
        a["name"], a["prop"] = name.strip(), parse_expr(prop)
        a["by"] = parse_step(lineno, by_src, None) if by_src else None
    elif verb == "use":
        a["expr"] = parse_expr(rest)
    elif verb == "rw":
        target, sep, at = rest.partition(" at ")
        a["rules"] = [r.strip() for r in _split_top_commas(target) if r.strip()]  # rw mul_comm(a, b), h
        a["at"] = at.strip() or None
    elif verb == "unfold":
        target, sep, at = rest.partition(" at ")
        a["names"], a["at"] = _names(target), at.strip() or None
    elif verb == "calc":
        a["start"], a["links"] = parse_expr(rest), []
    elif verb == "induct":
        var, _, names = rest.partition(" as ")
        a["var"] = var.strip()
        a["names"] = _names(names) if names else ["k", "ih"]
    elif verb == "show":
        a["prop"] = parse_expr(rest)
    elif verb == "ext":
        a["names"] = _names(rest) if rest else []
    elif verb == "todo":
        pass
    elif verb in AUTOMATION:
        m = re.search(r"(?:^|\s)at\s+(\S+)\s*$", rest)
        at = m.group(1) if m else ""
        head = rest[: m.start()].strip() if m else rest
        if head.startswith("with "):
            a["with"] = _expr_list(head[5:])
        elif head:
            raise QedSyntaxError(f"write extra facts as:  {verb} with fact1, fact2")
        a["at"] = at or None
    else:
        step.verb = "raw"
        a["lean"] = body
    return step


def _split_top_commas(src: str) -> list[str]:
    parts, depth, buf = [], 0, ""
    for ch in src:
        depth += ch in "([{"
        depth -= ch in ")]}"
        if ch == "," and depth == 0:
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    return parts + [buf]


def _expr_list(src: str) -> list[A.Expr]:
    p = ExprParser(src)
    items = [p.expr(0)]
    while p.at(","):
        p.next()
        items.append(p.expr(0))
    if not p.done():
        raise QedSyntaxError(f"unexpected {p.peek().text!r}", p.peek().col)
    return items
