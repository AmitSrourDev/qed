# Paper-style proofs: the full reference

A proof is written as on paper: `Claim.`, `Proof.`, one sentence per line, `∎`. Each
sentence starts with an opener and becomes one Lean step whose statement is the
sentence's own formula. Lean checks every sentence, then the whole proof again.
The authoritative grammar is `docs/proof-language.md` in the qed repository; this file
is the working version with recipes. Every ```qed block below is a complete file that
`scripts/check_skill.py` verifies.

Contents: 1 shape · 2 sentences · 3 labels and reasons · 4 what "then" can do ·
5 formulas · 6 pitfalls · 7 recipes by area (calculations, inequalities, logic, number
theory, sets and functions, induction and sums, limits, vectors and matrices, groups,
linear algebra) · 8 escapes.

## 1. Shape

```text
define a ⊕ b = |a + b| for a, b ∈ ℝ        definitions: parameters are real unless "for x ∈ ℤ" etc.
define f(x) = 2x + 3

Claim (name). <givens>. <statement>.          Claim · Theorem · Lemma · Proposition · Corollary · Exercise
Proof.
  <sentence>.                     (label)      one per line; indentation makes blocks
∎                                              ∎ · □ · qed
```

Givens come first, each its own sentence ending with a full stop:

| Given | Lean |
|---|---|
| `Let x, y ∈ ℝ.` · `Let v₁, v₂ ∈ ℝ³.` · `Let v₁, v₂ ∈ ℝⁿ.` (any n) · `Let x ∈ ℝ and n ∈ ℕ.` | variables |
| `Let u: ℕ → ℝ.` · `Let f: ℝ → ℝ.` | a sequence / function |
| `Let A, B be sets.` · `Let A be a subset of ℝ.` | sets |
| `Let G be a group.` · `Let G be an abelian group.` · `Let H, K be subgroups of G.` | groups |
| `Let V, W be vector spaces.` · `Let U be a subspace of V.` · `Let T: V → W be linear.` | linear algebra |
| `Suppose w = t₁u₁ + t₂u₂. (*)` | a hypothesis (label after the full stop is fine) |

The statement is the last sentence (`Then …`, `Prove that …`, or just the formula). The
name in brackets becomes the Lean name (spaces → `_`); if Mathlib already has it, qed
renames it. Without a name: `claim_<line>`.

## 2. Sentences

| Sentence | When (what's left to show) | Lean |
|---|---|---|
| `Let x ∈ ℝ.` · `Let s, t ∈ ℝ with s·u + t·v = 0.` · `Let ε > 0.` · `Let x ∈ A ∩ C.` · `Let a, b ∈ ℝ with f(a) = f(b).` | for every …, A ⊆ B, H ≤ K, independent, injective | `intro` (definitions unfolded as needed) |
| `Suppose P.  (H)` · `Suppose there is e ∈ ℝ with P.` | if P then …; not (there is …) | `intro` / `rintro` |
| `Suppose, for contradiction, P.  (*)` · `Suppose not.` | anything; P is the opposite of the goal | `intro` / `by_contra!` |
| `Take n = 7.` · `Take a = 1 and b = 2.` · `Take m = … .` (a choice still open) | there is …, even, odd, a ∣ b, a ≡ b (mod n), w ∈ span{u, v} | `use` — afterwards the name means the value |
| `Take x = 0.` | not (for every x, P): x is the counterexample | `push_neg; use` |
| `Let m = n! + 1.` · `Set m = …` · `Define m = …` | anything | m is a new name for the value (never a choice) |
| `There is k ∈ ℤ with n = 2k, by (H).` · `Choose N ∈ ℕ with N > 1/ε, by exists_nat_gt(1/ε).` · `There is a prime p with p ∣ n, by …` | a known line (or fact) says there is … | `obtain` (finishes the goal if it is what's left) |
| `Then P.` · `We get P.` · `Also P.` · `But P.` · a bare `P.` | P follows from the line above (and everything qed can combine) | `have h : P := by <a standard step>` |
| `So P.` · `Hence P.` · `Thus P.` · `Therefore P.` | P follows from the line above, and Lean must use that line (else ⚠) | same |
| `In particular, P.` | P is the line above (or a cited line) with its "for every" filled in | same |
| `Similarly, P.` | P follows the way the line above did | same, the last step tried first |
| `By (H), P.` · `P, by (H).` · `Since Q, P.` · `P, since Q.` | P follows from what is cited | same, using it |
| `Then a = b ≤ c < d.` | each link follows (cites apply to every link) | `calc`; the line states a < d **and** each link |
| `That is, P.` | the line above with its definition written out | same |
| `Contradiction.` · `This contradicts (*).` | two known lines clash | proves False |
| `We must show P.` · `We show P.` · `It remains to show P.` | P is exactly what's left (restates it, Lean checks) | `show` |
| `It suffices to show P.` | P would give what's left | `suffices` |
| `First, P.` + indented lines · `Next, P.` · `Finally, P.` (same, or plain facts without indentation) | a step that needs its own proof; the parts of an "and" or a chain | `have h : P := by …` |
| `Case P:` + lines · `Case Q:` + lines · `Otherwise:` + lines | cases that cover everything (any number; cite the "or" line, or end with Otherwise = none of the above, split into parts) | `obtain h \| h : P ∨ Q` |
| `Similarly.` as the only line of a case | the case goes like the one before | the previous case replayed with this case's assumption |
| `We prove the contrapositive: if ¬Q then ¬P.` · `We prove the contrapositive.` · `By contraposition, suppose ¬Q.` | if P then Q | `contrapose!`, checked to be the contrapositive |
| `By induction on n.` / `Base case (n = 0): …` / `Induction step: Let k ∈ ℕ and suppose P(k).  (IH)` + indented lines | a statement about every n ∈ ℕ (n introduced with Let) | `induction'` |
| `By strong induction on n.` / `Suppose for every m < n, P(m).  (IH)` / the lines for n, not indented (no base case) | P(n) follows from smaller cases | `induction' n using Nat.strong_induction_on` |
| `Done.` · `This proves the claim.` | what's left follows from the lines above (refused under `# qed: strict` unless the line above finished) | closes the goal |
| `…` | sentences still to write | open gap ⚠ (the next line is accepted for now) |
| `` `any Lean tactic` `` | anything qed can't say | as written |

