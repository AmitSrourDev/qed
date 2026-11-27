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
    "group": ("group", "close an equation in a group using only the group rules (never a·b = b·a).", "group"),
    "module": ("module", "close an identity between vectors, like a·(u + v) = a·u + a·v.", "module"),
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
    "all": "∀ x ∈ ℝ: P   — for EVERY real x, P. Opponent picks x → you write: take x   (type: all)",
    "some": "∃ n ∈ ℤ: P   — there is SOME integer n with P. You pick n → you write: pick 7   (type: some)",
    "in": "x ∈ S   — x is a member of S; after ∀/∃ it names where x lives   (type: in)",
    "=>": "P → Q   — if P then Q. Prove it: assume P (call it h), then prove Q   (type: =>)",
    "<=>": "P ↔ Q   — P if and only if Q: two directions, prove each after split   (type: <=>)",
    "and": "P ∧ Q   — both P and Q. Prove it: split   (type: and)",
    "or": "P ∨ Q   — at least one of P, Q. Prove it: left or right   (type: or)",
    "not": "¬P   — P is false. Prove it: assume P, reach a contradiction   (type: not)",
    "even": "even n  — n = k + k for some k", "odd": "odd n  — n = 2k + 1 for some k",
    "prime": "prime p  — p ≥ 2 with no divisors but 1 and p", "dvd": "a dvd b  — a divides b",
    "det": "det A  — determinant", "span": "span {u, v}  — all linear combinations",
    "independent": "independent [u, v]  — no nontrivial combination is 0",
    "sum": "∑ᵢ₌₀ⁿ e   — e added up for i = 0, 1, …, n   (type: sum i in 0..n: e)",
    "notin": "x ∉ S  — x is not a member of S   (type: notin)",
    "sub": "A ⊆ B  — every member of A is a member of B   (type: sub)",
    "cap": "A ∩ B  — members of both A and B   (type: cap)",
    "cup": "A ∪ B  — members of A or B (or both)   (type: cup)",
    "<=": "a ≤ b  — a is at most b   (type: <=)", ">=": "a ≥ b  — a is at least b   (type: >=)",
    "!=": "a ≠ b  — a and b are different   (type: !=)", "==": "a = b  — equal   (type: ==)",
    "*": "a · b  — times   (type: *)", "^": "x², xⁿ  — powers; Aᵀ transpose, A⁻¹ inverse   (type: x^2, A^T, A^-1)",
    "<-": "rw ←h  — rewrite right-to-left: replace h's right side by its left side   (type: <-)",
    "sqrt": "√x  — square root   (type: sqrt)", "pi": "π  — 3.14159…   (type: pi)",
    "N": "ℕ  — natural numbers 0, 1, 2, …   (type: N)", "Z": "ℤ  — integers …, -1, 0, 1, …   (type: Z)",
    "Q": "ℚ  — fractions   (type: Q)", "R": "ℝ  — real numbers   (type: R)", "C": "ℂ  — complex numbers   (type: C)",
}

KEYS = [  # (keys, what they do, help page)
    ("i a o O  Esc", "insert before / after / new line; back to NORMAL", "editing"),
    ("Enter (insert)", "new line, indented for proof steps under a claim", "editing"),
    ("K", "what is this? (word, symbol, verb, your definition, a library fact)", "notation"),
    ("gd", "go to where a name is defined", None),
    ("?", "hint ladder: question → moves → a finisher Lean confirms", "hints"),
    ("Space s", "search the library for a fact that closes the goal", "search"),
    ("Space i", "insert the last suggestion as the next line", "hints"),
    ("Space o", "outline the claim under the cursor: givens, what to show, … gaps", "paper"),
    ("Space =", "line up the reasons of every proof in a column", "paper"),
    ("Space t", "show / hide the Lean pane", "lean"),
    ("Space f", "facts by topic", "facts"),
    ("Space u", "paper notation ⇄ plain ASCII, whole file", "symbols"),
    ("Ctrl-k  Space n", "notation palette: every symbol, searchable", "notation"),
    ("Space c", "list of tutor chapters", "chapters"),
    ("gt  gT", "next / previous chapter (next / previous file in the folder)", "tutor"),
    ("]e  [e", "next / previous problem", "moving"),
    ("/  n  N", "search the file; next / previous match", "moving"),
    ("F1", "help", "index"),
    (":", "command line (Tab completes; see the list)", "commands"),
]


def verb_help(word: str) -> str | None:
    if word in VERBS:
        example, meaning, lean = VERBS[word]
        tail = f"\n   Lean: {lean}" if lean else ""
        return f"{word} — {meaning}\n   e.g. {example}{tail}"
    if word in WORDS:
        return WORDS[word]
    return None
