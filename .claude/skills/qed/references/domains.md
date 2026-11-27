# Recipes by area

Every `qed` block below is a complete file that `qed check` verifies (∎ for each
claim). Copy the shape, change the mathematics. The **Facts** lines list Mathlib
names that area often needs; use them with `use fact(args)`, `rw fact`,
`nlinarith with fact(args)` or `get … from fact(args)`.

Contents: 1 Calculations and identities · 2 Inequalities · 3 Logic and quantifiers ·
4 Number theory · 5 Sets and functions · 6 Induction and sums · 7 Limits (ε–M) ·
8 Vectors and matrices · 9 Sequences and indexed families · 10 Groups ·
11 Linear algebra · 12 Strategy when nothing fits

## 1 Calculations and identities

Lines without `claim` are computed (and the result proved) or decided. Identities
take `take` plus `ring`; long ones read better as `calc` with one reason per line.

```qed
2 + 3*4 == 14
7/2 + 1/3
det [1, 2; 3, 4]
gcd(84, 36) == 12

claim square_of_difference: all a b in R: (a - b)^2 == a^2 - 2*a*b + b^2
  take a b
  ring
qed

claim diff_squares_calc: all a b in R: (a - b) * (a + b) == a^2 - b^2
  take a b
  calc (a - b) * (a + b)
     == a*a + a*b - b*a - b*b   by ring
     == a^2 - b^2               by ring
qed

claim substitute: all x y in R: x == 2*y => x + y == 3*y
  take x y
  assume h
  rw h
  ring
qed
```

**Facts:** `mul_comm` `add_comm` `mul_assoc` `add_sq` `sub_sq` `two_mul` `pow_two`

## 2 Inequalities

Choose the finisher by what the inequality needs:

- **linear consequence of the givens:** `linarith`
- **squares or products:** `nlinarith`, often `with sq_nonneg(…)`
- **sign from the shape alone:** `positivity`
- **fractions:** clear them first (`field_simp`, or a `have` multiplied out), then `nlinarith`
- **absolute values:** `abs_le`, `abs_lt`, `abs_add_le`

```qed
claim linear_step: all x y in R: x > 1 => y > 2 => 2*x + y > 4
  take x y
  assume hx hy
  linarith
qed

claim am_gm_two: all a b in R: 2*a*b <= a^2 + b^2
  take a b
  nlinarith with sq_nonneg(a - b)
qed

claim square_grows: all x in R: x > 1 => x^2 > x
  take x
  assume h
  nlinarith
qed

claim sum_of_squares_plus: all x y in R: x^2 + y^2 + 1 > 0
  take x y
  positivity
qed

claim x_plus_inverse: all x in R: x > 0 => x + 1/x >= 2
  take x
  assume h
  have h2: x * (x + 1/x) == x^2 + 1 by field_simp
  nlinarith with sq_nonneg(x - 1), h2
qed

claim triangle: all x y in R: abs(x + y) <= abs(x) + abs(y)
  take x y
  use abs_add_le(x, y)
qed

claim chain_of_bounds: all x in R: x >= 2 => x^2 >= 4
  take x
  assume h
  calc x^2
     == x*x      by ring
     >= 2*2      by nlinarith
     == 4        by norm
qed
```

**Facts:** `sq_nonneg` `abs_nonneg` `abs_add_le` `abs_le` `abs_lt` `mul_pos` `mul_nonneg`
`pow_pos` `two_mul_le_add_sq` `div_le_iff₀` `le_div_iff₀` `div_lt_iff₀`

## 3 Logic and quantifiers

Who chooses: in `∀` the opponent picks (`take`), in `∃` you pick (`pick`). In
`∀ … ∃ …` your witness may depend on the variables taken before it.

