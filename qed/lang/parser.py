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
    "*": 70, "/": 70, "mod": 70, "cap": 70, "diff": 70,
    "^": 85,
    "⊕": 60, "△": 60, "⊗": 70, "⊙": 70, "⋆": 70, "∘": 80,  # your own operations (define a ⊕ b = …)
}
CUSTOM_OPS = ("⊕", "△", "⊗", "⊙", "⋆", "∘")
RIGHT_ASSOC = {"=>", "->", "^", "and", "&&", "or", "||"}
CANON = {"||": "or", "&&": "and", "->": "=>", "=": "=="}
NOT_BP, NEG_BP, APP_BP, POSTFIX_BP = 45, 75, 80, 90
JUXT_BP = 72  # 2k, s v₁, 3(x + 1): multiplication by writing side by side (tighter than *, looser than ^)
PRED_OPS = ("<", "<=", ">", ">=", "!=")  # ∀ ε > 0

# Words that apply to one operand without parentheses: `even n`, `det A`.
PREFIX_FUNS = {
    "even", "odd", "prime", "abs", "sqrt", "det", "trace", "rank", "transpose",
    "injective", "surjective", "bijective", "span", "independent", "floor", "ceil", "fib",
    "ker", "im", "closure", "normal", "order", "center",
}

KEYWORDS = {"all", "some", "sum", "in", "notin", "and", "or", "not", "sub", "ssub", "cap", "cup",
            "dvd", "equiv", "mod", "by", "claim", "let", "qed",
            # the words of a sentence on paper
            "if", "then", "is", "are", "iff", "for", "there", "such", "that", "with", "where", "implies",
            "since", "every", "each", "any", "whenever"}

# Spoken forms → the words the grammar knows:  for every → all,  there is → some,  divides → dvd
_QUANT_AFTER = {"for": {"all", "every", "each", "any"}, "there": {"exists", "exist", "is", "are"}}
_SAME = {"iff": ("op", "<=>"), "implies": ("op", "=>"), "divides": ("name", "dvd"), "union": ("name", "cup"),
         "intersect": ("name", "cap"), "subset": ("name", "sub"), "exists": ("name", "some")}
# x is ADJ:  word → a predicate (Call) or a comparison with 0
ADJ_CALL = {"even", "odd", "prime", "injective", "surjective", "bijective"}
ADJ_ZERO = {"positive": ">", "negative": "<", "nonnegative": ">=", "nonpositive": "<=", "nonzero": "!=",
            "zero": "=="}
ADJ_THAN = {("greater", "than"): ">", ("less", "than"): "<", ("at", "least"): ">=", ("at", "most"): "<=",
            ("equal", "to"): "=="}
ADJ_WORDS = sorted(ADJ_CALL | set(ADJ_ZERO) | {"divisible by", "a multiple of", "a subset of", "an element of",
                                              "in", "greater than", "less than", "at least", "at most", "equal to"})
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
            "R": "ℝ (real numbers)", "C": "ℂ (complex numbers)",
            "ℕ": "the natural numbers", "ℤ": "the integers", "ℚ": "the fractions", "ℝ": "the real numbers",
            "ℂ": "the complex numbers", "pi": "π (3.14159…)",
            "empty": "∅ (the empty set)", "top": "⊤ (the whole group or space)",
            "bot": "⊥ (the trivial subgroup {1} or the zero subspace {0})"}


def reserved_message(name: str) -> str:
    return (f"`{name}` always means {RESERVED[name]} in qed, so it can't name a variable. "
            f"Try {name.lower() if len(name) == 1 else name + '0'} or {name}_1 (shows as {name}₁).")


def _wordlike(name: str) -> bool:
    """`Obviously`, `here`: a word of prose, not a variable (variables are short: x, v₁, ε)."""
    from .symbols import GREEK_WORDS

    return len(name) >= 3 and name.isalpha() and name.isascii() and name not in GREEK_WORDS


def _prepare(src: str) -> str:
    """Text-level spellings: a final full stop, s.t., if and only if."""
    src = src.rstrip()
    if src.endswith(".") and not src.endswith(".."):
        src = src[:-1]
    src = re.sub(r"(?<![\w.])s\.t\.?(?![\w])", " such that ", src)
    return re.sub(r"\bif and only if\b", " iff ", src)


