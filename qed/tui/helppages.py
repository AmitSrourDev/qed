"""Help pages for the help viewer, generated from the real tables (commands, keys, verbs,
notation, chapters), so help can never fall behind what qed actually does.

Links are written |like this|; Enter on a link opens that page.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..help import KEYS, VERBS
from ..lang.notation import CATALOG, CATEGORIES
from .commands import BY_NAME, COMMANDS, TUTOR, TUTOR_HOME, TUTOR_PAPER, TUTOR_PAPER_HOME, is_done, is_tutor

LINK = re.compile(r"\|([^|\s][^|]*?)\|")
FOOTER = "\n\n─────\nEnter (or K, Ctrl-]) opens the link under the cursor · Backspace goes back · q closes · / searches"


def _title(text: str) -> str:
    return f"{text}\n{'═' * len(text)}\n"


def index() -> str:
    return _title("qed help") + """
Move with j / k (Ctrl-d, Ctrl-u for half a page). Put the cursor on a link (between bars) and
press Enter to open it. Backspace comes back here. q closes help.

START HERE
  |paper|        proofs written as on paper: Claim. Proof. Let … Then … ∎
  |tutor|        the lessons, and how to move between chapters
  |chapters|     every tutor chapter: open one with Enter
  |results|      what ✔ ∎ ✘ ⚠ false ? mean

PROVING
  |loop|         the proof loop: READ → MOVE → USE → FINISH
  |verbs|        every proof move (take, pick, assume, …)
  |hints|        stuck? the hint ladder
  |search|       find a library fact that closes the goal
  |facts|        library facts by topic
  |lean|         see the Lean 4 underneath

WRITING MATH
  |notation|     every symbol, and how to type it
  |symbols|      paper notation as you type, and Space u
  |matrices|     vectors and matrices
  |subscripts|   u₁ … uₙ, sequences, {u₁, …, uₙ}
  |chains|       a = b = c, 0 < x ≤ 1, a ≡ b ≡ c (mod n), U ⊆ W ⊆ V
  |groups|       groups, subgroups, {1} ≤ H ≤ K ≤ G
  |linear-algebra| vector spaces, subspaces, linear maps, kernels
  |reserved|     letters with a fixed meaning (ℕ ℤ ℚ ℝ ℂ)
  |aliases|      your own typing shortcuts

THE EDITOR
  |keys|         every shortcut
  |commands|     every :command
  |moving|       moving around (vim keys)
  |editing|      changing text (vim keys)
