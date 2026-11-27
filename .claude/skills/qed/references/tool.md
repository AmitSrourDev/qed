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
| `qed tutor [N] [--reset]` | open the lessons (chapter N; default: first unfinished); work is kept in `~/.qed/tutor` |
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
| `?` (repeat) | hint ladder: question → moves → finisher Lean confirms |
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
`:tutor [N]`, `:help [topic]`, `:notation [search]`, `:aliases`, `:facts [topic]`,
`:set ascii|symbols|rnu|nornu|raw|noraw`, `:export [file]`, `:check`, `:lean`,
`:restart`, `:42`.

**Paper notation as you type:** a word turns into its symbol when complete (`all ` → `∀ `,
`>=` → `≥`, `x^2` → `x²`, `u_1` → `u₁`, `sum i in 0..n:` → `∑ᵢ₌₀ⁿ`). One backspace
deletes a symbol; comments are never changed; files open rendered. `Space u`
switches to plain ASCII.

## The tutor (18 chapters)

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
