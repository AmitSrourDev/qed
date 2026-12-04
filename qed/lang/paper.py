"""Proofs written as on paper.

    define a ⊕ b = |a + b| for a, b ∈ ℝ

    Claim. There is no e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.
    Proof.
      Suppose, for contradiction, there is e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.  (*)
      In particular, (−1) ⊕ e = −1.                                    by (*)
      But (−1) ⊕ e = |−1 + e| ≥ 0.
      Contradiction.
    ∎

A proof is a list of sentences, one per line. A sentence starts with an opener (Let,
Suppose, Take, Then, There is, Contradiction, …), may end with a label (*) that later
sentences cite, and may give its reason (by (*), since |x| ≥ 0). Each opener has one
meaning, and one Lean translation (qed/engine/paper.py). The grammar lives here.
"""

from __future__ import annotations

import re

from . import ast as A
from .lexer import QedSyntaxError, canonical_name
from .parser import KEYWORDS, ExprParser, parse_expr

HEADER = re.compile(r"^(Claim|Theorem|Lemma|Proposition|Corollary|Exercise|Example)\b\s*"
                    r"(\d+|\([^)]*\))?\s*[.:]\s*(.*)$")
PROOF = re.compile(r"^Proof\b\s*[.:]?\s*(.*)$")
END = {"∎", "□", "■", "qed", "QED", "Q.E.D.", "q.e.d."}
DEFINE = re.compile(r"^define\s+(.+?)\s*(?::=|==|=)\s*(.+)$")
OP_NAMES = {"⊕": "oplus", "⊗": "otimes", "⊙": "odot", "⋆": "star_op", "∘": "circ", "△": "triangle"}

LABEL = r"\*{1,3}|★|†|‡|\d+|[A-Z][A-Za-z]*[\d₀-₉]*'*"  # (H2) is drawn (H₂) in the editor: the same label
_SUB_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def label_text(label: str) -> str:
    """One spelling per label: (H₂) and (H2) are the same."""
    return label.translate(_SUB_DIGITS)
_LABEL_END = re.compile(rf"\s+\(({LABEL})\)\s*\.?\s*$")
_REASON_AT = re.compile(r"(?:,\s*|\s+)(by|since|because)\s+")
_LABEL_REF = re.compile(rf"^\(({LABEL})\)(?:\s+with\s+(.+))?$")

# Openers whose sentence may own an indented block (its proof, or one case).
BLOCK_KINDS = {"block", "case", "otherwise", "base", "step"}
SECTION_KINDS = {"case", "otherwise", "base", "step"}  # without indentation they take the lines after them

OPENERS_HELP = ("Let …, Suppose …, Suppose, for contradiction, …, Take x = …, Then …, So …, Hence …, "
                "In particular …, There is … with …, By (*), …, Since …, …, Contradiction., We show …, "
                "It suffices to show …, First, …, Case …:, Otherwise:, Similarly, …, By induction on n., "
                "By strong induction on n., Base case:, Induction step:, We prove the contrapositive: …, "
                "That is, …, Done.")


def label_name(label: str) -> str:
    """A label as a Lean name, in its own namespace so (H) never clashes with a subgroup H:
    (*) → L_star, (**) → L_star2, (1) → L_1, (H) → L_H."""
    if set(label) == {"*"}:
        return "L_star" + (str(len(label)) if len(label) > 1 else "")
    if label in ("★", "†", "‡"):
        return {"★": "L_bigstar", "†": "L_dagger", "‡": "L_ddagger"}[label]
    return f"L_{label}"


def cite_of(name: str) -> str | None:
    """A Lean name back to how a sentence cites it (label_name reversed): L_H → (H), l7 → line 7."""
    if re.fullmatch(r"\(.+\)|line \d+", name):  # already as a sentence says it
        return name
    back = {"L_bigstar": "★", "L_dagger": "†", "L_ddagger": "‡"}
    if name in back:
        return f"({back[name]})"
    m = re.fullmatch(r"L_star(\d*)", name)
    if m:
        return "(" + "*" * (int(m.group(1)) if m.group(1) else 1) + ")"
    if name.startswith("L_"):
        return f"({name[2:]})"
    m = re.fullmatch(r"l(\d+)", name)
    return f"line {m.group(1)}" if m else None


def _depth_at(text: str, pos: int) -> int:
    depth = 0
    for ch in text[:pos]:
        depth += ch in "([{"
        depth -= ch in ")]}"
    return depth


def _strip_period(text: str) -> str:
    text = text.rstrip()
    return text[:-1].rstrip() if text.endswith(".") and not text.endswith("..") else text


# ── reasons ──────────────────────────────────────────────────────────────────

# Reasons in plain words → the library facts they name.
PLAIN_FACTS = {
    "triangle inequality": ["abs_add_le"], "distributive law": ["mul_add", "add_mul", "smul_add", "add_smul"],
    "distributivity": ["mul_add", "add_mul", "smul_add", "add_smul"],
    "linearity": ["map_add", "map_sub", "map_smul", "map_neg", "map_zero"],
    "commutativity": ["mul_comm", "add_comm"], "associativity": ["mul_assoc", "add_assoc"],
    "archimedean property": ["exists_nat_gt"], "squares are nonnegative": ["sq_nonneg"],
    "a square is nonnegative": ["sq_nonneg"], "transitivity": ["le_trans", "lt_of_lt_of_le", "dvd_trans"],
    "definition of absolute value": ["abs_of_nonneg", "abs_of_neg"],
    "uniqueness of inverses": ["inv_eq_of_mul_eq_one_right", "eq_inv_of_mul_eq_one_left"],
}


