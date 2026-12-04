---
name: qed
description: >-
  Write, check and fix mathematical proofs in qed, where a proof is written as on paper (Claim. Proof. Let … Suppose … Then … ∎) and every sentence is verified by Lean 4 + Mathlib (files ending in .qed, the `qed` command, the qed editor and its two tutors). Use this skill whenever the user asks to prove, formalize, verify or check a mathematical statement in qed or "with Lean but without writing Lean", wants a .qed file written or repaired, pastes a paper proof to turn into a checked one, asks what a qed message or goal means, or works on qed's tutor chapters, examples or syntax — for any area: arithmetic and identities, inequalities, logic and quantifiers, parity / divisibility / congruences, sets and functions, induction and sums, limits written with ε, vectors and matrices, groups and subgroups, vector spaces and linear maps. Use it even if the user only says "prove this in qed" or "make this check".
---

# Writing proofs in qed

In qed a proof is written the way it is written on paper: a claim, then sentences,
one per line, each starting with an opener (Let, Suppose, Take, Then, There is,
Contradiction, Case, By induction …). Every sentence becomes one Lean 4 step whose
statement is the sentence's own formula, and Lean's kernel then checks the whole proof.
A proof is finished when `qed check` prints `∎ verified by Lean` on its claim. Nothing
else counts as done.

```text
Claim (square of an even number). For every n ∈ ℤ, if n is even then n² is even.   ∎ verified by Lean
Proof.
  Let n ∈ ℤ.                                         ✔
  Suppose n is even.  (H)                            ✔
  There is k ∈ ℤ with n = 2k, by (H).  (H2)          ✔
  Take m = 2k².                                      ✔
  Then n² = (2k)² = 2(2k²), by (H2).                 ✔  ∎
∎
```

qed also has an older **short-move style** (`claim name: … / take x / ring / qed`). Both
work in the same file. Write new proofs in paper style unless the user's file or request
uses the short moves; then follow `references/moves.md` and `references/syntax.md`.

| Reference | Read it when |
|---|---|
| `references/paper.md` | writing a paper-style proof: every sentence, reason, formula, pitfall, and verified recipes for each area (number theory, sets, induction, limits, matrices, groups, linear algebra …) |
| `references/errors.md` | `qed check` printed ✘, ⚠, `false` or `?` and you need the fix |
| `references/tool.md` | the user asks about the editor, keys, tutors, config, aliases or the CLI |
| `references/moves.md`, `references/syntax.md`, `references/domains.md` | the short-move style: moves, expression syntax, recipes and library facts by area (the facts help in both styles) |

## Running qed

`scripts/qed` (in this skill folder) finds the installed `qed` and runs it:

```bash
<skill>/scripts/qed check proof.qed --goals            # check, showing what's left after every line
<skill>/scripts/qed outline proof.qed --line 3 --write # write the outline of the claim on line 3 into the file
<skill>/scripts/qed suggest proof.qed --line 7         # what's left at line 7 and what Lean suggests
<skill>/scripts/qed format proof.qed --write           # line up the reasons in a column
<skill>/scripts/qed check proof.qed --lean out.lean    # also write the Lean that Lean accepted
```

If the wrapper can't find qed, it says how to set `QED_HOME`. Each run starts Lean (a
few seconds, longer on a busy machine), then checks the whole file. Write the file,
check, read the output, edit, check again.

## The workflow

1. **State the claim exactly.** Givens first, each a sentence (`Let x ∈ ℝ.`,
   `Let G be a group.`, `Suppose … . (*)`), then the statement. Bind every variable and
   choose the number system on purpose: ℕ, ℤ, ℚ and ℝ behave differently (subtraction
   in ℕ truncates).
2. **Write the outline and check it.** `qed outline FILE --line N --write` writes
   `Proof.`, the opening sentences the claim asks for (Let / Suppose / There is …), `…`
   gaps and `∎`. Check: the outline should be ✔ with ⚠ only on the gaps. If the claim says
   `⚠ looks false: …`, fix the statement first.
3. **Fill the gaps with the proof loop** (next section). Write a few sentences, check
   with `--goals`, read what's left after the last good line, continue.
4. **When stuck, ask Lean.** Leave a `…` where you are stuck and run
   `qed suggest FILE --line N`: it shows what's left and a library fact that closes it,
   which you cite as `…, by fact_name.`
5. **Finish.** Every claim must show `∎ verified by Lean`, with no ✘, no ⚠ and no `…`.
   Report honestly: a `…` (or a line "accepted for now") is an unproved gap.

When the user asked for a proof, deliver the `.qed` file (or its text) and the `qed
check` output showing ∎. The proof already reads as the paper proof.

## The proof loop: READ → OPEN → USE → CLOSE

1. **READ** what's left to show (after ⊢ in `--goals`; the hint in brackets names the
   opener that fits) and find its *main*, outermost symbol.
