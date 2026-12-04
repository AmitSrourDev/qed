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
  Take x = 0.                                          not for every x: the counterexample
  Let m = n! + 1.                                      a new name for a value
  There is k ∈ ℤ with n = 2k, by (H).                  use a line that says "there is"
  Then P.  So P.  Hence P.  In particular, P.          P follows from the line above
  Similarly, P.                                        … the way the line above did
  By (H), P.   P, by (1) with a = 2.   Since Q, P.     … from what you cite
  P, by the case.   P, by the triangle inequality.     the case you're in; a fact by its name
  Then a = b ≤ c.                                      a chain: each link is checked
  That is, P.                                          the line above, definition written out
  Contradiction.   This contradicts (*).              two lines clash
  We must show P.   It suffices to show P.             restate / reduce what's left
  First, P.  (indented lines prove it)                 a step with its own proof
  Case P:  … Case Q: …  Otherwise: …                   cases that cover everything
    Similarly.                                         a case like the one before
  We prove the contrapositive: if ¬Q then ¬P.          for if P then Q
  By induction on n.  Base case: …  Induction step: Let k ∈ ℕ and suppose … (IH).
  By strong induction on n.  Suppose for every m < n, P(m). (IH)   then the lines for n
  Done.                                                it follows
  …                                                    sentences still to write (⚠)

TYPE AS YOU SAY IT
  for all x in R ...   → ∀ x ∈ ℝ      there exists / there is (in a claim) → ∃
  implies, =>  → ⇒      iff, <=> → ⇔   x not in A → x ∉ A    A subset B → A ⊆ B
  v1 → v₁   2k, s v1 + t v2 (products)   n is even   v1, v2 are independent   |x|
  a (+) b → a ⊕ b, after  define a ⊕ b = |a + b| for a, b ∈ ℝ
  A setminus B → A ∖ B   A^c → Aᶜ   g circ f → g ∘ f   f^-1(B) → f⁻¹(B)   f is surjective
  it is not true that P → ¬(P)     there is a prime p with …
  Words of the sentence stay words: Let, and, In particular, there is.

REASONS
  A reason you give is what Lean must use:  …, by (1)   …, by add_pow   …, since 2x = 6.
  So / Hence / Thus / Therefore say "from the line above": Lean must use that line.
  Then says only "this holds". A true line whose reason Lean didn't use is marked
  ⚠ true, but Lean's proof doesn't rest on (1): it follows from (H) — cite that, or drop the reason.
  Sure the step follows from (1)?  :report  opens a pre-filled issue for qed's authors.

STRICT MODE
  A line  # qed: strict  in the file: each sentence may use only the line above and
  the lines it cites, as a reader would judge it, and a reason Lean didn't use is ✘.
  The paper tutor is strict.

KEYS
  Space o   outline: the givens and what to show, with … gaps      (:outline)
  Space =   line up the reasons in a column                        (:format)

The full language, with every rule: docs/proof-language.md in the qed folder.
The lessons, from your first proof to linear algebra:  qed tutor  (or :tutor)

See also: |tutor| · |results| · |hints| · |notation|""",
    "tutor": """Tutor
═════
  qed tutor           (in the shell) opens the first unfinished chapter: proofs written
                      as on paper (Claim. Proof. Let … ∎)
  qed tutor --script  the same lessons in the short-move language (claim … qed, one
                      Lean step per line)
  :tutor 5            open chapter 5               :tutor! start over (fresh copies)
  :tutor script 5     chapter 5 of the short-move tutor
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
In a proof written as on paper:
  1. READ    what's left to show (the goal pane, after ⊢). Find its main, outermost symbol.
  2. OPEN    write the sentence that symbol asks for:
               ∀ Let x ∈ ℝ. · ⇒ Suppose P. (H) · ∃ Take x = … . · ¬ Suppose P. … Contradiction.
               ∧ both parts · ∨ the side that holds · ⇔ First, ⇒ … Next, ⇐ …
  3. USE     what you know (above ⊢): substitute, by (H) · There is k with …, by (H) · Case …:
  4. CLOSE   only a calculation left: state it.  Then a = b = c, by (H).
  Then READ again. Nothing left (✔ ∎)? Write ∎.
The goal pane names the opener for you (e.g. "for every … → Let x ∈ … .").

In the short-move style (claim … qed) the same loop reads READ → MOVE → USE → FINISH:
  ∀ take · → assume · ∃ pick · ∧ ↔ split · ∨ left / right · ¬ assume;
  rw h · get h1, h2 from h · cases h;  ring · norm · linarith · positivity · use h

See also: |paper| · |verbs| · |hints|""",
    "hints": """Getting unstuck: the hint ladder
════════════════════════════════
Put the cursor on the line where you're stuck (a … gap works well) and press ?

  ?  once     a guiding question about what's left
  ?  twice    the opener that fits (in a paper proof), or the moves (short-move style)
  ?  three    a sentence Lean confirms, e.g.  Then 0 ≤ x·y.   (short-move style: a finisher)
  Space i     insert that suggestion as your next line

From the shell:  qed suggest FILE --line N  says the same.
Nothing is ever filled in for you without asking.

See also: |search| · |loop| · |facts|""",
    "search": """Searching the library
═════════════════════
  Space s     ask Lean's library for one fact that finishes what's left
              (in a paper proof it offers a sentence:  Then 0 ≤ x·y, by mul_nonneg.)
  Space i     insert what it found
  K           on a fact's name: what it says
  Space f     browse facts by topic (or :facts topic)

See also: |facts| · |hints|""",
    "facts": """Facts
