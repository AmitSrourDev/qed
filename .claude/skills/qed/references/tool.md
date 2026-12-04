# The qed tool: CLI, editor, tutor, configuration

Use this when the user asks how to use qed itself.

## Installation layout

The qed repository (usually `~/Projects/qed`) contains:

- `qed/`: the language and editor (Python)
- `lean/`: the Lean project (Mathlib pinned at v4.35.0, plus the qed prelude `lean/Qed/Prelude.lean`)
- `tutor/`: the lessons; `examples/`: verified example files
- `.venv/bin/qed`: the command

Setup (once): install elan; `cd lean && lake exe cache get && lake build`; then
`python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'`.

**Adding Mathlib topics.** qed loads only part of Mathlib, to start fast. To use,
say, derivatives: add `import Mathlib.Analysis.Calculus.Deriv.Basic` to
`lean/Qed/Prelude.lean`, run `cd lean && lake build Qed`, and restart qed.
Expressions qed can't spell go in backticks.

## Command line

| Command | Does |
|---|---|
| `qed FILE` / `qed` | open the editor (scratch file if none) |
| `qed check FILE [--goals] [--raw] [--ascii] [--lean OUT]` | check every line; `--goals`: the goal after each step; `--raw`: Lean's own errors; `--lean OUT`: write the Lean that was accepted. Exit code 1 if any ✘. |
| `qed suggest FILE --line N` | the goal at line N (put `todo` there), the move that fits, finishers Lean confirms (`hint`), a library fact (`exact?`) |
| `qed translate FILE` | print the Lean 4 the file becomes |
| `qed eval 'EXPR'` | check one line |
| `qed tutor [N] [--reset] [--script]` | open the lessons, proofs written as on paper (chapter N; default: first unfinished); `--script`: the same lessons in the short-move style; work is kept in `~/.qed/tutor-paper` (`~/.qed/tutor`) |
| `qed outline FILE --line N [--write]` | the outline of the claim on line N (givens spelled out, what to show, `…` gaps); `--write` puts it into the proof |
| `qed format FILE [--write]` | line up the `by …` reasons of every paper proof in a column |
| `qed config` | create or show `~/.qed/config.toml` |

## The editor

Full-screen, vim keys; Lean checks as you type and shows verdicts at the end of
each line. Panes: goal (follows the cursor, says whose move it is), Lean
(`Space t`), insight (hints, explanations, matrix drawings), status bar.

| Keys | Action |
|---|---|
| `hjkl w b gg G 42G 0 $`, `i a o O Esc`, `r x dd yy p u Ctrl-r`, `/ n N` | vim editing and search |
| `K` | explain the word / symbol / verb / definition / Mathlib fact under the cursor |
| `gd` | jump to a definition |
| `?` (repeat) | hint ladder: question → moves (in a paper proof: the opener that fits) → a step Lean confirms (in a paper proof: a `Then …` sentence) |
| `Space o` / `Space =` | paper proofs: write the outline of the claim under the cursor / line up the reasons |
| `Space s` / `Space i` | search Mathlib for a closing fact / insert the suggestion |
| `Space t` | Lean pane |
| `Space f` | facts by topic |
| `Space u` | paper notation ⇄ ASCII for the whole file |
| `Ctrl-k` (insert) / `Space n` | notation palette: every symbol, searchable, Enter inserts |
| `Space c` / `gt` / `gT` | chapters; next / previous chapter |
| `]e` `[e` | next / previous problem |
| `F1`, `:help [topic]` | help viewer (j/k scroll, Enter follows a link, Backspace back, q closes) |
| `:` + `Tab` | command line with completion |

Commands: `:w [file]`, `:q`, `:q!`, `:wq`, `:e file`, `:next`, `:prev`, `:chapters`,
`:tutor [script] [N]`, `:outline`, `:format`, `:help [topic]` (`:help paper`), `:notation [search]`, `:aliases`, `:facts [topic]`,
`:set ascii|symbols|rnu|nornu|raw|noraw`, `:export [file]`, `:check`, `:lean`,
`:restart`, `:42`.

**Paper notation as you type:** a word turns into its symbol when complete (`all ` → `∀ `,
`>=` → `≥`, `x^2` → `x²`, `u_1` → `u₁`, `sum i in 0..n:` → `∑ᵢ₌₀ⁿ`). In paper proofs you type
what you'd say: `for all x in R` → `∀ x ∈ ℝ`, `there is` (in a claim) → `∃`, `implies` → `⇒`,
`iff` → `⇔`, `v1` → `v₁`, `(+)` → `⊕`; sentence words (Let, and, In particular) stay words,
and a set named C stays C (`CC` → ℂ). One backspace
deletes a symbol; comments are never changed; files open rendered. `Space u`
switches to plain ASCII.

## The tutors (18 chapters each)

`qed tutor` teaches proofs written as on paper; `qed tutor --script` the same chapters
in the short-move style. The paper tutor (chapter 4 introduces `Claim.`/`Proof.`/`Let`/`Then`, 5 `Suppose`
and labels, 6 chains/`since`/blocks, 7 `Take`, 8 cases, 9 `There is`/`That is`,
10 `Contradiction`, 11 library facts, 13 induction, 14 `We must show`/`Done`/`Space o`).
In the paper tutor an exercise is a claim with `…` gaps (or a ✎ line);
`scripts/check_tutor.py --paper` verifies it.

| # | Topic | # | Topic |
|---|---|---|---|
| 0 | the editor | 9 | even, odd, divides, congruences |
| 1 | numbers | 10 | not, contradiction |
| 2 | true or false, chains | 11 | inequalities, facts, hints |
| 3 | variables, "for all" | 12 | sets and functions |
| 4 | first proof, the proof loop | 13 | sums and induction |
| 5 | if … then | 14 | boss level |
| 6 | rewriting, calc, have | 15 | vectors, matrices, subscripts |
| 7 | there exists | 16 | groups |
| 8 | and, or, iff, chains | 17 | linear algebra |

Each chapter: the idea on paper → the words → worked examples (solution shown,
each line annotated with its step of the loop) → exercises (`todo` or a false
line) → answers at the bottom. A chapter is done when nothing is false, ✘ or ⚠.
`scripts/check_tutor.py` in the repository verifies every chapter.

## Configuration: `~/.qed/config.toml`

```toml
symbols = true          # start in paper notation
[aliases]               # your own typing shortcuts
fa = "∀"
eps = "ε"
"<<" = "≤"
```

Aliases convert as you type; files are always saved in the standard spelling, so
they work for everyone. Unknown target symbols are reported at start-up.
