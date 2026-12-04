## What this changes

<!-- One or two sentences. Link the issue if there is one: Fixes #12 -->

## How it was checked

- [ ] `pytest` passes with Lean built (`qed setup`, then `pytest`)
- [ ] Tutor changed? `python scripts/check_tutor.py` and `python scripts/check_tutor.py --paper`
- [ ] Commands or keys changed? `python scripts/gen_docs.py` (the docs test fails otherwise)
- [ ] The language or messages changed? `docs/proof-language.md` and the skill say so
- [ ] A step qed now accepts or refuses has a test (`tests/test_paper.py`)
