---
name: qed
description: >-
  Write, check and fix mathematical proofs in qed, the plain-language proof language whose every line is verified by Lean 4 + Mathlib (files ending in .qed, the `qed` command, the qed editor and tutor). Use this skill whenever the user asks to prove, formalize, verify or check a mathematical statement in qed or "with Lean but without writing Lean", wants a .qed file written or repaired, pastes a paper proof to turn into a checked one, asks what a qed error or goal means, or works on qed's tutor chapters, examples or syntax — for any area: arithmetic and identities, inequalities, logic and quantifiers, parity / divisibility / congruences, sets and functions, induction and sums, limits written with ε, vectors and matrices, groups and subgroups, vector spaces and linear maps. Use it even if the user only says "prove this in qed" or "make this check".
---

# Writing proofs in qed

qed is a small language for mathematical proofs. Each line of a proof is one
step a mathematician would write on paper ("Let x be arbitrary", "Take n = 7",
"Suppose h") and is translated to exactly one Lean 4 tactic; Lean's kernel then
checks the whole proof. A proof is finished when `qed check` prints
`∎ verified by Lean` for its claim. Nothing else counts as done.

This file is the working guide. Read it first; open a reference only when you need it:

| Reference | Read it when |
|---|---|
| `references/syntax.md` | you need the exact form of an expression, type, binder, chain or literal |
| `references/moves.md` | you want every proof move with its Lean meaning and an example |
| `references/domains.md` | you are proving something in a specific area (number theory, sets, induction, limits, matrices, groups, linear algebra …): verified recipes and the library facts that area needs |
| `references/errors.md` | `qed check` printed ✘, ⚠, `false` or `?` and you need the fix |
| `references/tool.md` | the user asks about the editor, keys, tutor, config, aliases or the CLI |

## Running qed

`scripts/qed` (in this skill folder) finds the installed `qed` and runs it:

```bash
<skill>/scripts/qed check proof.qed --goals     # check, showing the goal after every step
<skill>/scripts/qed suggest proof.qed --line 7  # the goal at line 7 and what Lean suggests there
<skill>/scripts/qed translate proof.qed         # the Lean 4 the file becomes
<skill>/scripts/qed check proof.qed --lean out.lean   # also write the Lean that Lean accepted
```

If the wrapper can't find qed, it says how to set `QED_HOME`. Each run starts Lean
(a few seconds, longer on a busy machine), then checks the whole file. Write the
file, check, read the output, edit, check again.

## The workflow

1. **State the claim exactly.** Turn the statement into one `claim` line with
   every variable bound and typed (`all x in R:`, `some n in N:`). Decide the
   number system on purpose: ℕ, ℤ, ℚ and ℝ behave differently (subtraction and
   division in ℕ and ℤ truncate).
2. **Check the statement before proving it.** Put `todo` as the only step and run
   `qed check`. If Lean prints `⚠ looks false: n = 0`, the statement is wrong:
   fix it before writing any proof.
3. **Prove it step by step with the proof loop** (next section). Write a few steps,
   check with `--goals`, read the goal after the last good step, continue.
4. **When stuck, ask Lean.** Replace the stuck step with `todo` and run
   `qed suggest file.qed --line N`. It prints the goal, the move that fits its
   shape, finishers Lean confirms, and a library fact that closes the goal.
5. **Finish.** Every claim must show `∎ verified by Lean`, with no ✘, no ⚠ and no
   `todo`. Report the result honestly. A `todo` is an unproved gap, so never
   present a proof containing one as complete.

When the user asked for a proof, deliver the `.qed` file (or its text), the
`qed check` output showing ∎, and, if they want it, the paper proof in words.
The qed lines read like a paper proof, so the two usually match line for line.

## The proof loop

Every proof is the same loop, repeated until no goal is left:

1. **READ** the goal (after ⊢ in the `--goals` output) and find its *main*,
   outermost symbol.
2. **MOVE**: the main symbol decides the move.
3. **USE** the givens (hypotheses above ⊢): unpack or rewrite with them.
4. **FINISH** when only a calculation is left.

