#!/usr/bin/env bash
# Shared helper for the garden workflows.
#   checkout        attach the `output` branch at ./dist (orphan if it doesn't exist yet)
#   publish <name>  commit ./dist if anything changed and push it to `output`
set -euo pipefail

remote_has_output() {
  # exit 0 = exists, 2 = absent, anything else (network/auth) = real failure
  local rc=0
  git ls-remote --exit-code --heads origin output >/dev/null || rc=$?
  if [ "$rc" -eq 0 ]; then return 0; fi
  if [ "$rc" -eq 2 ]; then return 1; fi
  echo "::error::git ls-remote failed with exit code $rc (network or auth problem?)" >&2
  exit "$rc"
}

case "${1:-}" in
  checkout)
    if remote_has_output; then
      git fetch origin output
      git worktree add dist origin/output
      git -C dist checkout -B output origin/output
    else
      git worktree add --detach dist
      git -C dist checkout --orphan output
      git -C dist rm -rf . >/dev/null
    fi
    ;;
  publish)
    cd dist
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
    git add -A
    if [ -n "$(git status --porcelain)" ]; then
      git commit -m "chore: update garden (${2:-run})"
      if remote_has_output; then
        git pull --rebase origin output
      fi
      git push origin HEAD:output
    fi
    ;;
  *)
    echo "usage: $0 checkout | publish <name>" >&2
    exit 64
    ;;
esac
