#!/bin/sh
set -eu
cd "$(dirname "$0")"
# Older cron entries passed --maintain to the batch launcher.
if [ "${1:-}" = "--maintain" ]; then shift; fi
exec uv run --locked python auto-list.py maintain "$@"