""" + FOOTER


def commands_page() -> str:
    width = max(len(c.usage) for c in COMMANDS) + 4
    lines = [_title("Commands"), "Type : then a command and Enter. Tab completes. Each name is a link.\n"]
    for c in COMMANDS:
        keys = f"   [{c.keys}]" if c.keys else ""
        link = f"|:{c.name}|"
        lines.append(f"  {link:<{width}} {c.summary}{keys}")
    lines.append("\n  :42            jump to line 42   [42G]")
    lines.append("\nAdd ! to force: :q! quits without saving, :e! opens without saving, :tutor! starts over.")
    lines.append("See also: |keys|")
    return "\n".join(lines) + FOOTER


def command_page(name: str) -> str:
    c = BY_NAME[name]
    other = ", ".join(f":{n}" for n in c.names[1:])
    out = [_title(f":{c.name}"), f"  {c.usage}", "", f"  {c.summary}."]
    if c.detail:
        out += ["", "  " + c.detail]
    if other:
        out += ["", f"  Also spelled: {other}"]
    if c.keys:
        out += ["", f"  Shortcut: {c.keys}"]
    out += ["", "See also: |commands| · |keys|"]
    return "\n".join(out) + FOOTER


def keys_page() -> str:
    width = max(len(k) for k, _, _ in KEYS) + 2
    out = [_title("Keys"), "All the usual vim editing works (see |moving|, |editing|). On top of that:\n"]
    for key, what, topic in KEYS:
        out.append(f"  {key:<{width}} {what}" + (f"   → |{topic}|" if topic else ""))
    return "\n".join(out) + "\n\nSee also: |commands|" + FOOTER


def verbs_page() -> str:
    width = max(len(v) for v in VERBS) + 2
    out = [_title("Proof moves"), "Each move is one line of a proof. Each name is a link.\n"]
    for verb, (_example, meaning, _lean) in VERBS.items():
        out.append(f"  {'|' + verb + '|':<{width + 2}} {meaning}")
    return "\n".join(out) + "\n\nSee also: |loop| · |hints|" + FOOTER


SEE_ALSO = {"take": "pick", "pick": "take", "assume": "contra", "split": "cases", "left": "right",
            "right": "left", "cases": "split", "get": "pick", "rw": "calc", "calc": "rw", "linarith": "nlinarith",
            "nlinarith": "linarith", "ring": "norm", "norm": "ring", "use": "have", "have": "use"}


def verb_page(verb: str) -> str:
    example, meaning, lean = VERBS[verb]
    out = [_title(verb), f"  {meaning}", "", "  Example:"]
    out += ["      " + line for line in example.splitlines()]
    if lean:
        out += ["", f"  Lean: {lean}"]
    extra = SEE_ALSO.get(verb)
    out += ["", "See also: " + (f"|{extra}| · " if extra else "") + "|verbs| · |loop|"]
    return "\n".join(out) + FOOTER


def notation_page() -> str:
    out = [_title("Notation"),
           "Press Ctrl-k while typing, or Space n, to search all of this and insert it.\n",
           "Groups:"]
    for cat in CATEGORIES:
        out.append(f"  |notation:{cat}|")
    out += ["", "See also: |symbols| · |matrices| · |subscripts| · |reserved| · |aliases|"]
    return "\n".join(out) + FOOTER


def notation_group(cat: str) -> str:
    from ..lang.notation import catalog

    items = [n for n in catalog() if n.category == cat]
    w1 = max(len(n.symbol) for n in items) + 2
    w2 = max(len(n.typed.replace("\n", " ")) for n in items) + 2
    out = [_title(cat), f"  {'see':<{w1}} {'type':<{w2}} meaning\n"]
    for n in items:
        out.append(f"  {n.symbol:<{w1}} {n.typed.replace(chr(10), ' '):<{w2}} {n.name}"
                   + (f": {n.meaning}" if n.meaning and n.meaning != n.name else ""))
    return "\n".join(out) + "\n\nSee also: |notation|" + FOOTER


def chapter_folder(current: Path | None) -> Path:
    """The tutor you're working in: the current file's folder if it's a tutor, else ~/.qed/tutor."""
    if current is not None and is_tutor(current):
        return current.parent
    return TUTOR_HOME if TUTOR_HOME.exists() else TUTOR


def is_source(folder: Path) -> bool:
    """The shipped lessons (not your copy in ~/.qed)."""
    return folder in (TUTOR, TUTOR_PAPER)


def chapters_page(current: Path | None = None) -> str:
    folder = chapter_folder(current)
    out = [_title("Tutor chapters"),
           "Move to a chapter and press Enter to open it.   gt / gT: next / previous chapter\n"]
    for path in sorted(folder.glob("*.qed")):
        text = path.read_text()
        m = re.search(r"Chapter \d+ · (.+)", text)
        title = m.group(1).strip() if m else path.stem
        todos = len(re.findall(r"^\s+(?:todo\b|…\s*$)", text, re.M))
        state = "✔ done" if is_done(path) and not todos else "open" + (f" · {todos} todo" if todos else "")
        here = "  ◀ you are here" if current is not None and path.name == current.name else ""
        out.append(f"  |chapter:{path.name[:2]}|  {title:<44} {state}{here}")
    out += ["", "See also: |tutor|"]
    return "\n".join(out) + FOOTER


