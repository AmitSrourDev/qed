"""Turn Lean error messages into one friendly sentence (raw text stays available)."""

from __future__ import annotations

import re

from .insights import classify


def friendly(raw: str, verb: str | None = None, goal: str | None = None) -> str:
    first = raw.strip().splitlines()[0] if raw.strip() else "Lean rejected this step"
    shape = classify(goal).key if goal else None

    if verb == "pick" and shape == "forall":
        return "This goal says 'for all' — the value is GIVEN to you, not chosen. Use `take x` first."
    if verb == "pick" and shape not in (None, "exists", "hidden_exists"):
        return f"`pick` answers a 'there exists' goal, but this goal is {shape_name(shape)}."
    if verb == "take" and ("introN" in raw or "no additional binders" in raw or "intro" in first.lower()):
        return f"Nothing to take: the goal isn't 'for all …' or 'if … then …' (it is {shape_name(shape)})."
    if verb == "ring" and goal and re.search(r"inst\S* : Group ", goal):
        return "ring needs a·b = b·a, which a group doesn't promise. Use group (only the group rules), or rw / calc."
    if verb == "split" and ("constructor" in raw or "failed" in first):
        return f"`split` needs an 'and' or 'iff' goal; this one is {shape_name(shape)}."

    rules = [
        (r"linarith failed", "linarith couldn't get this from the givens by adding them up. "
                             "Which given haven't you used yet? (squares/products → nlinarith or positivity)"),
        (r"ring failed|ring_nf failed|Try this: ring_nf",
         "The two sides aren't equal as polynomials. Check the algebra, or rewrite with a given first (`rw h`)."),
        (r"positivity failed|failed to prove positivity",
         "positivity couldn't see why this is ≥ 0 / > 0 from the shape of the expression alone."),
        (r"norm_num failed|simp made no progress", "Automatic simplification didn't make progress here."),
        (r"decide failed|failed to reduce to true|failed to synthesize\s+Decidable",
         "`decide` only works on concrete, finite checks (numbers, not variables)."),
        (r"[Uu]nknown (identifier|constant) [`']([^`']+)[`']",
         "`{2}` isn't known here. Did you `take` it first, define it with `let`, or misspell it?"),
        (r"did not find instance of the pattern|motive is not type correct",
         "`rw` needs the left side of the equation to appear in the goal exactly as written."),
        (r"`([^`]+)` has already been declared",
         "The name `{1}` is already taken (it's a known fact in Mathlib). Pick another claim name."),
        (r"no goals", "Nothing left to prove — the proof was already complete before this line."),
        (r"type mismatch", "The fact doesn't match the goal exactly."),
        (r"unsolved goals", "Not finished yet — there is still something to prove."),
        (r"timed out|took too long", "Lean gave up (too slow). Try a more specific step."),
        (r"numerals are data in Lean, but the expected type is a proposition",
         "A number was given where a statement was expected."),
        (r"function expected", "Something is used like a function but isn't one (check parentheses)."),
    ]
    for pattern, message in rules:
        m = re.search(pattern, raw)
        if m:
            return message.format(*([m.group(0)] + list(m.groups())))
    return first


def shape_name(key: str | None) -> str:
    return {
        "forall": "a 'for all' statement", "exists": "a 'there exists' statement",
        "implies": "an 'if … then …' statement", "not": "a 'not …' statement",
        "iff": "an 'if and only if'", "and": "an 'and' statement", "or": "an 'or' statement",
        "hidden_exists": "an even/odd/divides statement", "false": "'False'",
        "subset": "a subset statement", "eq": "an equation", "ineq": "an inequality",
    }.get(key or "", "something else")


# For proofs written as on paper: the same idea, in the words of a proof (never a tactic name).
PAPER_RULES = [
    (r"[Uu]nknown (?:identifier|constant) [`'«]?([^`'»\s]+)",
     "`{0}` isn't known here. Declare it in the claim (Let {0} ∈ ℝ.) or introduce it with a Let line."),
    (r"failed to synthesize|typeclass instance problem",
     "These pieces don't fit together: for example a number where a vector is meant, a vector written as 0, "
     "or a natural number where a real number is meant. Check what each name is."),
    (r"'calc' expression|invalid 'calc' step|calc.*relation",
     "The links of this chain don't fit together. Keep one direction (all ≤ or all ≥), and start each link "
     "where the last one ended."),
    (r"not an inductive type|major premise",
     "Induction works on a natural number introduced with Let n ∈ ℕ. (just above By induction on n.)"),
    (r"[Tt]ype mismatch|has type.*but is expected",
     "This doesn't match what's left to show (see the goal pane)."),
    (r"unexpected token|expected term|unexpected end of input",
     "I can't read this formula here. Check the brackets and the symbols."),
    (r"unsolved goals", "Lean couldn't finish this step on its own: add a line in between."),
    (r"timeout|maximum recursion|heartbeats", "Lean ran out of time on this step: break it into smaller lines."),
    (r"already been declared", "This name is already used for something else: choose another name."),
]


def paper_friendly(raw: str) -> str:
    """A Lean error, said in the language of a paper proof."""
    text = raw.strip()
    for pattern, message in PAPER_RULES:
        m = re.search(pattern, text, re.S)
        if m:
            return message.format(*m.groups())
    first = text.splitlines()[0] if text else "Lean didn't accept this"
    return f"Lean didn't accept this: {first}"
