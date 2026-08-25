# Coco Final Acceptance — NotoLAB Teaching Cockpit v1.0.0

## Verdict

**ACCEPT**

NotoLAB Teaching Cockpit의 최종 tree, isolated install, active `coco` profile install, backend/fixture performance, real Chromium Live/Replay/mobile, security, Kanban review provenance를 재검증했다. 최초 final acceptance에서 발견한 EvidencePanel/active Replay/mode-remount 결함은 qualified pass로 넘기지 않고 remediation 후 전체 gate를 다시 통과시켰다.

## Final provenance

- Final pre-report tree: `f33083a78b4ce247a17c3dc5271fc968b06366a8`
- Bori independent QA report: `a87398cece57967d20c14aceb1a4ee05b33bcb03`
- Dori documentation: `7fc7236d9eb69017011559deb7f9bcb93e9dc005`
- Kongyi implementation/report: `7d763249f94aefc84505ddd3278799b36bc57c0e`, `c2e42327b3f5b3d0ee73aaa4e99d71c62548b775`
- Nari attestation: `a91f7b33fe6d2405ac86ad773b9603cb881fc481`

Final-acceptance remediation commits:

- `d140f3dd4704f1bcebf856be39004cc93690ba49` — render canonical `{items, acceptance}` evidence and visually distinguish artifact acceptance
- `a2abadef45462345406aa0cb2192a2143ff6c6ed` — align nested task detail and active plugin-local Replay fixture fallback; add regression test
- `4914bbc97281bdcdbeab476028566df89729eb4f` — ignore empty WebSocket frames
- `1eb407cabc178c4a40b7924886126e6c7a2f6c04` — preserve Live/Replay mode across host remounts
- `f33083a78b4ce247a17c3dc5271fc968b06366a8` — Kongyi-authored focused Playwright acceptance coverage

## Active installation

- Profile: `coco`
- Installed path: `/home/notorioush2/.hermes/profiles/coco/plugins/notolab-agent-team-cockpit`
- Shared Kanban root: `/home/notorioush2/.hermes/kanban/boards`
- Active board: `notolab-agent-team-cockpit`
- Dashboard URL: `http://127.0.0.1:19319/cockpit`
- Dashboard mode: isolated process scoped to the active `coco` profile, backed by shared Kanban lifecycle truth

Active installation verification:

```text
scripts/install.sh (active profile)        PASS
scripts/install.sh second run              PASS / idempotent
installed scripts/verify.sh                VERIFY PASS
source/install SHA256 comparison           PASS
plugins.enabled occurrence                 exactly 1
existing model provider/default preserved  PASS
```

The active Dashboard remains running on loopback port `19319` at acceptance completion.

## Final objective commands

```text
python3 /tmp/bori_backend_qa.py             exit 0
bash e2e/run_all.sh --perf                  exit 0
bash scripts/verify.sh                      VERIFY PASS
python -m pytest tests -q                   57 passed, 1 warning
node e2e/final_acceptance.mjs               exit 0
git diff --check                            PASS
git status --porcelain                      empty
```

The one warning is the known non-failing Starlette/httpx deprecation warning.

## Fixture determinism

Two complete D1/D2/D3 generations remained byte-identical.

| Dataset | Tasks | Comments | Runs | Input events | Conversation output |
|---|---:|---:|---:|---:|---:|
| D1 | 20 | 40 | 25 | 500 | 496 |
| D2 | 200 | 400 | 250 | 5,000 | 4,960 |
| D3 | 2,000 | 4,000 | 2,500 | 50,000 | 49,600 |

Final observed fixture hashes:

- `demo-lecture.json`: `5d061c444d2d18cc8b33d507d189c0c26e93672c674b7256125dc9ed3164248f`
- `perf-d1.json`: `526018eb618c2bb89713eca8728e2b17d8bdcc454d4dd4cc5be9908ac5e09159`
- `perf-d2.json`: `d1e20943a5503cf39a8a43fc0a0112d4857c24082caeb811092d67338c6a9e76`
- `perf-d3.json`: `63ba0318c79867a2e3b4f13913d65787d3ec4025f8865ac4a3e745ffa5c494e1`

## Final backend/mapping rerun

| Gate | Final observed value | Contract | Result |
|---|---:|---:|---|
| P1 D2 board p95 | 17.1 ms | ≤150 ms | PASS |
| P2 D3 board p95 | 157.0 ms | ≤500 ms | PASS |
| P3 D2 payload | 0.15 MB | ≤1.5 MB | PASS |
| P4 D3 payload | 1.53 MB | ≤15 MB | PASS |
| P5 D2 task p95 | 2.6 ms | ≤100 ms | PASS |
| P6 D3 conversation p95 | 4.9 ms | ≤1,000 ms | PASS |
| P6 D3 conversation payload | 0.01 MB | ≤10 MB | PASS |
| P7 D1/D2/D3 replay p95 | 3.4 / 3.4 / 3.6 ms | ≤50 ms | PASS |
| P8 WebSocket | 0.287 ms | ≤2,000 ms | PASS |
| P12 mapping p95 | 111.7 ms | ≤200 ms | PASS |
| P15a mapping minimum | 443,068.9 events/s | ≥60 | PASS |
| P15a N_out | 49,600 | 49,600–52,500 | PASS |