| Goal's main symbol | Move | Paper sentence |
|---|---|---|
| `∀ x …` (also `A ⊆ B`, `H ≤ K`, `injective f`) | `take x` (for ⊆ / ≤: `take x hx`) | "Let x be arbitrary." The opponent picks x. |
| `P → Q` | `assume h` | "Suppose P." |
| `∃ x …` (also `even n`, `odd n`, `a ∣ b`, span membership after `rw`) | `pick 7` | "Take x = 7." You pick, and must then check the witness. |
| `P ∧ Q`, `P ↔ Q`, a chain `a < b ≤ c` | `split` | "We prove both parts." |
| `P ∨ Q` | `left` / `right` | "We show the first." |
| `¬P` | `assume h` (goal becomes False) | "Suppose P, for contradiction." |
| anything | `contra h` | "Suppose not." |
| `False` | find two clashing givens: `linarith`, `omega`, `simp at h` | "Contradiction." |
| a statement about every n ∈ ℕ | `induct n as k ih` | "By induction on n." |
| set / function equality | `ext x` | "Same members." |

| A given h says | Use it with |
|---|---|
| an equation `a = b` | `rw h` (left → right), `rw <-h` (right → left) |
| `P ∧ Q`, `x ∈ A ∩ B` | `get h1, h2 from h` |
| `∃ k, …`, `even n`, `odd n`, `a ∣ b`, `x ∈ f '' S` | `get k, hk from h` |
| `P ∨ Q`, `x ∈ A ∪ B` | `cases h as h1 \| h2` (then prove the goal twice) |
| `x ∈ {n ∈ S \| P n}` | `simp at h` |
| a definition you made with `let` | `unfold f at h` |
| exactly the goal | `use h` |
| a ∀ / → fact | `use h(x)`, `use h(x, hx)` (apply it) |

| Only a calculation left | Finisher |
|---|---|
| polynomial identity (commutative: numbers) | `ring` |
| identity in a group (no commutativity) | `group` |
| identity between vectors | `module` |
| concrete numbers (`7·7 = 49`, `3 ∣ 12`) | `norm` |
| follows *linearly* from the givens | `linarith` |
| needs products / squares of givens | `nlinarith` or `nlinarith with sq_nonneg(a - b)` |
| `0 ≤ e` / `0 < e` from the shape of e | `positivity` |
| whole-number linear facts (ℕ, ℤ) | `omega` |
| a finite concrete check | `decide` |
| simplification | `simp`, `simp at h`, `field_simp` (clears fractions) |
| a library fact | `use fact_name(args)` |
| don't know | `auto` (tries the finishers, reports which worked) |

## The language in one screen

```text
# comments start with #
2 + 3*4                      # a calculation: Lean computes it AND proves the result
2^10 > 1000                  # a statement: Lean decides it (true / false / counterexample)
let a := 5                   # a definition         f(x) := x^2 + 1   (parameter: f(x in R) := …)

claim name: STATEMENT        # a theorem; its proof is the indented lines below
  take x                     # one proof move per line, indented
  ring
qed                          # end of proof

claim short: 2 + 2 == 4 by norm          # one-line proof
```

Statements, typed in plain ASCII (the editor shows the right-hand symbols):

