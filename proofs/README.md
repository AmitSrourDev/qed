# proofs

**Theorems as they appear in a textbook, with every sentence checked by Lean.**

This directory is qed's library: named theorems from a first course in proofs, with complete
proofs that a mathematician can read without knowing any Lean. Each line is a sentence you
would write on paper, and each one has been checked by Lean 4 + Mathlib. When a theorem shows
`∎ verified by Lean`, Lean's kernel has accepted the whole proof.

The rest of the repository does other jobs. [`examples/`](../examples) shows the language one
feature at a time, and [`tutor-paper/`](../tutor-paper) teaches it chapter by chapter. Here the
mathematics comes first: real statements, under their usual names, proved the way a book
would prove them.

## What it is for

1. **Reading mathematics you can trust.** Each file reads like a page of a textbook, and there
   are no gaps, no "clearly" and no "left to the reader": Lean checked every step.
2. **Learning by imitation.** After the tutor, these are full proofs to read, copy and change.
3. **Teaching.** Delete a block, leave a `…`, and hand the file out. qed marks each sentence a
   student writes, the way a careful grader would.
4. **Testing qed on real mathematics.** Every theorem here tests the proof language. When a
   proof needs a raw Lean step, or a Mathlib name where a book would use words, that is a gap
   in qed, and it gets an issue. So the catalogue below is also a roadmap for the language.

## What a proof here looks like

Euclid's theorem, from [`number-theory/euclid.qed`](number-theory/euclid.qed). In a textbook:

> **Theorem.** There are infinitely many primes.
>
> *Proof.* Let n ∈ ℕ. Since n! + 1 ≥ 2, it has a prime factor q. If q ≤ n, then q divides
> n!, so it divides (n! + 1) − n! = 1. That is impossible, since q ≥ 2. Hence q > n. ∎

In qed, as `qed check` prints it:

```text
Lemma (factors of a factorial). For every n ∈ ℕ, for every q ∈ ℕ, if 1 ≤ q ≤ n then q ∣ n!.   ∎ verified by Lean
Proof.
  Let n ∈ ℕ.                                                                    ✔
  By induction on n.                                                            ✔
  Base case (n = 0): for every q ∈ ℕ, if 1 ≤ q ≤ 0 then q ∣ 0!.                 ✔
  Induction step: Let k ∈ ℕ and suppose for every q ∈ ℕ, if 1 ≤ q ≤ k then q ∣ k!.  (IH)  ✔
    Let q ∈ ℕ.                                                                  ✔
    Suppose 1 ≤ q ≤ k + 1.  (H)                                                 ✔
    Then (k + 1)! = (k + 1)·k!.  (F)                                            ✔
    Case q ≤ k:                                                                 ✔
      Then q ∣ k!.  (D)                    by (IH) and (H) and the case         ✔
      There is c ∈ ℕ with k! = q·c.  (C)   by (D)                               ✔
      Take m = (k + 1)c.                                                        ✔
      Then (k + 1)! = (k + 1)·k! = (k + 1)(q·c) = q·((k + 1)c), by (F) and (C).  ✔
    Otherwise:                                                                  ✔
      Then q = k + 1.  (E)                 by (H) and the case                  ✔
      Take m = k!.                                                              ✔
      Then (k + 1)! = (k + 1)·k! = q·k!, by (F) and (E).                        ✔  ∎
∎                                                                               ∎ verified by Lean

Theorem (Euclid). For every n ∈ ℕ, there is a prime p with p > n.             ∎ verified by Lean
Proof.
  Let n ∈ ℕ.                                                                    ✔
  Then n! ≥ 1.                                    by Nat.factorial_pos(n)       ✔
  So n! + 1 ≠ 1.                                                                ✔
  There is a prime q with q ∣ n! + 1.  (Q)        by Nat.exists_prime_and_dvd   ✔
  Then q ≥ 2.  (Q2)                               by Nat.Prime.two_le and (Q)   ✔
  Take p = q.                                                                   ✔
  Suppose, for contradiction, q ≤ n.  (*)                                       ✔
  Then 1 ≤ q ≤ n.  (B)                            by (Q2) and (*)               ✔
  In particular, if 1 ≤ q ≤ n then q ∣ n!.  (L)   by factors_of_a_factorial     ✔
  So q ∣ n!.  (D)                                 by (L) and (B)                ✔
  So q ∣ (n! + 1) − n!.  (S)                      by Nat.dvd_sub and (Q) and (D)  ✔
  So q ∣ 1.                                       by (S)                        ✔
  Hence q ≤ 1.                                                                  ✔
  This contradicts (Q2).                                                        ✔  ∎
∎                                                                               ∎ verified by Lean
```

