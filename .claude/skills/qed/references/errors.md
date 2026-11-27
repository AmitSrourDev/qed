# Reading qed's output, and fixing problems

`qed check` prints a verdict at the end of each line, and with `--goals` the goal
after each step. Add `--raw` to see Lean's own error text under qed's sentence.

## Paper-style proofs (Claim. Proof. … ∎)

| At the end of a line | Means | What to do |
|---|---|---|
| `✔` / `✔  ∎` | Lean checked the sentence (and it finished the claim or block) | nothing |
| `∎ verified by Lean` (on the claim and on ∎) | the kernel checked the whole proof | done |
| `⚠ proved, except the … gaps` | gaps remain | fill every `…` |
| `⚠ … your part: still to show …` | an open gap | write the sentences that go there |
| `⚠ accepted for now — it should follow once the … above is filled` | a line after a gap | fill the gap above |
| `⚠ choose m — you need: …` | `Take m = … .` still open | put the value |
| `⚠ looks false: x = 1` (on the claim) | random testing found a counterexample | fix the claim |
| `✘ I can't see why this follows from …` | the step is too big for one sentence | add the line in between, or a reason: `by (H)`, `since …`, `by fact` |
| `✘ The two sides aren't equal by algebra …` | an equation that isn't an identity | check it with a number; if it rests on a line, cite it |
| `✘ This is false here: Lean proved the opposite …` | the sentence is wrong | fix it |
| `✘ There is nothing to let here …` / `… nothing to suppose here …` | the opener doesn't fit what's left (shown in the message) | use the opener the goal asks for (`--goals` hint) |
| `✘ What's left says 'for every …': that value is given to you, not chosen` | `Take` on a ∀ (or ⇒) goal | `Let x ∈ … .` (or `Suppose … .`) |
| `✘ That's not what's left to show. Left to show: …` | `We must show P.` with the wrong P | restate exactly what's left |
| `✘ I don't see the contradiction yet …` | no two known lines clash yet | state the clash as a line first (`Then −1 ≥ 0.`) |
| `✘ I can't get this from … Is that the fact that says 'there is …'?` | `There is …` from the wrong line | cite the line (or fact) that says "there is" |
| `✘ I can't see why these cases cover everything` | cases don't exhaust | cite the "or" line, or make the last case `Otherwise:` |
| `✘ this part isn't finished — still to show …` | a block ends with its goal open | add the closing line of the block |
| `✘ not finished yet — still to show …` (on ∎) | the proof stops early | continue |
| `✘ not needed — already proved above` | a sentence after the claim was finished | delete it (a restatement of the finished goal is accepted) |
| `✘ no line is labelled (7) yet` | the reason cites a missing label | put `(7)` at the end of the line you mean |
| `✘ `Obviously we` reads as words, not mathematics` / `I can't read this sentence …` | no opener, or prose | start with an opener (`references/paper.md` §2) |
| `✘ `x` isn't known here …` | an undeclared name | declare it in the givens (`Let x ∈ ℝ.`) or a `Let` |
| `✘ ⊕ isn't defined yet` | your operation has no `define` | `define a ⊕ b = … for a, b ∈ ℝ` before the claim |

## The short-move style (claim name: … qed)

## Verdicts

| Mark | Meaning | What to do |
|---|---|---|
| `= 14 ✔` | computed and proved equal | nothing |
| `= 14` (no ✔) | computed, equality not proof-checked | fine for exploration; not a proof |
| `true ✔` | the statement was proved automatically | nothing |
| `false ✔` / `false — counterexample n = 0` | Lean proved the negation, or found a counterexample by testing | the statement is false: fix it |
| `? not settled automatically` | true or false, Lean couldn't decide alone | write it as a `claim` and prove it |
| `✔` | the step was accepted | read the next goal |
| `∎ verified by Lean` | the whole claim is proved (the kernel re-checked it) | done |
| `⚠ proved, except the todo steps` | there are `todo` gaps | fill them |
| `⚠ looks false: n = 0` | random testing found a counterexample to the claim | fix the statement before proving |
| `⚠ h is never used` | a given was introduced but not needed | missing idea, or rename it `_h` |
| `✘ …` | Lean rejected the line; the sentence says why | see below |
| `… 1 goal left to prove` | the proof stops early (no `qed` yet) | continue |
| (blank, after an error) | blocked by the error above | fix the first error first |

Always fix the **first** ✘ in a proof: every later step depends on it.

## Error messages

