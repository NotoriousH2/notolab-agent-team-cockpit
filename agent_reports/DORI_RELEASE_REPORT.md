# Dori Release Report — NotoLAB Teaching Cockpit v1.0.0

작성일: 2026-08-26 · 작성 프로필: `dori` (Documentation/Release)
본 보고는 커밋된 파일, Kongyi 구현 보고, 커밋된 JSON 증거, Kanban
히스토리를 기준으로 작성했습니다. 자격 증명/secret 값은 포함하지 않습니다.

## 1. 산출물 파일 (exact files)

본 릴리즈 문서화 작업에서 생성한 파일:

- `docs/OPERATIONS.md` — 설치/검증/실행/문제 해결/롤백/제거 운영 가이드
- `docs/ARCHITECTURE.md` — 독립 플러그인/SDK·인증 API/Kanban SQLite
  lifecycle truth/엔드포인트·WS 커서/결정적 리플레이/신뢰·보안 경계
- `agent_reports/DORI_RELEASE_REPORT.md` — 본 보고

(이전 Dori 문서: `README.md`, `CHANGELOG.md`, `docs/TEACHING_GUIDE.md`)

## 2. Kongyi 구현 SHA

| 항목 | SHA |
|---|---|
| 구현 checkpoint (최종) | `7d763249f94aefc84505ddd3278799b36bc57c0e` |
| 백엔드 + 테스트 | `ed10363b89070a7bd2ba7a3eb27b2580dd19bf25` |
| Live/Replay IIFE | `04ed5d46a1ee00ded917543285b90764b233b49c` |
| UI + install lifecycle | `3f039f256e59c3ac0e80dd0a943a6a0aeaac9b18` |
| 성능/브라우저 게이트 완료 | `7d763249f94aefc84505ddd3278799b36bc57c0e` |
| clean handoff SHA | `c2e42327b3f5b3d0ee73aaa4e99d71c62548b775` |
| 결정적 성능 게이트 추가 | `2f4780f9ffe1197eef6cf5df92c471f42f8a99ea` |

구현 프로필: `kongyi`. 검증 보고: `agent_reports/KONGYI_IMPL_REPORT.md`.

## 3. 검증된 지표 (커밋된 JSON 기준)

아래 수치는 `benchmarks/results-d{1,2,3}.json`과
`e2e/results-d3.json`의 **커밋된 마지막 실행** 기준입니다.
Kongyi 보고(`KONGYI_IMPL_REPORT.md`)의 수치와 실행 환경에 따라
소폭 다를 수 있습니다 (예: P1 D2 board p95 — 보고 13.5 ms vs
커밋 JSON 20.79 ms).

### 백엔드/매핑 (benchmarks/results-*.json)

| Gate | 커밋 JSON 결과 | 계약 | pass |
|---|---:|---:|---|
| P1 D2 board p95 | 20.79 ms | ≤150 ms | true |
| P2 D3 board p95 | 176.81 ms | ≤500 ms | true |
| P3 D2 payload max | 161,606 B (≈0.15 MB) | ≤1,572,864 B | true |
| P4 D3 payload max | 1,605,586 B (≈1.53 MB) | ≤15,728,640 B | true |
| P5 D2 task detail p95 | 2.85 ms | ≤100 ms | true |
| P6 D3 conversation p95 | 5.12 ms | ≤1,000 ms | true |
| P6 D3 conversation payload | 9,509 B | ≤10,485,760 B | true |
| P7 D1 replay p95 | 3.49 ms | ≤50 ms | true |
| P7 D2 replay p95 | 3.85 ms | ≤50 ms | true |
| P7 D3 replay p95 | 3.17 ms | ≤50 ms | true |
| P8 WebSocket | 0.305 ms | ≤2,000 ms | true |
| P12 mapping p95 | 113.44 ms | ≤200 ms | true |
| P15a mapping throughput min | 437,189.5 events/s | ≥60 events/s | true |
| P15a output invariant | 49,600 | 49,600–52,500 | true |

P12는 warmup 1회 + unpaced 매핑 샘플 5회. 각 샘플 전 cyclic GC 수집,
무순환 순수 매핑 구간에서만 GC 비활성. P15a는 동일 5개 샘플의 rate.