STATIC = {
    "paper": """Proofs written as on paper
══════════════════════════
  Claim (name). Let x ∈ ℝ. If x > 2, then x² > 4.     givens first, then the statement
  Proof.
    Suppose x > 2.  (H)                                one sentence per line; (H) labels it
    Then x² > 2·2 = 4.                    by (H)       a reason, lined up on the right
  ∎                                                    Lean checks every line, then the whole proof

SENTENCES (each opener means one thing; the goal pane says which fits)
  Let x ∈ ℝ.  Let ε > 0.  Let s, t ∈ ℝ with … .        for all … / ⊆ / independent / injective
  Suppose P.                                           if P then …
  Suppose, for contradiction, P.   Suppose not.        not … (or anything)
  Take s = t + 1.                                      there is s …   (even: n = 2k)
  There is k ∈ ℤ with n = 2k, by (H).                  use a line that says "there is"
  Then P.  So P.  Hence P.  In particular, P.          P follows from the line above
  By (H), P.   P, by (1) with a = 2.   Since Q, P.     … from what you cite
  Then a = b ≤ c.                                      a chain: each link is checked
  That is, P.                                          the line above, definition written out
  Contradiction.   This contradicts (*).              two lines clash
  We must show P.   It suffices to show P.             restate / reduce what's left
  First, P.  (indented lines prove it)                 a step with its own proof
  Case P:  … Case Q: …  Otherwise: …                   cases that cover everything
  By induction on n.  Base case: …  Induction step: Let k ∈ ℕ and suppose … (IH).
  Done.                                                it follows
  …                                                    sentences still to write (⚠)

TYPE AS YOU SAY IT
  for all x in R ...   → ∀ x ∈ ℝ      there exists / there is (in a claim) → ∃
  implies, =>  → ⇒      iff, <=> → ⇔   x not in A → x ∉ A    A subset B → A ⊆ B
  v1 → v₁   2k, s v1 + t v2 (products)   n is even   v1, v2 are independent   |x|
  a (+) b → a ⊕ b, after  define a ⊕ b = |a + b| for a, b ∈ ℝ
  Words of the sentence stay words: Let, and, In particular, there is.

KEYS
  Space o   outline: the givens and what to show, with … gaps      (:outline)
  Space =   line up the reasons in a column                        (:format)

The full language, with every rule: docs/proof-language.md in the qed folder.
The lessons, from your first proof to linear algebra:  qed tutor --paper  (or :tutor paper)

See also: |tutor| · |results| · |hints| · |notation|""",
    "tutor": """Tutor
═════
  qed tutor          (in the shell) opens the first unfinished chapter
  qed tutor --paper  the same lessons, with proofs written as on paper (Claim. Proof. Let … ∎)
  :tutor 5           open chapter 5               :tutor! start over (fresh copies)
  :tutor paper 5     chapter 5 of the paper tutor
  gt   or :next      next chapter                  (saves your work first)
  gT   or :prev      previous chapter              (saves your work first)
  :chapters          list of chapters; Enter opens one   [Space c]

A chapter is finished when nothing is false, ✘ or ⚠ and no todo or … is left; qed says so.
Answers are at the bottom of each chapter. Your work lives in ~/.qed/tutor (and ~/.qed/tutor-paper).

See also: |chapters| · |results| · |loop|""",
    "results": """What the marks mean
═══════════════════
  ✔        Lean checked this line
  ∎        the whole proof is verified by Lean's kernel
  ✘        a problem; the insight pane explains it (]e jumps to the next one)
  ⚠        unfinished: a todo, a claim that looks false, or a given you never used
  false    Lean decided the statement is false (with a proof or a counterexample)
  ?        Lean couldn't settle it alone: write a claim and prove it
  = 14 ✔   a computed value, proved equal by Lean

See also: |hints| · |keys|""",
    "loop": """The proof loop
══════════════
  1. READ    the goal (the goal pane, after ⊢). Find its main, outermost symbol.
  2. MOVE    the main symbol tells you the move:
               ∀ take · → assume · ∃ pick · ∧ ↔ split · ∨ left / right · ¬ assume
  3. USE     your givens (above ⊢): rw h · get h1, h2 from h · cases h · get k, hk from h
  4. FINISH  only a calculation left: ring · norm · linarith · positivity · use h
  Then READ the new goal again. "no goals" → qed.

The goal pane names the move for you (e.g. "opponent picks → take").

See also: |verbs| · |hints|""",
    "hints": """Getting unstuck: the hint ladder
════════════════════════════════
Put the cursor on the line where you're stuck (a todo works well) and press ?

  ?  once     a guiding question about the goal's shape
  ?  twice    the moves that fit this shape
  ?  three    a finisher Lean confirms, or a move that makes progress
  Space i     insert that suggestion as your next line

Nothing is ever filled in for you without asking.

See also: |search| · |loop| · |facts|""",
    "search": """Searching the library
═════════════════════
  Space s     ask Lean's library for one fact that closes the goal (exact?)
  Space i     insert what it found, e.g.  use mul_nonneg(hx, hy)
  K           on a fact's name: what it says
  Space f     browse facts by topic (or :facts topic)

See also: |facts| · |hints|""",
    "facts": """Facts
═════
Facts are results already proved in Lean's library (Mathlib), each with a name.
  :facts             the topics           :facts sets      one topic
  use fact(args)     finish with a fact   rw fact          rewrite with one
  nlinarith with sq_nonneg(a - b)         give a finisher an extra fact

See also: |search|""",
    "lean": """The Lean underneath
═══════════════════
  Space t        show / hide the Lean pane: the Lean 4 behind the current proof
  :export [f]    write the Lean that Lean accepted to a .lean file
  qed translate FILE   (in the shell) print the whole translation

See also: |commands|""",
    "symbols": """Paper notation
══════════════
You type plain keys; qed draws the symbols when a word is complete:
  all → ∀   some → ∃   in → ∈   => → →   >= → ≥   != → ≠   * → ·
  x^2 → x²  R → ℝ      sum i in 0..n: → ∑ᵢ₌₀ⁿ      u_1 → u₁   alpha → α
One backspace deletes a symbol. Comments are never touched.
  Space u          switch the whole file: paper notation ⇄ plain ASCII
  :set ascii       the same, as a command (:set symbols to come back)
Both spellings mean the same thing and give the same Lean.

See also: |notation| · |aliases|""",
    "matrices": """Vectors and matrices
════════════════════
  [1, 2, 3]            a vector
  [1, 2; 3, 4]         a matrix: rows separated by ;
  let A := [2, 1;      a line with an open [ continues on the next,
            1, 3]      so a matrix can be laid out in rows
  A * v   A * B        products (shown as ·)     det A    A^T    A^-1    I_3
  Mat(2, 2, R)         the type of 2×2 real matrices
With the cursor on a matrix (written or computed), the insight pane draws it.

See also: |notation| · |subscripts|""",
    "subscripts": """Subscripts and sequences
════════════════════════
  u_1 → u₁   x_n → xₙ   alpha_2 → α₂     (one-letter or Greek names only)
  all u in N -> R          u is a sequence: u₀, u₁, u₂, …
  u_i                      then means its i-th term
  all i in 1..n: …         i runs over 1, 2, …, n
  {u_1, ..., u_n}          the set of its first n terms
Example: if every uᵢ ≠ 0 (i in 1..n), every v in {u₁, …, uₙ} is nonzero
(tutor chapter 15).

See also: |matrices| · |notation|""",
    "chains": """Chains: a = b = c
══════════════════
On paper, a chain says every neighbouring pair holds. qed reads it the same way
(Python does too):
  1 + 1 = 2 = 2·1           1 + 1 = 2  and  2 = 2·1      (type: 1+1 == 2 == 2*1)
  0 < x ≤ 1                 0 < x  and  x ≤ 1            (type: 0 < x <= 1)
  x ∈ A ⊆ B                 x ∈ A  and  A ⊆ B            (∈ only at the start)
  A ∩ B ⊆ A ⊆ A ∪ B         two inclusions
  2 ∣ 4 ∣ 12                2 ∣ 4  and  4 ∣ 12
  17 ≡ 5 ≡ 2 (mod 3)        congruences share one modulus  (type: 17 equiv 5 equiv 2 (mod 3))
  P ↔ Q ↔ R                 the statements are all equivalent
  span{u} ⊆ span{u, v}      subspaces nested by inclusion (Lean writes ≤)

Refused, with an explanation:
  a ≠ b ≠ c     it doesn't say all three differ (a could equal c): write the pairs
  a < b > c     a chain goes in one direction
  a < b ∣ c     relations from different families: write the parts with and

Proving a chain: it is an "and", so  split  gives one goal per link.
A chain claims every link; calc is different: it proves a = c THROUGH the links.

In number theory and group theory, a ≡ b (mod n) means n ∣ a − b: a and b lie in the
same class (coset) of nℤ. Prove one with  rw Int.modEq_iff_dvd , then a divisibility
proof (pick …). Subgroup chains {1} ≤ H ≤ K ≤ G and subspace chains {0} ≤ U ≤ W ≤ V
follow the same rule (see |groups|, |linear-algebra|).

See also: |notation:Chains| · |split| · |calc|""",
    "groups": """Groups and subgroups
════════════════════
  all G in Group, a b in G: …      any group G and any elements a, b of it
  all G in CommGroup               an abelian group (a·b = b·a)
  1     a^-1 → a⁻¹                 identity and inverse; the operation is written · (type *)
  group                            FINISH an equation using only the group rules
  rules by name (for calc / rw):   mul_assoc  mul_one  one_mul  mul_inv_cancel  inv_mul_cancel
  mul_comm(a, b)                   a·b = b·a, only in a CommGroup

  all H K in Subgroup(G)           subgroups of G
  x in H                           membership; facts H.one_mem  H.mul_mem(ha, hb)  H.inv_mem(ha)
  H <= K   (or H sub K)            H is a subgroup of K: every member of H is in K
  {1} <= H <= K <= G               a chain; {1} is the trivial subgroup, G the whole group
                                   (Lean writes them ⊥ and ⊤; facts bot_le, le_top)
  H cap K                          intersection (Lean: ⊓; facts inf_le_left, inf_le_right)
  closure {a}   normal H   order(g)   center(G)

To prove H ≤ K by elements: take x, assume hx, then show x ∈ K.

See also: |chains| · |linear-algebra| · |group|""",
    "linear-algebra": """Linear algebra
══════════════
  all V in VectorSpace(R), u v in V, a in R: …   any real vector space, vectors, scalars
  a * u → a·u                      scalar times vector (Lean: •)
  module                           FINISH identities like a·(u + v) = a·u + a·v
  all U W in Subspace(V)           subspaces; facts U.zero_mem  U.add_mem(hu, hv)  U.smul_mem(a, hu)
  U <= W   (or U sub W)            U is a subspace of W
  {0} <= U cap W <= U <= U + W <= V   the subspace chain (Lean: ⊥ ≤ U ⊓ W ≤ U ≤ U ⊔ W ≤ ⊤)
  all T in Lin(V, W)               linear maps; T(v) applies one
  facts                            map_add  map_smul  map_sub  map_zero
  ker T    im T                    kernel and image (subspaces); v ∈ ker T ↔ T(v) = 0 is LinearMap.mem_ker
  span {u, v}                      all combinations; Submodule.span_mono, Submodule.span_le

Concrete vectors and matrices ([1, 2; 3, 4], det, ℝ³): see |matrices|.

See also: |groups| · |chains| · |module|""",
    "reserved": """Reserved letters
════════════════
  N Z Q R C     always mean ℕ ℤ ℚ ℝ ℂ        pi → π        empty → ∅
They can't name variables; qed suggests another name (r, R_1 → R₁).
Greek letters (alpha … omega, Gamma … Omega) are ordinary variable names.

See also: |notation|""",
    "aliases": """Your own shortcuts
══════════════════
  qed config       (in the shell) creates ~/.qed/config.toml with examples
In its [aliases] section:   fa = "∀"    eps = "ε"    "<<" = "≤"
Files always save in qed's standard spelling, so they work for everyone.
  :aliases         show yours

See also: |symbols| · |notation|""",
    "moving": """Moving around (vim)
═══════════════════
  h j k l        left, down, up, right         w b e      by word
  0  $           start, end of line            gg  G      top, bottom
  42G   :42      line 42                        f x        to the next x on the line
  /text  n  N    search, next, previous         Ctrl-d Ctrl-u  half a page
  ]e  [e         next / previous problem

See also: |editing| · |keys|""",
    "editing": """Changing text (vim)
═══════════════════
  i a            insert before / after the cursor     o O   new line below / above
  Esc            back to NORMAL mode                  r x   replace / delete a character
  dd  yy  p      delete, copy, paste a line           u  Ctrl-r   undo, redo
  cw  ciw        change a word                        .     repeat the last change
In INSERT mode, Enter indents proof steps under a claim; Ctrl-k opens the notation palette.

See also: |moving| · |symbols|""",
}