How to read it:

- **One sentence per line**, each starting with the word a mathematician would use: *Let*,
  *Suppose*, *Take*, *There is*, *Then*, *So*, *Case*, *By induction*. Each sentence is one
  Lean step, and its statement is the formula you see.
- **Labels and reasons** sit at the end of the line: `(Q)` names a line, and `by (Q2) and (*)`
  says what the line follows from. The file says `# qed: strict`, so a sentence may use only
  the line above it and what it cites. A reason that Lean's proof doesn't rely on is an
  error. As on paper, the reasons are part of the proof.
- **A lemma is cited by name**, the way a book cites "Lemma 1". A **library fact** is cited by
  its Mathlib name (`Nat.dvd_sub`). These are facts a book would use without comment.
- **✔** means Lean proved that sentence. **∎ verified by Lean** on the claim means Lean's
  kernel accepted the whole proof. `qed translate proofs/number-theory/euclid.qed` shows the
  Lean.

Writing this proof showed what still reads less like paper than it should. That is use 4
above, at work:

- The lemma is cited by its Lean name `factors_of_a_factorial`. Writing
  `by the factors of a factorial` is refused.
- `So q ∣ n!, by factors_of_a_factorial(n, q) and (B).` is refused. It takes two lines: one
  that fills in the lemma (`In particular, …`) and one that uses it.
- Four facts that a book would state in words need a Mathlib name: n! ≥ 1, a prime is ≥ 2, a
  common divisor divides a difference, and every number other than 1 has a prime factor.

## House rules

A proof belongs here when:

1. **It is a real theorem, under its usual name**, stated the way a textbook states it. Put
   its supporting lemmas above it in the same file.
2. **The file starts with a header comment**: the statement in words, a source (a book, a
   course, or a classical attribution), the idea of the proof in a short paragraph, and the
   library facts it cites, if any.
3. **It is written in strict mode** (`# qed: strict`), so every sentence states what it uses.
4. **It uses words before library names.** Prove a fact as a lemma when the fact is part of
   the story. Cite Mathlib only for what a book would use without comment.
5. **It has no raw Lean** (backtick steps or `lean:` lines). If one can't be avoided, the
   header explains why and links the issue that would remove it.
6. **Its reasons are lined up** by `qed format --write`.
7. **It is finished.** `qed check` shows `∎ verified by Lean` on every claim, with no ✘, no ⚠
   and no `…`. `tests/test_paper.py::test_proofs_are_verified` checks every `.qed` file in
   this directory in CI, so an unfinished proof fails the build. Work in progress belongs
   in a branch.

## Layout

One theorem per file, grouped by area. File names are the theorem's usual name, in kebab-case:

```text
proofs/
  README.md
  algebra/            identities and inequalities over ℝ
  logic/              quantifiers, negation, paradoxes
  number-theory/      parity, divisibility, primes, congruences
    euclid.qed        ✔
  sets/               sets, functions, images, cardinality
  induction/          sums, recurrences, strong induction
  analysis/           sequences and continuity, with ε
  matrices/           vectors, matrices, determinants
  groups/             groups, subgroups, homomorphisms
  linear-algebra/     vector spaces, subspaces, linear maps
```

To start a new proof:

```sh
qed proofs/<area>/<name>.qed                       # write the claim, then Space o for its outline
qed check proofs/<area>/<name>.qed --goals         # what's left after every line
qed suggest proofs/<area>/<name>.qed --line N      # stuck at a …: what's left, and a fact that closes it
qed format proofs/<area>/<name>.qed --write        # line up the reasons
```

## The catalogue

Every proof we would like here, grouped by area. The status column says how close each one
is:

