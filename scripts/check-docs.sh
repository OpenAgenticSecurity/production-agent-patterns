#!/usr/bin/env bash
# Entry point for `make check`. The rules live in scripts/check_docs.py and are
# documented in docs/format.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
PYTHONDONTWRITEBYTECODE=1 exec python3 "$ROOT/scripts/check_docs.py" --root "$ROOT" "$@"