A sentence that states exactly what was left (or one side of an "or") finishes it. At ∎
and at the end of a block, qed tries cheap closing steps once more. `Let k ∈ ℕ and
suppose P.` is two sentences on one line. A line that repeats a goal already finished
("Hence u + v ∈ ker T.") is checked and accepted.

## 3. Labels and reasons

Labels at the end of a line: `(*)` `(**)` `(1)` `(H)` `(H2)` `(IH)` (an uppercase word or a
number). Reasons at the end (`…, by (H).`) or the start (`By (H), …`):

| Reason | Means |
|---|---|
| `by (*)` · `by (1) and (2)` · `by (H1), (H2)` | those lines |
| `by (*) with a = −1` | line (*) with its "for every a" filled in |
| `since x² ≥ 0` · `because …` | Lean proves the formula first (from what's known), then uses it |
| `by definition of f` · `by definition of ⊕` | unfold your definition |
| `by the induction hypothesis` · `by IH` | the line labelled (IH) |
| `by (IH) with m = n − 2` | the (IH) at one smaller number (its "m < n" is checked on the way) |
| `by the case` | the assumption of the case you are in |
| `by the triangle inequality` · `by the distributive law` · `by linearity` · `by commutativity` · `by associativity` · `by transitivity` · `by the archimedean property` · `by uniqueness of inverses` · `by definition of absolute value` | the standard fact of that name |
| `by sq_nonneg(a − b)` · `by mul_nonneg` · `by Int.even_or_odd(n)` | a Mathlib fact by name (with or without arguments; it is fed the known lines) |
| `by line 7` | the fact on line 7 |

Without a reason, the line above is cited (arithmetic steps use every known fact anyway).
Under `# qed: strict` nothing else is used: only the line above and what the reason cites.

A reason must be what Lean used: `Then y > 0, by (1).` when the proof goes through (H)
instead is marked `⚠ true, but Lean's proof doesn't rest on (1): it follows from (H)` (✘ under strict).
A line saying the same as (1) counts as (1), and `by mul_assoc` covers `Matrix.mul_assoc`.

## 4. What "then" can do

The standard steps behind then / so / by, tried one at a time: arithmetic from the
known facts (`linarith`, `nlinarith`, `positivity`, `norm_num`, `omega`), algebra (`ring`,
`field_simp`), substitution of cited equations, filling in a cited "for every", vectors
(`module`), groups (`group`), sets (∩ ∪ ⊆ set-builder), logic, subgroup and subspace
membership (sums, products, inverses, multiples stay inside), ≤ between subgroups or
subspaces ({1} ≤ H ≤ G, H ∩ K ≤ H, U ≤ U + W, spans of nested sets), kernels (v ∈ ker T
⟺ T(v) = 0), linear-map rules, matrix and vector computation, determinants,
congruences, sums (`∑` up to k + 1 = sum up to k + last term), casts from ℕ to ℝ
(n ≥ N in ℕ used in ℝ), reciprocals (1/a < 1/b from b < a), and the paper forms of
even / independent / injective. The winner is recorded, so the exported Lean replays.

A step is too big when none of these closes it: qed says "I can't see why this follows
from …". Add the line in between, or a reason. Lean never accepts what it didn't prove.

## 5. Formulas (say it → see it)

| Type / say | Shows as |
|---|---|
| `for all x in R:` · `for every n in N,` · `… for every a in R` (after the formula) | `∀ x ∈ ℝ:` |
| `there exists s in R such that` · `there is` (in a claim) · `there is no e in R with` | `∃ s ∈ ℝ such that` · `¬∃ e ∈ ℝ with` |
| `for all eps > 0`, `there is N in N`, `for all n >= N` | `∀ ε > 0`, `∃ N ∈ ℕ`, `∀ n ≥ N` |
| `if P then Q` · `P implies Q` · `P => Q` · `Q whenever P` | `P ⇒ Q` |
| `P iff Q` · `P if and only if Q` · `P <=> Q` | `P ⇔ Q` |
| `n is even/odd/prime`, `f is injective`, `x is positive/negative/nonzero/non-negative` | |
| `n is divisible by 3`, `n is a multiple of 3`, `a divides b`, `x is at least 2`, `A is a subset of B` | |
| `v1, v2, v3 are independent` / `dependent`, `a, b are positive`, `u, v, w are distinct` | |
| `2k`, `s v1 + t v2`, `t1u1`, `3(x + 1)`, `a(u + v)`, `aT(u)`, `2ab` (a, b variables) | products |
| `x in A`, `x not in A`, `A subset B`, `A cap B`, `A union B`, `{n in Z | n > 2}` | `∈ ∉ ⊆ ∩ ∪`, set-builder |
| `|x|` · `x^2` · `v1` · `u_n` · `epsilon` · `a^-1` | `|x|` `x²` `v₁` `uₙ` `ε` `a⁻¹` |
| `sum i in 0..n: (2i + 1)` | `∑ᵢ₌₀ⁿ (2i + 1)` — ∑ takes the product after it, so bracket sums |
| `i in 1..n`, `{u1, ..., un}` | `i ∈ 1..n`, `{u₁, …, uₙ}` (u a sequence) |
| `a (+) b` | `a ⊕ b` (also ⊗ ⊙ ⋆ ∘ △) after `define` |
| `[1, 2]` · `[1, 2; 3, 4]` · `det A` · `span {u, v}` · `ker T` · `im T` · `closure {a}` | |
| `a equiv b (mod n)` | `a ≡ b (mod n)` |

## 6. Pitfalls

- **Every sentence starts with an opener.** "Obviously we win." is refused: two words side
  by side are prose, not a product. Variables are short (x, v₁, ε); `ab` is a·b only when a
  and b are variables in scope.
- **Take only for "there is"** (or its disguises: even, odd, ∣, ≡, span). For "for every"
  write Let; for "if … then" write Suppose — qed refuses Take there and says so.
- **Don't reuse the claim's bound name for your own choice.** In "there is M …", obtain
  `N` from a fact and write `Take M = N.` rather than naming both M.
- **Reserved letters** `N Z Q R C` mean ℕ ℤ ℚ ℝ ℂ. They may be bound (`∃ N ∈ ℕ`) or
  declared (`Let A, B, C be sets`), but not chosen as plain variable names elsewhere.
  After ∈, `ℕ`/`ℝ` always mean the number systems.
- **Number-only sentences** (`Then 2·(7/2) = 7.`) are read as written and over ℝ, so
  fractions are fine. A sentence like `a·0` where 0 is a vector is ambiguous: write the
  result (`= 0`).
- **ℕ subtraction truncates**: `n − 1 + 1 = n` fails at 0. Use ℤ or ℝ, or a hypothesis.
- **The last line of a block states what the block proves.** If a block's goal is still
  open at its end, qed says "this part isn't finished — still to show …".
- **Cases must cover everything**: cite the line that says "P or Q", or make the last case
  `Otherwise:`. Indent each case's lines under it.
- **Induction needs the variable introduced first** (`Let n ∈ ℕ.` then `By induction on n.`).
  The step's `Let k ∈ ℕ and suppose P(k). (IH)` names the variable and the hypothesis.
- **`…` is a gap**, shown ⚠. A line right after a gap is "accepted for now". Never report a
  proof with a gap as finished; the claim shows ∎ only when there is none.
- **"Similarly" only replays what is right before it**: `Similarly, P.` tries the step of the
  line above first; `Similarly.` as a whole case replays the case before. A symmetry it
  can't replay must be written out.
- **Under `# qed: strict`, cite every line you use** except the one just above, including
  the case you are in (`by the case`) and a `Let x ∈ A.` line (label it).
- **Claim names** that Mathlib already uses are renamed automatically; still prefer
  specific names.

## 7. Recipes

### Calculations and identities

```qed
Claim (square of a sum). For all a, b ∈ ℝ, (a + b)² = a² + 2ab + b².
Proof.
  Let a, b ∈ ℝ.
  Then (a + b)² = a² + 2ab + b².
∎

Claim (substitution). For all x, y ∈ ℝ, if x = 2y then x + y = 3y.
Proof.
  Let x, y ∈ ℝ.
  Suppose x = 2y.  (H)
  Then x + y = 2y + y = 3y, by (H).
∎

Claim (solve a linear equation). For every x ∈ ℝ, if 3x − 2 = 10 then x = 4.
Proof.
  Let x ∈ ℝ.
  Suppose 3x − 2 = 10.  (H)
  Then 3x = 12.
  So x = 4.
∎
```

### Inequalities

```qed
Claim (two a b). For all a, b ∈ ℝ, 2ab ≤ a² + b².
Proof.
  Let a, b ∈ ℝ.
  Then 2ab ≤ a² + b², since (a − b)² ≥ 0.
∎

Claim (square at least four). For every x ∈ ℝ, if x ≥ 2 then x² ≥ 4.
Proof.
  Let x ∈ ℝ.
  Suppose x ≥ 2.  (H)
  Then x² = x·x ≥ 2x ≥ 4, by (H).
∎

Claim (product of nonnegatives). For all x, y ∈ ℝ, 0 ≤ x ⇒ 0 ≤ y ⇒ 0 ≤ xy.
Proof.
  Let x, y ∈ ℝ.
  Suppose 0 ≤ x.  (H1)
  Suppose 0 ≤ y.  (H2)
  Then 0 ≤ xy, by mul_nonneg.
∎
```

### Logic: ∀ ∃, and, or, iff, cases, contradiction

```qed
Claim (no largest real). ∀ t ∈ ℝ ∃ s ∈ ℝ: s > t.
Proof.
  Let t ∈ ℝ.
  Take s = t + 1.
  Then s > t.
∎

Claim (iff). For every x ∈ ℝ, 2x > 6 ⇔ x > 3.
Proof.
  Let x ∈ ℝ.
  First, if 2x > 6 then x > 3.
    Suppose 2x > 6.  (H)
    Then x > 3, by (H).
  Next, if x > 3 then 2x > 6.
    Suppose x > 3.  (H2)
    Then 2x > 6, by (H2).
∎

Claim (absolute value). For every x ∈ ℝ, |x| ≥ x.
Proof.
  Let x ∈ ℝ.
  Case x ≥ 0:
    Then |x| = x.
  Otherwise:
    Then x < 0 ≤ |x|.
∎

Claim (at most zero). For every x ∈ ℝ, if x + x = 0 then x ≤ 0.
Proof.
  Let x ∈ ℝ.
  Suppose x + x = 0.  (H)
  Suppose, for contradiction, x > 0.  (*)
  Then x + x > 0, by (*).
  This contradicts (H).
∎

define a ⊕ b = |a + b| for a, b ∈ ℝ

Claim (no neutral element). There is no e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.
Proof.
  Suppose, for contradiction, there is e ∈ ℝ with a ⊕ e = a for every a ∈ ℝ.  (*)
  In particular, (−1) ⊕ e = −1.            by (*)
  But (−1) ⊕ e = |−1 + e| ≥ 0.
  Contradiction.
∎
```

```qed
Claim (contrapositive). For every x ∈ ℝ, if 3x = 3 then x < 2.
Proof.
  Let x ∈ ℝ.
  We prove the contrapositive: if x ≥ 2 then 3x ≠ 3.
  Suppose x ≥ 2.
  Then 3x ≥ 6.
  So 3x ≠ 3.
∎

Claim (counterexample). It is not true that for every n ∈ ℕ, n² ≥ 2n.
Proof.
  Take n = 1.
  Then 1² < 2·1.
∎

Claim (three cases). For all x ∈ ℝ, x² ≥ 0.
Proof.
  Let x ∈ ℝ.
  Case x > 0:
    Then x² > 0.
    So x² ≥ 0.
  Case x = 0:
    Then x² = 0.
    So x² ≥ 0.
  Otherwise:
    Then x < 0.
    So x² > 0.
    Hence x² ≥ 0.
∎

Claim (similar case). For all x ∈ ℝ, if x ≠ 0 then x² > 0.
Proof.
  Let x ∈ ℝ.
  Suppose x ≠ 0.
  Case x > 0:
    Then x·x > 0.
    So x² > 0.
  Otherwise:
    Similarly.
∎

Claim (abs by cases). For every x ∈ ℝ, |x| ≥ −x.
Proof.
  Let x ∈ ℝ.
  Case x ≥ 0:
    Then |x| = x.
    So |x| ≥ −x, by the case.
  Otherwise:
    Then x < 0.
    So |x| = −x.
    Hence |x| ≥ −x.
∎
```

### Number theory: even, odd, divides, congruences

```qed
Claim (odd square). For every n ∈ ℤ, if n is odd then n² is odd.
Proof.
  Let n ∈ ℤ.
  Suppose n is odd.  (H)
  There is k ∈ ℤ with n = 2k + 1, by (H).  (H2)
  Take m = 2k² + 2k.
  Then n² = (2k + 1)² = 2(2k² + 2k) + 1, by (H2).
∎

Claim (divides transitive). For all a, b, c ∈ ℤ, if a ∣ b then if b ∣ c then a ∣ c.
Proof.
  Let a, b, c ∈ ℤ.
  Suppose a ∣ b.  (H1)
  Suppose b ∣ c.  (H2)
  There is d ∈ ℤ with b = a·d, by (H1).  (D)
  There is e ∈ ℤ with c = b·e, by (H2).  (E)
  Take m = d·e.
  Then c = b·e = (a·d)·e = a·(d·e), by (D) and (E).
∎

Claim (congruence). For every k ∈ ℤ, 3k + 1 ≡ 1 (mod 3).
Proof.
  Let k ∈ ℤ.
  Take c = k.
  Then (3k + 1) − 1 = 3k.
∎

Claim (even or odd). For every n ∈ ℤ, n is even or n is odd.
Proof.
  Let n ∈ ℤ.
  Then n is even or n is odd, by Int.even_or_odd(n).
∎
```

```qed
Claim (odd square root). For every n ∈ ℤ, if n² is odd then n is odd.
Proof.
  Let n ∈ ℤ.
  We prove the contrapositive: if n is even then n² is even.
  Suppose n is even.  (H)
  There is k ∈ ℤ with n = 2k, by (H).  (K)
  Take m = 2k².
  Then n² = (2k)² = 2(2k²), by (K).
∎

Claim (prime square). Let p, n ∈ ℕ. If p is prime and p ∣ n², then p ∣ n.
Proof.
  Suppose p is prime and p ∣ n².  (H)
  Then p ∣ n, by Nat.Prime.dvd_of_dvd_pow and (H).
∎

Claim (prime factor). For every n ∈ ℕ, if n ≥ 2 then there is a prime p with p ∣ n.
Proof.
  Let n ∈ ℕ.
  Suppose n ≥ 2.  (H)
  Then n ≠ 1, by (H).
  So there is a prime p with p ∣ n, by Nat.exists_prime_and_dvd.
∎

Claim (define). For every n ∈ ℕ, n! + 1 > n!.
Proof.
  Let n ∈ ℕ.
  Let m = n! + 1.
  Then m > n!.
∎
```

### Sets and functions

```qed
Claim (intersections keep inclusion). Let A, B, C be sets. If A ⊆ B, then A ∩ C ⊆ B ∩ C.
Proof.
  Suppose A ⊆ B.  (H)
  Let x ∈ A ∩ C.
  Then x ∈ A and x ∈ C.
  So x ∈ B, by (H).
  Hence x ∈ B ∩ C.
∎

Claim (union swap). Let A, B be sets. Then A ∪ B = B ∪ A.
Proof.
  First, A ∪ B ⊆ B ∪ A.
    Let x ∈ A ∪ B.
    Then x ∈ B ∪ A.
  Next, B ∪ A ⊆ A ∪ B.
    Let x ∈ B ∪ A.
    Then x ∈ A ∪ B.
∎

Claim (bigger set). {n ∈ ℤ | n > 2} ⊆ {n ∈ ℤ | n > 0}.
Proof.
  Let x ∈ {n ∈ ℤ | n > 2}.
  Then x > 2.
  So x > 0.
  Hence x ∈ {n ∈ ℤ | n > 0}.
∎

define f(x) = 2x + 3

Claim (f is injective). f is injective.
Proof.
  Let a, b ∈ ℝ with f(a) = f(b).  (H)
  Then 2a + 3 = 2b + 3, by definition of f.
  So a = b.
∎
```

```qed
Claim (de morgan). Let A, B be sets. Then (A ∪ B)ᶜ = Aᶜ ∩ Bᶜ.
Proof.
  First, (A ∪ B)ᶜ ⊆ Aᶜ ∩ Bᶜ.
    Let x ∈ (A ∪ B)ᶜ.
    Then x ∉ A and x ∉ B.
    Hence x ∈ Aᶜ ∩ Bᶜ.
  Next, Aᶜ ∩ Bᶜ ⊆ (A ∪ B)ᶜ.
    Let x ∈ Aᶜ ∩ Bᶜ.
    Then x ∉ A and x ∉ B.
    Hence x ∈ (A ∪ B)ᶜ.
∎

Claim (composition). Let f, g: ℝ → ℝ. If f is injective and g is injective, then g ∘ f is injective.
Proof.
  Suppose f is injective and g is injective.  (H)
  Let a, b ∈ ℝ with (g ∘ f)(a) = (g ∘ f)(b).  (1)
  Then g(f(a)) = g(f(b)), by (1).
  So f(a) = f(b), by (H).
  Hence a = b, by (H).
∎

Claim (surjective double). Let f: ℝ → ℝ. If f(x) = 2x for every x ∈ ℝ, then f is surjective.
Proof.
  Suppose f(x) = 2x for every x ∈ ℝ.  (H)
  Let y ∈ ℝ.
  Take x = y/2.
  Then f(y/2) = 2(y/2) = y, by (H).
∎

Claim (image of a union). Let f: ℝ → ℝ. Let A, B be subsets of ℝ. Then f(A ∪ B) ⊆ f(A) ∪ f(B).
Proof.
  Let y ∈ f(A ∪ B).
  There is x with x ∈ A ∪ B and f(x) = y.  (X)
  Case x ∈ A:
    Then y ∈ f(A), by (X).
    So y ∈ f(A) ∪ f(B).
  Case x ∈ B:
    Then y ∈ f(B), by (X).
    So y ∈ f(A) ∪ f(B).
∎

Claim (preimage). Let f: ℝ → ℝ. Let A, B be subsets of ℝ. If A ⊆ B, then f⁻¹(A) ⊆ f⁻¹(B).
Proof.
  Suppose A ⊆ B.  (H)
  Let x ∈ f⁻¹(A).
  Then f(x) ∈ A.
  So f(x) ∈ B, by (H).
  Hence x ∈ f⁻¹(B).
∎
```

### Induction and sums

```qed
Claim (Gauss). For every n ∈ ℕ, (∑ i in 0..n: i)·2 = n(n + 1).
Proof.
  Let n ∈ ℕ.
  By induction on n.
  Base case (n = 0): (∑ i in 0..0: i)·2 = 0·(0 + 1).
  Induction step: Let k ∈ ℕ and suppose (∑ i in 0..k: i)·2 = k(k + 1).  (IH)
    Then (∑ i in 0..k+1: i)·2 = (∑ i in 0..k: i)·2 + 2(k + 1) = k(k + 1) + 2(k + 1) = (k + 1)(k + 2), by (IH).
∎

Claim (powers of two). For every n ∈ ℕ, 2^n ≥ n + 1.
Proof.
  Let n ∈ ℕ.
  By induction on n.
  Base case (n = 0): 2^0 ≥ 0 + 1.
  Induction step: Let k ∈ ℕ and suppose 2^k ≥ k + 1.  (IH)
    Then 2^(k + 1) = 2·2^k ≥ 2(k + 1) ≥ k + 2, by (IH).
∎
```

```qed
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
```

### Limits (ε–M)

Write the definition with quantifiers. The Archimedean property is the library fact
`exists_nat_gt`; a natural-number inequality is carried into ℝ automatically.

```qed
Claim (one over n goes to zero). For every ε > 0 there is M ∈ ℕ such that 1/(n + 1) < ε for every n ≥ M.
Proof.
  Let ε > 0.  (E)
  Choose N ∈ ℕ with N > 1/ε, by exists_nat_gt(1/ε).  (N1)
  Take M = N.
  Let n ∈ ℕ with n ≥ N.  (1)
  Then n + 1 > 1/ε, by (N1) and (1).
  So 1/(n + 1) < ε.
∎
```

### Vectors, matrices, spans, sequences, independence

```qed
Claim (in a span). [3, 5] ∈ span {[1, 1], [1, 2]}.
Proof.
  Take a = 1 and b = 2.
  Then 1·[1, 1] + 2·[1, 2] = [3, 5].
∎

Claim (determinant). det [1, 2; 3, 4] = −2.
Proof.
  Done.
∎

Claim (span chain). Let u, v, w ∈ ℝ³. Then span {u} ⊆ span {u, v} ⊆ span {u, v, w}.
Proof.
  First, span {u} ⊆ span {u, v}.
  Next, span {u, v} ⊆ span {u, v, w}.
∎

Claim (all nonzero). Let n ∈ ℕ. Let u: ℕ → ℝ³. If uᵢ ≠ 0 for every i ∈ 1..n, then v ≠ 0 for every v ∈ {u₁, …, uₙ}.
Proof.
  Suppose uᵢ ≠ 0 for every i ∈ 1..n.  (H)
  Let v ∈ {u₁, …, uₙ}.
  There is i with i ∈ 1..n and uᵢ = v.  (I)
  Then uᵢ ≠ 0, by (H).
  So v ≠ 0, by (I).
∎

Claim (part of an independent family). Let v1, v2, v3 ∈ ℝ^n. If v1, v2, v3 are independent, then v1, v2 are independent.
Proof.
  Suppose v₁, v₂, v₃ are independent.  (H)
  Let s, t ∈ ℝ with s v₁ + t v₂ = 0.
  Then s v₁ + t v₂ + 0 v₃ = 0.
  By (H), s = 0 and t = 0.
∎
```

### Groups and subgroups

```qed
Claim (solve on the left). Let G be a group. Let a, x, b ∈ G. If a·x = b, then x = a⁻¹·b.
Proof.
  Suppose a·x = b.  (H)
  Then x = a⁻¹·(a·x) = a⁻¹·b, by (H).
∎

Claim (abelian inverse). Let G be an abelian group. Let a, b ∈ G. Then (a·b)⁻¹ = a⁻¹·b⁻¹.
Proof.
  Then (a·b)⁻¹ = b⁻¹·a⁻¹ = a⁻¹·b⁻¹, by mul_comm(b⁻¹, a⁻¹).
∎

Claim (closed under a b inverse). Let G be a group. Let H be a subgroup of G. Let a, b ∈ G. If a ∈ H and b ∈ H, then a·b⁻¹ ∈ H.
Proof.
  Suppose a ∈ H and b ∈ H.  (H1)
  Then b⁻¹ ∈ H.
  So a·b⁻¹ ∈ H.
∎

Claim (subgroup chain). Let G be a group. Let H, K be subgroups of G. If H ≤ K, then {1} ≤ H ≤ K ≤ G.
Proof.
  Suppose H ≤ K.  (H1)
  First, {1} ≤ H.
  Next, H ≤ K, by (H1).
  Finally, K ≤ G.
∎
```

### Vector spaces, subspaces, linear maps

```qed
Claim (combinations stay inside). Let V be a vector space. Let U be a subspace of V. Let a, b ∈ ℝ and u, v ∈ V. If u ∈ U and v ∈ U, then au + bv ∈ U.
Proof.
  Suppose u ∈ U and v ∈ U.  (H)
  Then au ∈ U and bv ∈ U.
  So au + bv ∈ U.
∎

Claim (exchanging a vector). Let V be a vector space. Let u1, u2, u3, w ∈ V and t1, t2, t3 ∈ ℝ. Suppose w = t1 u1 + t2 u2 + t3 u3. (*) If u1, u2, w are independent, then t3 ≠ 0.
Proof.
  Suppose u₁, u₂, w are independent.  (H)
  Suppose, for contradiction, t₃ = 0.
  Then t₁u₁ + t₂u₂ + (−1)w = 0,             by (*)
  By (H), −1 = 0.
  Contradiction.
∎

Claim (one to one). Let V, W be vector spaces. Let T: V → W be linear. If ker T = {0}, then T is injective.
Proof.
  Suppose ker T = {0}.  (H)
  Let u, v ∈ V with T(u) = T(v).  (1)
  Then T(u − v) = T(u) − T(v) = 0, by (1).
  So u − v ∈ ker T.
  Hence u − v = 0, by (H).
  So u = v.
∎
```

```qed
Claim (socks and shoes). Let G be a group. Let a, b ∈ G. Then (a·b)⁻¹ = b⁻¹·a⁻¹.
Proof.
  Then (a·b)·(b⁻¹·a⁻¹) = a·(b·b⁻¹)·a⁻¹ = a·a⁻¹ = 1.  (1)
  So (a·b)⁻¹ = b⁻¹·a⁻¹, by (1) and the uniqueness of inverses.
∎

Claim (zero to zero). Let V, W be vector spaces. Let T: V → W be linear. Then T(0) = 0.
Proof.
  Then T(0) = T(0 + 0) = T(0) + T(0), by linearity.  (1)
  So T(0) = 0, by (1).
∎

Claim (sum of subspaces). Let V be a vector space. Let U, W be subspaces of V. Let u, w ∈ V. If u ∈ U and w ∈ W, then u + w ∈ U + W.
Proof.
  Suppose u ∈ U and w ∈ W.  (H)
  Then u + w ∈ U + W, by (H).
∎
```

## 8. Escapes

- **A library fact by name** works as a reason (`by fact(args)`) or a source
  (`Choose N ∈ ℕ with …, by exists_nat_gt(1/ε).`). `qed suggest FILE --line N` (or `Space s`)
  finds facts; `K` shows what a fact says.
- **A raw Lean step** on its own line in backticks: `` `exact_mod_cast h` ``,
  `` `interval_cases x` ``, `` `push_neg at h` ``. Use it only for the step that needs it.
- **A raw Lean command**: a line `lean: <command>`.
- **Topics outside the loaded library**: add the Mathlib module to `lean/Qed/Prelude.lean`
  and run `lake build Qed` (see `tool.md`).