def parse_reason(word: str, tail: str) -> A.Reason | None:
    """`by (*), (1) and abs_nonneg(x)` / `since |x| ≥ 0`, or None if the tail isn't a reason
    (so `n is divisible by 3` keeps its `by`)."""
    tail = _strip_period(tail.strip())
    if not tail:
        return None
    r = A.Reason(f"{word} {tail}")
    if word in ("since", "because"):
        try:
            r.since.append(parse_expr(tail))
        except QedSyntaxError:
            return None
        return r
    parts = [p.strip() for p in _split_top(_protect_with(tail)) if p.strip()]
    for part in parts:
        part = part.replace("\x00", ", ")
        m = _LABEL_REF.match(part)
        if m:
            bindings = []
            for b in re.split(r",\s*|\s+and\s+", m.group(2) or ""):
                if not b.strip():
                    continue
                name, eq, val = b.partition("=")
                if not eq:
                    return None
                try:
                    bindings.append((canonical_name(name.strip()), parse_expr(val)))
                except QedSyntaxError:
                    return None
            r.refs.append((label_text(m.group(1)), bindings))
            continue
        plain = PLAIN_FACTS.get(re.sub(r"^the\s+", "", part.lower()).rstrip("."))
        if plain:  # by the triangle inequality, by linearity, …
            r.terms += [parse_expr(name) for name in plain]
            r.plain.append((part, plain))
            continue
        m = re.match(r"^(?:the\s+)?(?:definition|def\.?)(?:\s+of\s+(.+))?$", part, re.I)
        if m:
            r.definitions.append((m.group(1) or "").strip())
            continue
        if re.match(r"^(?:the\s+)?(?:assumptions?|hypothes[ie]s|givens?|algebra|arithmetic|computation|"
                    r"calculation|simplifying|expanding|the above)$", part, re.I):
            continue
        if re.match(r"^(?:the\s+)?induction hypothesis$|^IH$", part, re.I):
            r.refs.append(("IH", []))
            continue
        if re.match(r"^(?:the|this)\s+case(?:\s+assumption)?$", part, re.I):
            r.refs.append(("the case", []))  # the assumption of the case we are in
            continue
        m = re.match(r"^line\s+(\d+)$", part, re.I)
        if m:
            r.refs.append((f"line {m.group(1)}", []))
            continue
        if re.match(r"^[A-Za-z][\w.']*(?:\(.*\))?$", part) and ("_" in part or "." in part.split("(")[0]
                                                                or part.endswith(")")):  # e3(a, b): an earlier claim
            try:
                r.terms.append(parse_expr(part))  # a library fact: abs_nonneg(x), Finset.sum_range_succ
            except QedSyntaxError:
                return None
            continue
        return None
    return r


def _split_top(text: str) -> list[str]:
    """Split a reason at commas and `and`, but not inside brackets: mul_comm(a, b)."""
    parts, depth, buf, i = [], 0, "", 0
    while i < len(text):
        ch = text[i]
        depth += ch in "([{"
        depth -= ch in ")]}"
        if depth == 0 and ch == ",":
            parts.append(buf)
            buf, i = "", i + 1
            continue
        m = re.match(r"\s+and\s+", text[i:])
        if depth == 0 and m:
            parts.append(buf)
            buf, i = "", i + m.end()
            continue
        buf += ch
        i += 1
    return parts + [buf]


def _protect_with(tail: str) -> str:
    """Keep `(1) with a = 1, b = 2` together when splitting a reason at commas."""
    out, in_with = [], False
    for piece in re.split(r"(,\s*)", tail):
        if re.search(r"\bwith\b", piece):
            in_with = True
        if in_with and re.fullmatch(r",\s*", piece):
            out.append("\x00")
            continue
        if re.match(r"\s*\(", piece):
            in_with = False
        out.append(piece)
    return "".join(out)


def split_reason(text: str) -> tuple[str, A.Reason | None]:
    """`P by (*)` → (P, reason). The reason is the last top-level by/since that reads as one."""
    for m in reversed(list(_REASON_AT.finditer(text))):
        if _depth_at(text, m.start()) != 0:
            continue
        r = parse_reason(m.group(1), text[m.end():])
        if r is not None:
            return text[: m.start()].rstrip().rstrip(","), r
    return text, None


def split_label(text: str) -> tuple[str, str | None]:
    m = _LABEL_END.search(text)
    if m:
        return text[: m.start()].rstrip(), label_text(m.group(1))
    return text, None


def _leading_reason(head: str) -> tuple[str, A.Reason | None]:
    """`By (*), P` / `Since x > 0, P` → (P, reason)."""
    m = re.match(r"^(by|from|using|since|because|as)\s+", head, re.I)
    if not m:
        return head, None
    word = {"from": "by", "using": "by", "as": "since"}.get(m.group(1).lower(), m.group(1).lower())
    rest = head[m.end():]
    for c in [i for i, ch in enumerate(rest) if ch == "," and _depth_at(rest, i) == 0]:
        r = parse_reason(word, rest[:c])
        body = rest[c + 1:].strip()
        if r is not None and body:
            return re.sub(r"^(?:we (?:get|have|obtain)|it follows that)\s+", "", body, flags=re.I), r
    return head, None


# ── sentences ────────────────────────────────────────────────────────────────

_SPLIT_BINDER = re.compile(r"\s+(?:with|such that|so that|where|satisfying)\s+|\s*:\s+")


def _names_domain(src: str) -> tuple[list[str], A.Expr | None]:
    """`k, l ∈ ℤ` / `k` → (names, domain)."""
    m = re.search(r"\s*(?:∈|\bin\b)\s*", src)
    left, dom = (src[: m.start()], src[m.end():]) if m else (src, "")
    names = [canonical_name(n) for n in re.split(r"[\s,]+", left.strip()) if n and n != "and"]
    for n in names:
        if not re.fullmatch(r"[A-Za-z_\u0391-\u03a9\u03b1-\u03c9][\w']*", n) or n in KEYWORDS:
            raise QedSyntaxError(f"{n!r} is not a name")
    return names, (parse_expr(dom) if dom.strip() else None)


_KINDS_OF_NUMBER = {"real number": "ℝ", "integer": "ℤ", "natural number": "ℕ", "rational number": "ℚ",
                    "complex number": "ℂ", "real": "ℝ"}


def _say_numbers(src: str) -> str:
    """`a, b be real numbers` → `a, b ∈ ℝ`."""
    return re.sub(r"^(.+?)\s+be\s+(?:an?\s+)?(real numbers?|integers?|natural numbers?|rational numbers?|"
                  r"complex numbers?|reals)\b",
                  lambda m: f"{m.group(1)} ∈ {_KINDS_OF_NUMBER[m.group(2).rstrip('s')]}", src.strip(), flags=re.I)


def _binders(src: str) -> tuple[list[A.BinderGroup], A.Expr | None]:
    """`s, t ∈ ℝ with s·v₁ + t·v₂ = 0` / `ε > 0` / `a, b be real numbers` → (groups, condition)."""
    p = ExprParser(_say_numbers(src))
    groups = p.groups()
    cond = None
    if not p.done():
        if p.at(":") or p.at(",") or p.peek().text in ("with", "where", "and"):
            p.next()
        cond = p.postfix_binder(p.expr(0))
        if not p.done():
            raise QedSyntaxError(f"unexpected {p.peek().text!r}", p.peek().col)
    return groups, cond


