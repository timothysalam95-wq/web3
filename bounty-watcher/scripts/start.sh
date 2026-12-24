#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

if ! command -v tmux >/dev/null 2>&1; then
    echo "tmux is required" >&2
    exit 1
fi

if tmux has-session -t bounty-watcher 2>/dev/null; then
    echo "tmux session bounty-watcher already exists" >&2
    exit 1
fi

tmux new-session -d -s bounty-watcher -n scraper \
    "cd '$ROOT' && docker compose up --build 2>&1 | tee -a scraper.log"
tmux new-window -t bounty-watcher -n signer-bridge \
    "cd '$ROOT/signer-bridge' && python3 -u signer_bridge.py 2>&1 | tee -a ../signer-bridge.log"
tmux new-window -t bounty-watcher -n logs \
    "cd '$ROOT' && tail -F scraper.log signer-bridge.log"
tmux select-window -t bounty-watcher:0
tmux attach-session -t bounty-watcher
