"""Immediate insight about a goal: its shape, whose move it is, and a hint ladder.

Hints come in rungs so nothing is spoiled by accident:
  1. a guiding question about the goal's shape
  2. the moves that fit this shape
  3. a tactic that Lean confirms works (Mathlib `hint`)
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..lang.pretty import split_goal


@dataclass(frozen=True)
class Shape:
    key: str
    move: str  # whose move, in one short phrase
    verbs: tuple[str, ...]
    question: str


SHAPES = {
    "forall": Shape("forall", "opponent picks → take",
                    ("take",),
                    "It must hold for EVERY value — you don't get to choose it. Who gives you the value?"),
    "exists": Shape("exists", "you pick → pick",
                    ("pick",),
                    "You must name ONE value that works. Which value makes the statement true?"),
    "implies": Shape("implies", "assume the 'if' part → assume",
                     ("assume",),
                     "To prove 'if P then Q', what are you allowed to suppose, and what is left to show?"),
    "not": Shape("not", "assume it, reach a contradiction → assume",
                 ("assume", "contra"),
                 "'not P' means 'P leads to something false'. If you suppose P, what breaks?"),
    "iff": Shape("iff", "two directions → split",
                 ("split",),
                 "An 'if and only if' is two implications. What are the two directions?"),
    "and": Shape("and", "two parts → split",
                 ("split",),
                 "Two things must be true at once (a chain like 0 < x ≤ 1 is two: 0 < x and x ≤ 1). "
                 "Can you prove each one separately?"),
    "subspace": Shape("subspace", "subspace inclusion → use Submodule.span_mono",
                      ("use Submodule.span_mono", "simp"),
                      "Is every vector of the smaller spanning set in the bigger one? Then the spans are nested."),
    "or": Shape("or", "choose a side → left / right",
                ("left", "right", "cases"),
                "Only one side needs to be true. Which side can you actually prove from the givens?"),
    "hidden_exists": Shape("hidden_exists", "∃ in disguise → unfold, pick",
                           ("unfold", "pick"),
                           "even / odd / divides secretly say 'there exists'. What value would witness it?"),
    "false": Shape("false", "givens clash → contradiction",
                   ("linarith", "simp at h", "contra"),
                   "You have to show the givens can't all be true. Which two of them disagree?"),
    "subset": Shape("subset", "take an element → take x, assume hx",
                    ("take", "assume"),
                    "A ⊆ B means every element of A is in B. Take an arbitrary element of A — what do you know about it?"),
    "eq": Shape("eq", "an equation → ring / rw / calc",
                ("ring", "rw", "calc", "simp", "norm"),
                "Are both sides the same after expanding? Or can a given rewrite one side into the other?"),
    "group_eq": Shape("group_eq", "a group equation → group / rw / calc",
                      ("group", "rw mul_assoc", "calc"),
                      "Only the group rules may be used here (associativity, 1, inverses), never a·b = b·a. "
                      "Can you regroup and cancel?"),
    "lattice": Shape("lattice", "subgroup / subspace inclusion → take x, assume hx",
                     ("take x, assume hx", "use bot_le", "use le_top", "use inf_le_left"),
                     "H ≤ K means every member of H is in K. Take one; or is it a standard fact ({1} ≤ H, H ≤ G, H ⊓ K ≤ H)?"),
    "membership": Shape("membership", "show it's a member → use the closure facts",
                        ("use H.mul_mem(…)", "use H.inv_mem(…)", "use H.one_mem", "use U.add_mem(…)", "use U.smul_mem(…)"),
                        "A subgroup (or subspace) is closed under its operations. Which operations build this element?"),
    "ineq": Shape("ineq", "an inequality → linarith / nlinarith / positivity",
                  ("linarith", "nlinarith", "positivity", "calc"),
                  "Does it follow linearly from the givens? Is there a square or a product that is never negative?"),
    "other": Shape("other", "look at the definitions → unfold, simp",
                   ("unfold", "simp", "auto"),
                   "What does this statement mean when you unfold the definitions?"),
}

_HIDDEN_EXISTS = re.compile(r"^(Even|Odd)\b|∣")


def _top_level(target: str, symbol: str) -> bool:
    depth = 0
    i = 0
    while i < len(target):
        ch = target[i]
        if ch in "([{⟨":
            depth += 1
        elif ch in ")]}⟩":
            depth -= 1
        elif depth == 0 and target.startswith(symbol, i):
            return True
        i += 1
    return False


def classify(goal: str) -> Shape:
    _, target, _ = split_goal(goal)
    t = target.strip()
    if t.startswith("∀") or t.startswith("Function.Injective"):
        return SHAPES["forall"]
    if t.startswith("∃"):
        return SHAPES["exists"]
    if t == "False":
        return SHAPES["false"]
    for sym, key in (("↔", "iff"), ("→", "implies"), ("∨", "or"), ("∧", "and")):
        if _top_level(t, sym):
            return SHAPES[key]
    if t.startswith("¬"):
        return SHAPES["not"]
    if _top_level(t, "⊆"):
        return SHAPES["subset"]
    if _HIDDEN_EXISTS.search(t) and not _top_level(t, "="):
        return SHAPES["hidden_exists"]
    if _top_level(t, "=") and re.search(r"inst\S* : (Comm)?Group ", goal):
        return SHAPES["group_eq"]
    if _top_level(t, "=") and not _top_level(t, "≠"):
        return SHAPES["eq"]
    algebraic = re.search(r"Subgroup|Submodule|→ₗ|: Group|: CommGroup|Module ", goal)
    if _top_level(t, "≤") and ("Submodule.span" in t or " ∙ " in t):
        return SHAPES["subspace"]
    if _top_level(t, "≤") and (algebraic or any(c in t for c in "⊤⊥⊓⊔")):
        return SHAPES["lattice"]
    if _top_level(t, "∈") and algebraic and not t.startswith("∀"):
        return SHAPES["membership"]
    if any(_top_level(t, s) for s in ("≤", "<", "≥", ">")):
        return SHAPES["ineq"]
    return SHAPES["other"]


def hint_rung(goal: str, rung: int) -> str:
    shape = classify(goal)
    if rung <= 1:
        return f"💭 {shape.question}"
    if rung == 2:
        return "🧭 moves that fit this goal: " + " · ".join(shape.verbs)
    return ""  # rung 3 asks Lean (`hint`) — done by the session


def parse_try_this(messages: list[str]) -> list[str]:
    """Pull tactic suggestions out of `hint` / `exact?` output."""
    found = []
    for msg in messages:
        for line in msg.splitlines():
            m = re.search(r"\[apply\]\s*(?:🎉️?\s*)?(.+)$", line)
            if m:
                found.append(m.group(1).strip())
    return found


def parse_hint(messages: list[str]) -> list[tuple[str, bool, str]]:
    """`hint` output → [(tactic, closes_goal, remaining goal)]. 🎉 marks tactics that finish."""
    out: list[tuple[str, bool, str]] = []
    for msg in messages:
        lines = msg.splitlines()
        for i, line in enumerate(lines):
            m = re.search(r"\[apply\]\s*(🎉️?)?\s*(.+)$", line)
            if not m:
                continue
            remaining = ""
            if i + 2 < len(lines) and "Remaining subgoals" in lines[i + 1]:
                remaining = lines[i + 2].strip().removeprefix("⊢").strip()
            if (m.group(2).strip(), bool(m.group(1)), remaining) not in out:
                out.append((m.group(2).strip(), bool(m.group(1)), remaining))
    return out


# Simple, instructive finishers first; heavyweight automation last.
PREFERENCE = ["rfl", "norm_num", "ring", "linarith", "positivity", "simp", "decide", "omega",
              "nlinarith", "tauto", "exact", "aesop", "grind"]


def rank(suggestions: list[str]) -> list[str]:
    def key(t: str) -> int:
        head = t.split()[0] if t.split() else t
        return PREFERENCE.index(head) if head in PREFERENCE else len(PREFERENCE) - 2
    return sorted(dict.fromkeys(suggestions), key=key)


def tactic_to_qed(tactic: str) -> str:
    """Show a Lean suggestion in qed spelling where it's a simple shape."""
    m = re.fullmatch(r"exact ([\w.']+)((?:\s+[\w.']+)*)", tactic)
    if m:
        args = m.group(2).split()
        return f"use {m.group(1)}" + (f"({', '.join(args)})" if args else "")
    if tactic == "norm_num":
        return "norm"
    return tactic