| Message (qed's sentence) | Cause | Fix |
|---|---|---|
| This goal says 'for all' — the value is GIVEN to you, not chosen. Use `take x` first. | `pick` on a ∀ goal | `take x`; `pick` only answers ∃ |
| `pick` answers a 'there exists' goal, but this goal is … | `pick` on a non-∃ goal | READ the main symbol again |
| Nothing to take: the goal isn't 'for all …' or 'if … then …' | `take` / `assume` on a goal without ∀ / → | maybe `unfold` first; or the next move is `split` / `get` |
| `split` needs an 'and' or 'iff' goal | wrong shape | for ∨ use `left`/`right` |
| The two sides aren't equal as polynomials. | `ring` failed: the identity is false, or a given must be used first | check the algebra (does the claim hold for small numbers?), or `rw h` first; for groups use `group`, for vectors `module` |
| ring needs a·b = b·a, which a group doesn't promise. | `ring` on group elements | `group`, or `calc` with `mul_assoc`, `mul_inv_cancel`, … |
| linarith couldn't get this from the givens by adding them up. | not linear, or a given is missing | which given is unused? squares or products need `nlinarith` (with `sq_nonneg(…)`) or `positivity`; add a `have` |
| positivity couldn't see why this is ≥ 0 / > 0 | the sign depends on hypotheses | `nlinarith` (it uses givens), or `positivity` after rewriting |
| Automatic simplification didn't make progress here. | `simp` / `norm` had nothing to do | a different move; `simp at h` for givens |
| `decide` only works on concrete, finite checks | variables in a `decide` | `norm`, `linarith`, `omega` |
| `x` isn't known here. Did you `take` it first, define it with `let`, or misspell it? | unknown name | take / define it; check the spelling; facts are case-sensitive (`Finset.sum_range_succ`) |
| `rw` needs the left side of the equation to appear in the goal exactly as written. | the pattern isn't in the goal | look at the goal (`--goals`); maybe `rw <-h`, `rw h at h2`, or `ring` first to reshape |
| The name `foo` is already taken (it's a known fact in Mathlib). | claim name collides with Mathlib | rename the claim (`foo_example`, a descriptive name) |
| `R` always means ℝ (real numbers) in qed, so it can't name a variable. | reserved letter as a variable | rename (`r`, `R_1`, `M`) |
| Nothing left to prove — the proof was already complete before this line. | an extra step (`pick`, `simp`, `group` can finish goals) | delete the line |
| The fact doesn't match the goal exactly. | `use fact` with the wrong fact or arguments | check the statement with `K` / `#check`; adjust arguments; maybe `use` then prove what remains |
| Not finished yet — there is still something to prove. | final check found goals left | continue the proof; after `split` both parts need proofs |
| Lean gave up (too slow). | a heavy finisher on a large goal | a more specific step, a `have`, or a `calc` |
| auto couldn't finish this goal on its own. | no standard finisher closes it | take a structural step first, or `qed suggest` |
| a ≠ b ≠ c doesn't say all three differ … | chained ≠ | write the pairs with `and` |
| this chain goes up and down | mixed directions | one direction per chain |
| these relations don't chain together | mixed families (e.g. `<` with `∣`) | write the parts with `and` |
| ≡ needs its modulus | `a equiv b` without `(mod n)` | `a equiv b (mod n)` |
| {u₁, …, uₙ} needs a sequence u | the base isn't declared as a sequence | bind `u in N -> R` (or `-> R^3`) |
| unexpected '…' / expected '…' | a syntax slip | compare with `references/syntax.md` (often: missing `:` after a binder, `f (x)` with a space, `=` vs `==` is fine) |

## Common traps (no error, but wrong or stuck)

- **ℕ subtraction and ℤ division.** A statement like `n - 1 + 1 == n` is false at n = 0 in ℕ. Use ℤ or ℝ, or add a hypothesis.
- **The witness has the wrong shape.** `even n` is n = k + k (not 2k), so after `get k, hk from h` the target `even (n^2)` needs `pick 2*k^2` (n² = 2k² + 2k²).
- **Order of `take` names.** `take` follows the binder order of the statement, including membership proofs for `∀ x ∈ S`, ⊆ and ≤ (`take x hx`).
- **Two goals after `split` / `cases` / `induct`.** The goal display shows `(+1 more goal)`; finish the first, then the next appears. Group the moves in that order.
- **Inequality direction.** `a >= b` is `b <= a` to Lean; finishers handle both, but `rw` patterns must match what the goal display shows.
- **Casts between ℕ and ℝ** (e.g. `n : ℕ` used inside a real inequality) need raw Lean: `` `exact_mod_cast hn` ``, `` `push_cast` ``.
