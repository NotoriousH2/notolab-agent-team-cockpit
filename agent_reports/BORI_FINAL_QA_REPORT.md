# Bori Independent QA — Teaching Cockpit Final Report

작성일: 2026-08-26 · 검증 프로필: `bori` (Independent QA/Verifier)
검증 대상: NotoLAB Teaching Cockpit v1.0.0 릴리즈 (branch `kongyi/cockpit-impl`)
검증 기준 커밋: `7fc7236d9eb69017011559deb7f9bcb93e9dc005` (docs: publish teaching cockpit guide)

본 보고는 Bori가 독립적으로 실행한 명령의 실제 exit code와 커밋된 JSON 증거,
Kanban 부모 태스크(t_58364b80, t_28586eb2, t_f06795eb)의 handoff 요약에 근거한다.
구현자(Kongyi)의 자기보고는 신뢰하지 않고, 실제 산출물(파일/테스트/JSON)로 판정했다.

## 1. 검증 전제

- 부모 태스크 t_58364b80 (Bori QA micro 3) 완료 확인: `bash e2e/run_all.sh --perf` exit 0,
  verify.sh PASS, 56 pytest passed, 실 Chromium d2/d3 실행, results-d3.json overall PASS.
- 검증 시작 시 `git status --porcelain` = 0 lines (tree clean), HEAD = `7fc7236d9eb69017011559deb7f9bcb93e9dc005`.
- Dori 문서 커밋 `7fc7236d9eb69017011559deb7f9bcb93e9dc005`가 HEAD와 일치함을 확인
  (`git log -1 --format='%H %s' 7fc7236d9eb69017011559deb7f9bcb93e9dc005` →
  `7fc7236d9eb69017011559deb7f9bcb93e9dc005 docs: publish teaching cockpit guide`).
  해당 커밋 diff는 docs/README/CHANGELOG/agent_reports 6파일, 1600 insertions만 포함.

## 2. 독립 실행 명령과 exit code

아래 명령은 Bori가 본 태스크 실행 중 직접 실행한 것이다.

| # | 명령 | exit code | 결과 |
|---|---|---:|---|
| 1 | `bash scripts/verify.sh` | 0 | `VERIFY PASS` |
| 2 | `python3 -m pytest tests -q` | 0 | `56 passed, 1 warning in 5.23s` |
| 3 | `git diff --check` | 0 | (no output, no whitespace errors) |
| 4 | `git status --porcelain` | 0 | 0 lines (clean tree) |
| 5 | secret scan (rg, assignment pattern, 16+ char values) | 0 | 0 findings |

pytest의 1 warning은 `StarletteDeprecationWarning` (non-failing, httpx 통합)이며
Dori 보고와 동일한 known limitation이다.

verify.sh가 검증하는 항목 (scripts/verify.sh 소스 확인):
- 필수 파일 존재: `dashboard/manifest.json`, `dashboard/plugin_api.py`,
  `dashboard/dist/index.js`, `dashboard/dist/style.css`, `requirements.txt`
- manifest 필드 일치 (name/entry/css/api)
- `node --check dashboard/dist/index.js`
- `python3 -m py_compile dashboard/plugin_api.py`
- 금지 JS 패턴 부재: `innerHTML`, `dangerouslySetInnerHTML`, `eval(`, `Function(`,
  `document.write`, `__HERMES_SESSION_TOKEN__`
- 금지 CSS 패턴 부재: `@import`, `url(`
- 모든 CSS 셀렉터가 `.tk-` 루트

## 3. 백엔드/매핑 지표 (benchmarks/results-d{1,2,3}.json 커밋 JSON 직접 읽기)

| Gate | 커밋 JSON 값 | 계약 | pass |
|---|---:|---:|---|
| P1 D2 board p95 | 20.79 ms | ≤150 ms | true |
| P2 D3 board p95 | 176.81 ms | ≤500 ms | true |
| P3 D2 payload max | 161,606 B | ≤1,572,864 B | true |
| P4 D3 payload max | 1,605,586 B | ≤15,728,640 B | true |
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

세 JSON 모두 `overall: PASS`.

## 4. 브라우저 지표 (e2e/results-d3.json 커밋 JSON 직접 읽기)

| Gate | 커밋 JSON 값 | 계약 | pass |
|---|---:|---:|---|
| P9 D2 initial render | 382.55 ms | ≤2,000 ms | true |
| P10 D3 initial render | 979.91 ms | ≤5,000 ms | true |
| P11 Live update | 160.64 ms | ≤3,000 ms | true |
| P13 conversation DOM | 27 rows | ≤200 rows | true |
| P14 unpaced render p95 | 2,341.73 ms | ≤3,000 ms | true |
| P15b renderer throughput min | 21,147.2 events/s | ≥60 events/s | true |
| Paced 1× | 3.64 events/s | 약 4 events/s | true |
| browser_errors | 0 | 0 | true |
| mobile_390 horizontal_overflow | false | false | true |
| hostile_markup_inert | sentinel_visible=true, img_nodes=0 | pass=true | true |

`overall: PASS`.

참고: 부모 태스크 t_58364b80 handoff의 Bori micro 3 재실행 수치(P9=334.7ms,
P10=949.5ms, P14 p95=1795.6ms, P15b min=27623.1 events/s)는 커밋 JSON과 소폭
다르다. 이는 커밋 JSON이 마지막 실행 기준이며 실행 환경에 따라 변동한다는
Dori 보고 §5 한계와 일치한다. 두 실행 모두 모든 게이트를 통과했다.

## 5. 보안/실패 의미론 증거

