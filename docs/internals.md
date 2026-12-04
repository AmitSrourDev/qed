# How it works

```text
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