_SENTENCE_WORDS = {"whenever", "if", "then", "for", "there", "is", "are", "such", "so", "that", "with", "where", "iff",
                   "implies", "not", "and", "or", "every", "each", "any", "all", "exists", "no"}


def _spoken(toks: list[Token]) -> list[Token]:
    """Merge spoken phrases into grammar tokens, and spread `v₁, v₂ are independent`."""
    toks = [Token(t.kind, t.text.lower(), t.col) if t.kind == "name" and len(t.text) > 1 and t.text[0].isupper()
            and t.text.lower() in _SENTENCE_WORDS else t for t in toks]  # If …, There is …, For every …
    out: list[Token] = []
    i = 0
    closing = 0
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        words = [x.text.lower() for x in toks[i:i + 6]]
        for phrase in (["it", "is", "not", "true", "that"], ["it", "is", "not", "the", "case", "that"]):
            if words[:len(phrase)] == phrase:  # it is not true that P = not (P), up to the end
                out += [Token("name", "not", t.col), Token("op", "(", t.col)]
                closing += 1
                i += len(phrase)
                break
        else:
            phrase = None
        if phrase:
            continue
        if t.kind == "end" and closing:
            out += [Token("op", ")", t.col)] * closing
            closing = 0
        if t.kind == "name" and t.text in _QUANT_AFTER and nxt and nxt.text in _QUANT_AFTER[t.text]:
            if t.text == "there" and i + 2 < len(toks) and toks[i + 2].text == "no":  # there is no x … = not ∃ x …
                out += [Token("name", "not", t.col), Token("name", "some", t.col)]
                i += 3
                continue
            out.append(Token("name", "all" if t.text == "for" else "some", t.col))
            i += 2
            continue
        if t.kind == "name" and t.text in ("such", "so") and nxt and nxt.text == "that":
            out.append(Token("op", ":", t.col))
            i += 2
            continue
        if t.kind == "name" and t.text == "not" and nxt and nxt.text == "in" and out and out[-1].kind != "op":
            out.append(Token("name", "notin", t.col))
            i += 2
            continue
        if t.kind == "name" and t.text in _SAME:
            kind, text = _SAME[t.text]
            out.append(Token(kind, text, t.col))
            i += 1
            continue
        if t.kind == "name" and t.text == "are":
            i = _are(out, toks, i)
            continue
        out.append(t)
        i += 1
    return out


def _are(out: list[Token], toks: list[Token], i: int) -> int:
    """`u, v and w are ADJ`: take the names back off `out`, push the spread-out form."""
    names: list[Token] = []
    while out and out[-1].kind == "name" and out[-1].text not in KEYWORDS:
        names.insert(0, out.pop())
        if out and (out[-1].text == "," or out[-1].text == "and") and len(out) > 1 and out[-2].kind == "name":
            out.pop()
            continue
        break
    col = toks[i].col
    if not names:
        raise QedSyntaxError("`are` needs the names before it, as in: v₁, v₂ are independent", col)
    j = i + 1
    neg = j < len(toks) and toks[j].text == "not"
    j += neg
    if j < len(toks) and toks[j].text == "linearly":
        j += 1
    word = toks[j].text if j < len(toks) else ""
    T = lambda kind, text: Token(kind, text, col)  # noqa: E731
    seq: list[Token] = []
    if word in ("independent", "dependent"):
        if neg != (word == "dependent"):
            seq.append(T("name", "not"))
        seq += [T("name", "independent"), T("op", "[")]
        for k, n in enumerate(names):
            seq += ([T("op", ",")] if k else []) + [n]
        seq.append(T("op", "]"))
    elif word in ("equal", "distinct", "different"):
        same = (word == "equal") != neg  # "not equal" means distinct, "not distinct" means equal
        if neg and len(names) > 2:
            raise QedSyntaxError(f"`are not {word}` with {len(names)} names is ambiguous: say which ones, e.g. "
                                 f"{names[0].text} ≠ {names[1].text}", col)
        pairs = list(zip(names, names[1:])) if same else [(a, b) for k, a in enumerate(names) for b in names[k + 1:]]
        seq.append(T("op", "("))
        for k, (a, b) in enumerate(pairs):
            seq += ([T("name", "and")] if k else []) + [a, T("op", "==" if same else "!="), b]
        seq.append(T("op", ")"))
    elif word in ADJ_CALL or word in ADJ_ZERO:
        seq.append(T("op", "("))
        for k, n in enumerate(names):
            seq += ([T("name", "and")] if k else []) + [n, T("name", "is")] + ([T("name", "not")] if neg else []) + [T("name", word)]
        seq.append(T("op", ")"))
    else:
        raise QedSyntaxError(f"I don't know `are {word}`. Try: independent, dependent, distinct, equal, "
                             "even, odd, positive, nonzero …", col)
    out += seq
    return j + 1


