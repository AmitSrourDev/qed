# The tutor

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