def parse_sentence(lineno: int, raw: str) -> A.Sentence:
    """One line of a proof → a Sentence (or QedSyntaxError saying what's wrong)."""
    indent = len(raw) - len(raw.lstrip())
    body = raw.strip()
    body = re.sub(r"^(?:[-•·*]\s+)", "", body)
    s = A.Sentence(lineno, raw, "fact", indent)
    if body in ("…", "...", "…."):
        s.kind = "gap"
        return s
    if len(body) > 1 and body.startswith("`") and body.endswith("`"):
        s.kind, s.args["lean"] = "raw", body[1:-1]
        return s
    m = re.match(r"^(?:this|which)\s+contradicts\s+(.+?)\.?$", body, re.I)
    if m:  # This contradicts (*).
        s.kind, s.reason = "contradiction", parse_reason("by", m.group(1))
        return s
    if re.match(r"^(?:similarly|by symmetry|the (?:other )?case is similar|the same argument works(?: here)?)\.?$",
                body, re.I):
        s.kind = "similarly"  # a whole case: the same steps as the case before
        return s
    m = re.match(r"^(?:we (?:will |now )?(?:prove|show|use) (?:the )?contrapositive|we argue by contraposition|"
                 r"by contraposition|by the contrapositive|contrapositively)\s*(?:[:,.]\s*(?:that\s+|namely\s*,?\s*)?"
                 r"(.*?))?\.?$", body, re.I)
    if m:  # We prove the contrapositive: if x ≥ 1 then 3x ≠ 3.
        s.kind, s.args["prop"] = "contrapositive", None
        rest_ = (m.group(1) or "").strip()
        if re.match(r"^(?:suppose|assume|let)\b", rest_, re.I):
            s.then = parse_sentence(lineno, " " * indent + rest_)
        elif rest_:
            s.args["prop"] = parse_expr(_strip_period(rest_))
        return s
    # compound: Suppose x > 3, then 2x > 6.  (the label and reason, if any, belong to the Then)
    m = re.match(r"^((?:suppose|assume)\s+.+?)\s*[,.]\s+(then\s+.+)$", body, re.I)
    if m:
        first = parse_sentence(lineno, " " * indent + m.group(1))
        first.then, first.text = parse_sentence(lineno, " " * indent + m.group(2)), raw
        return first
    head = _strip_period(body)
    without, label = split_label(head)
    if label and not re.search(r"(?:^|\s)(?:by|since|because|and)$|,$", without):  # `by (*)`, `(1) and (2)`: reasons
        head, s.label = without, label
    head, s.reason = split_reason(head)
    head = _strip_period(head)
    if s.label is None:
        head, s.label = split_label(head)
        head = _strip_period(head)
    low = head.lower()

    # compound: Let k ∈ ℕ and suppose P
    m = re.match(r"^(let\s+.+?)\s*,?\s+and\s+((?:suppose|assume)\s+.+)$", head, re.I)
    if m:
        first = parse_sentence(lineno, " " * indent + m.group(1))
        second = parse_sentence(lineno, " " * indent + m.group(2) + (f" ({s.label})" if s.label else ""))
        first.then, first.text = second, raw
        return first

    def rest(pattern: str) -> str | None:
        mm = re.match(pattern, head, re.I)
        return head[mm.end():].strip() if mm else None

    if (r := rest(r"^(?:by|we (?:proceed|argue|use) by|we use)\s+(?:strong|complete)\s+induction\s+on\s+")) is not None:
        s.kind, s.args["var"], s.args["strong"] = "induction", canonical_name(r.split()[0].rstrip(".,:")), True
        return s
    if (r := rest(r"^(?:by|we (?:proceed|argue|use) by|we use)\s+induction\s+on\s+")) is not None:
        s.kind, s.args["var"] = "induction", canonical_name(r.split()[0].rstrip(".,:"))
        return s
    if (r := rest(r"^(?:base case|base step|basis|the base case)\s*[:,]?\s*")) is not None:
        s.kind = "base"
        _section_text(s, r + (f"  ({s.label})" if s.label and r.strip() else ""))
        s.label = None if r.strip() else s.label  # the label belongs to the sentence after the colon
        return s
    if (r := rest(r"^(?:induction step|inductive step|the induction step)\s*[:,]?\s*")) is not None:
        s.kind = "step"
        _section_text(s, r + (f"  ({s.label})" if s.label and r.strip() else ""))
        s.label = None if r.strip() else s.label
        return s
    if re.match(r"^(?:otherwise|else|in the other case)\s*[:,]?$", head, re.I):
        s.kind = "otherwise"
        return s
    if (r := rest(r"^case\s*(?:\d+)?\s*[:.]?\s*")) is not None:
        s.kind, s.args["prop"] = "case", parse_expr(r.rstrip(":").strip())
        return s
    if re.match(r"^(?:suppose|assume)\s+not$", head, re.I):
        s.kind, s.args["prop"] = "contra", None
        return s
    if (r := rest(r"^(?:suppose|assume)\s*,?\s*(?:for (?:a |the sake of )?contradiction|to the contrary|"
                  r"by contradiction|towards a contradiction)\s*,?\s*(?:that\s+)?")) is not None:
        s.kind, s.args["prop"] = "contra", parse_expr(r)
        return s
    if (r := rest(r"^(?:suppose|assume)\s+(?:that\s+)?")) is not None:
        s.kind, s.args["prop"] = "suppose", parse_expr(r)
        return s
    if (r := rest(r"^(?:let|take|choose|pick|set|put|define)\s+")) is not None:
        m = re.match(r"^([A-Za-z_Α-Ωα-ω][\w']*)\s*(?::=|==|=)\s*(.+)$", r)
        if m and m.group(2).strip().rstrip(". ") in ("…", "...", ""):  # Take m = … : a choice still to make
            s.kind, s.args["choose"] = "gap", canonical_name(m.group(1))
            return s
        many = re.split(r"\s*,\s*(?=[A-Za-z_\u0391-\u03c9][\w']*\s*=)|\s+and\s+(?=[A-Za-z_\u0391-\u03c9][\w']*\s*=)", r)
        if len(many) > 1 and all(re.match(r"^[A-Za-z_\u0391-\u03c9][\w']*\s*=[^=]", x) for x in many):
            s.kind = "take"  # Take a = 1 and b = 2.
            s.args["pairs"] = [(canonical_name(x.split("=", 1)[0].strip()), parse_expr(x.split("=", 1)[1])) for x in many]
            s.args["name"], s.args["value"] = s.args["pairs"][0]
            return s
        if m and not re.match(r"^=", m.group(2)):
            s.kind, s.args["name"], s.args["value"] = "take", canonical_name(m.group(1)), parse_expr(m.group(2))
            if low.startswith(("let", "set", "put", "define")):
                s.kind = "define"  # Let m = n! + 1: a new name and its equation, never a choice of witness
            return s
        if low.startswith(("choose", "pick", "take")) and _SPLIT_BINDER.search(r):
            return _obtain(s, r)  # Choose N ∈ ℕ with N > 1/ε, by …
        s.kind = "let"
        s.args["groups"], s.args["cond"] = _binders(r)
        return s
    if (r := rest(r"^(?:(?:so|then|hence|thus|therefore|now|but|and)\s*,?\s+)?there\s+(?:is|are|exists?)\s+")) is not None:
        return _obtain(s, r)
    if re.match(r"^(?:this is a |a |which is a |this gives a |we get a |that is a |hence a |so a )?contradiction$|"
                r"^(?:this is |which is )?(?:impossible|absurd)$", head, re.I):
        s.kind = "contradiction"
        return s
    if (r := rest(r"^(?:this|which)\s+contradicts\s+")) is not None:
        s.kind = "contradiction"
        s.reason = parse_reason("by", r) or s.reason
        return s
    if (r := rest(r"^it (?:suffices|is enough) to (?:show|prove)(?: that)?\s+")) is not None:
        s.kind, s.args["prop"] = "suffices", parse_expr(r)
        return s
    if (r := rest(r"^(?:we (?:must |need to |want to |will |now |still )?(?:show|prove)|it remains to (?:show|prove)|"
                  r"to (?:show|prove)|we claim)(?: that)?\s+")) is not None:
        s.kind, s.args["prop"] = "show", parse_expr(r)
        return s
    if re.match(r"^(?:done|we are done|this (?:proves|completes|finishes) the (?:claim|proof|theorem|lemma)|"
                r"as (?:required|claimed|desired|wanted)|which (?:proves|is) (?:the claim|what we wanted))$", head, re.I):
        s.kind = "done"
        return s
    if (r := rest(r"^(?:that is|i\.e\.|in other words|equivalently)\s*,?\s*")) is not None:
        s.kind, s.args["prop"] = "that_is", parse_expr(r)
        return s
    if (r := rest(r"^(?:first|second|third|next|finally|claim)\s*[,:]\s*")) is not None:
        s.kind, s.args["prop"] = "block", parse_expr(r)
        s.args["opener"] = head.split(",")[0].split(":")[0].strip().capitalize()
        return s
    head2, lead = _leading_reason(head)
    if lead is not None:
        s.reason, head = lead, head2
    r = rest(r"^(?:in particular|similarly|then|so|hence|thus|therefore|consequently|now|also|clearly|but|and|note that|"
             r"we have|we get|we obtain|it follows that|this gives|this means|which means|so we get|which gives|"
             r"that gives|this shows|we see that)\s*,?\s*(?:that\s+)?")
    mo = re.match(r"^(in particular|similarly|then|so|hence|thus|therefore|also|but|now|clearly)\b", head, re.I)
    s.args["opener"] = mo.group(1).capitalize() if mo else None
    try:
        s.args["prop"] = parse_expr(head if r is None else r)
    except QedSyntaxError as e:
        if r is None and head.strip() and not re.match(r"^[^A-Za-z]", head) \
                and head.split()[0].lower() not in ("if", "for", "there"):
            raise QedSyntaxError(f"I can't read this sentence. A sentence starts with one of: {OPENERS_HELP}") from e
        raise
    if re.match(r"^in particular", head, re.I):
        s.args["particular"] = True
    return s