```qed
claim no_largest: all n in Z: some m in Z: m > n
  take n
  pick n + 1
  linarith
qed

claim least_natural: some m in N: all n in N: m <= n
  pick 0
  take n
  omega
qed

claim both_parts: all x in R: x > 2 => x > 0 and x > 1
  take x
  assume h
  split
  linarith
  linarith
qed

claim iff_shift: all x in R: x + 1 > 3 <=> x > 2
  take x
  split
  assume h
  linarith
  assume h
  linarith
qed

claim case_split: all x in R: (x == 1 or x == 2) => x > 0
  take x
  assume h
  cases h as h1 | h2
  linarith
  linarith
qed

claim not_negative: all x in R: x > 0 => not (x < 0)
  take x
  assume h
  assume h2
  linarith
qed

claim contradiction_example: all x in R: 3*x == 3 => x <= 1
  take x
  assume h
  contra h2
  linarith
qed
```

**Facts:** `not_not` `not_forall` `not_exists` `not_and_or` `Classical.em`
(for a case split on any statement: `cases Classical.em(P) as hp | hnp`)

## 4 Number theory

`even n` means n = k + k, `odd n` means n = 2k + 1, `a dvd b` means b = a·c, and
`a equiv b (mod n)` means n ∣ b − a. Each hides an ∃: unpack givens with `get`,
prove with `pick`, then `rw` and `ring`. Use `omega` for linear facts about
integers; it also understands `%`.

```qed
claim odd_square: all n in Z: odd n => odd (n^2)
  take n
  assume h
  get k, hk from h
  pick 2*k^2 + 2*k
  rw hk
  ring
qed

claim divides_trans: all a b c in Z: a dvd b => b dvd c => a dvd c
  take a b c
  assume h1 h2
  get x, hx from h1
  get y, hy from h2
  pick x*y
  rw hy, hx
  ring
qed

claim square_parity: all n in Z: even (n^2) or odd (n^2)
  take n
  cases Int.even_or_odd(n) as he | ho
  left
  get k, hk from he
  pick 2*k^2
  rw hk
  ring
  right
  get k, hk from ho
  pick 2*k^2 + 2*k
  rw hk
  ring
qed

claim congruence: all k in Z: 3*k + 1 equiv 1 (mod 3)
  take k
  rw Int.modEq_iff_dvd
  pick -k
  ring
qed

17 equiv 5 equiv 2 (mod 3)
prime 97
not (prime 91)

claim remainder_fact: all n in Z: n mod 2 == 0 or n mod 2 == 1
  take n
  omega
qed
```

**Facts:** `Int.even_or_odd` `Int.even_add` `Int.even_mul` `Int.odd_mul`
`Int.modEq_iff_dvd` `Int.emod_two_eq_zero_or_one` `dvd_trans` `dvd_mul_right`
`dvd_add` `Nat.Prime.two_le` `Nat.prime_two`

## 5 Sets and functions

`A ⊆ B` is `∀ x, x ∈ A → x ∈ B` (`take x hx`); `x ∈ A ∩ B` is an ∧ (`get`,
`split`); `x ∈ A ∪ B` is an ∨ (`cases`, `left`/`right`); set equality is `ext x`
then `split`; set-builder membership needs `simp` / `simp at hx`. Injective:
`take a b`, `assume h`, show a = b. Surjective: `take y`, `pick` a preimage.

```qed
claim inter_sub: all A B in Set(Z): A cap B sub A
  take A B x hx
  get h1, h2 from hx
  use h1
qed

claim union_comm: all A B in Set(Z): A cup B == B cup A
  take A B
  ext x
  split
  assume h
  cases h as h1 | h2
  right
  use h1
  left
  use h2
  assume h
  cases h as h1 | h2
  right
  use h1
  left
  use h2
qed

claim builder_sub: {n in Z | n > 2} sub {n in Z | n > 0}
  take x hx
  simp at hx
  simp
  linarith
qed

f(x in R) := 2*x + 3
claim f_injective: injective f
  take a b
  assume h
  unfold f at h
  linarith
qed

g(x in R) := 2*x + 1
claim g_surjective: surjective g
  take y
  pick (y - 1) / 2
  unfold g
  ring
qed

claim compose_injective: all p q in R -> R: injective p => injective q => injective(`q ∘ p`)
  take p q
  assume hp hq
  use Function.Injective.comp(hq, hp)
qed
```

