#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL="$ROOT/.claude/skills/bounty-watcher-scraper-copilot/SKILL.md"
if ! command -v claude >/dev/null 2>&1; then
  echo "Claude Code CLI is not installed or is not on PATH." >&2
  exit 127
fi
if [[ ! -f "$SKILL" ]]; then
  echo "Scraper co-pilot skill is missing. Run git submodule update --init --recursive from the repository root." >&2
  exit 1
fi
cd "$ROOT"
exec claude "$@"