### 실 Chromium / Hermes Dashboard (e2e/results-d3.json)

| Gate | 커밋 JSON 결과 | 계약 | pass |
|---|---:|---:|---|
| P9 D2 initial render | 382.55 ms | ≤2,000 ms | true |
| P10 D3 initial render | 979.91 ms | ≤5,000 ms | true |
| P11 Live update | 160.64 ms | ≤3,000 ms | true |
| P13 conversation DOM | 27 rows | ≤200 rows | true |
| P14 unpaced render p95 | 2,341.73 ms | ≤3,000 ms | true |
| P15b renderer throughput min | 21,147.2 events/s | ≥60 events/s | true |
| Paced 1× | 3.64 events/s | 약 4 events/s | true |

브라우저 수용성 (e2e/results-d3.json):
- `browser_errors.count`: 0 (console/page/network)
- `mobile_390.horizontal_overflow`: false
- `hostile_markup_inert`: sentinel_visible=true, img_nodes=0
- `overall`: PASS

### 정적/보안/라이프사이클

```text
bash scripts/verify.sh                         PASS
python -m pytest tests -q                     56 passed, 1 warning
node --check dashboard/dist/index.js          PASS
git diff --check                              PASS
isolated install/verify/install/uninstall×2   PASS
secret assignment scan                        0 findings
```

`python -m pytest tests -q`의 1 warning은
`StarletteDeprecationWarning` (non-failing, httpx 통합)입니다.

## 4. timeout / gave_up provenance

Kongyi 구현 과정에서 여러 로컬 Kongyi 실행이 **80-turn 또는 900-second
budget을 소진**했습니다. 그 timed-out, gave-up, reclaimed, blocked
실행들은 Kanban 히스토리에 남아 있습니다
(`agent_reports/KONGYI_IMPL_REPORT.md` Provenance 섹션).

회복은 동일한 Kongyi 로컬 모델을 tool-free one-shot lane으로
fixture/벤치마크 소스 생성에 사용했습니다. Coco가 잘못된 draft를
거부하고, 증거 기반 계약 수정을 적용하고, 모든 게이트를 실행했으며,
해당 태스크에 `operator_assisted_transition` 메타데이터를 기록했습니다.

Codex CLI과 Claude Code는 OAuth 세션 만료로 사용 불가했고,
OpenCode는 설정된 자격 증명이 없었습니다.
**외부 코딩 에이전트 결과를 성공으로 표기한 적이 없습니다.**

## 5. 한계 (limitations)

- **D3 fixture 크기**: 약 23 MB. 50,000 이벤트 결정적 코퍼스와
  49,600 이벤트 대화 기대값을 커밋하기 때문 (결정성 우선).
- **Playwright 임시 의존성**: `/tmp/notolab-playwright` 아래 설치,
  저장소에는 Node 의존성 미추가.
- **스크린샷 외부**: `/tmp/notolab-cockpit-evidence/`, 실행마다 재생성,
  커밋 안 함.
- **Starlette deprecation warning**: non-failing, 56 passed에 영향 없음.
- **수치 변동**: 커밋 JSON 수치는 마지막 실행 기준이며, 실행 환경에
  따라 소폭 변동. Kongyi 보고 수치와 다를 수 있음.
- **Bori 독립 QA 미반영**: 본 문서의 PASS 서술은 Kongyi 실행 기준.
  Bori가 독립 재실행해야 합니다.

## 6. 다음 과제

- D3 fixture 크기를 줄이는 압축/분할 전략 (현재는 결정성 우선).
- Bori 독립 QA 재실행 결과 반영.
- 강의 시나리오 확장 (fixture 기반 커리큘럼 추가).

## 7. 검증 방법 (본 보고 작성 시 실행)

```text
bash scripts/verify.sh          # VERIFY PASS
git diff --check                # PASS (no whitespace errors)
python -m pytest tests -q      # 56 passed, 1 warning (StarletteDeprecationWarning)
```

본 보고는 커밋된 JSON(`benchmarks/results-*.json`,
`e2e/results-d3.json`)의 수치를 직접 읽어 작성했으며,
Kongyi 보고(`agent_reports/KONGYI_IMPL_REPORT.md`)의 수치와
차이가 나는 부분은 명시했습니다.
