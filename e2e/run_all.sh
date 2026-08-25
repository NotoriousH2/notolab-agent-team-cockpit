#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash scripts/verify.sh

uv run --no-project --with fastapi --with httpx --with pytest --with websockets --with pyyaml python -m pytest tests -q

echo "E2E WRAPPER PASS (Playwright performance deferred to next task)"