**Facts:** `Set.mem_inter_iff` `Set.mem_union` `Set.subset_def` `Set.inter_subset_left`
`Set.subset_union_left` `Function.Injective.comp` `Function.Surjective.comp`

## 6 Induction and sums

`induct n as k ih` leaves the base case (n = 0, usually `simp` or `norm`), then the
step (k + 1, with `ih` for k). In a sum step, split off the last term with
`rw Finset.sum_range_succ`, use `ih`, and finish with `ring` or `linarith`.

```qed
claim gauss: all n in N: (sum i in 0..n: i) * 2 == n * (n + 1)
  take n
  induct n as k ih
  simp
  rw Finset.sum_range_succ, add_mul, ih
  ring
qed

claim squares_sum: all n in N: (sum i in 0..n: i^2) * 6 == n * (n + 1) * (2*n + 1)
  take n
  induct n as k ih
  simp
  rw Finset.sum_range_succ, add_mul, ih
  ring
qed

claim geometric: all n in N: (sum i in 0..n: 2^i) + 1 == 2^(n + 1)
  take n
  induct n as k ih
  simp
  rw Finset.sum_range_succ, pow_succ(2, k + 1)
  linarith
qed

claim power_bound: all n in N: 2^n >= n + 1
  take n
  induct n as k ih
  norm
  rw pow_succ
  linarith
qed
```

**Facts:** `Finset.sum_range_succ` `Finset.sum_range_zero` `Finset.sum_range_one`
`pow_succ` `pow_zero` `Nat.succ_le_of_lt`

Strong induction or a different starting point needs raw Lean, e.g.
`` `induction n using Nat.strong_induction_on with k ih` ``.

## 7 Limits (ε–M)

qed has no limit notation; write the definition with quantifiers. Name the
threshold `M` (N is reserved for ℕ). Casts between ℕ and ℝ are the usual raw-Lean
steps (`exact_mod_cast`); the Archimedean property is `exists_nat_gt`.

```qed
claim constant_limit: all c in R: all eps in R: eps > 0 => some M in N: all n in N: n >= M => abs(c - c) < eps
  take c eps
  assume h
  pick 0
  take n
  assume _hn                 # a given you don't need: start its name with _
  simp
  use h
qed

claim inverse_limit: all eps in R: eps > 0 => some M in N: all n in N: n >= M => 1 / (n + 1) < eps
  take eps
  assume h
  get M, hM from exists_nat_gt(1 / eps)
  pick M
  take n
  assume hn
  `rw [div_lt_iff₀ (by positivity)]`
  `have : (M : ℝ) ≤ n := by exact_mod_cast hn`
  `have h2 : 1 < eps * (M + 1) := by rw [div_lt_iff₀ h] at hM; nlinarith`
  nlinarith
qed
```

**Facts:** `exists_nat_gt` `abs_sub_lt_iff` `div_lt_iff₀` `abs_lt`

## 8 Vectors and matrices

Concrete vectors and matrices compute exactly (over ℚ). Equalities of vectors
close with `norm`. A vector w is in `span {u, v}` when w = a·u + b·v:
`rw Submodule.mem_span_pair`, then `pick a, b`, then `norm`.

```qed
let A := [2, 1;
          1, 3]
det A
A * [1, -1]
A * A
det I_3
[1, 2; 3, 4] * [1, 0] == [1, 3]

claim in_span: [3, 5] in span {[1, 1], [1, 2]}
  rw Submodule.mem_span_pair
  pick 1, 2
  norm
qed

claim std_independent: independent [[1, 0], [0, 1]]
  rw LinearIndependent.pair_iff
  take s t
  assume h
  have h0: s == 0 by `simpa using congrFun h 0`
  have h1: t == 0 by `simpa using congrFun h 1`
  split
  use h0
  use h1
qed

claim det_product: all A B in Mat(2, 2, R): det (A * B) == det A * det B
  take A B
  use Matrix.det_mul
qed

claim span_chain: all u v w in R^3: span {u} sub span {u, v} sub span {u, v, w}
  take u v w
  split
  use Submodule.span_mono
  simp
  use Submodule.span_mono
  take x hx
  simp at hx
  simp
  cases hx as h1 | h2
  left
  use h1
  right
  left
  use h2
qed
```