2. **OPEN** with the sentence that symbol asks for.
3. **USE** what you know (the lines above ⊢, shown with your labels).
4. **CLOSE** when only a calculation is left: state it, `Then … .`, often as a chain.

| What's left starts with | Sentence |
|---|---|
| `∀ x ∈ S` (also `A ⊆ B`, `H ≤ K`) | `Let x ∈ S.` · `Let x ∈ A.` · `Let ε > 0.` |
| `P ⇒ Q` | `Suppose P.  (H)` |
| `∃ x` (also even, odd, `a ∣ b`, `≡ (mod n)`, `w ∈ span{u, v}`) | `Take x = 7.` · `Take a = 1 and b = 2.` (you choose; then check) |
| `P and Q`, a chain | `Then P and Q.` · or `First, P.` / `Next, Q.` (indent lines to prove a part) |
| `P or Q` | `Then P.` (the side that holds) |
| `P ⇔ Q` | `First, if P then Q.` + block, `Next, if Q then P.` + block |
| `¬P`, `there is no …` | `Suppose P.` / `Suppose there is e ∈ ℝ with … .` … `Contradiction.` |
| anything (by contradiction) | `Suppose, for contradiction, <the opposite>.  (*)` … `Contradiction.` |
| `False` | `Contradiction.` (two known lines clash) |
| `u, v are independent` | `Let s, t ∈ ℝ with s u + t v = 0.` then show `s = 0 and t = 0` |
| `f is injective` | `Let a, b ∈ ℝ with f(a) = f(b).` then show `a = b` |
| set equality | `First, A ⊆ B.` + block, `Next, B ⊆ A.` + block |
| a statement about every n ∈ ℕ | `Let n ∈ ℕ.` `By induction on n.` `Base case (n = 0): …` `Induction step: Let k ∈ ℕ and suppose P(k).  (IH)` + block |

| You know | Use it with |
|---|---|
| an equation `x = 2y`  (H) | substitute in a chain: `Then x + y = 2y + y = 3y, by (H).` |
| `P and Q` | either part, directly (`Then …, by (H).`) |
| `P or Q`, `x ∈ A ∪ B` | `Case P:` + block, `Case Q:` + block |
| there is …, even, odd, `a ∣ b`, `x ∈ {u₁, …, uₙ}` | `There is k ∈ ℤ with n = 2k, by (H).` |
| a "for every" fact | `In particular, P.` or `…, by (H) with a = 2.` |
| a definition | `That is, P.` · `…, by definition of f.` |
| a library fact | `…, by sq_nonneg(a − b).` · `Choose N ∈ ℕ with N > 1/ε, by exists_nat_gt(1/ε).` |

| Close | Sentence |
|---|---|
| algebra, arithmetic, inequalities from what's known | `Then <what's left>.` (add `by (H)` for the line it uses) |
| a calculation in steps | `Then a = b = c ≤ d.` (each link checked; cites apply to every link) |
| needs a square ≥ 0 | `…, since (a − b)² ≥ 0.` |
| follows from the lines above | `Done.` |

## Sentences in one screen

```text
define a ⊕ b = |a + b| for a, b ∈ ℝ                     define f(x) = 2x + 3

Claim (name). Let V be a vector space. Let u, w ∈ V and t ∈ ℝ. Suppose w = t u. (*) Then … .
Proof.
  Let x ∈ ℝ.   Let s, t ∈ ℝ with s u + t v = 0.  (1)   Let ε > 0.   Let x ∈ A ∩ C.
  Suppose P.  (H)        Suppose there is e ∈ ℝ with P.   Suppose, for contradiction, P.   Suppose not.
  Take n = 7.            Take a = 1 and b = 2.            Take m = … .   (a choice still open)
  Let m = n! + 1.        (a new name for a value, never a choice)        Take x = 0.  (on a ¬∀: the counterexample)
  There is k ∈ ℤ with n = 2k, by (H).                     Choose N ∈ ℕ with N > 1/ε, by exists_nat_gt(1/ε).
  Then P.   So P.   Hence P.   In particular, P.   Similarly, P.   By (H), P.   P, since Q.   That is, P.
  Then a = b ≤ c < d, by (H) and (1).                     # a chain
  First, P.                                               # a block: the indented lines prove P
    …
  Case x ≥ 0:            Case x = 0:      Otherwise:      # cases, each with an indented block
    Similarly.                                            # a whole case, like the one before
  We prove the contrapositive: if x ≥ 2 then 3x ≠ 3.      By contraposition, suppose x ≥ 2.
  By induction on n.     Base case (n = 0): … .           Induction step: Let k ∈ ℕ and suppose … .  (IH)
  By strong induction on n.   Suppose for every m < n, P(m).  (IH)   (then the lines for n, not indented)
  We must show P.        It suffices to show P.           Done.        Contradiction.
  …                                                       # a gap: sentences still to write (⚠)
  `exact_mod_cast h`                                      # a raw Lean step