def _obtain(s: A.Sentence, r: str) -> A.Sentence:
    """There is k ∈ ℤ with n = 2k."""
    m = _SPLIT_BINDER.search(r)
    if not m:
        raise QedSyntaxError("write it as:  There is k ∈ ℤ with n = 2k")
    s.kind = "obtain"
    pm = re.match(r"^(?:an?\s+)?primes?\s+(.+)$", r[: m.start()].strip(), re.I)
    if pm:  # There is a prime p with p ∣ n.
        s.args["names"] = [canonical_name(x.strip()) for x in re.split(r"\s*,\s*|\s+and\s+", pm.group(1))]
        s.args["domain"] = A.Name("ℕ")
        prop = parse_expr(r[m.end():])
        for n in reversed(s.args["names"]):
            prop = A.BinOp("and", A.Call("prime", [A.Name(n)]), prop)
        s.args["prop"] = prop
        return s
    s.args["names"], s.args["domain"] = _names_domain(r[: m.start()])
    s.args["prop"] = parse_expr(r[m.end():])
    return s


def _section_text(s: A.Sentence, text: str) -> None:
    """`Base case (n = 0): ∑ … = 1`: an `n = 0` is a description; anything after is a sentence."""
    text = text.strip()
    m = re.match(r"^\(?\s*([A-Za-z]\w*)\s*(?:==|=|→|->)\s*([\w+ ]+?)\s*\)?\s*(?::|$|\.)\s*(.*)$", text)
    if m and not re.search(r"[<>≤≥∑]", m.group(2)):
        s.args["about"] = text[: len(text) - len(m.group(3))].strip()
        text = m.group(3)
    if text.strip():
        s.args["inline"] = parse_sentence(s.lineno, " " * (s.indent + 2) + text)


def nest(flat: list[A.Sentence]) -> list[A.Sentence]:
    """Indentation → blocks: a deeper line belongs to the block opener above it. Cases, base
    case and induction step written without indentation take the lines up to the next one."""
    root: list[A.Sentence] = []
    stack: list[tuple[int, list[A.Sentence], A.Sentence | None]] = [(-1, root, None)]
    for s in flat:
        while len(stack) > 1 and s.indent <= stack[-1][0]:
            stack.pop()
        parent_list = stack[-1][1]
        parent_list.append(s)
        if s.kind in BLOCK_KINDS:
            if "inline" in s.args:
                s.children.append(s.args.pop("inline"))
            stack.append((s.indent, s.children, s))
    _absorb(root)
    return root


def _absorb(level: list[A.Sentence]) -> None:
    out: list[A.Sentence] = []
    owner: A.Sentence | None = None
    for s in level:
        if s.kind in SECTION_KINDS:
            owner = s if not s.children or all(c.lineno == s.lineno for c in s.children) else None
            out.append(s)
        elif owner is not None and s.kind != "induction":
            owner.children.append(s)
        else:
            owner = None
            out.append(s)
    level[:] = out
    for s in level:
        _absorb(s.children)


# ── the claim: header, givens, statement ─────────────────────────────────────

_STRUCT = re.compile(r"^let\s+(.+?)\s+be\s+(?:a\s+|an\s+)?(real\s+|complex\s+)?(vector space|group|abelian group|"
                     r"commutative group)s?(?:\s+over\s+(\S+))?$", re.I)
_SETS = re.compile(r"^let\s+(.+?)\s+be\s+(?:sets|a set|subsets of|a subset of)\s*(\S*)$", re.I)
_SUBS = re.compile(r"^let\s+(.+?)\s+be\s+(?:a\s+)?(subgroups?|subspaces?)\s+of\s+(\S+)$", re.I)
_LINEAR = re.compile(r"^let\s+(\S+)\s*(?::\s*(\S+)\s*(?:→|->)\s*(\S+)\s+be\s+(?:a\s+)?linear(?:\s+map)?|"
                     r"\s+be\s+a\s+linear\s+map\s+from\s+(\S+)\s+to\s+(\S+))$", re.I)