**Facts:** `Submodule.mem_span_pair` `Submodule.span_mono` `Submodule.subset_span`
`Submodule.span_le` `LinearIndependent.pair_iff` `Matrix.det_mul` `Matrix.det_transpose`
`Matrix.det_fin_two` `Matrix.mulVec_add`

## 9 Sequences and indexed families

A sequence is a function from ℕ: `all u in N -> R^3:`. Then `u_i` is its i-th term,
`all i in 1..n:` ranges over indices, and `{u_1, ..., u_n}` is the set of its first
n terms (unpack membership with `get i, hi, hiv from hv`). Separately named
vectors use subscripted names: `all u_1 u_2 in R^3:`.

```qed
claim terms_nonneg: all u in N -> R: (all i in N: u_i >= 0) => u_1 + u_2 >= 0
  take u
  assume h
  have h1: u_1 >= 0 by use h(1)
  have h2: u_2 >= 0 by use h(2)
  linarith
qed

claim all_nonzero: all n in N, u in N -> R^3: (all i in 1..n: u_i != 0) => all v in {u_1, ..., u_n}: v != 0
  take n u
  assume h
  take v hv
  get i, hi, hiv from hv
  rw <-hiv
  use h(i, hi)
qed

claim vectors_commute: all u_1 u_2 in R^3: u_1 + u_2 == u_2 + u_1
  take u_1 u_2
  ring
qed
```

## 10 Groups

A statement over any group: `all G in Group, a b in G:` (or `CommGroup`). The
finisher `group` uses only the group rules; for a step-by-step proof, rewrite
with the rules by name. Subgroups: `all H K in Subgroup(G)`, closure facts
`H.one_mem`, `H.mul_mem(ha, hb)`, `H.inv_mem(ha)`; inclusion `H <= K` is proved with
`take x hx` or a standard fact. Next to subgroups, `{1}` is the trivial subgroup
and `G` the whole group.

```qed
claim cancel_steps: all G in Group, a b in G: a * b * b^-1 == a
  take G a b
  calc a * b * b^-1
     == a * (b * b^-1)   by rw mul_assoc
     == a * 1            by rw mul_inv_cancel
     == a                by rw mul_one
qed

claim socks_shoes: all G in Group, a b in G: (a * b)^-1 == b^-1 * a^-1
  take G a b
  group
qed

claim solve_left: all G in Group, a x b in G: a * x == b => x == a^-1 * b
  take G a x b
  assume h
  calc x
     == a^-1 * (a * x)   by group
     == a^-1 * b         by rw h
qed

claim abelian_inverse: all G in CommGroup, a b in G: (a * b)^-1 == a^-1 * b^-1
  take G a b
  rw mul_comm(a, b)
  group
qed

claim closed_mul_inv: all G in Group, H in Subgroup(G), a b in G: a in H => b in H => a * b^-1 in H
  take G H a b
  assume ha hb
  use H.mul_mem(ha, H.inv_mem(hb))
qed

claim subgroup_chain: all G in Group, H K in Subgroup(G): H <= K => {1} <= H <= K <= G
  take G H K
  assume h
  split
  use bot_le
  split
  use h
  use le_top
qed

claim subgroup_trans: all G in Group, H K L in Subgroup(G): H <= K => K <= L => H <= L
  take G H K L
  assume hHK hKL
  take x hx
  use hKL(hHK(hx))
qed

claim intersection_right: all G in Group, H K in Subgroup(G): H cap K <= K
  take G H K x hx
  get h1, h2 from hx
  use h2
qed

claim in_closure: all G in Group, a in G: a in closure {a}
  take G a
  use Subgroup.subset_closure
  simp
qed
```

