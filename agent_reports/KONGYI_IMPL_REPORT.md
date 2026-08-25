# Kongyi Implementation Report

## Verdict

**IMPLEMENTATION COMPLETE — READY FOR DORI DOCUMENTATION AND BORI INDEPENDENT QA**

This report records the final implementation checkpoint for the standalone NotoLAB Teaching Cockpit. Hermes Kanban remains the lifecycle source of truth; the plugin is read-only against per-board Kanban SQLite data.

## Provenance

- Implementation profile: `kongyi`
- Implementation checkpoint: `7d763249f94aefc84505ddd3278799b36bc57c0e`
- Prior checkpoints:
  - `ed10363b89070a7bd2ba7a3eb27b2580dd19bf25` — backend and tests
  - `04ed5d46a1ee00ded917543285b90764b233b49c` — Live/Replay IIFE
  - `3f039f256e59c3ac0e80dd0a943a6a0aeaac9b18` — UI and install lifecycle
- Several local Kongyi runs exhausted their 80-turn or 900-second budgets. Those timed-out, gave-up, reclaimed, and blocked runs remain in Kanban history.
- Recovery used the same Kongyi local model in tool-free one-shot lanes for fixture and benchmark source generation. Coco rejected incorrect drafts, applied evidence-driven contract corrections, executed all gates, and recorded `operator_assisted_transition` metadata on the corresponding tasks.
- Codex CLI and Claude Code were unavailable because their OAuth sessions had expired. OpenCode had no configured credentials. No external coding-agent result was represented as successful.

## Implemented surfaces

- `dashboard/plugin_api.py`: authenticated read-only FastAPI board/task/conversation/evidence/replay/WebSocket API
- `dashboard/dist/index.js`, `style.css`: Korean Live/Replay Teaching Cockpit
- `scripts/install.sh`, `uninstall.sh`, `verify.sh`: isolated and active installation lifecycle
- `dashboard/fixtures/`: deterministic demo, D1, D2, and D3 corpora
- `benchmarks/`: reproducible backend/mapping gates and JSON evidence
- `e2e/`: real temporary Hermes Dashboard and Chromium performance/acceptance runner

## Objective verification

### Static, unit, security, and lifecycle

```text
bash scripts/verify.sh                         PASS
python -m pytest tests -q                     56 passed
node --check dashboard/dist/index.js          PASS
git diff --check                              PASS
isolated install/verify/install/uninstall×2   PASS
secret assignment scan                        0 findings
```

`bash e2e/run_all.sh --perf` exited 0 and includes the verification and pytest commands above.

### Deterministic fixtures

| Dataset | Tasks | Comments | Runs | Input events | Output conversation |
|---|---:|---:|---:|---:|---:|
| D1 | 20 | 40 | 25 | 500 | 496 |
| D2 | 200 | 400 | 250 | 5,000 | 4,960 |
| D3 | 2,000 | 4,000 | 2,500 | 50,000 | 49,600 |

Two complete generations produced byte-identical SHA256 values for all four fixture files.

### Backend and mapping performance

| Gate | Result | Contract |
|---|---:|---:|
| P1 D2 board p95 | 13.5 ms | ≤150 ms |
| P3 D2 payload max | 0.15 MB | ≤1.5 MB |
| P5 D2 task detail p95 | 2.7 ms | ≤100 ms |
| P7 D2 replay p95 | 3.1 ms | ≤50 ms |
| P2 D3 board p95 | 133.1 ms | ≤500 ms |
| P4 D3 payload max | 1.53 MB | ≤15 MB |
| P6 D3 conversation p95 | 4.7 ms | ≤1,000 ms |
| P6 D3 conversation payload | 0.01 MB | ≤10 MB |
| P7 D3 replay p95 | 3.2 ms | ≤50 ms |
| P8 WebSocket | 0.357 ms | ≤2,000 ms |
| P12 mapping p95 | 101.2 ms | ≤200 ms |
| P15a mapping throughput minimum | 472,286.8 events/s | ≥60 events/s |
| P15a output invariant | 49,600 | 49,600–52,500 |

P12 measures one warmup plus five unpaced mapping samples. Cyclic GC is collected before each sample and disabled only during the acyclic pure-mapping interval; the same five samples provide P15a rates. Paced playback is not mixed into this measurement.

### Real Chromium / Hermes Dashboard

| Gate | Result | Contract |
|---|---:|---:|
| P9 D2 initial render | 342.9 ms | ≤2,000 ms |
| P10 D3 initial render | 953.8 ms | ≤5,000 ms |
| P11 Live update | 161.5 ms | ≤3,000 ms |
| P13 conversation DOM | 27 rows | ≤200 rows |
| P14 unpaced render p95 | 1,798.3 ms | ≤3,000 ms |
| P15b renderer throughput minimum | 27,571.9 events/s | ≥60 events/s |
| Paced 1× | 3.64 events/s | approximately 4 events/s |

Additional browser acceptance:

- Chromium console/page/network errors: 0
- 390px horizontal overflow: false
- hostile markup sentinel visible as text: true
- hostile markup `<img>` DOM nodes: 0
- screenshots: `/tmp/notolab-cockpit-evidence/` (external evidence, not committed)
- machine-readable result: `e2e/results-d3.json`

## Security boundaries

- No `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `Function`, `document.write`, or direct dashboard session-token access.
- Untrusted markup is preserved as text and rendered through React text children.
- sensitive-key/value masking and control-character handling retain hard-failure tests.
- Board DB benchmarks explicitly unset inherited `HERMES_KANBAN_DB` and assert exact temporary DB resolution.
- The plugin performs no Kanban lifecycle writes.

## Known limitations

- D3 fixture is approximately 23 MB because it commits the exact 50,000-event deterministic corpus and expected 49,600-event conversation.
- Playwright installs its runtime under `/tmp/notolab-playwright`; it does not add Node dependencies to the repository.
- Browser screenshots are intentionally external and are regenerated per run.
- The Starlette test client emits a non-failing deprecation warning concerning its httpx integration.

## Handoff

Dori should document only claims traceable to this report, committed results JSON, source, and Kanban history. Bori must independently rerun installation, security, backend performance, and real Chromium gates and must not trust this PASS prose without reproduction.