ALIASES = {  # what people type after :help → page
    "claim": "paper", "proof": "paper", "sentences": "paper", "openers": "paper", "outline": ":outline",
    "space o": ":outline", "space =": ":format", "two columns": ":format", "?": "hints", "hint": "hints", "k": "keys", "gd": "keys", "space s": "search", "exact": "search",
    "space i": "hints", "space t": "lean", "space f": "facts", "space u": "symbols", "space n": "notation",
    "ctrl-k": "notation", "palette": "notation", "space c": "chapters", "gt": ":next", "gt next": ":next",
    "gT": ":prev", "]e": "moving", "[e": "moving", "back": ":prev", "previous": ":prev", "next chapter": ":next",
    "previous chapter": ":prev", "chapter": "chapters", "toc": "chapters", "sigma": "notation:Sums",
    "sum": "notation:Sums", "greek": "notation:Greek letters", "vim": "moving", "f1": "index",
    "chain": "chains", "congruence": "chains", "mod": "chains", "equiv": "chains", "transitive": "chains",
    "group theory": "groups", "subgroup": "groups", "subgroups": "groups", "linear algebra": "linear-algebra",
    "vector space": "linear-algebra", "subspace": "linear-algebra", "kernel": "linear-algebra", "ker": "linear-algebra",
    "linear map": "linear-algebra",
}


