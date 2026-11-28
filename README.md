# qed

Math proofs with calculator muscle memory, checked by **Lean 4 + Mathlib**, in an editor with **vim keys**.

You never write Lean. Every line you type is translated to one Lean step, and Lean
answers on the right as you type. A ∎ means Lean's kernel checked the whole proof.

```
2 + 3*4                                        = 14  ✔
2^10 > 1000                                    true  ✔
all n in N: n^2 >= n + 1                       false — counterexample n = 0

claim even_sq: all n in Z: even n => even (n^2) ∎ verified by Lean
  take n                                       ✔     # ∀: the opponent picks n
  assume h                                     ✔     # h : n is even
  get k, hk from h                             ✔     # n = k + k
  pick 2*k^2                                   ✔     # ∃: you pick the witness
  rw hk                                        ✔
  ring                                         ✔  ∎
qed
```

### Or write it as on paper

```
Claim. For every n ∈ ℤ, if n is even then n² is even.        ∎ verified by Lean
Proof.
  Let n ∈ ℤ.                                                 ✔
  Suppose n is even.  (H)                                    ✔
  There is k ∈ ℤ with n = 2k, by (H).                        ✔
  Take m = 2k².                                              ✔
  Then n² = (2k)² = 2(2k²).                                  ✔  ∎
∎
```

One sentence per line, each starting with an opener you'd write on paper, labels like
`(H)` and reasons like `by (H)`, `since |x| ≥ 0` or `by the triangle inequality`. Type what
you'd say (`for all n in Z, if n is even then …`) and it appears in symbols. `Space o`
writes the outline of a claim (givens and what to show); `Space =` lines the reasons up in
a column. Lean checks every sentence and the whole proof. With `# qed: strict` in the
file, a sentence may use only the line above and what it cites, as a reader of a written
proof would judge it.

The words: **Let** x ∈ ℝ · **Let** m = n! + 1 · **Suppose** P · **Suppose, for
contradiction,** P · **Take** x = … · **There is** k ∈ ℤ with … · **Then / So / Hence /
Thus** P · **In particular** · **Similarly** · **Since** Q, P · **That is** · **First /
Next / Finally** (blocks) · **Case** P: / **Otherwise:** · **By induction on** n /
**Base case** / **Induction step** · **By strong induction on** n · **We prove the
contrapositive** · **Contradiction.** / **This contradicts** (*) · **We must show** ·
**It suffices to show** · **Done.** · `…` (a gap to fill later).

The full language: [docs/proof-language.md](docs/proof-language.md); examples:
`examples/09-paper-proofs.qed`; lessons: `qed tutor --paper`.

## Quick start

```sh
# 1. Lean toolchain (once): elan, then Mathlib's prebuilt cache (~6 GB in lean/.lake)
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh -s -- -y --default-toolchain none
cd lean && lake exe cache get && lake build && cd ..

# 2. qed itself
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'

# 3. go
.venv/bin/qed tutor            # 18 chapters: from 1 + 1 to groups and linear algebra, no proof experience needed
.venv/bin/qed tutor --paper    # the same 18 chapters, with proofs written as on paper
.venv/bin/qed myproofs.qed     # the editor
.venv/bin/qed check examples/03-numbers.qed --goals
.venv/bin/qed translate examples/03-numbers.qed   # see the Lean underneath
.venv/bin/qed check examples/09-paper-proofs.qed --goals   # proofs written as on paper
.venv/bin/qed outline myproofs.qed --line 5        # the outline of the claim on line 5
```

Lean loads once per session (a few seconds; longer on a machine short of memory). After
that each line answers in milliseconds, because Lean's answers are cached per line.

## The language

This section is the short-move language (`claim … qed`, one Lean tactic per line). Proofs
written as on paper use the sentences above instead; there `=` is equality, `⇒` is
"implies", `define a ⊕ b = |a + b| for a, b ∈ ℝ` defines an operation, and a matrix is
written `[1, 2; 3, 4]`. See [docs/proof-language.md](docs/proof-language.md).

