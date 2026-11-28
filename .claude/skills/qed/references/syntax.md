# qed syntax reference

Contents: 1 File structure · 2 Lines · 3 Expressions · 4 Types and binders ·
5 Relations and chains · 6 Words (built-in functions) · 7 Literals and number types ·
8 Names · 9 Paper notation (Unicode) · 10 Raw Lean

## 1 File structure

A `.qed` file is a sequence of lines, checked top to bottom. Later lines can use
names defined earlier (`let`, claims). `#` starts a comment, except inside
backticks. Blank lines are ignored.

A line with an unclosed `(`, `[` or `{` continues on the next lines, which lets a
matrix be laid out by rows:

```text
let A := [2, 1;
          1, 3]
```

## 2 Lines

| Line | Form | Lean |
|---|---|---|
| calculation | `2 + 3*4`, `det [1, 2; 3, 4]`, `f(3)` | `#eval`, then `example : e = value` proved |
| statement | `2^10 > 1000`, `all n in N: n + 0 == n` | decided automatically: `true` / `false` (proved negation or a counterexample) / `?` (not settled) |
| definition | `let a := 5`, `let A := [1, 2; 3, 4]` | `def a := (5 : ℤ)` (vectors and matrices get explicit types) |
| function | `f(x) := x^2 + 1` or `let f(x in R) := 2*x + 3` | `def f (x : ℚ) := …` (untyped parameters are ℚ; ℝ makes it `noncomputable`) |
| claim | `claim name: STATEMENT` then indented steps, then `qed` | `theorem name : … := by` + one tactic per step |
| one-line claim | `claim name: STATEMENT by STEP` | the same, with one step |
| raw command | `lean: <Lean command>` | sent to Lean unchanged |

A claim's proof is every indented line below it until `qed` (or the next
unindented line, which leaves the claim unfinished). A step line may start with
`- ` or `· ` (a bullet), which is ignored. If the statement of a claim fails to
parse, its proof lines are skipped until the statement is fixed.

## 3 Expressions

Precedence, loosest first:

| Level | Operators |
|---|---|
| binders | `all … :`, `some … :`, `sum i in a..b:` (extend as far right as possible: wrap them in brackets inside larger expressions) |
| 10 | `<=>` (chains) |
| 20 | `=>`, `->` (right associative) |
| 30 | `or`, `\|\|` |
| 40 | `and`, `&&` |
| 45 | `not`, `!` (prefix) |
| 50 | `==` (also `=`), `!=`, `<`, `<=`, `>`, `>=`, `in`, `notin`, `sub`, `ssub`, `dvd`, `equiv` (chains) |
| 60 | `+`, `-`, `cup` |
| 70 | `*`, `/`, `mod`, `cap` |
| 75 | unary `-` |
| 80 | word application without brackets: `even n`, `det A`, `ker T` |
| 85 | `^` (right associative); `^T` transpose, `^-1` inverse |
| 90 | postfix `!` (factorial) |
| atoms | numbers, names, `( … )`, `[ … ]`, `{ … }`, `` `raw` `` |

- **Function calls:** `f(x, y)`, with no space before `(`. With a space, `f (x)` is
  only accepted for the built-in words of section 6.
- **`*` adapts to its operands:** number · number is `*`; number · vector, matrix or
  abstract vector is `•`; matrix · vector is `Matrix.mulVec`; matrix · matrix is `*`.
- **`+`** of two subspaces is their sum `⊔`. **`cap`** of subgroups or subspaces is `⊓`.
- **Vectors and matrices:** `[1, 2, 3]` is a vector; `[1, 2; 3, 4]` (rows split by
  `;`) or `[[1, 2], [3, 4]]` is a matrix. All rows need the same length.
- **Sets:** `{1, 2, 3}`, `{x in Z | x > 0}` (set-builder), `{u_1, ..., u_n}` (the
  first n terms of a sequence u, i.e. `u '' Set.Icc 1 n`), `empty` (∅).
- **Sums:** `sum i in 0..n: e` is `∑ i ∈ Finset.range (n + 1), e`; `sum i in 0..<n: e`
  is over `range n`; `sum i in a..b: e` (a ≠ 0) is over `Finset.Icc a b`. Wrap
  sums in brackets inside comparisons: `(sum i in 0..n: i) * 2 == n * (n + 1)`.
- **Constants:** `true`, `false`, `pi` (π), `empty` (∅), `top` (⊤), `bot` (⊥).

## 4 Types and binders