def resolve(query: str) -> str | list[str]:
    """A page id for what someone typed after :help, or the list of pages that mention it."""
    q = query.strip()
    if not q:
        return "index"
    low = q.lower()
    if q in ALIASES:
        return ALIASES[q]
    if low in ALIASES:
        return ALIASES[low]
    if low in STATIC or low in {"index", "commands", "keys", "verbs", "notation", "chapters"}:
        return low  # pages first: "chapters" is the list, ":chapters" the command
    if low.startswith("notation:"):
        cat = next((c for c in CATEGORIES if c.lower() == low.split(":", 1)[1]), None)
        if cat:
            return f"notation:{cat}"
    name = q.lstrip(":")
    if name.rstrip("!") in BY_NAME:
        return f":{BY_NAME[name.rstrip('!')].name}"
    if name in VERBS:
        return name
    cat = next((c for c in CATEGORIES if c.lower().startswith(low)), None)
    if cat:
        return f"notation:{cat}"
    hits = [t for t in all_topics() if low in page(t).lower()]
    return hits[0] if len(hits) == 1 else hits


def all_topics() -> list[str]:
    return (["index", "commands", "keys", "verbs", "notation", "chapters"] + list(STATIC)
            + [f":{c.name}" for c in COMMANDS] + list(VERBS) + [f"notation:{c}" for c in CATEGORIES])


def page(topic: str, current: Path | None = None) -> str:
    if topic == "index":
        return index()
    if topic == "commands":
        return commands_page()
    if topic == "keys":
        return keys_page()
    if topic == "verbs":
        return verbs_page()
    if topic == "notation":
        return notation_page()
    if topic == "chapters":
        return chapters_page(current)
    if topic.startswith("notation:"):
        return notation_group(topic.split(":", 1)[1])
    if topic.startswith(":"):
        return command_page(topic[1:])
    if topic in VERBS:
        return verb_page(topic)
    if topic in STATIC:
        return STATIC[topic] + FOOTER
    raise KeyError(topic)


def search_page(query: str, hits: list[str]) -> str:
    out = [_title(f"Help for “{query}”")]
    if not hits:
        out.append("  Nothing matches. Try |index|, |commands|, |keys| or |verbs|.")
    else:
        out.append("  These pages mention it:\n")
        out += [f"  |{t}|" for t in hits[:40]]
    return "\n".join(out) + FOOTER
