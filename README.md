# qed

[![PyPI](https://img.shields.io/pypi/v/qed-lean)](https://pypi.org/project/qed-lean/)
[![CI](https://github.com/AmitSrourDev/qed/actions/workflows/ci.yml/badge.svg)](https://github.com/AmitSrourDev/qed/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/AmitSrourDev/qed/blob/main/LICENSE)

**Write math proofs the way you write them on paper, and have Lean 4 + Mathlib check
every line**, in a terminal editor with vim keys.

You never write Lean. Every line you type is translated to Lean, and Lean answers on the
right as you type. A ∎ means Lean's kernel checked the whole proof.

```text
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

### Or write it as on paper

```text
Claim. For every n ∈ ℤ, if n is even then n² is even.        ∎ verified by Lean
Proof.
  Let n ∈ ℤ.                                                 ✔
  Suppose n is even.  (H)                                    ✔
  There is k ∈ ℤ with n = 2k, by (H).                        ✔
  Take m = 2k².                                              ✔
  Then n² = (2k)² = 2(2k²).                                  ✔  ∎
∎
```

One sentence per line, each starting with an opener you'd write on paper (**Let**,
**Suppose**, **Take**, **There is**, **Then**, **Case**, **By induction on** …), labels like
`(H)` and reasons like `by (H)` or `since |x| ≥ 0`. Type plain keys (`for all n in Z, …`)
and they appear in symbols. If you'd rather think in moves, the short-move language
(`take`, `assume`, `pick`, `ring` …) maps one line to one Lean step.

## Install

| | |
|---|---|
| **uv** | `uv tool install qed-lean` |
| **pipx** | `pipx install qed-lean` |
| **Homebrew** | `brew install AmitSrourDev/tap/qed` |
| **npm** | `npm install -g qed-lean` (runs the Python package through uv or pipx) |

Then, once, let qed install Lean and Mathlib's prebuilt cache (~6 GB, in `~/.qed`):

```sh
qed setup
```

Needs Python 3.11+, macOS or Linux, and `curl` and `git` for Lean's installer.

## Quick start

```sh
qed tutor                 # 18 chapters, from 1 + 1 to groups and linear algebra; no proof experience needed
qed tutor --paper         # the same chapters, with proofs written as on paper
qed myproofs.qed          # the editor (F1 for help, K on anything explains it)
qed check myproofs.qed --goals                 # check a file from the shell
qed translate myproofs.qed                     # see the Lean underneath
qed eval '2^10 > 1000'                         # one line
qed suggest myproofs.qed --line 7              # the goal at a line and what Lean suggests
qed outline myproofs.qed --line 5              # the outline of the claim on line 5
qed format myproofs.qed --write                # line up the `by …` reasons
qed config                                     # ~/.qed/config.toml: aliases, default notation
qed report myproofs.qed --line 7               # qed got line 7 wrong? a pre-filled issue (:report in the editor)
```

Lean loads once per session (a few seconds). After that each line answers in
milliseconds, because Lean's answers are cached per line.

## Documentation

- [Proofs written as on paper](https://github.com/AmitSrourDev/qed/blob/main/docs/proof-language.md): the full language
- [The short-move language](https://github.com/AmitSrourDev/qed/blob/main/docs/short-moves.md): one Lean step per line, notation, matrices, groups
- [The tutor](https://github.com/AmitSrourDev/qed/blob/main/docs/tutor.md): what the 18 chapters teach
- [The editor](https://github.com/AmitSrourDev/qed/blob/main/docs/editor.md): keys and commands
- [How it works](https://github.com/AmitSrourDev/qed/blob/main/docs/internals.md): architecture, tests
- Examples: [`examples/`](https://github.com/AmitSrourDev/qed/tree/main/examples)

## Develop

```sh
git clone https://github.com/AmitSrourDev/qed && cd qed
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/qed setup       # in a checkout, Lean is built in lean/
.venv/bin/pytest
```

The docs' generated parts come from qed's own tables: run `python scripts/gen_docs.py`
after changing commands; `tests/test_docs.py` fails when the docs drift from the code.

## Status

A small personal project, built in a garage, maintained when there's time. Issues and
pull requests are welcome ([CONTRIBUTING](https://github.com/AmitSrourDev/qed/blob/main/CONTRIBUTING.md)); answers may be slow.
Changes: [CHANGELOG](https://github.com/AmitSrourDev/qed/blob/main/CHANGELOG.md).

## License

[MIT](https://github.com/AmitSrourDev/qed/blob/main/LICENSE). Lean 4 and Mathlib are Apache-2.0.
