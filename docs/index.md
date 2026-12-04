# qed

**Write a proof the way you would on paper. Lean checks every sentence.**

![Typing a proof by induction in qed: each sentence gets ✔, the goal pane shows what is left, and the Lean pane shows the theorem the sentences become](https://raw.githubusercontent.com/qed-lean/qed/main/docs/demo.gif)

qed is a terminal editor for mathematical proofs written in plain mathematical language:
*Claim. Proof. Let … Suppose … Then … ∎.* Every sentence becomes one step of
[Lean 4](https://lean-lang.org), the proof assistant behind
[Mathlib](https://leanprover-community.github.io), and Lean answers next to it as you type.
A ∎ means Lean's kernel checked the whole proof. You never have to write Lean.

You type plain keys and they appear as you'd write them on paper; when a step is wrong, qed
says so in words, the way a careful reader would:

![Typing a claim in plain keys that turn into symbols; a false step is refused in words, a reason the line doesn't rest on is flagged, and the fixed proof ends with ∎](https://raw.githubusercontent.com/qed-lean/qed/main/docs/typing.gif)

## Install

| | |
|---|---|
| **uv** | `uv tool install qed-lean` |
| **pipx** | `pipx install qed-lean` |
| **Homebrew** | `brew install qed-lean/tap/qed` |
| **npm** | `npm install -g qed-lean` |

Then, once, `qed setup` installs Lean and Mathlib's prebuilt cache (~6 GB, in `~/.qed`), and
`qed tutor` starts the lessons.

## Read on

- [The proof language](proof-language.md): every sentence, reason and message, with examples
- [The tutor](tutor.md): eighteen chapters, from the first "Let" to linear algebra
- [The editor](editor.md): keys and commands
- [How it works](internals.md): from sentences to Lean, and the tests
- [The short-move language](short-moves.md): one Lean step per line, for people who know Lean

qed is a small open-source project: [source, issues and releases on GitHub](https://github.com/qed-lean/qed).
