# qed

Math proofs with calculator muscle memory, checked by **Lean 4 + Mathlib**, in an editor with **vim keys**.

You never write Lean. Every line you type is translated to one Lean step, and Lean
answers on the right as you type. A ∎ means Lean's kernel checked the whole proof.

```
2 + 3*4                                        = 14  ✔
2^10 > 1000                                    true  ✔
all n in N: n^2 >= n + 1                       false — counterexample n = 0

claim even_sq: all n in Z: even n => even (n^2) ∎ verified by Lean
  take n                                       ✔     # ∀: the opponent picks n
  assume h                                     ✔     # h : n is even
  get k, hk from h                             ✔     # n = k + k
  pick 2*k^2                                   ✔     # ∃: you pick the witness
  rw hk                                        ✔
  ring                                         ✔  ∎
qed
```

## Quick start

```sh
# 1. Lean toolchain (once): elan, then Mathlib's prebuilt cache (~6 GB in lean/.lake)
curl https://elan.lean-lang.org/elan-init.sh -sSf | sh -s -- -y --default-toolchain none
cd lean && lake exe cache get && lake build && cd ..

# 2. qed itself
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'

# 3. go
.venv/bin/qed tutor            # interactive lessons, like vimtutor
.venv/bin/qed myproofs.qed     # the editor
.venv/bin/qed check examples/03-numbers.qed --goals
.venv/bin/qed translate examples/03-numbers.qed   # see the Lean underneath
```

Lean loads once per session (a few seconds; longer on a machine short of memory). After
that each line answers in milliseconds, because Lean's answers are cached per line.

## The language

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

Typing is ASCII; Unicode (`∀ ∃ → ≤ ℝ`) is accepted too. Literal-only lines are exact:
integers by default, fractions when you divide, naturals for primes and factorials.

## Editor keys

All the usual vi editing (`hjkl w b gg G 0 $ dd yy p u Ctrl-r`, counts, visual mode). Plus:

| Key | Does |
|---|---|
| `K` | what is this? (verb, word, your definition, or the Mathlib fact) |
| `gd` | jump to a definition |
| `?` | hint ladder: question → moves that fit → a finisher Lean confirms |
| `Space s` | search Mathlib for a fact that closes the goal (`exact?`) |
| `Space i` | insert the last suggestion as the next step |
| `Space t` | toggle the Lean pane |
| `Space f` | fact list by topic |
| `]e` `[e` | next / previous problem |
| `:w :q :wq :e file` | as in vim |
| `:export [file]` | write the Lean 4 that Lean accepted |
| `:set ascii` / `:set rnu` | goals in typed spelling / relative numbers |
| `:help [verb]`, `:tutor` | help, lessons |

## How it works

```
.qed text ─▶ qed/lang   line parser + Pratt expression parser ─▶ Lean 4 text
          ─▶ qed/engine persistent Lean REPL (leanprover-community/repl), cached per line,
                        every finished proof re-checked by the kernel, friendly errors
          ─▶ qed/tui    prompt_toolkit editor   ·   qed/cli  check / translate / eval
```

- `lean/` pins Mathlib **v4.35.0**. `lean/Qed/Prelude.lean` imports only the slice of
  Mathlib qed talks about, which loads several times faster than all of Mathlib.
- `pick` uses `use (discharger := skip)` so Lean never finishes a goal behind your back.
- `facts/starter.json` is built from Lean itself (`scripts/build_facts.py`), so fact
  statements can't drift from Mathlib.

## Tests

```sh
.venv/bin/pytest            # parser, translation (golden files), insights, editor keys,
                            # and end-to-end against real Lean (skipped if not built)
```
