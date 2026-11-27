# Proof moves

One move per line, indented under the claim. Each is one Lean tactic; the Lean
column shows exactly what is sent. Contents: structure moves · using givens ·
rewriting and chaining · finishers · placeholders and escapes.

## Structure moves (change the shape of the goal)

| Move | Goal it answers | Lean | Notes |
|---|---|---|---|
| `take x y` | `∀ x y …`, `A ⊆ B`, `H ≤ K`, `injective f`, `∀ v ∈ S` | `intro x y` | names variables in binder order. For ⊆ / ≤ / `∀ v ∈ S` the next name is the membership hypothesis: `take x hx`. Groups and vector spaces also introduce their structure: `take G a` → `intro G _ a`. |
| `assume h` / `assume h1 h2` | `P → Q` (and `¬P`) | `intro h` | `assume h: P` checks that the supposition is P |
| `pick e` / `pick e1, e2` | `∃ …`, `even n`, `odd n`, `a ∣ b`, `∃ a b` (span membership after rw) | `use (discharger := skip) e` | the goal becomes the check for your witness; finish it |
| `split` | `P ∧ Q`, `P ↔ Q`, chains | `constructor` | two goals: prove the first, then the second appears. A three-link chain needs `split` twice. |
| `left` / `right` | `P ∨ Q` | `left` / `right` | choose the side you can prove |
| `contra h` | any goal | `by_contra h` | h is "the goal is false"; the new goal is `False` |
| `induct n as k ih` | statements about every n ∈ ℕ (n already taken) | `induction' n with k ih` | base case first (n = 0), then the step: prove for k + 1 with `ih` for k |
| `ext x` | equality of sets, functions or vectors | `ext x` | then usually `split` (for sets: x ∈ A ↔ x ∈ B) |
| `show P` | any | `show P` | restates the goal; Lean checks it matches (good for readability) |
| `unfold f` / `unfold f at h` | definitions | `unfold f` | `even`, `odd`, `prime`, `injective` and your own `let` names |

## Using givens

| Move | Given | Lean | Notes |
|---|---|---|---|
| `get k, hk from h` | `h : ∃ k, P k`, `even n` (n = k + k), `odd n` (n = 2k + 1), `a ∣ b` (b = a·c), `x ∈ f '' S` | `obtain ⟨k, hk⟩ := h` | also `P ∧ Q`, `x ∈ A ∩ B`, `x ∈ H ⊓ K`: `get h1, h2 from h`; nested: `get i, hi, hiv from hv` |
| `get … from fact(args)` | a library fact that is an ∃ / ∧ | `obtain ⟨…⟩ := fact args` | `get M, hM from exists_nat_gt(1 / eps)` |
| `cases h as h1 \| h2` | `h : P ∨ Q`, `x ∈ A ∪ B` | `rcases h with h1 \| h2` | prove the goal once with h1, then once with h2 |
| `cases fact(args) as h1 \| h2` | a library fact that is an ∨ | `rcases fact args with …` | `cases Int.even_or_odd(n) as he \| ho` |
| `use h` | h is the goal | `apply h` | also partial application: `use h(x)`, `use h(x, hx)`, `use hKL(hHK(hx))` |
| `use fact(args)` | a library fact that gives the goal | `apply fact args` | `use sq_nonneg(x)`, `use H.mul_mem(ha, hb)`, `use Submodule.span_mono` (then prove what remains) |
| `simp at h` | membership in a set-builder, routine simplification | `simp at h` | `x ∈ {n \| n > 2}` becomes `2 < x` |
| `have h2: P by step` | a stepping stone | `have h2 : P := by step` | the step is one move (`linarith`, `ring`, `rw h`, `use …`, `` `raw` ``); without `by` the stepping stone becomes the next goal |

## Rewriting and chaining

| Move | Lean | Notes |
|---|---|---|
| `rw h` | `rw [h]` | replaces h's left side by its right side in the goal |
| `rw <-h` | `rw [← h]` | right side by left side |
| `rw h1, h2, fact(args)` | `rw [h1, h2, fact args]` | several, in order; facts by name (`mul_comm(a, b)`, `Finset.sum_range_succ`, `LinearMap.mem_ker`) |
| `rw h at h2` | `rw [h] at h2` | rewrite inside a given |
| `calc` | `calc` | see below |

```text
calc a^2                      # start: the left end of the chain
   == (b + 1)^2   by rw h     # each next line: relation, right side, by ONE move
   == b^2 + 2*b + 1  by ring
   <= c           by nlinarith   # relations may mix: = with ≤ / < (one direction)
```

A `calc` proves "first = … = last" (or ≤ / <) through its links. A chain
*statement* `a == b == c` claims every link, and is proved with `split`.

## Finishers (close a goal)

| Move | Lean | Closes |
|---|---|---|
| `ring` | `ring` | polynomial identities in commutative rings (ℕ ℤ ℚ ℝ ℂ). If the sides differ, qed reports ✘ instead of silently normalizing. |
| `group` | `group` | identities in any group using associativity, 1 and inverses only |
| `module` | `module` | identities between vectors: `a·(u + v) = a·u + a·v`, `(a + b)·u = …` |
| `norm` | `norm_num` | facts about concrete numbers: `7·7 = 49`, `21 = 7·3`, `prime 97`, `(3:ℝ)/2 < 2` |
| `linarith` | `linarith` | linear consequences of the givens (also over ℕ, ℤ, ℚ); also proves `False` from clashing givens |
| `nlinarith` / `nlinarith with f1, f2` | `nlinarith [f1, f2]` | non-linear: multiplies givens and the extra facts (e.g. `sq_nonneg(a - b)`, `mul_pos(ha, hb)`, a `have`) |
| `positivity` | `positivity` | `0 ≤ e`, `0 < e`, `e ≠ 0` from e's shape (squares, sums, products of positives) |
| `omega` | `omega` | linear arithmetic over ℕ and ℤ, including `%` and `/` by constants |
| `decide` | `decide` | finite concrete checks |
| `simp` | `simp` | simplifies, and closes the goal if it becomes trivial |
| `field_simp` | `field_simp` | clears denominators (needs the denominators ≠ 0 provable or given) |
| `tauto` | `tauto` | propositional logic |
| `abel` | `abel` | identities in commutative additive groups |
| `rfl`, `trivial`, `assumption`, `exfalso` | same | the obvious |
| `auto` | the first of `rfl decide norm_num simp ring group module linarith nlinarith positivity omega tauto` that closes the goal (also after `intros`) | the line shows which one worked (`✔ auto → linarith`) |

## Placeholders and escapes

| Move | Lean | Notes |
|---|---|---|
| `todo` | `sorry` | skips the goal; shown ⚠. Use it to check a statement or the first half of a proof. Never in a finished proof. |
| `` `any Lean tactic` `` | as written | for anything qed doesn't spell: casts (`exact_mod_cast`), `push_neg`, `interval_cases x`, `norm_num [Finset.sum_range_succ]`, strong induction |

## Worked example using many moves

```qed
claim odd_product: all a b in Z: odd a => odd b => odd (a * b)
  take a b
  assume ha hb
  get x, hx from ha
  get y, hy from hb
  pick 2*x*y + x + y
  rw hx, hy
  ring
qed

claim between: all x in R: x >= 5 => 0 < x <= 2*x
  take x
  assume h
  split
  linarith
  linarith
qed

claim no_zero_successor: not (some n in N: n + 1 == 0)
  assume h
  get n, hn from h
  omega
qed

claim at_most_zero: all x in R: x + x == 0 => x <= 0
  take x
  assume h
  contra h2
  linarith
qed
```