# The same shapes, in the words of a proof on paper (Claim. … Proof. … ∎).
PAPER_MOVES = {
    "forall": "for every … → Let x ∈ … .",
    "exists": "there is … → Take x = … .",
    "hidden_exists": "there is … in disguise → Take k = … .  (even: n = 2k, divides: b = a·c)",
    "implies": "if … then … → Suppose … .  (or: We prove the contrapositive: if not … then not … .)",
    "not": "not … → Suppose, for contradiction, … .",
    "iff": "⇔ → First, ⇒ (block). Next, ⇐ (block).",
    "and": "two parts → state each: Then … . (or First, … / Next, … blocks)",
    "or": "or → state the side that holds: Then … .",
    "false": "two lines must clash → Contradiction.",
    "subset": "⊆ → Let x ∈ … . We must show x ∈ … .",
    "subspace": "subspaces → Let v ∈ … . We must show v ∈ … .",
    "eq": "an equation → Then … = … = … .  (a chain, each step by algebra or by (label))",
    "group_eq": "an equation in a group → Then … = … = … .",
    "lattice": "subgroups / subspaces → Let x ∈ … . We must show x ∈ … .",
    "membership": "membership → Then x ∈ … . (say why: by …)",
    "ineq": "an inequality → Then … ≤ … < … .  (a chain)",
    "other": "state what follows: Then … .  (Space o writes an outline)",
}


