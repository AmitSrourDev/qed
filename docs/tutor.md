# The tutor

```sh
qed tutor              # proofs written as on paper (the default)
qed tutor --script     # the same lessons in the short-move language
qed tutor 7            # chapter 7          · qed tutor --reset   start over
```

`qed tutor` assumes you have never written a proof. Eighteen chapters, each built only on
the ones before (a test enforces this), teach you to write proofs in sentences —
`Claim.` · `Proof.` · `Let …` · `Suppose …` · `Then …` · `∎` — with Lean checking every one.

The loop every proof follows: READ the main symbol of what's left → OPEN with the sentence it
asks for (Let, Suppose, Take, …) → USE what you know (There is …, by (H)) → CLOSE
(Then <what's left>.). Chapter by chapter:

| | Chapter | You learn |
|---|---|---|
| 0–3 | Start, numbers, true or false, "for all" | the editor; statements and chains (a = b = c); variables; counterexamples |
| 4 | Your first proof | `Claim.` / `Proof.` / `∎`, `Let`, `Then`, and `…` (a gap to fill later) |
| 5 | If … then | `Suppose`, labels like `(H)`, reasons `by (H)` |
| 6 | Calculating | substitution, chains, `since`, `First,` blocks |
| 7 | There exists | `Take` (you choose the value) |
| 8 | And, or, if and only if | parts of a statement, cases |
| 9 | Even, odd, divides, congruences | `There is`, `That is` |
| 10 | Not, and proof by contradiction | `Contradiction`, opposites, counterexamples, the contrapositive |
| 11 | Inequalities, facts, getting unstuck | library facts by name |
| 12 | Sets and functions | ⊆ ∩ ∪ ∖ ᶜ ∘, images, injective and surjective |
| 13 | Sums and induction | `By induction`, `By strong induction`, ∑ |
| 14 | Boss level | `We must show`, primes, `Space o` (the outline), long proofs |
| 15 | Vectors, matrices, subscripts | matrices, span, sequences u₁ … uₙ |
| 16 | Groups | the three group rules, solving equations, subgroups, {1} ≤ H ≤ K ≤ G |
| 17 | Linear algebra | spaces, subspaces, linear maps, kernel, image |

Every chapter teaches the idea on paper first, then works an example sentence by sentence,
then gives exercises that change one small thing at a time, with `…` gaps for your
sentences. Answers sit at the bottom of each chapter. Every chapter runs in strict mode, so
each sentence says what it follows from, as a reader would judge it. When nothing is left to
fix, qed says so; `gt` (or `:next`) opens the next chapter and `:chapters` lists them all.
`scripts/check_tutor.py --paper` checks every worked example and answer with Lean, and the
teaching order.

## The short-move tutor: `qed tutor --script`

The same eighteen chapters in the short-move language, where every line is one Lean step
(`take x`, `assume h`, `pick 7`, `ring`) — for people who want to see how a proof assistant
works underneath. Its loop: READ the main symbol → MOVE → USE the givens → FINISH.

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

Each chapter's worked example shows the solution line by line, each line annotated with its
step of the loop and the sentence you'd write on paper. `scripts/check_tutor.py` verifies
every worked example and answer with Lean.