| Type | Means | Type | Means |
|---|---|---|---|
| `all x y in R:` | ∀ x y ∈ ℝ | `some n in N:` | ∃ n ∈ ℕ |
| `all x in R, n in N:` | two binder groups | `all x in S:` | ∀ x ∈ S (S a set) |
| `P => Q` | P → Q | `P <=> Q` | P ↔ Q |
| `and` `or` `not` | ∧ ∨ ¬ | `==` `!=` | = ≠ |
| `<` `<=` `>` `>=` | < ≤ > ≥ | `a dvd b` | a ∣ b |
| `x in A` `notin` | ∈ ∉ | `sub` `ssub` | ⊆ ⊂ |
| `cap` `cup` | ∩ ∪ | `{x in Z \| P}` `{1, 2}` | sets |
| `x^2` `a^-1` `A^T` | x² a⁻¹ Aᵀ | `5!` `17 mod 5` | factorial, remainder |
| `abs(x)` `sqrt x` `gcd(a, b)` | \|x\| √x gcd | `even n` `odd n` `prime p` | parity, primality |
| `a equiv b (mod n)` | a ≡ b (mod n) | `sum i in 0..n: e` | ∑ᵢ₌₀ⁿ e |
| `N Z Q R C` | ℕ ℤ ℚ ℝ ℂ | `R^3` `Mat(2, 2, R)` `Set(Z)` | ℝ³, matrices, sets |
| `[1, 2]` `[1, 2; 3, 4]` | vector, matrix | `A * v` `det A` `I_3` | product, determinant, identity |
| `u_1` `x_n` | u₁ xₙ | `u in N -> R` | a sequence; then `u_i` is its i-th term |
| `all G in Group, a b in G:` | any group | `Subgroup(G)` | subgroups |
| `all V in VectorSpace(R), u v in V:` | any vector space | `Subspace(V)` `Lin(V, W)` | subspaces, linear maps |
| `ker T` `im T` `T(v)` | kernel, image, apply | `span {u, v}` `independent [u, v]` | span, independence |

**Chains** mean every neighbouring pair: `0 < x <= 1` is `0 < x ∧ x ≤ 1`;
`a == b == c`, `x in A sub B`, `a dvd b dvd c`, `a equiv b equiv c (mod n)`,
`P <=> Q <=> R`, `{1} <= H <= K <= G`, `{0} <= U cap W <= U <= U + W <= V`.
Prove a chain with `split` (one goal per link). `a != b != c`, mixed directions
and mixed families are refused because they don't say what they seem to.

Step syntax worth memorizing:

```text
take a b                     assume h1 h2               pick 2*k^2   /   pick 1, 2
get k, hk from h             get M, hM from exists_nat_gt(1 / eps)     # unpack a given or a fact
cases h as h1 | h2           cases Int.even_or_odd(n) as he | ho
have h2: 2*x == 6 by linarith                         # a stepping stone, proved on the spot
rw h1, <-h2 at h3            rw mul_comm(a, b)          unfold f at h      simp at h
use h                        use H.mul_mem(ha, H.inv_mem(hb))          # apply a given / fact
nlinarith with sq_nonneg(a - b), h2                   # give a finisher extra facts
calc a^2                                              # a chain of equalities / inequalities
   == (b + 1)^2      by rw h
   <= c              by nlinarith
induct n as k ih             # two goals follow: the base case, then the step (with ih)
`any Lean tactic`            # escape hatch: a raw Lean step in backticks
```

## Pitfalls that cost the most time

- **Reserved letters.** `N Z Q R C`, `pi`, `empty`, `top`, `bot` always mean ℕ ℤ ℚ ℝ ℂ,
  π, ∅, ⊤, ⊥. They can't be variable names, so pick `M`, `N_0` (→ N₀), `r`, `S`
  instead. In ε–N proofs, call the threshold `M`.
- **Claim names that already exist in Mathlib** (`sq`, `flip`, `trans`, `dvd_add`,
  `small_set`, …) fail with "name is already taken". Use descriptive, specific
  names such as `odd_square_odd` or `kernel_add_closed`.
- **`pick` leaves the check to you.** After `pick 7` the goal is `7·7 = 49`; finish it
  with `norm`, `ring` or `linarith`. Lean is deliberately told not to do it silently.
- **`ring` is for commutative arithmetic.** On group elements use `group`; on
  vectors use `module`. qed's error message says this if you mix them up.
- **`linarith` only adds givens and multiplies them by constants.** Squares and
  products need `nlinarith` (often `with sq_nonneg(…)`) or `positivity`.