### 5.1 읽기 전용 (read-only)
- `tests/security/test_security.py::test_read_only_connection`:
  `plugin_api._ro_connect`로 연결 후 `INSERT` 실행 시 `sqlite3.OperationalError`
  발생을 검증. pytest 56 passed에 포함.
- `test_no_write_endpoints`: POST/PUT/PATCH/DELETE 모두 405 반환 검증.
- `test_db_checksum_unchanged`: board/task/conversation/evidence/boards/health
  GET 호출 후 DB checksum 불변 검증.

### 5.2 Secret 마스킹
- `test_secret_masking_in_events`: 이벤트 payload의 `GITHUB_TOKEN` 값이
  응답에 `<masked>`로 대체됨을 검증.
- `test_secret_masking_in_run_metadata`: run metadata의 `api_key`가
  `<masked>`로 대체됨을 검증.

### 5.3 Hostile markup 무력화
- `e2e/helpers.mjs::insertLiveComment`가 실제 `<img src=x onerror=alert(1)>`
  태그를 포함한 comment를 DB에 삽입.
- `e2e/perf.e2e.mjs`가 `.tk-conversation-feed img` 노드 수 = 0을 검증
  (hostile_markup_inert).
- `dashboard/dist/index.js`는 `React.createElement` 기반이며 `innerHTML`/
  `dangerouslySetInnerHTML` 부재 (verify.sh 금지 패턴 체크 통과).
  comment body는 `safeText()`로 텍스트 노드로만 렌더링.
- `dashboard/plugin_api.py`의 `scrub_text`가 control chars를 space로 대체,
  secret 값을 마스킹, 500자 제한.

### 5.4 실패 의미론 (failure semantics)
- `test_unknown_status_degrades`: 미지 status → 200 + `status: "unknown"` +
  `warning` 필드 (500이 아닌 graceful degradation).
- `test_bad_board_slug`: `../etc`, `a/b`, `UPPER`, `has space`, `a*100` →
  400 + `{"error": "bad_board_slug"}`.
- `test_board_not_found`: 존재하지 않는 board → 404 + `{"error": "board_not_found"}`.
- `test_fixture_id_validation`: `replay/../secret`, `replay/UPPER` → 400/404.
- `test_url_normalization`: `ftp://`, `javascript:`, 빈 host, 3000자 URL 등
  거부 검증.
- `test_github_runs_url_match`: GitHub runs URL만 허용, evil.com/경로 변형 거부.

### 5.5 Secret scan
- `rg -n -i -e '(api[_-]?key|secret|password|passwd|token|credential|private[_-]?key)\s*[:=]\s*["\x27][A-Za-z0-9+/=_-]{16,}' . -g '!.git'`
  → 0 findings (exit 0).

## 6. Dori 문서 SHA

- Dori 릴리즈 문서 커밋: `7fc7236d9eb69017011559deb7f9bcb93e9dc005`
- `agent_reports/DORI_RELEASE_REPORT.md`가 해당 커밋에 포함됨 확인.
- Dori 보고 §5 한계 "Bori 독립 QA 미반영"이 본 보고로 해소됨.

## 7. Known limitations

1. **D3 fixture 크기**: 약 23 MB (50,000 이벤트 결정적 코퍼스 + 49,600 이벤트
   대화 기대값 커밋). 결정성 우선.
2. **Playwright 임시 의존성**: `/tmp/notolab-playwright` 설치, 저장소 Node
   의존성 미추가.
3. **스크린샷 외부**: `/tmp/notolab-cockpit-evidence/` (d2-desktop.png,
   d3-desktop.png, d3-mobile-390.png, d3-replay.png), 실행마다 재생성, 커밋 안 함.
4. **Starlette deprecation warning**: non-failing, 56 passed에 영향 없음.
5. **수치 변동**: 커밋 JSON 수치는 마지막 실행 기준, 실행 환경에 따라 소폭 변동.
   Bori micro 3 재실행 수치와 커밋 JSON 간 차이 존재 (모두 PASS).
6. **Bori micro 3 재실행은 부모 태스크 handoff 기준**: 본 태스크에서
   `e2e/run_all.sh --perf`를 재실행하지 않음 (EXECUTION BOUND 준수).
   커밋 JSON + 부모 handoff + verify.sh/pytest 독립 실행으로 검증.

## 8. 요구사항별 판정

| 요구사항 | 판정 | 근거 |
|---|---|---|
| verify.sh PASS | PASS | exit 0, `VERIFY PASS` |
| pytest 56 passed | PASS | exit 0, `56 passed, 1 warning` |
| git diff --check clean | PASS | exit 0, no output |
| tree clean | PASS | `git status --porcelain` 0 lines |
| secret scan 0 findings | PASS | rg 0 findings |
| 백엔드 지표 (P1–P8, P12, P15a) | PASS | 커밋 JSON 전체 pass=true |
| 브라우저 지표 (P9–P11, P13–P15b) | PASS | 커밋 JSON 전체 pass=true |
| 보안 (read-only, masking, hostile markup) | PASS | 테스트 + verify.sh + e2e |
| 실패 의미론 (400/404/405, graceful degradation) | PASS | 테스트 |
| Dori 문서 SHA 확인 | PASS | `7fc7236d9eb69017011559deb7f9bcb93e9dc005` |
| 부모 태스크 완료 | PASS | t_58364b80 completed |

## 9. 최종 verdict

**PASS**

모든 게이트(백엔드/브라우저/보안/실패 의미론/정적)를 통과.
커밋 JSON, 독립 실행 명령, 부모 태스크 handoff가 일관됨.
본 보고만 커밋하고, 다른 파일은 수정하지 않음.
