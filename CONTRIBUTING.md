# Contributing

qed is a small personal project. Issues and pull requests are welcome; replies may take
a while.

**Most useful:** a proof you know on paper that qed can't express (there's an issue
template for it), and tutor exercises that confused you.

**Setting up:**

```sh
git clone https://github.com/qed-lean/qed && cd qed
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

**Setting up the repository (once).** `qed-lean/qed` and `qed-lean/homebrew-tap` live in the
`qed-lean` organization.

1. `scripts/github_setup.sh`: description, topics, merge settings, the issue labels, the
   `pypi` environment, private vulnerability reports.
2. `scripts/tap_key.sh`: a deploy key that lets the release workflow write the Homebrew
   formula to `homebrew-tap` (and nothing else), stored as the `TAP_DEPLOY_KEY` secret.
3. PyPI → the `qed-lean` project → Publishing → add a trusted publisher: owner `qed-lean`,
   repository `qed`, workflow `release.yml`, environment `pypi`. Then delete any API token.
4. npm: publish once by hand (`cd packaging/npm && cp ../../LICENSE . && npm publish --access public`),
   then on npmjs.com add GitHub Actions as trusted publisher (`qed-lean/qed`, `release.yml`).
5. Actions → Demo GIF → Run, then put `![qed demo](docs/demo.gif)` under the README's tagline.