def parse_statement(text: str) -> tuple[list[A.Param], A.Expr]:
    """`Let v₁, v₂ ∈ ℝ³. If v₁, v₂ are independent, then …` → (givens, statement)."""
    parts: list[str] = []
    for p in re.split(r"(?<=\.)\s+(?=[A-Z∀∃¬(|])", text.strip()):
        m = re.match(rf"^\(({LABEL})\)\s*", p)
        if m and parts:  # `Suppose w = …. (*) If …`: the label belongs to the sentence before
            parts[-1] = f"{_strip_period(parts[-1])} ({label_text(m.group(1))})."
            p = p[m.end():]
        if p.strip():
            parts.append(p)
    params: list[A.Param] = []
    statement = None
    for part in parts:
        body, label = split_label(_strip_period(part))
        body = _strip_period(body)
        m = _STRUCT.match(body)
        if m:
            kind = "space" if "vector" in m.group(3).lower() else "group"
            fld = {"complex ": "C"}.get((m.group(2) or "").lower(), (m.group(4) or "R").replace("ℝ", "R").replace("ℂ", "C"))
            names = [canonical_name(n) for n in re.split(r"[\s,]+|\s+and\s+", m.group(1)) if n and n != "and"]
            params.append(A.Param(kind, names, field=fld if kind == "space" else
                                  ("comm" if "abelian" in m.group(3).lower() or "commutative" in m.group(3).lower() else "")))
            continue
        m = _SUBS.match(body)
        if m:  # Let H, K be subgroups of G / Let U be a subspace of V
            names = [canonical_name(n) for n in re.split(r"[\s,]+|\s+and\s+", m.group(1)) if n and n != "and"]
            kind = "subgroup" if m.group(2).lower().startswith("subgroup") else "subspace"
            params.append(A.Param(kind, names, field=canonical_name(m.group(3))))
            continue
        m = _LINEAR.match(body)
        if m:  # Let T: V → W be linear / Let T be a linear map from V to W
            dom, cod = (m.group(2), m.group(3)) if m.group(2) else (m.group(4), m.group(5))
            params.append(A.Param("linmap", [canonical_name(m.group(1))], field=f"{canonical_name(dom)},{canonical_name(cod)}"))
            continue
        body = re.sub(r"^(let\s+[\w\u0391-\u03c9₀-₉', ]+?)\s*:\s*(?=[ℕℤℚℝℂNZQRC]|[A-Z]\s*(?:→|->))", r"\1 ∈ ", body,
                      flags=re.I)  # Let u: ℕ → ℝ  is  Let u ∈ ℕ → ℝ
        body = re.sub(r"\s+be\s+(?:a|an)\s+(?:sequence|function|vector|number)s?$", "", body)
        m = _SETS.match(body)
        if m:  # Let A, B be sets (of anything) / Let A be a subset of ℝ
            names = [canonical_name(n) for n in re.split(r"[\s,]+|\s+and\s+", m.group(1)) if n and n != "and"]
            params.append(A.Param("sets", names, parse_expr(m.group(2)) if m.group(2) else None))
            continue
        m = re.match(r"^let\s+", body, re.I)
        if m:
            pieces = re.split(r"\s*,?\s+and\s+(?:let\s+)?(?=[\w\u0391-\u03c9₀-₉', ]+\s*(?:∈|\bin\b|>|<|≥|≤|≠))|;\s*",
                              body[m.end():])
            for piece in pieces:
                groups, cond = _binders(piece)
                for g in groups:
                    params.append(A.Param("var", g.names, g.domain, g.pred))
                if cond is not None:
                    params.append(A.Param("hyp", prop=cond, label=label))
            continue
        m = re.match(r"^(?:suppose|assume|given)(?: that)?\s+", body, re.I)
        if m:
            params.append(A.Param("hyp", prop=parse_expr(body[m.end():]), label=label))
            continue
        body = re.sub(r"^(?:then|prove that|show that)\s*,?\s*", "", body, flags=re.I)
        if statement is not None:
            raise QedSyntaxError("a claim has one statement; put givens first:  Let x ∈ ℝ. Suppose x > 0. Then …")
        statement = parse_expr(body)
    if statement is None:
        raise QedSyntaxError("the claim needs a statement, e.g.  Claim. ∀ t ∈ ℝ ∃ s ∈ ℝ: s > t.")
    return params, statement


def claim_name(name_src: str | None, lineno: int) -> str:
    if not name_src:
        return f"claim_{lineno + 1}"
    slug = re.sub(r"[^A-Za-z0-9]+", "_", name_src.strip("() ").lower()).strip("_")
    if not slug or slug[0].isdigit():
        slug = f"claim_{slug}" if slug else f"claim_{lineno + 1}"
    return slug


def parse_define(lineno: int, raw: str, body: str) -> A.Define:
    m = DEFINE.match(body)
    if not m:
        raise QedSyntaxError("write it as:  define a ⊕ b = |a + b| for a, b ∈ ℝ   or   define f(x) = x² + 1")
    lhs, rhs = m.group(1).strip().replace("(+)", "⊕"), m.group(2).strip()
    domain = None
    mm = re.search(r"\s+(?:for|where)\s+(?:all\s+|every\s+)?([\wΑ-ω₀-₉', ]+?)\s*(?:∈|\bin\b)\s*(.+)$", rhs)
    if mm:
        rhs, domain = rhs[: mm.start()], mm.group(2).strip().rstrip(".")
    rhs = _strip_period(rhs)
    op = re.match(r"^([A-Za-z]\w*)\s*([⊕⊗⊙⋆∘△])\s*([A-Za-z]\w*)$", lhs)
    if op:
        return A.Define(lineno, raw, OP_NAMES[op.group(2)], op.group(2),
                        [canonical_name(op.group(1)), canonical_name(op.group(3))], domain, parse_expr(rhs))
    fn = re.match(r"^([A-Za-z]\w*)\s*(?:\(([^)]*)\))?$", lhs)
    if not fn:
        raise QedSyntaxError("the left side should be  a ⊕ b,  f(x)  or a name")
    params = [canonical_name(p.strip()) for p in (fn.group(2) or "").split(",") if p.strip()]
    return A.Define(lineno, raw, fn.group(1), None, params, domain, parse_expr(rhs))


