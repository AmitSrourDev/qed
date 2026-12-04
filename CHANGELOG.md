# Changelog

## 0.1.2 — unreleased

- `qed tutor` opens the lessons with proofs written as on paper; `qed tutor --script`
  (`:tutor script`) opens the short-move tutor. `--paper` still works.
- The README shows typing and qed's answers to wrong steps (a second GIF), and has a
  section on the tutor. npm's package page shows the README.

## 0.1.1 — 2026-12-04

- The Lean pane shows a paper proof's whole theorem, the sentence under the cursor
  highlighted; the goal of an induction step shows (IH), not Lean's internal names; an
  unfinished part says what's left in the proof's notation.
- The README and the package descriptions lead with what qed is: proofs in plain
  mathematical language, checked by Lean (and the PyPI page gets the demo GIF).
- `npx qed-lean` no longer makes pipx or uv warn that `qed` is already on the PATH.

## 0.1.0 — 2026-12-04

First public release.

- Proofs written as on paper (`Claim. … Proof. … ∎`) and the short-move language
  (`claim … qed`), every line checked by Lean 4 + Mathlib.
- A terminal editor with vim keys, paper notation, hints, library search and help.
- Two tutors of 18 chapters each: `qed tutor` and `qed tutor --paper`.
- `qed check`, `translate`, `eval`, `suggest`, `outline`, `format`, `config`, `setup`, `report`.
- A reason is what the line rests on: when a sentence says `by (1)`, `by add_pow` or
  `since …`, or opens with *So / Hence / Thus / Therefore*, Lean must use that reason.
  A true line whose reason Lean didn't use is marked ⚠ (✘ under `# qed: strict`), with
  what it does follow from and why. A reason counts only when the step fails without it,
  and qed tries Mathlib's library search through the reason before marking a line.
- `:report` / `qed report FILE --line N`: qed got a line wrong? A pre-filled GitHub issue
  (nothing is sent until you press Submit).
- A step from the lines it cites that qed's own steps can't make is tried with Mathlib's
  library search (`exact? using …`) before "I can't see why".
- Install with uv, pipx, Homebrew or npm; `qed setup` installs Lean and Mathlib, and an
  upgraded qed rebuilds its own Lean files on first start.
