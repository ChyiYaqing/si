#!/usr/bin/env bash
set -euo pipefail
if [[ ${1:-} == --require-codex ]]; then
    shift
    if ! command -v codex >/dev/null 2>&1; then
        echo "Codex CLI is required for native integration tests." >&2
        exit 1
    fi
fi
if (( $# )); then
    echo "Usage: $0 [--require-codex]" >&2
    exit 2
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd -- "$root"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
