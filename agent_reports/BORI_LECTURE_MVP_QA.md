# Bori Independent QA — Teaching Cockpit 2.0 Lecture MVP

## Verdict

**PASS** on the exact pre-report tree `26a791a17748fd86de8d3e4a372637081ef4632d`.

This is a bounded continuation after Bori Run 13 exhausted its iteration budget during repeated test enumeration. Run 13 remains in the Kanban audit trail and is not represented as completed. This continuation independently executed the objective gates below.

## Commands and results

### Source verification

```text
VERIFY PASS
```

### Python regression and security suite

```text
........................................................................ [ 77%]
.....................                                                    [100%]
=============================== warnings summary ===============================
../lab/.uv-cache/archive-v0/dWuUowgkDLeiJqF8aEFi2/lib/python3.11/site-packages/fastapi/testclient.py:1
  /home/notorioush2/lab/.uv-cache/archive-v0/dWuUowgkDLeiJqF8aEFi2/lib/python3.11/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
93 passed, 1 warning in 7.05s
```

### Focused real Chromium Lecture MVP

```text
Installed: /tmp/notolab-cockpit-e2e-d1-210469/plugins/notolab-agent-team-cockpit
{
  "chapters": "Claim versus record -> Debrief export",
  "rubric_score": "8/10",
  "session_storage": true,
  "reload_persisted": true,
  "kanban_db_unchanged": true,
  "download": "lecture-done-vs-l5-debrief.md",
  "report_sections": [
    "## Scenario",
    "## Chapters",
    "## Choices",
    "## Evidence Expectations",
    "## Rubric"
  ],
  "mobile390_no_overflow": true,
  "browser_errors": []
}
```

### Full real Chromium performance regression

```text
============== warnings summary ===============================
../lab/.uv-cache/archive-v0/vciCxLGukufxb4HRhwGm7/lib/python3.11/site-packages/fastapi/testclient.py:1
  /home/notorioush2/lab/.uv-cache/archive-v0/vciCxLGukufxb4HRhwGm7/lib/python3.11/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
93 passed, 1 warning in 7.18s
Installed: /tmp/notolab-cockpit-e2e-d2-210734/plugins/notolab-agent-team-cockpit
P9: 445.5ms <= 2000ms PASS
Installed: /tmp/notolab-cockpit-e2e-d3-210734/plugins/notolab-agent-team-cockpit
P10: 1027.3ms <= 5000ms PASS
P11: 1438.3ms <= 3000ms PASS
P13: 27 rows <= 200 PASS
P14: p95=2252.2ms <= 3000ms PASS
P15b: min=20996.5 events/s >= 60 PASS
paced_1x: 3.64 events/s target≈4 PASS
PLAYWRIGHT PERFORMANCE PASS
E2E WRAPPER + PLAYWRIGHT PERFORMANCE PASS

╔═══════════════════════════════════════════════════════════════════════════════╗
║ WARNING: It looks like you are running 'npx playwright install' without first ║
║ installing your project's dependencies.                                       ║
║                                                                               ║
║ To avoid unexpected behavior, please install your dependencies first, and     ║
║ then run Playwright's install command:                                        ║
║                                                                               ║
║     npm install                                                               ║
║     npx playwright install                                                    ║
║                                                                               ║
║ If your project does not yet depend on Playwright, first install the          ║
║ applicable npm package (most commonly @playwright/test), and                  ║
║ then run Playwright's install command to download the browsers:               ║
║                                                                               ║
║     npm install @playwright/test                                              ║
║     npx playwright install                                                    ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
```

## Independent assertions

- canonical scenario SHA256: `82b259950324c9cc74ac6b4063eeba34bee0b9a58f755b91fcdbb929a46df3ff`
- scenario: 8 chapters totaling 75 minutes
- Instructor navigation: C1 to C8 PASS
- learner selection: browser session storage only
- reload persistence: PASS
- Kanban DB checksum unchanged after learner rehearsal: PASS
- deterministic five-dimension rubric: PASS
- five-section Markdown export: PASS
- 390px horizontal overflow: false
- browser errors: 0
- existing P9–P15b thresholds: PASS
- forbidden JS/token access scan: PASS
- source tree clean before this report: PASS

## Security and semantics

Scenario strings remain React text children. The plugin exposes no learner or Instructor Kanban mutation path. Lifecycle `done` remains separate from artifact L5 acceptance. The learner rehearsal stores only checkpoint choice IDs in `sessionStorage`; the focused browser test compares the Kanban DB checksum before and after interaction.

## Known limitation

The Playwright runtime is installed under `/tmp/notolab-playwright`. The existing non-failing Starlette/httpx deprecation warning remains. Browser performance varies by host but the unchanged thresholds passed in this run.
