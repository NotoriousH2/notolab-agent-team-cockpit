#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

bash scripts/verify.sh

uv run --no-project --with fastapi --with httpx --with pytest --with websockets --with pyyaml python -m pytest tests -q

if [[ "${1:-}" == "--perf" ]]; then
  PLAYWRIGHT_ROOT="${PLAYWRIGHT_ROOT:-/tmp/notolab-playwright}"
  if [[ ! -f "$PLAYWRIGHT_ROOT/node_modules/playwright/package.json" ]]; then
    npm install --prefix "$PLAYWRIGHT_ROOT" playwright@1.62.1
  fi
  PLAYWRIGHT_ROOT="$PLAYWRIGHT_ROOT" npx --yes playwright@1.62.1 install chromium
  PLAYWRIGHT_ROOT="$PLAYWRIGHT_ROOT" node e2e/perf.e2e.mjs
  echo "E2E WRAPPER + PLAYWRIGHT PERFORMANCE PASS"
else
  echo "E2E WRAPPER PASS (run with --perf for Playwright performance gates)"
fi
