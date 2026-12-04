# Proofs written as on paper — the language

A proof in qed is written the way you write it on paper: a claim, then sentences, one per
line, each saying something true. Lean 4 checks every sentence, and the whole proof again
at the end. You never see a Lean command; the words are the words of a proof.

```qed
Claim (no largest real). ∀ t ∈ ℝ ∃ s ∈ ℝ: s > t.
Proof.
  Let t ∈ ℝ.
  Take s = t + 1.
  Then s > t.
∎
```

Contents: 1 the shape · 2 formulas · 3 sentences · 4 labels and reasons · 5 what "then" may
skip · 6 strict mode · 7 the outline · 8 what qed answers · 9 limits.

## 1. The shape

```text
define a ⊕ b = |a + b| for a, b ∈ ℝ          a definition (parameters are real unless stated)

Claim (name). <givens>. <statement>.            Claim · Theorem · Lemma · Proposition · Corollary · Exercise
Proof.
  <sentence>.                     (label)        one sentence per line
  <sentence>.                     by (label)     a reason, lined up on the right (Space = or :format)
  First, <statement>.                            a block: the lines indented under it prove it
    <sentence>.
∎                                                ∎ · □ · qed
```

**Givens** come before the statement, as on paper:

| You write | Means |
|---|---|
| `Let v₁, v₂ ∈ ℝ³.` / `Let x, y ∈ ℝ and n ∈ ℕ.` | variables of the claim |
| `Let v₁, v₂ ∈ ℝⁿ.` | any dimension n |
| `Let V be a vector space.` / `Let G be a group.` / `Let G be an abelian group.` | a structure |
| `Let A, B, C be sets.` / `Let A be a subset of ℝ.` | sets |
| `Suppose w = t₁u₁ + t₂u₂. (*)` | a hypothesis, labelled for later |

The statement is the last sentence (`Then …`, `Prove that …` or just the formula).

## 2. Formulas

Write mathematics with its symbols, or say it in words; both mean the same. In the editor,
what you say turns into the symbol as you type (one backspace undoes it); prose words stay
words.

| Say / type | See | Meaning |
|---|---|---|
| `for all x in R:` · `for every` · `for each` | `∀ x ∈ ℝ:` | for all |
| `there exists s in R such that` · `there is` | `∃ s ∈ ℝ such that` | there exists (in a claim) |
| `there is no e in R with …` | `¬∃ e ∈ ℝ with …` | there is no |
| `… for every a in R` (after the formula) | `… ∀ a ∈ ℝ` | for all, written last |
| `for all eps > 0`, `there is N in N`, `for all n >= N` | `∀ ε > 0`, `∃ N ∈ ℕ`, `∀ n ≥ N` | bounded quantifiers |
| `if P then Q` · `P implies Q` · `P => Q` · `Q whenever P` | `P ⇒ Q` | implies |
| `P iff Q` · `P if and only if Q` · `P <=> Q` | `P ⇔ Q` | if and only if |
| `P and Q`, `P or Q`, `not P` | (unchanged) | and, or, not |
| `x in A`, `x not in A`, `A subset B`, `A cap B`, `A union B` | `x ∈ A`, `x ∉ A`, `A ⊆ B`, `A ∩ B`, `A ∪ B` | sets |
| `A setminus B`, `A^c` | `A ∖ B`, `Aᶜ` | difference, complement |
| `g circ f`, `f(A)`, `f^-1(B)` | `g ∘ f`, `f(A)`, `f⁻¹(B)` | composition, image, preimage |
| `it is not true that P` · `it is not the case that P` | `¬(P)` | not, for a whole statement |
| `there is a prime p with …` · `for every prime p, …` | | p ∈ ℕ and p is prime |
| `>=  <=  !=` | `≥ ≤ ≠` | relations; chains `a = b ≤ c` |
| `n is even`, `n is odd`, `p is prime`, `f is injective`, `f is surjective` | | predicates |
| `x is positive / negative / nonzero / non-negative` | | `x > 0`, `x < 0`, `x ≠ 0`, `x ≥ 0` |
| `n is divisible by 3`, `n is a multiple of 3`, `a divides b` | `3 ∣ n`, `a ∣ b` | divisibility |
| `x is at least 2`, `x is greater than y`, `A is a subset of B` | | comparisons |
| `v1, v2, v3 are independent` / `are dependent` | `v₁, v₂, v₃ are independent` | linear independence |
| `a, b are positive`, `u, v, w are distinct` | | each one / every pair |
| `2k`, `s v1 + t v2`, `t1u1`, `3(x + 1)`, `x^2` | `2k`, `s v₁ + t v₂`, `t₁u₁`, `3(x + 1)`, `x²` | multiplication by juxtaposition, powers |
| `v1`, `u_n`, `alpha`, `epsilon` | `v₁`, `uₙ`, `α`, `ε` | subscripts, Greek |
| `abs(x)` · `|x|` | `|x|` | absolute value; for a matrix, `|A|` is `det A` |
| `sum i in 0..n: (2i + 1)` | `∑ᵢ₌₀ⁿ (2i + 1)` | a sum (it takes the product after it: write `∑ᵢ₌₀ⁿ (2i + 1)`) |
| `a (+) b` · `a oplus b` | `a ⊕ b` | your own operation (also ⊗ ⊙ ⋆ ∘ △), after `define` |
| `R N Z Q`, `RR … CC` | `ℝ ℕ ℤ ℚ`, `ℂ` | number sets (after ∈ or →; a set called C stays C) |

