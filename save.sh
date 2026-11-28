#!/usr/bin/env bash
set -euo pipefail
cd ~/projects/energy-core
git add .
if ! git diff --cached --quiet; then
  git commit -m "Checkpoint: $(date '+%Y-%m-%d %H:%M')"
fi
git push -u origin main