| You type | Means | Lean |
|---|---|---|
| `2 + 3*4`, `7/2`, `5!`, `gcd(12, 18)`, `det [[1,2],[3,4]]` | compute (exact) | `#eval`, then proved equal |
| `let a := 5`, `f(x) := x^2 + 1` | define | `def` |
| `all x in R: P`, `some n in N: P` | for all / there exists | `∀ x : ℝ, P`, `∃ n : ℕ, P` |
| `=>  <=>  and  or  not` | logic | `→ ↔ ∧ ∨ ¬` |
| `==  !=  <  <=  in  sub  dvd` | relations | `= ≠ < ≤ ∈ ⊆ ∣` |
| `even n`, `prime p`, `injective f`, `span {u, v}`, `independent [u, v]` | words | `Even`, `Nat.Prime`, `Function.Injective`, `Submodule.span`, `LinearIndependent` |
| `claim name: P` … `qed` | a proof | `theorem name : P := by …` |

Proof steps (one Lean tactic each):

| Goal looks like | Whose move | You write |
|---|---|---|
| `all x …` | opponent picks x | `take x` |
| `some x …` | you pick | `pick 7` |
| `P => Q` | suppose P | `assume h` |
| `P and Q`, `P <=> Q` | two parts | `split` |
| `P or Q` | choose a side | `left` / `right` |
| a given `h : some k, …` | unpack it | `get k, hk from h` |
| an equation | algebra / rewrite | `ring`, `rw h`, `calc` |
| an inequality | arithmetic | `linarith`, `nlinarith`, `positivity` |

Also `have h: P by …`, `use fact`, `cases h`, `contra h`, `unfold f`, `induct n as k ih`,
`ext x`, `show P`, `norm`, `simp`, `decide`, `omega`, `auto` (says which finisher worked),
`todo` (skip; marked ⚠). Anything unsupported: write Lean between backticks.

Literal-only lines are exact: integers by default, fractions when you divide, naturals
for primes and factorials.

### Paper notation

You type plain keys; the editor draws what you'd write on paper as soon as a word is
complete: `all` → `∀`, `some` → `∃`, `in` → `∈`, `=>` → `→`, `>=` → `≥`, `x^2` → `x²`,
`*` → `·`, `R` → `ℝ`, and `sum i in 0..n:` → `∑ᵢ₌₀ⁿ` (index and bounds on the sigma).
One backspace deletes a symbol, sigma included. Comments and raw Lean are never touched.
`Space u` switches the whole file between symbols and plain ASCII; both spellings are
the same qed (the lexer reads either, and they translate to identical Lean).

**Forgot how to type something?** `Ctrl-k` while typing (vim's digraph key), or `Space n`
in normal mode, opens the notation palette: every symbol and template, grouped (logic,
comparisons, sets, number systems, arithmetic, sums, subscripts, vectors & matrices,
Greek letters, proof moves). Type to search by symbol, typed form, name or meaning
("subset", "sigma", "for all"), Enter inserts. `K` on any symbol explains it.

**Matrices.** Rows are separated by `;`, and a line with an open bracket continues on
the next lines, so you can lay a matrix out in 2D:

```
let A := [2, 1;
          1, 3]
A * A                     = [5, 5; 5, 10]  ✔
```

With the cursor on a line that has a matrix (written or computed), the insight pane
draws it with real brackets (⎡ ⎤ ⎣ ⎦). `I_3` is the identity, `A^T`, `A^-1`, `det A` (or `|A|`).

**Subscripts and sequences.** `u_1` shows as `u₁` (also `x_n`, `alpha_2` → `α₂`); one-letter
and Greek names only, so `find_n` and `sq_nonneg` stay as typed. Declare a sequence with
`all u in N -> R^3`; then `u_i` means its i-th term, `i in 1..n` ranges over indices, and
`{u_1, ..., u_n}` is the set of its first n terms:

```
claim all_nonzero: all n in N, u in N -> R^3: (all i in 1..n: u_i != 0) => all v in {u_1, ..., u_n}: v != 0
  take n u
  assume h
  take v hv
  get i, hi, hiv from hv
  rw <-hiv
  use h(i, hi)
qed
```

**Chains.** As on paper (and in Python), a chain means every neighbouring pair holds:
`1+1 == 2 == 2*1` is `1 + 1 = 2 ∧ 2 = 2·1`. It works for `0 < x <= 1`, `x in A sub B`,
`A sub B sub C`, `a dvd b dvd c`, congruences `17 equiv 5 equiv 2 (mod 3)` (≡, one
modulus per chain), equivalences `P <=> Q <=> R`, and subspaces
`span {u} sub span {u, v}` (Lean orders subspaces with ≤; qed translates). Chains that
don't say what they seem to are refused with an explanation: `a != b != c` (a could
equal c), `a < b > c` (one direction only), mixed families like `a < b dvd c`. Goals
show chains folded back (`0 < x ≤ 1`). A chain is an "and", so `split` proves it link
by link; `calc` is different: it proves `a = c` through the links.