Targeted conversation/L2/redaction/board-isolation/replay/GitHub-degradation tests: `46 passed`.

## Final real Chromium rerun

After all final remediation:

| Gate | Final observed value | Contract | Result |
|---|---:|---:|---|
| P9 D2 initial render | 347.9 ms | ≤2,000 ms | PASS |
| P10 D3 initial render | 949.8 ms | ≤5,000 ms | PASS |
| P11 Live update | 1,473.9 ms | ≤3,000 ms | PASS |
| P13 conversation DOM | 27 rows | ≤200 | PASS |
| P14 unpaced render p95 | 2,211.8 ms | ≤3,000 ms | PASS |
| P15b renderer minimum | 21,455.6 events/s | ≥60 | PASS |
| Paced 1× | 3.64 events/s | approximately 4 | PASS |

Additional full browser checks:

- real temporary `HERMES_HOME` installation: PASS
- Live event appearance: PASS
- Replay load: PASS
- 390px horizontal overflow: false
- hostile markup sentinel visible as text: true
- hostile `<img>` DOM nodes: 0
- console/page/network errors: 0
- screenshots external to repository: `/tmp/notolab-cockpit-evidence/`

## Focused active-install acceptance

`node e2e/final_acceptance.mjs` ran against the active profile installation and the real `notolab-agent-team-cockpit` board.

### Status versus artifact acceptance

Accepted Dori task:

```text
task: t_858b7c5d
status badge: done
artifact banner: Artifact acceptance: 수락됨 (L5)
data-accepted: true
border: rgb(61, 220, 151)
evidence items: 4
```

Pending Bori report task:

```text
task: t_34863063
status badge: done
artifact banner: Artifact acceptance: 미수락 — 누락: l2_review, accept_comment
data-accepted: false
border: rgb(255, 180, 84)
evidence items: 2
```

Both tasks visibly retain lifecycle status `done`, while artifact acceptance is rendered as a separate green accepted or amber pending surface. This satisfies the explicit distinction requirement.

Focused active checks also passed:

- plugin discovery and board selection: `notolab-agent-team-cockpit`
- plugin-local active Replay fixture fallback: PASS
- `demo-lecture` Replay frame: rendered
- 390px Replay overflow: false
- browser errors: 0
- evidence: `/tmp/notolab-cockpit-final-evidence/`

## Security and failure semantics

- Kanban DB connections remain read-only.
- No lifecycle write endpoint exists in the plugin.
- POST/PUT/PATCH/DELETE return 405.
- DB checksum remains unchanged after read APIs.
- secret key/value masking tests pass.
- hostile markup remains a React text child and creates no executable image node.
- direct Dashboard session-token access, `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `Function`, and `document.write` remain forbidden.
- board slug/path, Replay fixture ID, evidence URL, and GitHub runs URL validation pass.
- independent mutation test produced a genuine pytest `AssertionError`, `1 failed`, and non-zero exit—not an import or collection error.
- repository secret assignment scans found no credential values.

## Kanban audit trail

The final board preserves rather than deletes:

- Nari timed-out/gave-up/remediation/review history
- Kongyi backend/UI/fixture/performance timeouts and operator-assisted recoveries
- Dori Run 44/45 and Teaching Guide Run 47 turn exhaustion
- Bori Run 53 mutation-check hold and Run 54 closeout
- Coco Run 58 final-acceptance block
- Kongyi remediation Run 59 investigation loop and reclaim
- remediation task `t_a863c2cb`
- completed Dori Coco-review provenance (Run 51, `source_status=review`)
- explicit `acceptance:` comment producing L5 for the Dori documentation artifact

No failed/reclaimed/blocked history was removed to manufacture a clean narrative.

## Known limitations

1. D3 fixture remains approximately 23 MB because determinism and the exact 50,000/49,600 corpus are prioritized.
2. Playwright is installed under `/tmp/notolab-playwright`; it is not a repository Node dependency.
3. Browser screenshots are external and regenerated per run.
4. The Starlette/httpx deprecation warning remains non-failing.
5. Performance values vary slightly by run; every recorded final and independent run remained within unchanged thresholds.
6. The active Dashboard URL is loopback-only and tied to the currently running process.

## Final acceptance

**ACCEPT** — the standalone plugin is installed in the active authorized `coco` profile, the real Dashboard is running, all applicable P1–P15 gates pass, security and failure semantics pass, lifecycle truth remains in Hermes Kanban, Replay works from the active install, and lifecycle `done` is visibly distinct from artifact acceptance.
