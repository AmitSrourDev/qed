# Changelog

## 0.1.0 — unreleased

First public release.

- Proofs written as on paper (`Claim. … Proof. … ∎`) and the short-move language
  (`claim … qed`), every line checked by Lean 4 + Mathlib.
- A terminal editor with vim keys, paper notation, hints, library search and help.
- Two tutors of 18 chapters each: `qed tutor` and `qed tutor --paper`.
- `qed check`, `translate`, `eval`, `suggest`, `outline`, `format`, `config`, `setup`.
- A reason is what the line rests on: when a sentence says `by (1)`, `by add_pow` or
  `since …`, or opens with *So / Hence / Thus / Therefore*, Lean must use that reason.
  A true line whose reason Lean didn't use is marked ⚠ (✘ under `# qed: strict`), with
  what it does follow from.
- Install with uv, pipx, Homebrew or npm; `qed setup` installs Lean and Mathlib, and an
  upgraded qed rebuilds its own Lean files on first start.
