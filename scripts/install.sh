#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

HOME_ROOT="${HERMES_HOME:-$HOME/.hermes}"
TARGET="$HOME_ROOT/plugins/notolab-agent-team-cockpit"

if [ -L "$TARGET" ]; then
  echo "ERROR: $TARGET is a symlink; refusing to install over it." >&2
  exit 1
fi

mkdir -p "$(dirname "$TARGET")"
rm -rf "$TARGET"
mkdir -p "$TARGET"

cp -a "$REPO_ROOT/dashboard" "$TARGET/dashboard"
cp -a "$REPO_ROOT/requirements.txt" "$TARGET/requirements.txt"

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
if not isinstance(plugins, dict):
    plugins = {}
    data["plugins"] = plugins

enabled = plugins.get("enabled")
if not isinstance(enabled, list):
    enabled = []
    plugins["enabled"] = enabled

if name not in enabled:
    enabled.append(name)

os.makedirs(os.path.dirname(config_path) or ".", exist_ok=True)
with open(config_path, "w", encoding="utf-8") as f:
    yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
PYEOF

echo "Installed: $TARGET"