∎
```

Formulas are written with symbols or as you'd say them: `for all x in R`, `there is n in
N such that`, `there is no e in R with`, `if P then Q`, `P iff Q`, `n is even`, `x is
positive`, `n is divisible by 3`, `v1, v2 are independent`, `|x|`, `2k`, `s v1 + t v2`,
`x^2`, `v1` → v₁, `sum i in 0..n: (2i + 1)`, `{u1, ..., un}`, `a ≡ b (mod n)`, `A setminus B`,
`A^c`, `g circ f`, `f(A)`, `f^-1(B)`, `f is surjective`, `there is a prime p with …`, `it is
not true that P`. Reasons may name a fact in words: `by the triangle inequality`, `by the
distributive law`, `by linearity`, `by the case`. The full table is in `references/paper.md` §5.

**Strict mode.** A file with the line `# qed: strict` lets each sentence use only the line
above and the lines it cites, and refuses a `Done.` that would do work. Write strictly when
the proof is for a person to read (the paper tutor is strict): cite every line you use.

## Pitfalls that cost the most time

- **Every sentence starts with an opener**, one sentence per line. Prose like "Obviously
  …" is refused; two words side by side are prose, not a product.
- **Take only answers "there is"** (and even, odd, ∣, ≡, span). For "for every" write
  `Let`, for "if … then" write `Suppose`; qed refuses Take there.
- **A step that's too big** gets "I can't see why this follows from …": add the line in
  between, or a reason (`by (H)`, `since x² ≥ 0`, `by fact`). See `references/paper.md` §4
  for what one sentence can skip.
- **Cite what you use, and only that.** Without a reason a sentence uses the line above;
  arithmetic also sees every known fact, but substitution and "for every" facts need
  `by (label)`. A reason Lean didn't use is marked `⚠ true, but Lean's proof doesn't rest on (1): it
  follows from (H)` (✘ under strict): cite the line it names, or drop the reason. *So /
  Hence / Thus / Therefore* promise the line above is used; write *Then* when it isn't.
- **The last line of a block states what the block proves**, and cases must cover
  everything (cite the "or" line, or end with `Otherwise:`).
- **Don't reuse the claim's bound name** for your choice: obtain `N`, then `Take M = N.`
- **Reserved letters** `N Z Q R C` mean ℕ ℤ ℚ ℝ ℂ unless bound (`∃ N ∈ ℕ`) or declared
  (`Let A, B, C be sets`). After ∈ they always mean the number systems.
- **∑ takes the product after it**: write `∑ i in 0..n: (2i + 1)` with brackets.
- **ℕ subtraction truncates**; bind in ℤ or ℝ when you subtract.
- **A gap is not a proof.** `…` and lines "accepted for now" are ⚠; ∎ appears only without them.
- **The opposite must be the real opposite.** "Suppose, for contradiction" is checked: the
  opposite of `x ≤ 1` is `x > 1`, not `x ≥ 1`; of "for every x, P" it is "there is x with ¬P".
- **`Let x = e` names a value; `Take x = e` chooses one** for a "there is". Use Take for a witness.

## When qed's words aren't enough

- **Library facts** (Mathlib) by name: `…, by fact(args).`, `There is … with …, by fact(args).`
  `qed suggest` finds them; `references/domains.md` lists the useful ones per area.
- **A raw Lean step** in backticks on its own line, for the one step that needs it
  (`interval_cases`, `push_neg`, unusual casts).
- **A raw Lean command**: a line `lean: <command>`.
- **Topics outside the loaded library** (derivatives, integrals, …): add the Mathlib module
  to `lean/Qed/Prelude.lean` in the qed repository and run `lake build Qed` (`references/tool.md`).

## Translating a paper proof

Most sentences go over unchanged. Adjust these:

| On paper | qed |
|---|---|
| Let x be an arbitrary real number. | `Let x ∈ ℝ.` |
| Assume / suppose that P. | `Suppose P.  (H)` |
| Since n is even, n = 2k for some integer k. | `There is k ∈ ℤ with n = 2k, by (H).` |
| Choose / take / set k = a + b. | `Take k = a + b.` (only when something must be shown to exist; else `Let k = a + b.`) |
| We prove both directions. | `First, if P then Q.` + block, `Next, if Q then P.` + block |
| Case 1: … Case 2: … | `Case P:` + block, `Case Q:` + block |
| Suppose, to the contrary, that … | `Suppose, for contradiction, … .  (*)` |
| a = b = c = d, by (1), by algebra, by (2) | `Then a = b = c = d, by (1) and (2).` |
| …, which is impossible. | `Contradiction.` |
| "Clearly" / "it is easy to see" | the sentence itself; if Lean can't see it, add the missing step |