class PaperBuilder:
    """Collects the lines of one Claim … Proof. … ∎ block."""

    def __init__(self, lineno: int, raw: str, m: re.Match):
        self.lineno, self.raw = lineno, raw
        self.name = claim_name(m.group(2), lineno)
        self.statement_parts = [m.group(3)] if m.group(3).strip() else []
        self.header_lines = [lineno]
        self.proof_line: int | None = None
        self.flat: list[A.Sentence] = []
        self.problems: list[A.Problem] = []
        self.end_line: int | None = None

    def add(self, lineno: int, raw: str, code: str) -> bool:
        """Feed one line; False once the block has ended (at ∎)."""
        body = code.strip()
        if body in END:
            self.end_line = lineno
            return False
        if self.proof_line is None:
            m = PROOF.match(body)
            if m:
                self.proof_line = lineno
                if m.group(1).strip():
                    self._sentence(lineno, " " * (len(code) - len(code.lstrip()) + 2) + m.group(1))
                return True
            self.statement_parts.append(body)
            self.header_lines.append(lineno)
            return True
        self._sentence(lineno, code)
        return True

    def _sentence(self, lineno: int, code: str) -> None:
        if not _strip_period(code.strip()):
            self.problems.append(A.Problem(lineno, code, "an empty sentence: write one, or delete the line", 0))
            return
        try:
            self.flat.append(parse_sentence(lineno, code))
        except QedSyntaxError as e:
            self.problems.append(A.Problem(lineno, code, e.message, e.col))
        except Exception as e:  # never let one line stop the whole file
            self.problems.append(A.Problem(lineno, code, f"I can't read this sentence ({type(e).__name__}).", 0))

    def finish(self) -> list[A.Line]:
        try:
            params, statement = parse_statement(" ".join(self.statement_parts))
        except QedSyntaxError as e:
            return [A.Problem(self.lineno, self.raw, e.message, 0)]
        claim = A.PaperClaim(self.lineno, self.raw, self.name, params, statement, nest(self.flat),
                             self.proof_line, self.end_line, self.header_lines, len(self.problems))
        return [claim, *self.problems]


# ── printing formulas back in paper notation (for outlines) ──────────────────

_SHOW_OP = {"==": "=", "!=": "≠", "<=": "≤", ">=": "≥", "in": "∈", "notin": "∉", "sub": "⊆", "ssub": "⊂",
            "dvd": "∣", "and": "and", "or": "or", "=>": "⇒", "<=>": "⇔", "cap": "∩", "cup": "∪", "*": "·",
            "mod": "mod"}
_PREC = {"<=>": 10, "=>": 20, "or": 30, "and": 40, "+": 60, "-": 60, "cup": 60, "*": 70, "/": 70, "cap": 70,
         "mod": 70, "^": 85}
_TYPES = {"N": "ℕ", "Z": "ℤ", "Q": "ℚ", "R": "ℝ", "C": "ℂ", "ℕ": "ℕ", "ℤ": "ℤ", "ℚ": "ℚ", "ℝ": "ℝ", "ℂ": "ℂ"}
_SUP = str.maketrans("0123456789n+-", "⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ⁺⁻")
_VARS: set[str] = set()  # names the claim declares (a set called C is C, not ℂ)


def show(e: A.Expr, prec: int = 0) -> str:
    """A formula as you would write it on paper."""
    if isinstance(e, A.Num):
        return e.text
    if isinstance(e, A.Name):
        return e.id if e.id in _VARS else _TYPES.get(e.id, e.id)
    if isinstance(e, A.Raw):
        return f"`{e.text}`"
    if isinstance(e, A.UnOp):
        if e.op == "not":
            return f"not {show(e.operand, 45)}"
        return f"−{show(e.operand, 75)}"
    if isinstance(e, A.Call):
        if e.func == "abs":
            return f"|{show(e.args[0])}|"
        if e.func == "independent" and e.args and isinstance(e.args[0], A.VecLit):
            return f"{', '.join(show(x) for x in e.args[0].items)} are independent"
        if e.func in ("even", "odd", "prime", "injective", "surjective", "bijective") and len(e.args) == 1:
            return _wrap(f"{show(e.args[0], 61)} is {e.func}", 50, prec)
        return f"{e.func}({', '.join(show(a) for a in e.args)})"
    if isinstance(e, A.BinOp):
        if e.op == "^" and isinstance(e.left, A.Name) and e.left.id in _TYPES and isinstance(e.right, (A.Num, A.Name)):
            return _TYPES[e.left.id] + (e.right.text if isinstance(e.right, A.Num) else e.right.id).translate(_SUP)
        if e.op == "^" and isinstance(e.right, A.Num):
            return show(e.left, 86) + e.right.text.translate(_SUP)
        if e.op == "*" and not (isinstance(e.left, A.Num) and isinstance(e.right, A.Num)):
            p = 72
            return _wrap(f"{show(e.left, p)}{show(e.right, p + 1)}" if isinstance(e.left, A.Num)
                         else f"{show(e.left, p)}·{show(e.right, p + 1)}", p, prec)
        p = _PREC.get(e.op, 50)
        sym = _SHOW_OP.get(e.op, e.op)
        right_p = p if e.op in ("=>", "and", "or") else p + 1
        return _wrap(f"{show(e.left, p + (e.op in ('=>',)))} {sym} {show(e.right, right_p)}", p, prec)
    if isinstance(e, A.Chain):
        out = show(e.terms[0], 51)
        for op, t in zip(e.ops, e.terms[1:]):
            out += f" {_SHOW_OP.get(op, op)} {show(t, 51)}"
        return _wrap(out, 50, prec)
    if isinstance(e, A.Binder):
        q = "∀" if e.quant == "all" else "∃"
        groups = ", ".join(_show_group(g) for g in e.groups)
        sep = " " if isinstance(e.body, A.Binder) else ": "
        return _wrap(f"{q} {groups}{sep}{show(e.body)}", 5, prec)
    if isinstance(e, A.VecLit):
        return "(" + ", ".join(show(x) for x in e.items) + ")"
    if isinstance(e, A.SetLit):
        return "{" + ", ".join("…" if isinstance(x, A.Dots) else show(x) for x in e.items) + "}"
    if isinstance(e, A.Sum):
        return f"∑ {e.var} ∈ {show(e.lo)}..{show(e.hi)}: {show(e.body, 61)}"
    if isinstance(e, A.Postfix):
        return show(e.operand, 90) + {"!": "!", "T": "ᵀ", "inv": "⁻¹"}[e.op]
    return "…"


def _show_group(g: A.BinderGroup) -> str:
    names = ", ".join(g.names)
    if g.domain is None:
        return f"{names} {_SHOW_OP.get(g.pred[0], g.pred[0])} {show(g.pred[1], 51)}"
    return f"{names} ∈ {show(g.domain, 51)}"


def _wrap(text: str, p: int, need: int) -> str:
    return f"({text})" if p < need else text


# ── outline: the frame of a proof, read off the claim ───────────────────────