**Groups and linear algebra.** Statements can range over any group or vector space:

```
claim solve_left: all G in Group, a x b in G: a * x == b => x == a^-1 * b
  take G a x b
  assume h
  calc x
     == a^-1 * (a * x)   by group
     == a^-1 * b         by rw h
qed

claim subgroup_chain: all G in Group, H K in Subgroup(G): H <= K => {1} <= H <= K <= G
claim kernel_add: all V W in VectorSpace(R), T in Lin(V, W), u v in V: u in ker T => v in ker T => u + v in ker T
```

`Group`, `CommGroup`, `Subgroup(G)`, `VectorSpace(R)`, `Subspace(V)`, `Lin(V, W)`, `ker T`,
`im T`, `closure {a}`, `normal H`, `order(g)`, `center(G)`; `1` and `a^-1`; `a * u` for a
scalar times a vector. Next to subgroups and subspaces, `{1}` / `{0}` mean the trivial
one and `G` / `V` the whole thing (Lean: ⊥ and ⊤), so chains read as on paper. `H sub K`
and `H <= K` both mean "subgroup of". Finishers `group` (only the group rules, never
commutativity) and `module` (vector identities). Goals show `G : Group`,
`H K : Subgroup(G)`, `T : Lin(V, W)`, `ker T`, `{1} ≤ H ≤ G`.

**Reserved letters.** `N Z Q R C` always mean ℕ ℤ ℚ ℝ ℂ (and `pi`, `empty` mean π, ∅), so
qed refuses them as variable names and suggests another (`r`, `R_1` → `R₁`). Greek letters
(`alpha` … `omega`, `Gamma` … `Omega`) are ordinary variable names drawn as α … Ω.

**Your own aliases.** `qed config` creates `~/.qed/config.toml`:

```toml
symbols = true          # start in paper notation
[aliases]
fa = "∀"                # type fa, see ∀
eps = "ε"
"<<" = "≤"
```

Files are always saved in qed's standard spelling, so they work for people without your
aliases. `:aliases` lists yours.

## The tutor

`qed tutor` assumes you have never written a proof. Eighteen chapters, each built only on
the ones before (a test enforces this):

| | Chapter | You learn |
|---|---|---|
| 0–3 | Start, numbers, true/false, "for all" | the editor; statements and chains (a = b = c); variables; counterexamples |
| 4 | Your first proof | what a proof is; **the proof loop**: READ the main symbol → MOVE → USE the givens → FINISH |
| 5–8 | If-then, rewriting, there-exists, and/or/iff | `assume` `linarith` `use` · `rw` `calc` `have` · `pick` `norm` · `split` `left` `right` `cases` `get` |
| 9–10 | Definitions, contradiction | even/odd/divides as hidden ∃ (the first long chains) · `contra` `omega` |
| 11–13 | Inequalities, sets, induction | `nlinarith with` facts, the hint ladder and search · ⊆ ∩ ∪ `ext` injective · ∑ and `induct` |
| 14 | Boss level | long chains with few hints, `auto`, `show` |
| 15 | Vectors, matrices, subscripts | matrices with `;` rows, span, sequences u₁ … uₙ and {u₁, …, uₙ} |
| 16 | Groups | the three group rules, `group`, solving equations, abelian groups, subgroups, {1} ≤ H ≤ K ≤ G |
| 17 | Linear algebra | vector spaces, subspaces, {0} ≤ U ∩ W ≤ U ≤ U + W ≤ V, linear maps, kernel, image |