| Binder domain | Example | Lean |
|---|---|---|
| number systems | `all x y in R:`, `some n in N:` | `∀ x y : ℝ,` / `∃ n : ℕ,` |
| several groups | `all x in R, n in N:` | `∀ x : ℝ, ∀ n : ℕ,` |
| a set (not a type) | `all x in S:`, `some x in A cap B:` | `∀ x ∈ S,` |
| an index range | `all i in 1..n:` (`1..<n` excludes n) | `∀ i ∈ Set.Icc 1 n,` |
| vectors | `all v in R^3:` | `∀ v : Fin 3 → ℝ,` |
| matrices | `all A B in Mat(2, 2, R):` | `∀ A B : Matrix (Fin 2) (Fin 2) ℝ,` |
| sets | `all A B in Set(Z):` | `∀ A B : Set ℤ,` |
| functions | `all f in R -> R:` | `∀ f : ℝ → ℝ,` |
| sequences | `all u in N -> R^3:` | `∀ u : ℕ → Fin 3 → ℝ,` (then `u_i` is `u i`) |
| groups | `all G in Group:`, `all G in CommGroup:` | `∀ (G : Type) [Group G],` |
| group elements | `all a b in G:` (after G is bound) | `∀ a b : G,` |
| subgroups | `all H K in Subgroup(G):` | `∀ H K : Subgroup G,` |
| vector spaces | `all V W in VectorSpace(R):` | `∀ (V : Type) [AddCommGroup V] [Module ℝ V] (W : Type) …,` |
| vectors of V | `all u v in V:` | `∀ u v : V,` |
| subspaces | `all U W in Subspace(V):` | `∀ U W : Submodule ℝ V,` |
| linear maps | `all T in Lin(V, W):` | `∀ T : V →ₗ[ℝ] W,` |

`some` (∃) works with every domain except `Group` and `VectorSpace`. A claim's
statement is usually `all … : hypothesis => hypothesis => conclusion`. Proving it
starts with `take` (all binders, in order) and `assume` (the hypotheses, in order).

## 5 Relations and chains

Relations: `==` (=), `!=` (≠), `<`, `<=`, `>`, `>=`, `in` (∈), `notin` (∉),
`sub` (⊆), `ssub` (⊂), `dvd` (∣), `a equiv b (mod n)` (≡), `<=>` (↔).

Next to subgroups and subspaces, `sub`/`<=` both mean ≤ (Lean orders them with
≤). `{1}` (in a group) and `{0}` (in a space) mean ⊥, the trivial subgroup or
zero subspace. The group or space itself means ⊤. So `{1} <= H <= G` is
`⊥ ≤ H ∧ H ≤ ⊤`.

**Chains** mean every neighbouring pair holds, joined by ∧:
`a R b S c` is `a R b ∧ b S c`. Allowed families:

| Family | Relations | Example |
|---|---|---|
| order | `== < <= > >=` (one direction) | `0 < x <= 1`, `c >= b > a` |
| sets | `in` (first link only) `sub ssub ==` | `x in A sub B`, `A cap B sub A sub A cup B` |
| divisibility | `dvd ==` | `2 dvd 4 dvd 12` |
| congruence | `equiv` with one `(mod n)` at the end | `17 equiv 5 equiv 2 (mod 3)` |
| equivalence | `<=>` | `P <=> Q <=> R` |
| subgroups / subspaces | `<= sub ==` with `{1}`/`{0}` and G/V | `{0} <= U cap W <= U <= U + W <= V` |

Refused, with an explanation: chains containing `!=`; mixed directions (`a < b > c`);
relations from different families (`a < b dvd c`); `in` after the first link.
A single `equiv` needs its modulus: `a equiv b (mod n)`. It becomes Lean's
`a ≡ b [ZMOD n]`, or `[MOD n]` when a side is ℕ.

## 6 Words (built-in functions)

Written as `word x` (one argument, no brackets needed) or `word(x, y)`:

| Word | Lean | Word | Lean |
|---|---|---|---|
| `even n`, `odd n` | `Even n`, `Odd n` (∃ in disguise) | `prime p` | `Nat.Prime p` (ℕ) |
| `abs(x)`, `\|A\|` (matrix: det) | `\|x\|`, `Matrix.det A` | `sqrt x` | `Real.sqrt x` |
| `gcd(a, b)`, `lcm(a, b)` | `gcd`, `lcm` | `choose(n, k)`, `factorial(n)`, `n!` | `Nat.choose`, `Nat.factorial` |
| `max(a, b)`, `min(a, b)` | `max`, `min` | `floor x`, `ceil x` | `⌊x⌋`, `⌈x⌉` |
| `fib n` | `Nat.fib n` | `injective f`, `surjective f`, `bijective f` | `Function.Injective f` … |
| `det A`, `trace A`, `rank A` | `Matrix.det` … | `transpose A`, `A^T`, `A^-1` | `Matrix.transpose A`, `Aᵀ`, `A⁻¹` |
| `I_3` | the 3×3 identity matrix | `span {u, v}` | `Submodule.span ℝ {u, v}` (field from the vectors) |
| `independent [u, v]` | `LinearIndependent ℝ ![u, v]` | `ker T`, `im T` | `LinearMap.ker T`, `LinearMap.range T` |
| `closure {a}` | `Subgroup.closure {a}` | `normal H` | `Subgroup.Normal H` |
| `order(g)` | `orderOf g` | `center(G)` | `Subgroup.center G` |

Any other name applied to arguments, like `sq_nonneg(a - b)` or `H.mul_mem(ha, hb)`,
is passed to Lean as an application (`sq_nonneg (a - b)`). That is how Mathlib
facts are used. Arguments containing spaces are bracketed automatically.

## 7 Literals and number types

- **A line with no variables** (a calculation or a variable-free claim) gets one
  number type: ℕ if it uses `!`, `prime`, `choose`, `fib`; otherwise ℚ if it divides,
  has a decimal, or contains a vector or matrix; otherwise ℤ.
- **Inside claims**, the binders decide (`all x in R:` makes `x + 1` real), and
  literals adapt to the variables around them.
- **`let` values** are typed the same way, so `let price := 120` is an integer and
  `price / 7` truncates. Literal-only lines with `/` are exact fractions.
- **Proof steps never force a type.** `pick 7` takes the goal's type.

## 8 Names

- Letters, digits, `_` and `'`; Greek letters are allowed (`alpha` shows as α;
  Lean receives `alpha`).
- **Subscripts:** `u_1` → u₁, `x_n` → xₙ, `alpha_2` → α₂. The base must be one letter
  or a Greek letter's name, and the index digits or one of the letters
  `a e h i j k l m n o p r s t u v x`. `u_1` and `u₁` are the same name.
- **Dotted names** reach into Mathlib: `Nat.succ_le`, `H.mul_mem`, `hx.1`.
- **Reserved** (cannot name a variable): `N Z Q R C pi empty top bot`, and the
  keywords `all some in notin and or not sub ssub cap cup dvd equiv mod by claim let qed sum`.

## 9 Paper notation (Unicode)

Everything can be typed in ASCII; Unicode spellings are read identically and
translate to the same Lean. The editor converts as you type:

| Typed | Shown | Typed | Shown | Typed | Shown |
|---|---|---|---|---|---|
| `all` | ∀ | `some` | ∃ | `in` | ∈ |
| `=>` `->` | → | `<=>` | ↔ | `and` `or` `not` | ∧ ∨ ¬ |
| `==` | = | `!=` | ≠ | `<=` `>=` | ≤ ≥ |
| `sub` `ssub` | ⊆ ⊂ | `cap` `cup` | ∩ ∪ | `dvd` | ∣ |
| `equiv` | ≡ | `*` | · | `x^2` | x² |
| `A^T` `A^-1` | Aᵀ A⁻¹ | `N Z Q R C` | ℕ ℤ ℚ ℝ ℂ | `sqrt` `pi` `empty` | √ π ∅ |
| `top` `bot` | ⊤ ⊥ | `u_1` | u₁ | `alpha` … `omega` | α … ω |
| `sum i in 0..n:` | ∑ᵢ₌₀ⁿ | `...` | … | `rw <-h` | rw ←h |

In files, either spelling works. When writing a `.qed` file for someone, prefer
ASCII: it is unambiguous to type, and the editor renders it.

## 10 Raw Lean

- **A whole proof step:** `` `nlinarith [sq_nonneg (a + b), sq_nonneg (a - b)]` ``.
  It runs exactly as written, as one tactic.
- **Part of an expression:** ``claim c: all n in N: `(Finset.range n).card` == n by simp``.
- **A whole command:** `lean: open Real`, `lean: #check Nat.Prime.two_le`.

Raw Lean must use Lean's own names and syntax: `sq_nonneg (a - b)` with a space,
`↑n` or `(n : ℝ)` casts, and `ℝ`.