═════
Facts are results already proved in Lean's library (Mathlib), each with a name.
  :facts             the topics           :facts sets      one topic
In a paper proof, cite one as a reason:
  Then 2ab ≤ a² + b², by sq_nonneg(a − b).        There is N ∈ ℕ with N > 1/ε, by exists_nat_gt(1/ε).
Some have plain names too:  by the triangle inequality ·  by the distributive law ·  by linearity
In the short-move style:  use fact(args) · rw fact · nlinarith with sq_nonneg(a - b)

See also: |search|""",
    "lean": """The Lean underneath
═══════════════════
  Space t        show / hide the Lean pane: the Lean 4 behind the current proof
  :export [f]    write the Lean that Lean accepted to a .lean file
  qed translate FILE   (in the shell) print the whole translation

See also: |commands|""",
    "symbols": """Paper notation
══════════════
You type plain keys, the way you'd say the mathematics; qed draws the symbols when the
words are complete:
  for all → ∀   there is → ∃ (in a claim)   x in R → x ∈ ℝ   implies, => → ⇒   iff → ⇔
  >= → ≥   != → ≠   * → ·   x^2 → x²   v1 → v₁   alpha → α   sum i in 0..n: → ∑ᵢ₌₀ⁿ
In a proof sentence the words of the sentence stay words (Let, and, there is, In particular).
A set called C stays C; type CC for ℂ.  (Short-move style: all → ∀, some → ∃, => → →.)
One backspace deletes a symbol. Comments are never touched.
  Space u          switch the whole file: paper notation ⇄ plain ASCII
  :set ascii       the same, as a command (:set symbols to come back)
Both spellings mean the same thing and give the same Lean.

See also: |notation| · |aliases|""",
    "matrices": """Vectors and matrices
════════════════════
  [1, 2, 3]            a vector
  [1, 2; 3, 4]         a matrix: rows separated by ;
  define A = [2, 1;    a line with an open [ continues on the next,
              1, 3]    so a matrix can be laid out in rows
  A * v   A * B        products (shown as ·)     det A    A^T    A^-1    I_3
  [3, 5] ∈ span {[1, 1], [1, 2]}       prove it with  Take a = 1 and b = 2.
With the cursor on a matrix (written or computed), the insight pane draws it.
(Short-move style: let A := [2, 1; 1, 3]; Mat(2, 2, R) is the type of 2×2 real matrices.)

See also: |notation| · |subscripts|""",
    "subscripts": """Subscripts and sequences
════════════════════════
  v1 → v₁   u_n → uₙ   alpha2 → α₂     (one-letter or Greek names)
  Let u: ℕ → ℝ.            u is a sequence: u₀, u₁, u₂, …   (short-move style: all u in N -> R)
  uᵢ                       then means its i-th term
  i ∈ 1..n                 i runs over 1, 2, …, n
  {u₁, …, uₙ}              the set of its first n terms (type {u1, ..., un})
Example: if uᵢ ≠ 0 for every i ∈ 1..n, then v ≠ 0 for every v ∈ {u₁, …, uₙ}
(the paper tutor, chapter 15).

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
In a claim (paper style):
  Let G be a group.  Let a, b ∈ G.       any group, any elements      (an abelian group: a·b = b·a)
  1     a^-1 → a⁻¹                       identity and inverse; the operation is written · (type *)
  Then a·b·b⁻¹ = a·(b·b⁻¹) = a·1 = a.    a chain: each step one group rule (by mul_assoc, …)
  Let H, K be subgroups of G.            subgroups
  x ∈ H                                  "Then" knows 1 ∈ H, products and inverses stay in H
  H ≤ K                                  H is a subgroup of K: Let x ∈ H. … Then x ∈ K.
  {1} ≤ H ≤ K ≤ G                        a chain: First, {1} ≤ H. Next, … (one line per link)
  H ∩ K    closure {a}                   intersection; the subgroup generated by a
Rules by name: mul_assoc · mul_one · one_mul · mul_inv_cancel · inv_mul_cancel · mul_comm (abelian only)

Short-move style: all G in Group, a b in G: … · group · H.mul_mem(ha, hb) · bot_le · le_top

See also: |chains| · |linear-algebra|""",
    "linear-algebra": """Linear algebra
══════════════
In a claim (paper style):
  Let V be a vector space.  Let a ∈ ℝ and u, v ∈ V.     a real vector space, a scalar, vectors
  a u  ·  a·u  ·  a(u + v)                              a scalar times a vector
  Let U, W be subspaces of V.                           subspaces; "Then" knows 0, sums, multiples stay inside
  U ≤ W      U ∩ W      U + W                           inside · intersection · sum (all u + w)
  {0} ≤ U ∩ W ≤ U ≤ U + W ≤ V                           the subspace chain: one line per link
  Let T: V → W be linear.     T(v)                      a linear map, and T applied to v
  ker T    im T                                         kernel (v ∈ ker T means T(v) = 0) and image
  span {u, v}    u, v are independent                   all combinations · independence
Reasons in plain words: by linearity · by the distributive law

Short-move style: all V in VectorSpace(R) · Subspace(V) · Lin(V, W) · module · U.add_mem(hu, hv)
Concrete vectors and matrices ([1, 2; 3, 4], det, ℝ³): see |matrices|.

See also: |groups| · |chains|""",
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
  V  v           select lines / characters; then y copies, d deletes, p pastes over them
In INSERT mode, Enter indents proof steps under a claim; Ctrl-k opens the notation palette;
Tab / Shift-Tab move the line right / left (indent = 2 in ~/.qed/config.toml).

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
