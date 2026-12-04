# Contributing

qed is a small personal project. Issues and pull requests are welcome; replies may take
a while.

**Most useful:** a proof you know on paper that qed can't express (there's an issue
template for it), and tutor exercises that confused you.

**Setting up:**

```sh
git clone https://github.com/AmitSrourDev/qed && cd qed
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/qed setup        # Lean + Mathlib in lean/ (~6 GB, once)
.venv/bin/pytest           # Lean tests skip themselves if Lean isn't built
```

**Before a pull request:**

- `pytest` passes, with Lean built.
- Changed the tutor? `python scripts/check_tutor.py` and `python scripts/check_tutor.py --paper`.
- Changed commands? `python scripts/gen_docs.py` (`tests/test_docs.py` fails when the docs drift).
- A `qed` block in the README or docs is checked by Lean; use `text` for fragments.

**qed got a line wrong?** In the editor, `:report` on that line (or `qed report FILE --line N`)
opens the "qed got a line wrong" issue form, filled in with the line, what qed said and the
claim. These are the most useful issues: each becomes a test in `tests/test_paper.py`.

## Maintainer notes

**Releasing.** Bump `version` in `pyproject.toml` and `packaging/npm/package.json`, change the
CHANGELOG's `## X.Y.Z — unreleased` to the date, commit, then
`git tag vX.Y.Z && git push --tags`. The release workflow refuses a tag that doesn't match
those three, runs CI, publishes to PyPI, makes the GitHub release (notes from the CHANGELOG),
updates the Homebrew tap and publishes to npm.

**Setting up the repository (once).**

1. Create `AmitSrourDev/qed` (public, empty) and `AmitSrourDev/homebrew-tap` (public, empty),
   then `git remote add origin https://github.com/AmitSrourDev/qed.git && git push -u origin main`.
2. `scripts/github_setup.sh`: description, topics, merge settings, the issue labels, the
   `pypi` environment, private vulnerability reports.
3. PyPI → Account → Publishing → add a pending publisher: project `qed-lean`, owner
   `AmitSrourDev`, repository `qed`, workflow `release.yml`, environment `pypi`.
4. A fine-grained token with contents read/write on `homebrew-tap` only, saved as the
   `TAP_TOKEN` secret of `qed`.
5. npm: publish once by hand (`cd packaging/npm && cp ../../LICENSE . && npm publish --access public`),
   then on npmjs.com add GitHub Actions as trusted publisher (`AmitSrourDev/qed`, `release.yml`).
6. Actions → Demo GIF → Run, then put `![qed demo](docs/demo.gif)` under the README's tagline.
