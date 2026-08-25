#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

KEEP_SOURCE=0
for arg in "$@"; do
  case "$arg" in
    --keep-source)
      KEEP_SOURCE=1
      ;;
    *)
      echo "ERROR: unknown argument: $arg" >&2
      echo "Usage: $0 [--keep-source]" >&2
      exit 1
      ;;
  esac
done

HOME_ROOT="${HERMES_HOME:-$HOME/.hermes}"
TARGET="$HOME_ROOT/plugins/notolab-agent-team-cockpit"

if [ -L "$TARGET" ]; then
  echo "ERROR: $TARGET is a symlink; refusing to remove it." >&2
  exit 1
fi

if [ -d "$TARGET" ]; then
  rm -rf "$TARGET"
  echo "Removed: $TARGET"
else
  echo "Not installed: $TARGET"
fi

uv run --with pyyaml python - "$HOME_ROOT/config.yaml" <<'PYEOF'
import sys
import os
import yaml

config_path = sys.argv[1]
name = "notolab-agent-team-cockpit"

data = {}
if os.path.exists(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        loaded = yaml.safe_load(f)
    if isinstance(loaded, dict):
        data = loaded

plugins = data.get("plugins")
if isinstance(plugins, dict):
    enabled = plugins.get("enabled")
    if isinstance(enabled, list):
        enabled[:] = [item for item in enabled if item != name]

if os.path.exists(config_path):
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
PYEOF

if [ "$KEEP_SOURCE" -eq 1 ]; then
  echo "Source repo untouched: $REPO_ROOT"
fi

echo "Uninstalled: notolab-agent-team-cockpit"