Every chapter teaches the idea on paper first, then the qed word, then a worked example
with the solution shown line by line (each line annotated with its step of the loop and
the sentence you'd write on paper), then exercises that change one small thing at a time.
Answers sit at the bottom of each chapter. When nothing is left to fix, qed says so;
`:next` opens the next chapter. `scripts/check_tutor.py` verifies every worked example and
every answer with Lean.

**`qed tutor --paper`** is the same eighteen chapters with proofs written as on paper. The
loop reads READ → OPEN (the sentence the main symbol asks for: Let, Suppose, Take, …) →
USE what you know (There is …, by (H)) → CLOSE (Then <what's left>.). Chapter by chapter it
teaches `Claim.`/`Proof.`/`∎`, `Let`, `Then`, `…` (4) · `Suppose`, labels, `by (H)` (5) ·
chains, `since`, `First,` blocks (6) · `Take` (7) · cases (8) · `There is`, `That is` (9) ·
`Contradiction`, opposites, counterexamples, the contrapositive (10) · library facts by
name (11) · sets and functions: ∖ ᶜ ∘, images, surjective (12) · `by induction`, `by strong
induction` (13) · `We must show`, primes, `Space o` (14). Every chapter runs in strict
mode, so each sentence says what it follows from. Answers fill the `…` gaps;
`scripts/check_tutor.py --paper` checks it all, including the teaching order.

## Editor keys

All the usual vi editing (`hjkl w b gg 42G 0 $ r dd yy p u Ctrl-r .`, counts, visual mode). Plus:

| Key | Does |
|---|---|
| `K` | what is this? (verb, word, symbol, your definition, or the Mathlib fact; on a blank spot, the line's first word) |
| `gd` | jump to a definition |
| `?` | hint ladder: question → moves that fit → a finisher Lean confirms |
| `Space s` | search Mathlib for a fact that closes the goal (`exact?`) |
| `Space i` | insert the last suggestion as the next step |
| `Space t` | toggle the Lean pane |
| `Space f` | fact list by topic |
| `Space u` | paper notation ⇄ plain ASCII, whole file |
| `Ctrl-k` (insert) / `Space n` | notation palette: every symbol by group, searchable |
| `Tab` `Shift-Tab` (insert) | move the line right / left by `indent` spaces (2; set it in `~/.qed/config.toml`) |
| `/` `n` `N` | search the file, like vim |
| `]e` `[e` | next / previous problem |
| `:w :q :wq :e file` | as in vim |
| `:export [file]` | write the Lean 4 that Lean accepted |
| `gt` `gT` · `:next` `:prev` | next / previous chapter (any folder of .qed files); saves first |
| `Space c` · `:chapters` | list of tutor chapters (done / open); Enter opens one |
| `F1` · `:help [topic]` | the help viewer (see below) |
| `:` then `Tab` | command line with completion: every command, what it does, its shortcut |
| `:set rnu` | relative line numbers |
| `:tutor [N]` | lessons (chapter N; `:tutor!` starts over) |

### Help

`F1` or `:help` opens a scrollable help viewer, built from qed's own tables so it lists
every command, key and proof move. Scroll with `j`/`k`, `Ctrl-d`/`Ctrl-u`, `gg`/`G`,
search with `/`. Enter (or `K`, `Ctrl-]`) follows a `|link|`, Backspace goes back, `q` (or
`:q`) closes. Jump straight to a page with `:help next`, `:help take`, `:help Space s`,
`:help matrices`; anything else lists the pages that mention it. Every command has a
page with its shortcut, and a test checks that no link leads nowhere. Output too long
for the insight pane (fact lists, for example) opens in the same viewer.

## How it works

```
.qed text ─▶ qed/lang   line parser + Pratt expression parser ─▶ Lean 4 text
          ─▶ qed/engine persistent Lean REPL (leanprover-community/repl), cached per line,
                        every finished proof re-checked by the kernel, friendly errors
          ─▶ qed/tui    prompt_toolkit editor   ·   qed/cli  check / translate / eval
```

- `lean/` pins Mathlib **v4.35.0**. `lean/Qed/Prelude.lean` imports only the slice of
  Mathlib qed talks about, which loads several times faster than all of Mathlib.
- `pick` uses `use (discharger := skip)` so Lean never finishes a goal behind your back.
- `facts/starter.json` is built from Lean itself (`scripts/build_facts.py`), so fact
  statements can't drift from Mathlib.

## Tests

```sh
.venv/bin/pytest            # parser, translation (golden files), insights, editor keys,
                            # and end-to-end against real Lean (skipped if not built)
```