**Facts:** `mul_assoc` `mul_one` `one_mul` `mul_inv_cancel` `inv_mul_cancel` `mul_inv_rev`
`mul_comm` (CommGroup only) `inv_inv` `bot_le` `le_top` `inf_le_left` `inf_le_right`
`Subgroup.subset_closure` `Subgroup.mem_inf`

## 11 Linear algebra

Any vector space: `all V in VectorSpace(R), u v in V, a in R:` (and `a * u` is a·u).
The finisher `module` proves vector identities. Subspaces: `Subspace(V)`, closure facts
`U.zero_mem`, `U.add_mem(hu, hv)`, `U.smul_mem(a, hu)`, `U.sub_mem(hu, hv)`. Linear maps
`Lin(V, W)`, applied as `T(v)`, with facts `map_add`, `map_smul`, `map_sub`, `map_zero`.
Kernel membership: `rw LinearMap.mem_ker` (turns `v ∈ ker T` into `T(v) = 0`).

```qed
claim distribute: all V in VectorSpace(R), a b in R, u in V: (a + b) * u == a*u + b*u
  take V a b u
  module
qed

claim combination_mem: all V in VectorSpace(R), U in Subspace(V), a b in R, u v in V: u in U => v in U => a*u + b*v in U
  take V U a b u v
  assume hu hv
  use U.add_mem(U.smul_mem(a, hu), U.smul_mem(b, hv))
qed

claim subspace_chain: all V in VectorSpace(R), U W in Subspace(V): {0} <= U cap W <= U <= U + W <= V
  take V U W
  split
  use bot_le
  split
  use inf_le_left
  split
  use le_sup_left
  use le_top
qed

claim map_combination: all V W in VectorSpace(R), T in Lin(V, W), a b in R, u v in V: T(a*u + b*v) == a*T(u) + b*T(v)
  take V W T a b u v
  rw map_add, map_smul, map_smul
qed

claim kernel_add: all V W in VectorSpace(R), T in Lin(V, W), u v in V: u in ker T => v in ker T => u + v in ker T
  take V W T u v
  assume hu hv
  rw LinearMap.mem_ker at hu
  rw LinearMap.mem_ker at hv
  rw LinearMap.mem_ker
  rw map_add, hu, hv
  simp
qed

claim injective_from_kernel: all V W in VectorSpace(R), T in Lin(V, W): ker T == {0} => injective T
  take V W T
  assume h
  use LinearMap.ker_eq_bot.mp
  use h
qed

claim span_inside: all V in VectorSpace(R), U in Subspace(V), u in V: u in U => span {u} <= U
  take V U u
  assume hu
  rw Submodule.span_le
  simp
  use hu
qed
```

**Facts:** `smul_add` `add_smul` `map_add` `map_smul` `map_sub` `map_zero` `LinearMap.mem_ker`
`LinearMap.ker_eq_bot` `LinearMap.mem_range` `Submodule.span_le` `Submodule.subset_span`
`bot_le` `le_top` `inf_le_left` `le_sup_left` `le_sup_right`

## 12 Strategy when nothing fits

1. **Run `qed suggest file.qed --line N`** on a `todo` line. It shows the goal, the
   move for its shape, finishers Lean confirms, and a library fact (`exact?`) that
   closes the goal.
2. **Read the goal's main symbol again.** Most "stuck" moments are a missing
   `take` / `assume` / `split` / `get`.
3. **Add a stepping stone** with `have`: the intermediate fact from the paper proof,
   proved separately, makes the finisher's job easy.
4. **Give the finisher the key fact:** `nlinarith with sq_nonneg(x - y), h`.
5. **Unfold definitions:** `unfold f at h`, `simp at h`, `rw LinearMap.mem_ker`.
6. **Escape to Lean for one step** in backticks (casts, `push_neg`, `interval_cases`).
7. **Is the claim even true?** A `⚠ looks false` warning on the claim line means
   Lean found a counterexample by testing.