- **Number types of literals.** A line of literals is ℤ by default, ℚ with a `/`
  or a decimal, ℕ with `!`, `prime` or `choose`. Inside a claim, the binders
  decide. In ℕ, `2 - 5 = 0`; in ℤ, `7 / 2 = 3`. Bind variables in ℚ or ℝ when
  you mean real division.
- **⊆ and ≤ hide a ∀ and a →.** Prove `A ⊆ B` and `H ≤ K` with `take x hx` (or
  `take x` then `assume hx`). The same goes for `∀ v ∈ S:`.
- **Unpacking membership in a set-builder** needs `simp at hx`; for the goal side,
  use `simp`.
- **Subscripts** apply only to one-letter or Greek names: `u_1` → u₁, but
  `find_n` stays as written. `u_i` means "term i of u" only if `u` is a sequence
  (`u in N -> R`).
- **`take` names variables in order.** In `all G in Group, a b in G`, write
  `take G a b`. Group and vector-space structure is introduced for you.
- **A goal that suddenly disappears** ("✘ not needed") means the previous step
  already finished it (`simp`, `group` and `pick` can). Delete the extra line.
- **`todo` is a placeholder**, shown as ⚠. It is never part of a finished proof.
- **"⚠ `h` is never used"** means a given wasn't needed. Either the proof missed
  an idea, or the hypothesis really is superfluous; then name it `_h` to say so.

## When qed's words aren't enough

qed covers a deliberately small vocabulary. Lean's library (Mathlib) is far
larger, and every proof can reach it:

- **Use any Mathlib fact by name:** `use fact(args)`, `rw fact`, `get … from fact(args)`,
  `cases fact(args) as …`, `nlinarith with fact(args)`. `qed suggest` finds such facts.
  `K` in the editor (or `#check` via a `lean:` line) shows what a fact says.
- **Raw Lean steps:** put any tactic in backticks on its own line, e.g.
  `` `exact_mod_cast hn` ``, `` `field_simp` ``, `` `norm_num [Finset.sum_range_succ]` ``.
  Use this for casts between ℕ and ℝ, `interval_cases`, `push_neg`, or strong induction.
- **Raw Lean commands:** a line `lean: <command>` is sent to Lean as is (e.g. `lean: open Real`).
- **Lean expressions qed can't spell** go in backticks inside a statement or a step:
  ``claim card_range: all n in N: `(Finset.range n).card` == n by simp``.
- **Topics outside the loaded library.** qed loads a slice of Mathlib (numbers,
  sets, sums, matrices, spans, groups, linear maps). For limits, write the ε–M
  definition with quantifiers (`references/domains.md` has verified recipes).
  For derivatives, integrals, measure theory and so on, add the Mathlib module to
  `lean/Qed/Prelude.lean` in the qed repository and run `lake build Qed` there
  (see `references/tool.md`).

Prefer qed's own moves where they exist: they read as a proof, and qed's goal
display and error messages understand them. Use raw Lean only for the step that needs it.

## Translating a paper proof

Read the paper proof sentence by sentence; most sentences are one qed step:

| On paper | qed |
|---|---|
| Let x ∈ ℝ be arbitrary. | `take x` |
| Suppose x > 2. | `assume h` |
| Take n = 7. / Choose k = a + b. | `pick 7` / `pick a + b` |
| Since n is even, n = 2k for some k. | `get k, hk from h` (even gives n = k + k) |
| We prove both directions. | `split` |
| Case 1: … Case 2: … | `cases h as h1 \| h2` |
| Suppose not. | `contra h` |
| By (a stepping stone), … | `have h2: … by …` |
| Substituting x = 2y, … | `rw h` |
| a = b = c = d, by …, by …, by … | `calc` with one reason per line |
| By induction on n. | `induct n as k ih` |
| This follows by algebra / arithmetic. | `ring` / `linarith` / `norm` |

Mathlib's definitions sometimes differ from a textbook's. qed's `even n` means
`n = k + k`, not `2k`, and `odd n` means `n = 2k + 1`. After `get`, look at the
goal display, write the witness to match, and finish with `ring`.
