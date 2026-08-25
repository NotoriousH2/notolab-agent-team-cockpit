#!/usr/bin/env bash
set -euo pipefail

ROOT="${1:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"

fail() {
  echo "VERIFY FAIL: $1" >&2
  exit 1
}

for f in dashboard/manifest.json dashboard/plugin_api.py dashboard/dist/index.js dashboard/dist/style.css requirements.txt; do
  [ -f "$ROOT/$f" ] || fail "missing file: $f"
done

python3 - "$ROOT" <<'PYEOF'
import json
import sys

root = sys.argv[1]
with open(f"{root}/dashboard/manifest.json", encoding="utf-8") as fh:
    manifest = json.load(fh)

expected = {
    "name": "notolab-agent-team-cockpit",
    "entry": "dist/index.js",
    "css": "dist/style.css",
    "api": "plugin_api.py",
}
for key, want in expected.items():
    got = manifest.get(key)
    if got != want:
        print(f"VERIFY FAIL: manifest {key} = {got!r}, expected {want!r}", file=sys.stderr)
        sys.exit(1)
PYEOF

node --check "$ROOT/dashboard/dist/index.js"
python3 -m py_compile "$ROOT/dashboard/plugin_api.py"

python3 - "$ROOT" <<'PYEOF'
import re
import sys

root = sys.argv[1]
js = open(f"{root}/dashboard/dist/index.js", encoding="utf-8").read()
css = open(f"{root}/dashboard/dist/style.css", encoding="utf-8").read()

forbidden_js = [
    "innerHTML",
    "dangerouslySetInnerHTML",
    "eval(",
    "Function(",
    "document.write",
    "__HERMES_SESSION_TOKEN__",
]
for pat in forbidden_js:
    if pat in js:
        print(f"VERIFY FAIL: forbidden JS pattern {pat!r} found in dist/index.js", file=sys.stderr)
        sys.exit(1)

for pat in ("@import", "url("):
    if pat in css:
        print(f"VERIFY FAIL: forbidden CSS pattern {pat!r} found in dist/style.css", file=sys.stderr)
        sys.exit(1)

# Strip comments, then @media blocks (allowed), then check every selector is rooted at .tk-
css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
css_no_media = re.sub(r"@media[^{]*\{", "", css)
# Remove all rule bodies, leaving only selector lists
selectors = re.sub(r"\{[^{}]*\}", "", css_no_media)
for chunk in selectors.split(";"):
    chunk = chunk.strip()
    if not chunk:
        continue
    for sel in chunk.split(","):
        sel = sel.strip()
        if not sel:
            continue
        if not sel.startswith(".tk-"):
            print(f"VERIFY FAIL: CSS selector not rooted at .tk-: {sel!r}", file=sys.stderr)
            sys.exit(1)
PYEOF

echo "VERIFY PASS"
