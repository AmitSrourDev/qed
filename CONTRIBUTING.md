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

**Releasing** (maintainer): bump `version` in `pyproject.toml` and
`packaging/npm/package.json`, date the CHANGELOG entry, then `git tag vX.Y.Z && git push --tags`.
The release workflow publishes to PyPI, Homebrew and npm.
