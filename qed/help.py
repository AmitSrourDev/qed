"""Help text shared by the editor (K, :help) and the docs."""

VERBS = {
    "take": ("take x y", "∀ goal: the opponent gives you x — name it.", "intro x y"),
    "assume": ("assume h", "'if P then Q' goal: suppose P (called h), prove Q.", "intro h"),
    "pick": ("pick 3", "∃ goal: YOU choose the value that works.", "use 3"),
    "get": ("get k, hk from h", "unpack a given 'there exists' / 'and' into named parts.", "obtain ⟨k, hk⟩ := h"),
    "split": ("split", "'and' / 'iff' goal: prove each part separately.", "constructor"),
    "cases": ("cases h", "given 'P or Q': handle each case.", "rcases h with h | h"),
    "left": ("left", "'P or Q' goal: prove P.", "left"),
    "right": ("right", "'P or Q' goal: prove Q.", "right"),
    "contra": ("contra h", "proof by contradiction: suppose the goal is false (h).", "by_contra h"),
    "have": ("have h: x > 0 by linarith", "prove a stepping stone and keep it as h.", "have h : x > 0 := by linarith"),
    "use": ("use h", "finish (or reduce) the goal with a given or a known fact.", "apply h"),
    "rw": ("rw h, <-h2 at h3", "rewrite with an equation (left side → right side).", "rw [h, ← h2] at h3"),
    "unfold": ("unfold even", "replace a word by its definition.", "unfold Even"),
    "calc": ("calc a\n  == b  by ring\n  <= c  by linarith", "a chain of steps, each with its reason.", "calc a = b := by ring ..."),
    "induct": ("induct n as k ih", "induction: prove for 0, then from k to k+1 (ih = hypothesis).", "induction' n with k ih"),
    "show": ("show x^2 >= 0", "restate the goal (Lean checks it matches).", "show x ^ 2 ≥ 0"),
    "ext": ("ext x", "two functions/sets/vectors are equal if they agree everywhere.", "ext x"),
    "ring": ("ring", "close an equation that is true by algebra.", "ring"),
    "simp": ("simp  /  simp at h", "simplify with known rules.", "simp"),
    "linarith": ("linarith", "close a goal that follows linearly from the givens.", "linarith"),
    "nlinarith": ("nlinarith with sq_nonneg(a - b)", "like linarith, also multiplies givens; extra facts after `with`.", "nlinarith [sq_nonneg (a - b)]"),
    "positivity": ("positivity", "prove 0 ≤ e or 0 < e from the shape of e.", "positivity"),
    "norm": ("norm", "settle number facts (2 + 2 = 4, 7 ∣ 21).", "norm_num"),
    "decide": ("decide", "check a finite, concrete statement by computation.", "decide"),
    "omega": ("omega", "linear arithmetic over ℕ / ℤ.", "omega"),
    "auto": ("auto", "try the standard finishers; shows which one worked.", "first | ring | linarith | …"),
    "todo": ("todo", "skip this goal for now (marked ⚠, not a real proof).", "sorry"),
    "qed": ("qed", "end of the proof.", ""),
    "claim": ("claim name: statement", "state something to prove; proof steps go below, indented.", "theorem name : statement := by"),
    "let": ("let a := 5   /   f(x) := x^2", "define a value or a function.", "def a := 5"),
}

WORDS = {
    "all": "all x in R: P   — for every real x, P", "some": "some x in Z: P   — there is an integer x with P",
    "in": "x in S   — membership; in binders: the type or set", "=>": "P => Q   — if P then Q",
    "<=>": "P <=> Q   — P if and only if Q", "and": "P and Q", "or": "P or Q", "not": "not P",
    "even": "even n  — n = k + k for some k", "odd": "odd n  — n = 2k + 1 for some k",
    "prime": "prime p  — p ≥ 2 with no divisors but 1 and p", "dvd": "a dvd b  — a divides b",
    "det": "det A  — determinant", "span": "span {u, v}  — all linear combinations",
    "independent": "independent [u, v]  — no nontrivial combination is 0",
    "sum": "sum i in 0..n: e   — e summed over i = 0 … n",
}

KEYS = [
    ("i a o O / Esc", "insert / back to normal mode (all usual vi motions work)"),
    ("Enter (insert)", "new line with smart indent; the line is checked as you type"),
    ("K", "what is this? (verb, word, your definition, or a Mathlib fact)"),
    ("gd", "go to the definition of the name under the cursor"),
    ("?", "hint ladder: question → moves → a tactic Lean confirms (press again)"),
    ("Space s", "search Mathlib for a fact that closes the goal (exact?)"),
    ("Space i", "insert the last suggestion as the next proof step"),
    ("Space t", "toggle the Lean pane (see the Lean behind each line)"),
    ("Space f", "fact list by topic"),
    ("] e  / [ e", "next / previous problem"),
    (":w :q :wq :e", "write / quit / write+quit / open file"),
    (":export [f]", "write the generated Lean 4 file"),
    (":set ascii", "goals in typed spelling (:set unicode to undo); :set rnu for relative numbers"),
    (":help [verb]", "this help, or one verb"),
]


def verb_help(word: str) -> str | None:
    if word in VERBS:
        example, meaning, lean = VERBS[word]
        tail = f"\n   Lean: {lean}" if lean else ""
        return f"{word} — {meaning}\n   e.g. {example}{tail}"
    if word in WORDS:
        return WORDS[word]
    return None


def help_text(topic: str | None = None) -> str:
    if topic:
        return verb_help(topic) or f"no help for {topic!r}"
    keys = "\n".join(f"  {k:<16} {v}" for k, v in KEYS)
    verbs = "  " + " · ".join(VERBS)
    return f"KEYS\n{keys}\n\nVERBS (K on any of them, or :help verb)\n{verbs}"
