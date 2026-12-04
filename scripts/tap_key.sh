#!/usr/bin/env bash
# One-time: a deploy key with write access to qed-lean/homebrew-tap only, for the release workflow.
# The public half goes on the tap; the private half becomes the TAP_DEPLOY_KEY secret of qed-lean/qed
# and is deleted here. Run again to replace the key.
set -euo pipefail
ORG=${1:-qed-lean}
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
ssh-keygen -q -t ed25519 -N "" -C "qed release → homebrew-tap" -f "$dir/key"
for id in $(gh api "repos/$ORG/homebrew-tap/keys" --jq '.[] | select(.title == "qed release") | .id'); do
  gh api -X DELETE "repos/$ORG/homebrew-tap/keys/$id"  # the key this script made before
done
gh api "repos/$ORG/homebrew-tap/keys" -f title="qed release" -f key="$(cat "$dir/key.pub")" -F read_only=false > /dev/null
gh secret set TAP_DEPLOY_KEY --repo "$ORG/qed" < "$dir/key"
echo "done: homebrew-tap has the deploy key 'qed release'; qed has the TAP_DEPLOY_KEY secret."