def outline(claim: A.PaperClaim) -> list[str]:
    """The sentences every proof of this claim starts with: what is given, what to show.
    `…` marks the places that need your mathematics."""
    declared = {n for p in claim.params for n in p.names}
    _VARS.clear()
    _VARS.update(declared)
    gen = _Outline(declared | _free_names(claim.statement))
    for p in claim.params:
        if p.kind == "hyp" and p.prop is not None:
            gen.expand_given(p.prop, p.label, 0)
    gen.frame(claim.statement, 0)
    _VARS.clear()
    return gen.lines


_BASES = {"coef": ["s", "t", "r", "a", "b", "c"], "witness": ["k", "m", "j", "l"], "factor": ["c", "d", "e"],
          "point": ["x", "y", "z"], "pair": ["a", "b", "c", "d"]}


class _Outline:
    def __init__(self, used: set[str]):
        self.lines: list[str] = []
        self.used = set(used)  # names in scope: the claim's, and those Let / Take introduced
        self.hyps = 0

    def say(self, depth: int, text: str) -> None:
        self.lines.append("  " * depth + text)

    def names(self, kind: str, n: int, keep: bool = True) -> list[str]:
        """n fresh names of a kind (s, t, r … for coefficients). keep: they stay in scope."""
        pool = [b for b in _BASES[kind] if b not in self.used]
        pool += [canonical_name(f"{_BASES[kind][0]}_{i}") for i in range(1, 20)]
        out = [x for x in pool if x not in self.used][:n]
        if keep:
            self.used.update(out)
        return out

    def label(self) -> str:
        self.hyps += 1
        return "(H)" if self.hyps == 1 else f"(H{self.hyps})"

    def expand_given(self, e: A.Expr, label: str | None, depth: int) -> None:
        """Under a given whose definition the proof needs: what it says (∀) or what it gives (∃)."""
        cite = f", by {label}" if label else ""
        unfolded = self.unfold(e, keep=False)
        if unfolded is None:
            return
        if isinstance(unfolded, A.Binder) and unfolded.quant == "some":
            g = unfolded.groups[0]
            self.used.update(g.names)
            self.say(depth, f"There is {_show_group(g)} with {show(unfolded.body)}{cite}.")
        else:
            self.say(depth, f"That is, {show(unfolded)}.")

    def unfold(self, e: A.Expr, keep: bool = True) -> A.Expr | None:
        if isinstance(e, A.Call) and e.func == "independent" and e.args and isinstance(e.args[0], A.VecLit) \
                and 2 <= len(e.args[0].items) <= 3:
            vs = e.args[0].items
            cs = self.names("coef", len(vs), keep)
            combo = _sum([A.BinOp("*", A.Name(c), v) for c, v in zip(cs, vs)])
            goal = _and([A.BinOp("==", A.Name(c), A.Num("0")) for c in cs])
            return A.Binder("all", [A.BinderGroup(cs, A.Name("R"))],
                            A.BinOp("=>", A.BinOp("==", combo, A.Num("0")), goal))
        if isinstance(e, A.Call) and e.func in ("even", "odd") and len(e.args) == 1:
            k = self.names("witness", 1, keep)[0]
            rhs = A.BinOp("*", A.Num("2"), A.Name(k))
            if e.func == "odd":
                rhs = A.BinOp("+", rhs, A.Num("1"))
            return A.Binder("some", [A.BinderGroup([k], A.Name("Z"))], A.BinOp("==", e.args[0], rhs))
        if isinstance(e, A.BinOp) and e.op == "dvd":
            c = self.names("factor", 1, keep)[0]
            return A.Binder("some", [A.BinderGroup([c], A.Name("Z"))],
                            A.BinOp("==", e.right, A.BinOp("*", e.left, A.Name(c))))
        if isinstance(e, A.BinOp) and e.op == "sub":
            x = self.names("point", 1, keep)[0]
            return A.Binder("all", [A.BinderGroup([x], e.left)], A.BinOp("in", A.Name(x), e.right))
        return None

    def frame(self, e: A.Expr, depth: int) -> None:
        if isinstance(e, A.Binder) and e.quant == "all":
            groups = ", ".join(_show_group(g) for g in e.groups)
            self.used |= {n for g in e.groups for n in g.names}
            self.say(depth, f"Let {groups}.")
            self.frame(e.body, depth)
            return
        if isinstance(e, A.BinOp) and e.op == "=>":
            label = self.label()
            self.say(depth, f"Suppose {show(e.left)}.  {label}")
            self.expand_given(e.left, label, depth)
            self.frame(e.right, depth)
            return
        if isinstance(e, A.UnOp) and e.op == "not":
            inner = e.operand
            if isinstance(inner, A.Binder) and inner.quant == "some":
                groups = ", ".join(_show_group(g) for g in inner.groups)
                self.say(depth, f"Suppose, for contradiction, there is {groups} with {_postfix(inner.body)}.  (*)")
            else:
                self.say(depth, f"Suppose, for contradiction, {show(inner)}.  (*)")
            self.say(depth, "…")
            self.say(depth, "Contradiction.")
            return
        if isinstance(e, A.Binder) and e.quant == "some":
            g = e.groups[0]
            self.say(depth, f"Take {g.names[0]} = … .")
            self.say(depth, f"# then show: {show(e.body)}")
            return
        if isinstance(e, A.BinOp) and e.op == "and" or isinstance(e, A.Chain) and "equiv" not in e.ops:
            parts = _conjuncts(e)
            for k, part in enumerate(parts):
                self.say(depth, f"{'First' if k == 0 else 'Next'}, {show(part)}.")
                self.frame(part, depth + 1)
            return
        if isinstance(e, A.BinOp) and e.op == "<=>":
            self.say(depth, f"First, {show(A.BinOp('=>', e.left, e.right))}.")
            self.frame(A.BinOp("=>", e.left, e.right), depth + 1)
            self.say(depth, f"Next, {show(A.BinOp('=>', e.right, e.left))}.")
            self.frame(A.BinOp("=>", e.right, e.left), depth + 1)
            return
        if isinstance(e, A.BinOp) and e.op == "sub":
            x = self.names("point", 1)[0]
            self.say(depth, f"Let {x} ∈ {show(e.left, 51)}.")
            self.say(depth, f"We must show {x} ∈ {show(e.right, 51)}.")
            self.say(depth, "…")
            return
        if isinstance(e, A.Call) and e.func == "independent" and e.args and isinstance(e.args[0], A.VecLit) \
                and 2 <= len(e.args[0].items) <= 3:
            u = self.unfold(e)
            g = u.groups[0]
            self.say(depth, f"Let {', '.join(g.names)} ∈ ℝ with {show(u.body.left)}.")
            self.say(depth, f"We must show {show(u.body.right)}.")
            self.say(depth, "…")
            return
        if isinstance(e, A.Call) and e.func == "injective" and len(e.args) == 1:
            f = show(e.args[0])
            a, b = self.names("pair", 2)
            self.say(depth, f"Let {a}, {b} with {f}({a}) = {f}({b}).")
            self.say(depth, f"We must show {a} = {b}.")
            self.say(depth, "…")
            return
        if isinstance(e, A.Call) and e.func in ("even", "odd") or isinstance(e, A.BinOp) and e.op == "dvd":
            u = self.unfold(e)
            g = u.groups[0]
            self.say(depth, f"Take {g.names[0]} = … .")
            self.say(depth, f"# then show: {show(u.body)}")
            return
        self.say(depth, "…")