## 3. Sentences

Every sentence starts with an opener. Each opener has one meaning, and becomes one Lean
step whose statement is your sentence's own formula — what you read is what Lean checked.

| Sentence | Use it when what's left to show is … | Lean |
|---|---|---|
| `Let x ∈ ℝ.` · `Let s, t ∈ ℝ with s·u + t·v = 0.` · `Let ε > 0.` · `Let x ∈ A ∩ C.` | for all …, A ⊆ B, independent, injective | `intro (x : ℝ) …` (unfolding the definition if needed) |
| `Suppose P.  (H)` | if P then … | `intro (H : P)` |
| `Suppose there is e ∈ ℝ with P.` | if (there is …) then … , or not (there is …) | `rintro ⟨e, h⟩` |
| `Suppose, for contradiction, P.  (*)` · `Suppose not.` | anything (most often a "not") | `intro` / `by_contra!` |
| `Take s = t + 1.` · `Choose N = 5.` | there is s … (even: n = 2k; divides: b = a·c) | `use t + 1` — from then on s means t + 1 |
| `Take x = 0.` | not (for every x, P): x is the counterexample | `push_neg; use 0` |
| `Let m = n! + 1.` · `Set m = …` · `Define m = …` | (anything) | m is a new name for n! + 1 — never a choice |
| `There is k ∈ ℤ with n = 2k, by (H).` · `Choose N ∈ ℕ with N > 1/ε, by fact(…)` · `There is a prime p with p ∣ n, by …` | (a line says there is …) | `obtain ⟨k, h⟩ := H` (and it finishes the goal if that is what's left) |
| `Then P.` · `We get P.` · bare `P.` | anything: P holds, given the lines above | `have h : P := by <a standard step>` |
| `So P.` · `Hence P.` · `Thus P.` · `Therefore P.` | anything: P follows **from the line above** (Lean must use it — see 4) | the same |
| `In particular, P.` | P is a special case of the line above (or of the cited one) | the same, filling in its "for all" |
| `Similarly, P.` | P follows the way the line above did | the same, trying the last step first |
| `By (H), P.` · `P, by (H).` · `Since Q, P.` · `P, since Q.` | P follows from (H), or from Q | the same, using what you cite |
| `Then a = b = c ≥ d.` (a chain) | each link follows | `calc` — gives a ≥ d |
| `That is, P.` | P is the line above with its definition written out | the same |
| `Contradiction.` · `This contradicts (*).` | two lines clash | proves False from them |
| `We show P.` · `We must show P.` · `It remains to show P.` | P is exactly what's left (restating) | `show P` |
| `It suffices to show P.` | P would give what's left | `suffices h : P` |
| `First, P.` + indented lines · `Next, P.` · `Finally, P.` | a step that needs its own proof | `have h : P := by …` |
| `Case P:` + indented lines · `Case Q:` … · `Otherwise:` | split into cases that cover everything (any number; Otherwise = none of the above) | `obtain h \| h : P ∨ Q`, one block each |
| `Similarly.` (the only line of a case) | this case goes like the one before | the case before, replayed with this case's assumption |
| `We prove the contrapositive: if ¬Q then ¬P.` · `We prove the contrapositive.` · `By contraposition, suppose ¬Q.` | if P then Q | `contrapose!` (checked to be the contrapositive) |
| `By induction on n.` then `Base case: …` and `Induction step: Let k ∈ ℕ and suppose P(k). (IH)` + lines | statements about every n ∈ ℕ | `induction' n with k IH` |
| `By strong induction on n.` then `Suppose for every m < n, P(m). (IH)` and the lines for n (not indented) | P(n) follows from smaller cases | `induction' n using Nat.strong_induction_on` |
| `Done.` · `This proves the claim.` | it follows from the lines above (refused in strict mode, unless the line above finished) | closes the goal |
| `…` | sentences still to write | open gap (⚠); the next line is accepted for now |
| `` `any Lean tactic` `` | anything qed can't say | as written |

A sentence that states exactly what was left to show finishes it, also with the numbers worked out
differently (`2·3 < 2x` for `2x > 6`) or for all letters at once (`Then ∀ a, b ∈ ℝ, …` after `Let a, b ∈ ℝ`).
`Let k ∈ ℕ and suppose P.` and `Suppose P, then Q.` are two sentences on one line. The last line of a block should state what the block proves.

## 4. Labels and reasons

A label at the end of a line names it: `(*)`, `(**)`, `(1)`, `(H)`, `(IH)`, `(H2)`. A reason
says what a line follows from, at the end (`… by (H).`) or the start (`By (H), …`):

| Reason | Means |
|---|---|
| `by (*)` · `by (1) and (2)` | those lines |
| `by (*) with a = −1` | line (*) with its "for all a" filled in |
| `since Q` · `because Q` | Lean first proves Q from the lines above, then uses it |
| `by definition of ⊕` · `by the definition` | unfold your definition |
| `by the induction hypothesis` · `by IH` | the line labelled (IH) |
| `by the case` | the assumption of the case you are in |
| `by the triangle inequality` · `by the distributive law` · `by linearity` · `by commutativity` · `by associativity` · `by transitivity` · `by the archimedean property` · `by uniqueness of inverses` · `by definition of absolute value` · `by squares are nonnegative` | the standard fact of that name |
| `by abs_nonneg(x)` · `by Finset.sum_range_succ` | a fact from Lean's library, by name |
| `by isUnit_iff_ne_zero.mpr(H)` · `by Matrix.nonsing_inv_mul and isUnit_iff_ne_zero.mpr(3)` | a library fact applied to your line (H) or (3); several facts may feed each other |
| `by e3(a, b)` | your earlier claim e3, with its letters filled in |
| `by line 7` | the fact stated on line 7 |
| `by assumption` · `by algebra` | (nothing specific — said for the reader) |

After `Suppose there is x ∈ ℝ³ with x ≠ 0 and M x = 0. (H)`, (H) is both what was said about x
(`by (H)` gives x ≠ 0) and the whole 'there is' statement (`by Matrix.exists_mulVec_eq_zero_iff.mp(H)`).

Without a reason, a sentence follows from the line above it (and anything qed can combine
with it — see 5).

**A reason is what the line rests on.** When a sentence gives a reason (`by (1)`, `by add_pow`,
`since 2x = 6`), Lean must use it: qed looks at the proof Lean built, and if the sentence is
true but the proof doesn't use the reason, the line is marked
`⚠ true, but Lean's proof doesn't rest on (1): it follows from (H)` (or `…: it holds on its own`). The
same goes for *so, hence, thus, therefore*, which say "from the line above": the line above
must be used. *Then* claims no source, so `Then (a + b)² = a² + 2ab + b².` after an unrelated
line is fine, while `So …` there is marked. A cited line counts when Lean's proof uses it
*and the same step fails without it* — a step like `subst_vars` that substitutes y = 3
everywhere touches a line without resting on it. A line saying the same thing counts as the
cited one, and a library fact counts in any namespace (`by mul_assoc` covers
`Matrix.mul_assoc`). Before marking a line, qed looks for a proof that does go
through the reason — cancelling, rewriting with it, using only it — so `So T(0) = 0, by (1).`
after `T(0) = T(0) + T(0)  (1)` is accepted even though Lean knows T(0) = 0 directly. The
mark is yellow, between ✔ and ✘, and with the cursor on the line the insight pane says why
(`qed check` prints it under the line). The claim itself is still proved (its ∎ stands):
the mark is about the write-up, never about whether the mathematics is right.

The check can be wrong in one direction: a step that really does follow from your reason,
in a way neither qed's steps nor Lean's library search find, is still marked. If you're
sure, `:report` (or `qed report FILE --line N`) opens a pre-filled GitHub issue with the
line, what qed said and the claim, so the step can be taught to qed. Nothing is sent until
you press Submit. `Space =` (or `:format`) lines the reasons up in a column, as in a
two-column proof.

## 5. What "then" may skip

Behind *then / so / by* is a fixed list of standard Lean steps, tried one at a time with
the lines a sentence cites: arithmetic and inequalities that follow by adding up the givens
(`linarith`, `nlinarith`, `positivity`, `norm_num`), algebra (`ring`, `field_simp`), vectors
(`module`), sets (∩, ∪, ⊆), logic (and, or, not), filling in a "for all", unfolding your
definitions and the paper forms of independent / even / injective. Whatever works is
recorded, so the exported Lean file (`qed check FILE --lean OUT`) replays exactly.

A step is too big when none of these closes it. Then qed says *"I can't see why this
follows from …"* — write the line in between, or give the reason. Lean never accepts a step
it didn't prove; the list only decides how big a step may be.

## 6. Strict mode

A file with the line `# qed: strict` is checked strictly: each sentence may use only the
line just above it and the lines it cites — nothing else Lean happens to know from earlier
lines — and `Done.` may not do work of its own. A reason that doesn't suffice is refused
instead of silently helped, and a reason Lean didn't use (4) is an error, not a warning:
this is how a reader of a written proof judges it. The paper
tutor runs in strict mode.

## 7. The outline (Space o, `:outline`, `qed outline FILE --line N`)

Put the cursor on a claim with an empty proof and press `Space o`: qed writes the opening of
every proof of it — the givens, spelled out, and what is left to show — with `…` where your
mathematics goes. Lean checks the outline at once (only the gaps are open).

| The claim says | The outline writes |
|---|---|
| ∀ x ∈ S: … | `Let x ∈ S.` |
| if P then Q | `Suppose P.  (H)` and what P gives |
| not (there is e with P) / not P | `Suppose, for contradiction, there is e with P.  (*)` · `…` · `Contradiction.` |
| there is x with P | `Take x = … .` |
| P and Q, a chain | `First, P.` / `Next, Q.` with a block each |
| P ⇔ Q | `First, P ⇒ Q.` / `Next, Q ⇒ P.` |
| A ⊆ B | `Let x ∈ A.` · `We must show x ∈ B.` |
| u, v, w are independent | `Let s, t, r ∈ ℝ with s·u + t·v + r·w = 0.` · `We must show s = 0 and t = 0 and r = 0.` |
| f is injective | `Let a, b with f(a) = f(b).` · `We must show a = b.` |
| a given "n is even" / "a ∣ b" | `There is k ∈ ℤ with n = 2k, by (H).` |
| a given "u, v are independent" / "A ⊆ B" | `That is, ∀ s, t ∈ ℝ: s·u + t·v = 0 ⇒ s = 0 and t = 0.` |

## 8. What qed answers

| At the end of a line | Means |
|---|---|
| `✔` | Lean checked this sentence |
| `✔  ∎` | … and it finished the claim (or the block) |
| `∎ verified by Lean` | on the claim and on ∎: the kernel checked the whole proof |
| `⚠ … your part: still to show …` | an open gap |
| `⚠ accepted for now — it should follow once the … above is filled` | a line right after a gap |
| `⚠ true, but Lean's proof doesn't rest on (1): it follows from (H)` | the sentence holds, but not for the reason it gives (4): cite what it uses, or drop the reason; in strict mode this is ✘ |
| `✘ I can't see why this follows from …` | the step is too big: add a line, or a reason |
| `✘ This is false here: Lean proved the opposite …` | the sentence is wrong |
| `✘ There is nothing to let / suppose here …` | the opener doesn't fit what's left to show (the goal pane says what fits) |
| `✘ not finished yet — still to show …` | the proof stops early |

The goal pane shows what you know (with your labels) and what's left, and the opener that
fits: *for every … → Let x ∈ … .*

## 9. Limits

- The grammar is fixed, not free English: a sentence starts with one of the openers above.
- Two words side by side are prose, not a product (`Obviously we win` is refused).
- "Similarly" reuses the step or the case just before; a symmetry it can't replay must be
  written out.
- What "then" may skip is the list in 5; deeper library facts are cited by name.
- Lean's library is loaded in part (for start-up speed); to add more, import it in `lean/Qed/Prelude.lean` (see [How it works](internals.md)).

## Examples (all checked by `tests/test_paper.py`)

```qed
define a ⊕ b = |a + b| for a, b ∈ ℝ

Claim (no neutral element). There is no e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.
Proof.
  Suppose, for contradiction, there is e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.  (*)
  In particular, (−1) ⊕ e = −1.            by (*)
  But (−1) ⊕ e = |−1 + e| ≥ 0.
  Contradiction.
∎

Claim (part of an independent family). Let v1, v2, v3 ∈ ℝ^n. If v1, v2, v3 are independent, then v1, v2 are independent.
Proof.
  Suppose v₁, v₂, v₃ are independent.  (H)
  Let s, t ∈ ℝ with s v₁ + t v₂ = 0.
  Then s v₁ + t v₂ + 0 v₃ = 0.
  By (H), s = 0 and t = 0.
∎

Claim (odd numbers add up to a square). For every n ∈ ℕ, ∑ i in 0..n: (2i + 1) = (n + 1)².
Proof.
  Let n ∈ ℕ.
  By induction on n.
  Base case (n = 0): ∑ i in 0..0: (2i + 1) = (0 + 1)².
  Induction step: Let k ∈ ℕ and suppose ∑ i in 0..k: (2i + 1) = (k + 1)².  (IH)
    Then ∑ i in 0..k+1: (2i + 1) = (k + 1)² + (2(k + 1) + 1) = (k + 2)²,   by (IH)
∎

Claim (intersections keep inclusion). Let A, B, C be sets. If A ⊆ B, then A ∩ C ⊆ B ∩ C.
Proof.
  Suppose A ⊆ B.  (H)
  Let x ∈ A ∩ C.
  Then x ∈ A and x ∈ C.
  So x ∈ B, by (H).
  Hence x ∈ B ∩ C.
∎

Claim (absolute value). For every x ∈ ℝ, |x| ≥ x.
Proof.
  Let x ∈ ℝ.
  Case x ≥ 0:
    Then |x| = x.
  Otherwise:
    Then x < 0 ≤ |x|.
∎

Claim (odd square root). For every n ∈ ℤ, if n² is odd then n is odd.
Proof.
  Let n ∈ ℤ.
  We prove the contrapositive: if n is even then n² is even.
  Suppose n is even.  (H)
  There is k ∈ ℤ with n = 2k, by (H).  (K)
  Take m = 2k².
  Then n² = (2k)² = 2(2k²), by (K).
∎

Claim (not always bigger). It is not true that for every x ∈ ℝ, x² > x.
Proof.
  Take x = 0.
  Then 0² ≤ 0.
∎

Claim (halves). For every n ∈ ℕ, there are a, b ∈ ℕ with n = 2a + b and b < 2.
Proof.
  Let n ∈ ℕ.
  By strong induction on n.
  Suppose for every m < n, there are a, b ∈ ℕ with m = 2a + b and b < 2.  (IH)
  Case n < 2:
    Take a = 0 and b = n.
    Then n = 2·0 + n and n < 2.
  Otherwise:
    There are c, d ∈ ℕ with n − 2 = 2c + d and d < 2, by (IH) with m = n − 2.  (1)
    Take a = c + 1 and b = d.
    Then n = 2(c + 1) + d and d < 2, by (1) and the case.
∎

Claim (composition). Let f, g: ℝ → ℝ. If f is injective and g is injective, then g ∘ f is injective.
Proof.
  Suppose f is injective and g is injective.  (H)
  Let a, b ∈ ℝ with (g ∘ f)(a) = (g ∘ f)(b).  (1)
  Then g(f(a)) = g(f(b)), by (1).
  So f(a) = f(b), by (H).
  Hence a = b, by (H).
∎
```
