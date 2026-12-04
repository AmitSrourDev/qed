#!/usr/bin/env bash
# One-time setup of the GitHub repository (run by the maintainer, logged in with `gh auth login`):
# description, topics, labels the issue forms use, and the `pypi` environment the release needs.
# Safe to run again.
set -euo pipefail
REPO=${1:-AmitSrourDev/qed}

gh repo edit "$REPO" \
  --description "Write math proofs as on paper; Lean 4 + Mathlib checks every line. A vim-keyed terminal editor with two tutors." \
  --homepage "https://github.com/$REPO#readme" \
  --enable-issues --enable-wiki=false --enable-projects=false \
  --delete-branch-on-merge --enable-squash-merge --enable-merge-commit=false --enable-rebase-merge=false \
  --add-topic lean4 --add-topic mathlib --add-topic theorem-proving --add-topic proof-assistant \
  --add-topic math-education --add-topic tui --add-topic vim --add-topic python

label() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }
label checker  "e5c07b" "qed flags or refuses a step that is right on paper (from :report)"
label language "61afef" "a proof qed has no sentence or word for"
label bug      "e06c75" "qed crashed, hung, or the editor misbehaved"
label tutor    "98c379" "the tutor chapters"
label packaging "abb2bf" "pip, brew, npm, qed setup"

# the release workflow publishes to PyPI from this environment (PyPI trusted publishing)
gh api -X PUT "repos/$REPO/environments/pypi" > /dev/null
# private vulnerability reports (SECURITY.md)
gh api -X PUT "repos/$REPO/private-vulnerability-reporting" > /dev/null || true

echo "done. Still by hand: PyPI pending publisher, the TAP_TOKEN secret, npm (see CONTRIBUTING.md → Releasing)."