def paper_move(goal: str) -> str:
    goal = goal.replace(" ⇒ ", " → ").replace(" ⇔ ", " ↔ ")  # the paper display writes ⇒ ⇔
    target = goal.strip().splitlines()[-1] if goal.strip() else ""
    if "→" not in target and "∀" not in target and re.search(r"⊢.* is (?:even|odd)$|⊢\s*(?:Even|Odd) |⊢[^=]*∣", target):
        return PAPER_MOVES["hidden_exists"]
    if re.search(r"⊢\s*¬\s*\(?\s*∀", target):
        return "not for every … → Take x = … .  (the counterexample)"
    if re.search(r"⊢\s*(?:LinearIndependent|.* are independent$)", goal):
        return "independent → Let s, t ∈ ℝ with s·u + t·v = 0. We must show s = 0 and t = 0."
    return PAPER_MOVES.get(classify(goal).key, PAPER_MOVES["other"])


# ── sentences for a proof written as on paper (? and Space s) ───────────────

def _and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _hypothesis_names(goal: str) -> list[str]:
    """The names in a goal's hypotheses (`L_H1 L_H2 : x > 0`, or as shown: `(H1) : …`, `line 7 : …`), in order."""
    names = []
    for line in goal.split("⊢")[0].splitlines():
        if " : " in line:
            names += re.findall(r"\([^)]*\)|line \d+|[\w']+", line.split(" : ")[0])
    return names


def then_sentence(target: str, goal: str, strict: bool) -> str:
    """`Then <what's left>.` In strict mode a sentence may use only the line above and what it
    cites, and Lean's finisher doesn't say which lines it used: cite every labelled line."""
    from ..lang.paper import cite_of

    lines = [c for c in map(cite_of, _hypothesis_names(goal)) if c and not c.startswith("line")]
    return f"Then {target}, by {_and(lines)}." if strict and lines else f"Then {target}."


def library_sentence(target: str, tactic: str) -> tuple[str, str] | None:
    """exact Left.mul_nonneg L_H1 L_H2 → (`Then …, by Left.mul_nonneg, (H1) and (H2).`, the fact's name)."""
    from ..lang.paper import cite_of

    m = re.search(r"(?:exact|apply|refine)\s+([\w.']+)", tactic)
    if not m:
        return None
    lines = [c for c in map(cite_of, re.findall(r"[\w']+", tactic[m.end():])) if c]
    return f"Then {target}, by {_and([m.group(1), *dict.fromkeys(lines)])}.", m.group(1)
