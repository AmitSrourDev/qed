# The short-move language

This section is the short-move language (`claim … qed`, one Lean tactic per line). Proofs
written as on paper use the sentences above instead; there `=` is equality, `⇒` is
"implies", `define a ⊕ b = |a + b| for a, b ∈ ℝ` defines an operation, and a matrix is
written `[1, 2; 3, 4]`. See [docs/proof-language.md](proof-language.md).

| You type | Means | Lean |
|---|---|---|
| `2 + 3*4`, `7/2`, `5!`, `gcd(12, 18)`, `det [[1,2],[3,4]]` | compute (exact) | `#eval`, then proved equal |
| `let a := 5`, `f(x) := x^2 + 1` | define | `def` |
| `all x in R: P`, `some n in N: P` | for all / there exists | `∀ x : ℝ, P`, `∃ n : ℕ, P` |
| `=>  <=>  and  or  not` | logic | `→ ↔ ∧ ∨ ¬` |
| `==  !=  <  <=  in  sub  dvd` | relations | `= ≠ < ≤ ∈ ⊆ ∣` |
| `even n`, `prime p`, `injective f`, `span {u, v}`, `independent [u, v]` | words | `Even`, `Nat.Prime`, `Function.Injective`, `Submodule.span`, `LinearIndependent` |
| `claim name: P` … `qed` | a proof | `theorem name : P := by …` |

Proof steps (one Lean tactic each):

| Goal looks like | Whose move | You write |
|---|---|---|
| `all x …` | opponent picks x | `take x` |
| `some x …` | you pick | `pick 7` |
| `P => Q` | suppose P | `assume h` |
| `P and Q`, `P <=> Q` | two parts | `split` |
| `P or Q` | choose a side | `left` / `right` |
| a given `h : some k, …` | unpack it | `get k, hk from h` |
| an equation | algebra / rewrite | `ring`, `rw h`, `calc` |
| an inequality | arithmetic | `linarith`, `nlinarith`, `positivity` |

Also `have h: P by …`, `use fact`, `cases h`, `contra h`, `unfold f`, `induct n as k ih`,
`ext x`, `show P`, `norm`, `simp`, `decide`, `omega`, `auto` (says which finisher worked),
`todo` (skip; marked ⚠). Anything unsupported: write Lean between backticks.

Literal-only lines are exact: integers by default, fractions when you divide, naturals
for primes and factorials.

## Paper notation

You type plain keys; the editor draws what you'd write on paper as soon as a word is
complete: `all` → `∀`, `some` → `∃`, `in` → `∈`, `=>` → `→`, `>=` → `≥`, `x^2` → `x²`,
`*` → `·`, `R` → `ℝ`, and `sum i in 0..n:` → `∑ᵢ₌₀ⁿ` (index and bounds on the sigma).
One backspace deletes a symbol, sigma included. Comments and raw Lean are never touched.
`Space u` switches the whole file between symbols and plain ASCII; both spellings are
the same qed (the lexer reads either, and they translate to identical Lean).

**Forgot how to type something?** `Ctrl-k` while typing (vim's digraph key), or `Space n`
in normal mode, opens the notation palette: every symbol and template, grouped (logic,
comparisons, sets, number systems, arithmetic, sums, subscripts, vectors & matrices,
Greek letters, proof moves). Type to search by symbol, typed form, name or meaning
("subset", "sigma", "for all"), Enter inserts. `K` on any symbol explains it.

**Matrices.** Rows are separated by `;`, and a line with an open bracket continues on
the next lines, so you can lay a matrix out in 2D:

```text
let A := [2, 1;
          1, 3]
A * A                     = [5, 5; 5, 10]  ✔
```

With the cursor on a line that has a matrix (written or computed), the insight pane
draws it with real brackets (⎡ ⎤ ⎣ ⎦). `I_3` is the identity, `A^T`, `A^-1`, `det A` (or `|A|`).

**Subscripts and sequences.** `u_1` shows as `u₁` (also `x_n`, `alpha_2` → `α₂`); one-letter
and Greek names only, so `find_n` and `sq_nonneg` stay as typed. Declare a sequence with
`all u in N -> R^3`; then `u_i` means its i-th term, `i in 1..n` ranges over indices, and
`{u_1, ..., u_n}` is the set of its first n terms:

```qed
claim all_nonzero: all n in N, u in N -> R^3: (all i in 1..n: u_i != 0) => all v in {u_1, ..., u_n}: v != 0
  take n u
  assume h
  take v hv
  get i, hi, hiv from hv
  rw <-hiv
  use h(i, hi)
qed
```

**Chains.** As on paper (and in Python), a chain means every neighbouring pair holds:
`1+1 == 2 == 2*1` is `1 + 1 = 2 ∧ 2 = 2·1`. It works for `0 < x <= 1`, `x in A sub B`,
`A sub B sub C`, `a dvd b dvd c`, congruences `17 equiv 5 equiv 2 (mod 3)` (≡, one
modulus per chain), equivalences `P <=> Q <=> R`, and subspaces
`span {u} sub span {u, v}` (Lean orders subspaces with ≤; qed translates). Chains that
don't say what they seem to are refused with an explanation: `a != b != c` (a could
equal c), `a < b > c` (one direction only), mixed families like `a < b dvd c`. Goals
show chains folded back (`0 < x ≤ 1`). A chain is an "and", so `split` proves it link
by link; `calc` is different: it proves `a = c` through the links.

**Groups and linear algebra.** Statements can range over any group or vector space:

```qed
claim solve_left: all G in Group, a x b in G: a * x == b => x == a^-1 * b
  take G a x b
  assume h
  calc x
     == a^-1 * (a * x)   by group
     == a^-1 * b         by rw h
qed
```

```text
claim subgroup_chain: all G in Group, H K in Subgroup(G): H <= K => {1} <= H <= K <= G
claim kernel_add: all V W in VectorSpace(R), T in Lin(V, W), u v in V: u in ker T => v in ker T => u + v in ker T
```

`Group`, `CommGroup`, `Subgroup(G)`, `VectorSpace(R)`, `Subspace(V)`, `Lin(V, W)`, `ker T`,
`im T`, `closure {a}`, `normal H`, `order(g)`, `center(G)`; `1` and `a^-1`; `a * u` for a
scalar times a vector. Next to subgroups and subspaces, `{1}` / `{0}` mean the trivial
one and `G` / `V` the whole thing (Lean: ⊥ and ⊤), so chains read as on paper. `H sub K`
and `H <= K` both mean "subgroup of". Finishers `group` (only the group rules, never
commutativity) and `module` (vector identities). Goals show `G : Group`,
`H K : Subgroup(G)`, `T : Lin(V, W)`, `ker T`, `{1} ≤ H ≤ G`.

**Reserved letters.** `N Z Q R C` always mean ℕ ℤ ℚ ℝ ℂ (and `pi`, `empty` mean π, ∅), so
qed refuses them as variable names and suggests another (`r`, `R_1` → `R₁`). Greek letters
(`alpha` … `omega`, `Gamma` … `Omega`) are ordinary variable names drawn as α … Ω.

**Your own aliases.** `qed config` creates `~/.qed/config.toml`:

```toml
symbols = true          # start in paper notation
[aliases]
fa = "∀"                # type fa, see ∀
eps = "ε"
"<<" = "≤"
```

Files are always saved in qed's standard spelling, so they work for people without your
aliases. `:aliases` lists yours.