def _postfix(e: A.Expr) -> str:
    """`a ⊕ e = a for every a ∈ ℝ`: a ∀ inside a sentence reads best after its formula."""
    if isinstance(e, A.Binder) and e.quant == "all" and not isinstance(e.body, A.Binder):
        return f"{show(e.body)} for every {', '.join(_show_group(g) for g in e.groups)}"
    return show(e)


def _free_names(e) -> set[str]:
    return _all_names(e)


def _all_names(e) -> set[str]:
    out: set[str] = set()

    def walk(x):
        if isinstance(x, A.Name):
            out.add(x.id)
        if isinstance(x, A.Binder):
            for g in x.groups:
                out.update(g.names)
        for v in getattr(x, "__dict__", {}).values():
            for item in (v if isinstance(v, list) else [v]):
                if isinstance(item, (A.Expr, A.BinderGroup)):
                    walk(item)
                elif isinstance(item, tuple):
                    for y in item:
                        if isinstance(y, A.Expr):
                            walk(y)
    walk(e)
    return out


def _sum(items: list[A.Expr]) -> A.Expr:
    out = items[0]
    for x in items[1:]:
        out = A.BinOp("+", out, x)
    return out


def _and(items: list[A.Expr]) -> A.Expr:
    out = items[-1]
    for x in reversed(items[:-1]):
        out = A.BinOp("and", x, out)
    return out


def _conjuncts(e: A.Expr) -> list[A.Expr]:
    if isinstance(e, A.BinOp) and e.op == "and":
        return _conjuncts(e.left) + _conjuncts(e.right)
    if isinstance(e, A.Chain) and e.modulus is not None:  # a ≡ b (mod n) is one statement; ≡ needs its modulus
        return [e] if len(e.terms) == 2 else [A.Chain([a, b], [op], e.modulus) for a, op, b in
                                              zip(e.terms, e.ops, e.terms[1:])]
    if isinstance(e, A.Chain):
        return [A.BinOp(op, a, b) for a, op, b in zip(e.terms, e.ops, e.terms[1:])]
    return [e]


# ── the two columns: sentences on the left, reasons lined up on the right ────

def align(text: str, column: int | None = None) -> str:
    """Line up the `by …` reasons of every proof in a column, as in a two-column proof."""
    lines = text.split("\n")
    out = list(lines)
    in_proof = False
    block: list[tuple[int, str, str]] = []

    def flush() -> None:
        if block:
            width = column or min(64, max(len(left) for _, left, r in block if r) + 3) if any(r for *_, r in block) else 0
            for i, left, reason in block:
                out[i] = left.ljust(width) + reason if reason else left
            block.clear()

    for i, line in enumerate(lines):
        body = line.strip()
        if PROOF.match(body) and not in_proof:
            in_proof = True
            continue
        if body in END or HEADER.match(body):
            flush()
            in_proof = False
            continue
        if not in_proof or not body or body.startswith(("#", "`")):
            continue
        code, hashmark, comment = line.partition(" #")
        code = code.rstrip()
        core, label = split_label(code)
        if label and re.search(r"(?:^|\s)(?:by|since|because)$", core):  # `by (*).` is a reason
            core, label = code, None
        period = core.rstrip().endswith(".")
        head, r = split_reason(_strip_period(core))
        if r is None:
            block.append((i, line.rstrip(), ""))
            continue
        left = head.rstrip().rstrip(",") + ("." if period else "") + (f"  ({label})" if label else "")
        block.append((i, left, r.text + (f"  #{comment}" if hashmark else "")))
    flush()
    return "\n".join(out)


def outline_edit(text: str, row: int) -> tuple[str, int]:
    """Write the outline into the proof of the claim at `row`: (new text, row of the first gap).
    The proof must be empty (or just …); a claim without `Proof.` gets `Proof.` and `∎` too."""
    from .parser import parse_document

    lines = text.split("\n")
    claim = None
    for item in parse_document(text):
        if isinstance(item, A.PaperClaim):
            last = item.end_line if item.end_line is not None else max(
                [item.lineno, *item.header_lines, item.proof_line or 0, _deepest(item.sentences)])
            if item.lineno <= row <= last:
                claim = item
                break
    if claim is None:
        raise QedSyntaxError("put the cursor on a claim (a line starting with Claim. / Theorem. / Lemma.)")
    if any(s.kind != "gap" for s in claim.sentences):
        raise QedSyntaxError("this proof already has sentences — the outline goes into an empty proof")
    base = " " * (len(lines[claim.lineno]) - len(lines[claim.lineno].lstrip()))
    body = [base + "  " + line for line in outline(claim)]
    if claim.proof_line is not None:
        gaps = [s.lineno for s in claim.sentences]
        keep = [line for i, line in enumerate(lines) if i not in gaps]
        at = claim.proof_line + 1 - sum(1 for g in gaps if g < claim.proof_line)
        new = keep[:at] + body + keep[at:]
        if claim.end_line is None:
            new.insert(at + len(body), base + "∎")
    else:
        at = max(claim.header_lines) + 1
        new = lines[:at] + [base + "Proof."] + body + [base + "∎"] + lines[at:]
        at += 1
    first_gap = next((at + k for k, line in enumerate(body) if line.strip() in ("…", "...")), at)
    return "\n".join(new), first_gap


def _deepest(sentences: list[A.Sentence]) -> int:
    out = 0
    for s in sentences:
        out = max(out, s.lineno, _deepest(s.children))
    return out


def line_context(lines: list[str], row: int) -> str | None:
    """Where the cursor is: "claim" (a claim's statement, a define), "sentence" (a proof
    written as on paper), or None (the calculator language)."""
    if row >= len(lines):
        return None
    here = lines[row].strip()
    if here.startswith("define ") or HEADER.match(here):
        return "claim"
    if PROOF.match(here):
        return "sentence"
    saw_proof = False
    for i in range(row - 1, max(-1, row - 400), -1):
        body = lines[i].strip()
        if body in END:
            return None
        if PROOF.match(body):
            saw_proof = True
        if HEADER.match(body):
            return "sentence" if saw_proof else "claim"
        if lines[i][:1] not in (" ", "\t", "") and body.startswith(("claim ", "let ", "define ", "lean:")):
            return None
    return None
