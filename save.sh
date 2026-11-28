#!/usr/bin/env bash
set -euo pipefail
cd ~/projects/energy-core
git add .
if ! git diff --cached --quiet; then
  git commit -m "Checkpoint: $(date '+%Y-%m-%d %H:%M')"
fi
GIT_SSH_COMMAND="ssh -i /root/.ssh/id_ed25519 -o IdentitiesOnly=yes" git push -u origin main
