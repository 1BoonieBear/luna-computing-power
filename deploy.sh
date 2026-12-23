#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 refresh.py > /dev/null
git add -A
if git diff --cached --quiet; then echo "no changes"; exit 0; fi
git commit -m "refresh: $(date '+%Y-%m-%d %H:%M')"
git push origin main
echo "pushed $(date '+%Y-%m-%d %H:%M')"