class ExprParser:
    def __init__(self, src: str):
        self.src = src
        self.toks = _spoken(tokenize(_prepare(src)))
        self.i = 0
        self.no_juxt = 0  # inside a binder's domain, `ℝ t` is not a product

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

    def ident(self, allow_reserved: bool = False) -> str:
        t = self.peek()
        if t.kind == "name" and t.text in RESERVED and not (allow_reserved and len(t.text) == 1 and t.text.isascii()):
            raise QedSyntaxError(reserved_message(t.text), t.col)
        if t.kind != "name" or t.text in KEYWORDS:
            raise QedSyntaxError(f"expected a name, found {t.text!r}", t.col)
        return self.next().text

    # ── grammar ──
    def parse(self) -> A.Expr:
        e = self.postfix_binder(self.expr(0))
        if not self.done():
            t = self.peek()
            raise QedSyntaxError(f"unexpected {t.text!r}", t.col)
        return e

    def postfix_binder(self, e: A.Expr) -> A.Expr:
        """`a ⊕ e = a for every a ∈ ℝ`: a quantifier written after its statement."""
        if self.at("all"):
            self.next()
            return A.Binder("all", self.groups(), e)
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
            if t.text == "whenever" and INFIX["=>"] > min_bp:  # Q whenever P  =  P ⇒ Q
                self.next()
                left = A.BinOp("=>", self.expr(INFIX["=>"] - 1), left)
                continue
            if t.text == "is" and 50 > min_bp:  # n is even, x is positive, n is divisible by 3
                self.next()
                neg = self.at("not")
                if neg:
                    self.next()
                left = self.adjective(left, t.col)
                left = A.UnOp("not", left) if neg else left
                continue
            bp = INFIX.get(t.text)
            if bp is None and JUXT_BP > min_bp and self.juxtaposed(left):  # 2k, s v₁, 3(x + 1)
                left = A.BinOp("*", left, self.expr(JUXT_BP))
                continue
            if bp is None or bp <= min_bp:
                break
            self.next()
            op = CANON.get(t.text, t.text)
            if op == "^":
                left = self.power(left)
                continue
            if op in CHAINABLE:
                right = self.expr(bp)
                if op in ("in", "notin") and (self.at("..") or self.at("..<")):  # i ∈ 1..n
                    inclusive = self.next().text == ".."
                    right = A.Range(right, self.expr(INFIX["+"]), inclusive)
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

    def juxtaposed(self, left: A.Expr) -> bool:
        """Does the next token multiply `left` just by standing next to it?"""
        if isinstance(left, A.Postfix) and left.op == "inv" and self.peek().text == "(":
            return True  # f⁻¹(B): a preimage, even inside a binder's domain
        if self.no_juxt:
            return False
        t = self.peek()
        if isinstance(left, A.Name) and (left.id in RESERVED and left.id != "C" or left.id in KEYWORDS):
            return False  # ℝ t is a binder's domain and a statement, not a product (C A is: C is often a matrix or set)
        if t.kind == "raw":
            return True
        if t.kind == "name":
            if t.text in KEYWORDS or t.text in INFIX or t.text in ("T", "linearly"):
                return False
            if _wordlike(t.text) and t.text not in PREFIX_FUNS or isinstance(left, A.Name) and _wordlike(left.id):
                raise QedSyntaxError(f"`{getattr(left, 'id', '…')} {t.text}` reads as words, not mathematics", t.col)
            return True
        if t.text == "[":  # x₁[1, 1], B [t; t]: a number or matrix times a vector or matrix
            return True
        if t.text != "(" or self.peek(1).text == "mod":  # a ≡ b (mod n) is not a product
            return False
        return not (isinstance(left, A.Name) and t.col == self.toks[self.i - 1].col + len(left.id))

    def adjective(self, left: A.Expr, col: int) -> A.Expr:
        """What can follow `is`: even, positive, divisible by 3, a subset of B, at least 2 …"""
        w = self.peek().text
        w2 = self.peek(1).text
        if w in ADJ_CALL:
            self.next()
            return A.Call(w, [left])
        if w == "non" and self.peek(1).text == "-" and self.peek(2).text in ("negative", "positive", "zero"):
            self.i += 3
            return A.BinOp({"negative": ">=", "positive": "<=", "zero": "!="}[self.toks[self.i - 1].text], left, A.Num("0"))
        if w in ADJ_ZERO:
            self.next()
            return A.BinOp(ADJ_ZERO[w], left, A.Num("0"))
        if (w, w2) in ADJ_THAN:
            self.i += 2
            return A.BinOp(ADJ_THAN[(w, w2)], left, self.expr(50))
        if w == "divisible" and w2 == "by":
            self.i += 2
            return A.BinOp("dvd", self.expr(50), left)
        if w in ("a", "an") and w2 in ("multiple", "sub", "element") and self.peek(2).text == "of":
            self.i += 3  # (`subset` already reads as sub)
            right = self.expr(50)
            return {"multiple": A.BinOp("dvd", right, left), "sub": A.BinOp("sub", left, right),
                    "element": A.BinOp("in", left, right)}[w2]
        if w == "in":
            self.next()
            return A.BinOp("in", left, self.expr(50))
        raise QedSyntaxError(f"I don't know `is {w}`. After `is` you can write: {', '.join(ADJ_WORDS)}", col)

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
        if self.at("compl"):
            self.next()
            return A.Postfix("compl", base)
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
        if t.text == "if":  # if P then Q
            cond = self.postfix_binder(self.expr(0))
            if self.at(","):
                self.next()
            self.expect("then")
            return A.BinOp("=>", cond, self.postfix_binder(self.expr(INFIX["=>"] - 1)))
        if t.text == "|":  # |x|
            inner = self.expr(0)
            self.expect("|")
            return A.Call("abs", [inner])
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
        return t.text in ("(", "[", "{", "-", "|")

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
        save = self.i  # {f(x) | x ∈ A}: the values of an expression
        try:
            body = self.expr(0)
            if self.at("|") and self.peek(1).kind == "name" and self.peek(2).text == "in":
                self.next()
                var = self.ident()
                self.expect("in")
                domain = self.expr(INFIX["in"])
                self.expect("}")
                return A.SetImage(body, var, domain)
        except QedSyntaxError:
            pass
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
        k = self.i + (1 if self.peek().text in ("a", "an") else 0)
        if k + 1 < len(self.toks) and self.toks[k].text == "prime" and self.toks[k + 1].kind == "name" \
                and self.toks[k + 1].text not in KEYWORDS:  # there is a prime p with …  /  for every prime p, …
            self.i = k + 1
            names = [self.ident()]
            while self.at(",") and self.i + 2 < len(self.toks) and self.toks[self.i + 1].kind == "name" \
                    and self.toks[self.i + 2].text in (",", ":", "with", "where"):  # primes p, q with …
                self.next()
                names.append(self.ident())
            if self.at(":") or self.at(",") or self.peek().text in ("with", "where"):
                self.next()
            body = self.postfix_binder(self.expr(0))
            primes = [A.Call("prime", [A.Name(n)]) for n in names]
            cond = primes[0]
            for c in primes[1:]:
                cond = A.BinOp("and", cond, c)
            return A.Binder(quant, [A.BinderGroup(names, A.Name("ℕ"))],
                            A.BinOp("and" if quant == "some" else "=>", cond, body))
        groups = self.groups()
        if self.at(":") or self.at(",") or self.peek().text in ("with", "where"):
            self.next()
        elif not (self.at("all") or self.at("some") or self.starts_operand() or self.at("if") or self.at("not")):
            t = self.peek()
            got = repr(t.text) if t.kind != "end" else "the end of the line"
            raise QedSyntaxError(f"after the quantifier write : or such that, then the statement (found {got})", t.col)
        return A.Binder(quant, groups, self.postfix_binder(self.expr(0)))

    def groups(self) -> list[A.BinderGroup]:
        """x, y ∈ ℝ  |  ε > 0 (first group only)  |  several groups split by commas."""
        groups: list[A.BinderGroup] = []
        while True:
            names = [self.ident(allow_reserved=True)]  # ∃ N ∈ ℕ: a bound N is a variable
            while not (self.at("in") or (not groups and self.peek().text in PRED_OPS)):
                if self.at(","):
                    self.next()
                names.append(self.ident(allow_reserved=True))
            if self.at("in"):
                self.next()
                self.no_juxt += 1
                try:
                    domain = self.expr(INFIX["=>"] - 1)  # allow R -> R as a domain
                    if self.at("..") or self.at("..<"):  # all i in 1..n
                        inclusive = self.next().text == ".."
                        domain = A.Range(domain, self.expr(INFIX["=>"] - 1), inclusive)
                finally:
                    self.no_juxt -= 1
                groups.append(A.BinderGroup(names, domain))
            else:  # ∀ ε > 0
                op = CANON.get(self.next().text, self.toks[self.i - 1].text)
                self.no_juxt += 1
                try:
                    groups.append(A.BinderGroup(names, None, (op, self.expr(50))))
                finally:
                    self.no_juxt -= 1
            if self.at(",") and self.group_ahead():
                self.next()
                continue
            return groups

    def group_ahead(self) -> bool:
        """After a comma: another `y ∈ S` group (True), or the statement (False)?"""
        k = self.i + 1
        seen = False
        while k < len(self.toks):
            t = self.toks[k]
            if t.kind == "name" and t.text not in KEYWORDS:
                seen = True
            elif t.text == "," and seen:
                pass
            elif t.text == "in" and seen:
                return True
            else:
                return False
            k += 1
        return False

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
        # as on paper, ∑ takes the product after it: ∑ᵢ (2i + 1) = (n + 1)² is a sum equal to (n + 1)²
        return A.Sum(var, lo, hi, inclusive, self.expr(INFIX["+"]))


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
    from . import paper  # proofs written as on paper: Claim. … Proof. … ∎

    items: list[A.Line] = []
    claim: A.Claim | None = None
    broken = False  # a claim whose statement didn't parse: skip its proof quietly
    building: paper.PaperBuilder | None = None
    for lineno, raw, code, extra in _logical_lines(text):
        indented = code[0].isspace()
        body = code.strip()
        if building is not None:
            if not indented and (paper.HEADER.match(body) or body.startswith(("define ", "claim ", "let "))):
                items += building.finish()  # a new top-level item ends a proof that forgot its ∎
                building = None
            elif building.add(lineno, raw, code):
                continue
            else:
                items += building.finish()
                building = None
                continue
        if not indented and claim is None:
            m = paper.HEADER.match(body)
            if m:
                building = paper.PaperBuilder(lineno, raw, m)
                continue
            if body.startswith("define "):
                try:
                    items.append(paper.parse_define(lineno, raw, body))
                except QedSyntaxError as e:
                    items.append(A.Problem(lineno, raw, e.message, e.col))
                continue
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
    if building is not None:
        items += building.finish()
    return items


def parse_top(lineno: int, body: str, raw: str) -> A.Line:
    if body == "qed":
        raise QedSyntaxError("qed without an open claim")
    if body.startswith("lean:"):
        return A.RawCommand(lineno, raw, raw.strip()[5:].strip())  # from raw: # is Lean's here (#check, #eval)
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