| Mark | Meaning |
|---|---|
| ✅ | in this directory and verified |
| ◇ | a version already checks somewhere in qed (the examples, the tutor, or the skill's recipes), so it needs a header, strict mode and a textbook statement |
| ○ | planned, and expected to fit today's language |
| △ | planned, and needs something qed can't say yet (named in the notes) |

Only ✅ and ◇ have been checked. A ○ is a prediction, and writing the proof will confirm it
or turn it into a △.

### Algebra: identities and inequalities

| Theorem | Statement | Notes | |
|---|---|---|---|
| Square of a sum | (a + b)² = a² + 2ab + b² | one chain | ◇ |
| Two squares bound a product | 2ab ≤ a² + b² | since (a − b)² ≥ 0 | ◇ |
| AM–GM, two numbers | 4ab ≤ (a + b)² for a, b ∈ ℝ | the √ form needs √ in formulas | ○ |
| A number plus its reciprocal | x + 1/x ≥ 2 for x > 0 | multiply out, (x − 1)² ≥ 0 | ○ |
| Brahmagupta–Fibonacci identity | (a² + b²)(c² + d²) = (ac − bd)² + (ad + bc)² | one chain | ○ |
| Cauchy–Schwarz in the plane | (ac + bd)² ≤ (a² + b²)(c² + d²) | from the identity: (ad − bc)² ≥ 0 | ○ |
| Triangle inequality | \|a + b\| ≤ \|a\| + \|b\| | cases on signs | ○ |
| Reverse triangle inequality | \|\|a\| − \|b\|\| ≤ \|a − b\| | from the triangle inequality | ○ |
| Roots of a quadratic | x² − 5x + 6 = 0 ⇒ x = 2 or x = 3 | factor, then a product is 0 | ○ |
| Bernoulli's inequality | (1 + x)ⁿ ≥ 1 + nx for x ≥ −1 | induction on n over ℝ | ○ |

### Logic

| Theorem | Statement | Notes | |
|---|---|---|---|
| No largest real | ∀ t ∈ ℝ ∃ s ∈ ℝ: s > t | Take | ◇ |
| Order of quantifiers | ∀ x ∃ y: y > x holds, ∃ y ∀ x: y > x fails | a proof and a refutation | ○ |
| No neutral element | no e ∈ ℝ with \|a + e\| = a for every a | contradiction, a defined operation | ◇ |
| Drinker's paradox | in a non-empty bar, someone is such that if they drink, everyone drinks | needs predicates on an arbitrary set | △ |
| Barber paradox | no barber shaves exactly those who don't shave themselves | needs a relation on a set | △ |

### Number theory

| Theorem | Statement | Notes | |
|---|---|---|---|
| Squares of even numbers | n even ⇒ n² even | There is, Take | ◇ |
| Squares of odd numbers | n odd ⇒ n² odd | | ◇ |
| Odd square, odd root | n² odd ⇒ n odd | contrapositive | ◇ |
| Divisibility is transitive | a ∣ b, b ∣ c ⇒ a ∣ c | | ◇ |
| Consecutive integers | n(n + 1) is even | cases even / odd | ○ |
| Three consecutive integers | 6 ∣ n³ − n | cases mod 2 and mod 3 | ○ |
| Division by two | n = 2a + b with b < 2 | strong induction | ◇ |
| Prime factors exist | n ≥ 2 ⇒ some prime divides n | strong induction, without the library fact | ○ |
| **Euclid** | infinitely many primes | lemma by induction, contradiction | ✅ |
| √2 is irrational | no a, b ∈ ℕ with b ≥ 1 and a² = 2b² | infinite descent, by strong induction | ○ |
| Sums of two squares | n ≡ 3 (mod 4) is never a² + b² | squares are 0 or 1 mod 4 | ○ |
| Odd squares don't add to a square | a, b odd ⇒ a² + b² is not a square | mod 4 | ○ |
| Postage stamps | every n ≥ 8 is 3a + 5b | strong induction, three base cases | ○ |
| Bézout's identity | gcd(a, b) = ax + by for some x, y ∈ ℤ | needs gcd in formulas | △ |
| Fermat's little theorem | p prime ⇒ aᵖ ≡ a (mod p) | induction on a with the binomial theorem, needs binomial coefficients | △ |

### Sets and functions

| Theorem | Statement | Notes | |
|---|---|---|---|
| Intersections keep inclusion | A ⊆ B ⇒ A ∩ C ⊆ B ∩ C | | ◇ |
| De Morgan's laws | (A ∪ B)ᶜ = Aᶜ ∩ Bᶜ, and (A ∩ B)ᶜ = Aᶜ ∪ Bᶜ | two inclusions each | ◇ |
| Distributive law | A ∩ (B ∪ C) = (A ∩ B) ∪ (A ∩ C) | cases | ○ |
| Set difference of a union | A ∖ (B ∪ C) = (A ∖ B) ∩ (A ∖ C) | | ○ |
| Image of a union | f(A ∪ B) = f(A) ∪ f(B) | the ⊆ half is a recipe | ◇ |
| Preimage of an intersection | f⁻¹(A ∩ B) = f⁻¹(A) ∩ f⁻¹(B) | | ○ |
| Composition of injections | f, g injective ⇒ g ∘ f injective | | ◇ |
| Composition of surjections | f, g surjective ⇒ g ∘ f surjective | | ○ |
| First factor injective | g ∘ f injective ⇒ f injective | | ○ |
| Left inverse | g ∘ f = id ⇒ f injective | | ○ |
| Cantor's theorem | no f: A → 𝒫(A) is surjective | the diagonal set, needs power sets in formulas | △ |
| Schröder–Bernstein | injections both ways ⇒ a bijection | long, needs iterated images | △ |

### Induction and sums

| Theorem | Statement | Notes | |
|---|---|---|---|
| Odd numbers add up to a square | ∑ᵢ₌₀ⁿ (2i + 1) = (n + 1)² | | ◇ |
| Gauss's sum | 2 ∑ᵢ₌₀ⁿ i = n(n + 1) | | ◇ |
| Sum of squares | 6 ∑ᵢ₌₀ⁿ i² = n(n + 1)(2n + 1) | | ○ |
| Nicomachus's theorem | ∑ᵢ₌₀ⁿ i³ = (∑ᵢ₌₀ⁿ i)² | via Gauss's sum, as a lemma | ○ |
| Geometric series | (r − 1) ∑ᵢ₌₀ⁿ rⁱ = rⁿ⁺¹ − 1 | over ℝ | ○ |
| Powers of two grow | 2ⁿ ≥ n + 1 | | ◇ |
| Powers of two beat squares | 2ⁿ > n² for n ≥ 5 | induction from 5, stated as 2ⁿ⁺⁵ > (n + 5)² | ○ |
| Factorials beat powers of two | n! ≥ 2ⁿ⁻¹ for n ≥ 1 | | ○ |
| Factors of a factorial | 1 ≤ q ≤ n ⇒ q ∣ n! | the lemma in Euclid | ✅ |
| Fibonacci identities | ∑ᵢ₌₀ⁿ Fᵢ = Fₙ₊₂ − 1, Cassini's identity | needs recursive definitions | △ |

### Analysis: sequences and continuity

| Theorem | Statement | Notes | |
|---|---|---|---|
| 1/n tends to 0 | ∀ ε > 0 ∃ M ∀ n ≥ M: 1/(n + 1) < ε | the Archimedean property | ◇ |
| Constant sequences converge | uₙ = c ⇒ uₙ → c | | ○ |
| Limits are unique | uₙ → a and uₙ → b ⇒ a = b | ε = \|a − b\|/2, contradiction | ○ |
| Sum of limits | uₙ → a, vₙ → b ⇒ uₙ + vₙ → a + b | ε/2 and the larger of two indices | ○ |
| Constant multiple | uₙ → a ⇒ c·uₙ → c·a | cases c = 0 | ○ |
| Squeeze theorem | uₙ ≤ vₙ ≤ wₙ, uₙ, wₙ → a ⇒ vₙ → a | | ○ |
| A line is continuous | f(x) = 2x + 3 is continuous at every a, ε–δ | δ = ε/2 | ○ |
| Convergent ⇒ bounded | a convergent sequence is bounded | needs a max over finitely many terms | △ |
| x² is continuous | ε–δ at every a | δ = min(1, ε/(2\|a\| + 1)), needs min in formulas | △ |
| Monotone convergence | bounded increasing ⇒ convergent | needs sup and completeness | △ |
| Intermediate value theorem | f continuous on [a, b], f(a) < 0 < f(b) ⇒ a root | needs sup and completeness | △ |

### Vectors and matrices

| Theorem | Statement | Notes | |
|---|---|---|---|
| A vector in a span | [3, 5] ∈ span{[1, 1], [1, 2]} | Take the coefficients | ◇ |
| A determinant | det [1, 2; 3, 4] = −2 | | ◇ |
| Spans grow | span{u} ⊆ span{u, v} ⊆ span{u, v, w} | | ◇ |
| Part of an independent family | v₁, v₂, v₃ independent ⇒ v₁, v₂ independent | | ◇ |
| Determinant of a product, 2 × 2 | det(AB) = det A · det B | symbolic entries | ○ |
| Inverse of a 2 × 2 matrix | ad − bc ≠ 0 ⇒ the usual formula is an inverse | | ○ |

### Groups

| Theorem | Statement | Notes | |
|---|---|---|---|
| Socks and shoes | (ab)⁻¹ = b⁻¹a⁻¹ | uniqueness of inverses | ◇ |
| The identity is unique | e·x = x for every x ⇒ e = 1 | | ○ |
| Inverses are unique | ab = 1 ⇒ b = a⁻¹ | | ○ |
| Cancellation | ax = ay ⇒ x = y | | ○ |
| Exponent two ⇒ abelian | x² = 1 for every x ⇒ G is abelian | a classic exercise | ○ |
| Subgroup test | a, b ∈ H ⇒ ab⁻¹ ∈ H | | ◇ |
| Intersection of subgroups | H ∩ K is closed under ab⁻¹ | | ○ |
| Subgroup chain | H ≤ K ⇒ {1} ≤ H ≤ K ≤ G | | ◇ |
| Kernel of a homomorphism | ker φ is a subgroup | needs group homomorphisms | △ |
| Cyclic ⇒ abelian | G = closure{a} ⇒ G abelian | needs integer powers aⁿ | △ |
| Lagrange's theorem | \|H\| divides \|G\| | needs cosets and orders | △ |

### Linear algebra

| Theorem | Statement | Notes | |
|---|---|---|---|
| Combinations stay in a subspace | u, v ∈ U ⇒ au + bv ∈ U | | ◇ |
| Linear maps fix 0 | T(0) = 0 | | ◇ |
| Trivial kernel ⇒ injective | ker T = {0} ⇒ T injective | | ◇ |
| Injective ⇒ trivial kernel | the converse | | ○ |
| The kernel is a subspace | u, v ∈ ker T ⇒ au + bv ∈ ker T | | ○ |
| The image is a subspace | closed under combinations | | ○ |
| Exchanging a vector | w = t₁u₁ + t₂u₂ + t₃u₃, u₁, u₂, w independent ⇒ t₃ ≠ 0 | | ◇ |
| Eigenvectors are independent | T(u) = λu, T(v) = μv, u, v ≠ 0, λ ≠ μ ⇒ u, v independent | apply T to a relation | ○ |
| Composition of linear maps | S, T linear ⇒ S ∘ T linear | needs ∘ for linear maps | △ |
| Rank–nullity | dim ker T + dim im T = dim V | needs dimension | △ |

## Milestones

1. **The first proof** (done): this plan, Euclid, and the CI check for `proofs/`.
2. **Port the ◇ proofs.** 28 proofs already check somewhere in qed. Each one needs a
   header, strict mode and a textbook statement. This is quick, and it gives every area a
   first proof.
3. **The ○ classics**, one area at a time. Any proof that needs a library name where a book
   uses words, or a raw Lean step, gets an issue.
4. **The △ proofs**, each together with the qed feature it needs: √, min and max, gcd,
   recursive definitions, power sets, sup, homomorphisms, dimension. These are the
   language's roadmap, ordered by how many theorems each feature unlocks.

Five good next proofs, one per area, each about one evening's work: the triangle
inequality, √2 is irrational, the distributive law, limits are unique, and exponent two ⇒
abelian.
