# qed

[![PyPI](https://img.shields.io/pypi/v/qed-lean)](https://pypi.org/project/qed-lean/)
[![CI](https://github.com/qed-lean/qed/actions/workflows/ci.yml/badge.svg)](https://github.com/qed-lean/qed/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/qed-lean/qed/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/docs-qed--lean.github.io-7e57c2)](https://qed-lean.github.io/qed/)

**Write a proof the way you would on paper. Lean checks every sentence.**

![Typing a proof by induction in qed: each sentence gets ✔, the goal pane shows what is left, and the Lean pane shows the theorem the sentences become](https://raw.githubusercontent.com/qed-lean/qed/main/docs/demo.gif)

qed is a terminal editor for mathematical proofs written in plain mathematical language:
*Claim. Proof. Let … Suppose … Then … ∎.* Every sentence becomes one step of
[Lean 4](https://lean-lang.org), the proof assistant behind [Mathlib](https://leanprover-community.github.io),
and Lean answers next to it as you type. A ∎ means Lean's kernel checked the whole proof. You
never have to write Lean; `Space t` shows it if you're curious.

```text
Claim (odd numbers add up to a square). ∀ n ∈ ℕ, ∑ᵢ₌₀ⁿ (2i + 1) = (n + 1)².      ∎ verified by Lean
Proof.
  Let n ∈ ℕ.                                                        ✔
  By induction on n.                                                ✔
  Base case (n = 0): ∑ᵢ₌₀⁰ (2i + 1) = (0 + 1)².                     ✔
  Induction step: Let k ∈ ℕ and suppose ∑ᵢ₌₀ᵏ (2i + 1) = (k + 1)².  (IH)    ✔
    Then ∑ᵢ₌₀ᵏ⁺¹ (2i + 1) = (k + 1)² + (2(k + 1) + 1) = (k + 2)², by (IH).  ✔  ∎
∎                                                                   ∎ verified by Lean
```

You type plain keys (`for every n in N, sum i in 0..n: (2i + 1)`) and they appear as you'd write
them on paper. And when a step is wrong, qed says so in words, the way a careful reader would:

![Typing a claim in plain keys that turn into symbols; a false step is refused in words, a reason the line doesn't rest on is flagged, and the fixed proof ends with ∎](https://raw.githubusercontent.com/qed-lean/qed/main/docs/typing.gif)

```text
  Then x < 1.               ✘ This is false here: Lean proved the opposite from what we know so far.
  Then x³ > 8, by (H).      ✘ I can't see why this follows from (H). Add a line in between, or say why …
  Then x² > 4, by (1).      ⚠ true, but Lean's proof doesn't rest on (1): it follows from (H)
```

- **Mathematical language, real checking.** One sentence per line, each starting with an
  opener you'd write anyway: **Let**, **Suppose**, **Take**, **There is**, **Then**, **So**,
  **Case**, **By induction on**, **Contradiction**. Each is a Lean step, and nothing is
  accepted that Lean didn't prove.
- **Reasons are checked too.** `by (H)`, `since x² ≥ 0`, `by the triangle inequality`: the reason
  you give must be what Lean's proof rests on, and *So* must follow from the line above.
- **See what's left to prove** in the goal pane, in your notation and with your labels, and
  `Space o` writes the outline of a claim (its givens and what to show) for you.
- **Learn to write proofs** with the tutor (below).

## Install

| | |
|---|---|
| **uv** | `uv tool install qed-lean` |
| **pipx** | `pipx install qed-lean` |
| **Homebrew** | `brew install qed-lean/tap/qed` |
| **npm** | `npm install -g qed-lean` (runs the Python package through uv or pipx) |

Then, once, let qed install Lean and Mathlib's prebuilt cache (~6 GB, in `~/.qed`):

```sh
qed setup
```

Needs Python 3.11+, macOS or Linux, and `curl` and `git` for Lean's installer.

## Learn with the tutor

```sh
qed tutor
```

Eighteen chapters that assume you have never written a proof: numbers and true/false first,
then "for all", "if … then", "there is", contradiction, inequalities, sets, induction, and
on to vectors, groups and linear algebra. Each chapter explains an idea on paper, works an
example sentence by sentence, then gives exercises with `…` gaps for you to fill; Lean checks
your answers as you type, and the answers are at the bottom when you're stuck. The tutor runs
in strict mode: every sentence may use only the line above and what it cites, as a reader
would judge it. qed remembers where you stopped (`:chapters` lists them, `gt` goes on).

`qed tutor --script` is the same eighteen chapters in the short-move language, one Lean step
per line, for people who want to see how Lean itself works.

## Quick start

```sh
qed tutor                 # the lessons (above)
qed myproofs.qed          # the editor (F1 for help, K on anything explains it, Space t shows the Lean)
qed check myproofs.qed --goals                 # check a file from the shell
qed outline myproofs.qed --line 5              # the outline of the claim on line 5: givens, what to show
qed suggest myproofs.qed --line 7              # what's left at a line, and the sentence that fits
qed format myproofs.qed --write                # line up the `by …` reasons in a column
qed translate myproofs.qed                     # the Lean underneath
qed eval '2^10 > 1000'                         # one formula, checked
qed config                                     # ~/.qed/config.toml: aliases, default notation
qed report myproofs.qed --line 7               # qed got line 7 wrong? a pre-filled issue (:report in the editor)
```

Lean loads once per session (a few seconds). After that each sentence answers in
milliseconds, because Lean's answers are cached per line.

## Documentation

**[qed-lean.github.io/qed](https://qed-lean.github.io/qed/)** has everything below, searchable:

- [The proof language](https://qed-lean.github.io/qed/proof-language/): every sentence, reason and message, with examples
- [The tutor](https://qed-lean.github.io/qed/tutor/): what the chapters teach
- [The editor](https://qed-lean.github.io/qed/editor/): keys and commands
- [How it works](https://qed-lean.github.io/qed/internals/): from sentences to Lean, and the tests
- [The short-move language](https://qed-lean.github.io/qed/short-moves/): one Lean step per line, for people who know Lean (`qed tutor --script` teaches it)
- Examples: [`examples/`](https://github.com/qed-lean/qed/tree/main/examples)

## Develop

```sh
git clone https://github.com/qed-lean/qed && cd qed
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/qed setup       # in a checkout, Lean is built in lean/
.venv/bin/pytest
```

The docs' generated parts come from qed's own tables: run `python scripts/gen_docs.py`
after changing commands; `tests/test_docs.py` fails when the docs drift from the code.

## Status

A small personal project, built in a garage, maintained when there's time. Issues and
pull requests are welcome ([CONTRIBUTING](https://github.com/qed-lean/qed/blob/main/CONTRIBUTING.md)); answers may be slow.
Changes: [CHANGELOG](https://github.com/qed-lean/qed/blob/main/CHANGELOG.md).

## License

[MIT](https://github.com/qed-lean/qed/blob/main/LICENSE). Lean 4 and Mathlib are Apache-2.0.
