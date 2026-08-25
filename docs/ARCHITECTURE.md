# NotoLAB Teaching Cockpit — Architecture

버전 1.0.0 · 구현 checkpoint `7d763249f94aefc84505ddd3278799b36bc57c0e` (profile `kongyi`)
본 문서는 `dashboard/plugin_api.py`, `dashboard/manifest.json`,
`dashboard/dist/index.js`, `e2e/helpers.mjs`의 실제 코드를 기준으로 작성했습니다.

## 목적

Teaching Cockpit의 구조를 한눈에 이해하게 하는 것입니다:
독립 플러그인으로서의 위치, SDK/인증 API 경계, Kanban SQLite가
lifecycle의 단일 진실(source of truth)인 이유, REST/WS 엔드포인트와
커서 기반 이벤트 스트림, 결정적 리플레이, 그리고 신뢰/보안 경계.

## 1. 독립 플러그인 (standalone plugin)

- Hermes Dashboard **플러그인**으로 동작합니다. 저장소 루트의
  `dashboard/` 디렉터리가 플러그인 본문이고, `dashboard/manifest.json`이
  Dashboard에 등록 메타데이터를 제공합니다:
  - `name: notolab-agent-team-cockpit`, `version: 1.0.0`
  - `tab: { path: "/cockpit", position: "after:kanban" }`
  - `entry: dist/index.js`, `css: dist/style.css`, `api: plugin_api.py`
- 설치 시 `scripts/install.sh`가 `dashboard/` + `requirements.txt`를
  `${HERMES_HOME}/plugins/notolab-agent-team-cockpit`으로 복사하고
  `config.yaml`의 `plugins.enabled`에 등록합니다. 저장소 외부의
  Hermes 설치에 **독립적으로** 들어갑니다.
- UI(`dist/index.js`)는 IIFE 형태의 단일 JS 파일이며, CSS 선택자는
  전부 `.tk-` prefix로 루팅되어 Dashboard 기존 스타일과 격리됩니다
  (`scripts/verify.sh`가 강제).

## 2. SDK / 인증 API 경계

- 백엔드는 `dashboard/plugin_api.py`의 FastAPI `APIRouter`입니다.
  Dashboard가 플러그인 API를 로드하고, UI는 `API_BASE`로 해당 라우터를
  호출합니다.
- **인증은 Hermes Dashboard 세션이 담당합니다.** 플러그인 JS는
  dashboard session token에 직접 접근하지 않습니다
  (`__HERMES_SESSION_TOKEN__` 패턴은 `verify.sh`가 금지).
  플러그인은 Dashboard의 인증된 컨텍스트 안에서만 서비스됩니다.
- 플러그인 자체는 별도 인증 계층을 두지 않습니다 —
  "Dashboard가 인증한 세션 안에서만 동작"이 경계입니다.

## 3. Kanban SQLite = lifecycle의 단일 진실

- **Hermes Kanban SQLite가 lifecycle의 source of truth입니다.**
  태스크 생성/상태 변경/완료/댓글/이벤트는 모두 Kanban 커널이
  보드 DB(`<kanban-home>/kanban/boards/<slug>/kanban.db`)에 기록합니다.
- 이 플러그인은 **읽기 전용**입니다:
  - 모든 SQLite 연결은 `file:...?mode=ro` URI (`_ro_connect`).
  - 어떤 핸들러도 INSERT/UPDATE/DELETE를 수행하지 않습니다.
  - (모듈 docstring 명시: "No handler performs INSERT/UPDATE/DELETE
    against any Kanban database.")
- 따라서 Cockpit은 Kanban 상태를 **파생(derive)**만 하고,
  lifecycle에 영향을 주지 않습니다. 보드 DB가 바뀌면 Cockpit은
  다음 폴링/스냅샷에서 그 변화를 반영할 뿐입니다.
- 벤치마크는 상속된 `HERMES_KANBAN_DB`를 명시적으로 unset하고
  임시 DB가 정확히 해석되는지 단언합니다 (S4 보안 테스트).

### 경로 해석 (kernel semantics mirror)

- kanban home: `HERMES_KANBAN_HOME` → `HERMES_HOME` → 기본 홈
- 보드 루트: `<kanban-home>/kanban/boards`
- active board: `HERMES_KANBAN_BOARD` env → `<kanban-home>/kanban/current`
- 보드 DB: `HERMES_KANBAN_DB` env (절대 경로 오버라이드) →
  `<boards-root>/<slug>/kanban.db`
- 보드 존재: `board.json` 또는 `kanban.db` 존재

## 4. REST 엔드포인트

모든 엔드포인트는 `?board=<slug>`를 선택적으로 받아 active board를
오버라이드합니다. board 해석 실패 시 400/404, DB 없음 시 503.

| 엔드포인트 | 설명 |
|---|---|
| `GET /health` | 보드 DB 존재/상태 헬스 체크 |
| `GET /boards` | 사용 가능 보드 목록 + active 보드 |
| `GET /board` | 보드 스냅샷 (태스크/컬럼/이벤트 커서) |
| `GET /tasks/{task_id}` | 태스크 상세 (댓글/run/증거 포함) |
| `GET /tasks/{task_id}/conversation` | 태스크별 대화 이벤트 (커서 페이지네이션) |
| `GET /evidence/{task_id}` | 태스크 증거 (run 산출물) |
| `GET /replay/fixtures` | 사용 가능 리플레이 fixture 목록 |
| `GET /replay/{fixture_id}` | 특정 fixture의 리플레이 이벤트 |
| `WS /events` | 실시간 이벤트 스트림 (커서 기반) |

## 5. WebSocket 커서 기반 이벤트 스트림

`WS /events`는 `task_events` 테이블을 **id 커서**로 폴링합니다:

- `since` 쿼리 파라미터 = 시작 커서 (정수, `task_events.id`).
  없으면 0.
- 루프: `SELECT id, task_id, run_id, kind, payload, created_at
  FROM task_events WHERE id > ? ORDER BY id LIMIT 200`
- 새 행이 있으면 `{"events": [...], "cursor": <last_id>}` 전송,
  없으면 `{"events": [], "cursor": <cursor>}` 전송.
- 1초 간격 폴링. 커서는 마지막 전송된 `id`로 갱신.
- board 해석 실패/`since` 비정수 → close code 1008.
  예외 → close code 1011.
- 각 이벤트 payload는 `_json_parse` → `_sanitize_payload` →
  `mask_secrets` 파이프라인을 거쳐 secret masking 후 전송.

UI(`dist/index.js`)는 보드 스냅샷의 `event_cursor`를 `since`로 사용해
WS를 열고, 수신한 `cursor`로 이어받습니다.

## 6. 결정적 리플레이 (deterministic replay)

- `dashboard/fixtures/`에 결정적 이벤트 코퍼스가 있습니다:
  - `demo-lecture.json` (데모 강의 시나리오)
  - `perf-d1.json` (20 태스크 / 500 이벤트)
  - `perf-d2.json` (200 / 5,000)
  - `perf-d3.json` (2,000 / 50,000)
- 2회 완전 생성에서 4개 fixture 파일 모두 **byte-identical SHA256**
  (결정성 검증).
- Replay 뷰는 이 코퍼스를 1× paced 재생과 unpaced 렌더로 재생합니다.
- `benchmarks/build_fixtures.py`가 fixture를 생성하고,
  `benchmarks/run_bench.py`가 P1–P8, P12, P15a 백엔드/매핑 게이트를
  실행해 `results-d{1,2,3}.json`에 기록합니다.
- `e2e/perf.e2e.mjs`가 실 Chromium에서 P9–P15b를 실행해
  `e2e/results-d3.json`에 기록합니다.

## 7. 신뢰/보안 경계 (trust/security boundaries)

- **읽기 전용**: Kanban lifecycle write 없음 (모듈 docstring +
  `mode=ro` 연결).
- **XSS 방어**: `innerHTML`, `dangerouslySetInnerHTML`, `eval`,
  `Function`, `document.write` 금지 (`verify.sh` 강제).
  신뢰할 수 없는 markup은 텍스트로 보존되어 React text children으로
  렌더링 (hostile markup sentinel 테스트: `<img>` DOM 노드 0개).
- **secret masking**: `mask_secrets`가 sensitive key/value
  (password/secret/api_key/token/private_token/authorization)를
  마스킹. control character 처리. hard-failure 테스트 존재.
- **session token 접근 금지**: `__HERMES_SESSION_TOKEN__` 패턴 금지.
- **CSS 격리**: 모든 선택자 `.tk-` 루팅.
- **DB 해석 격리**: 벤치마크는 `HERMES_KANBAN_DB` unset +
  임시 DB 해석 단언.
- **자격 증명 없음**: 저장소/문서에 secret 값 미포함.

## 8. 구성 파일 지도

```
dashboard/
  manifest.json        # Dashboard 등록 메타데이터 (tab/entry/css/api)
  plugin_api.py        # FastAPI read-only API + WebSocket (1,348 lines)
  dist/index.js        # Korean Live/Replay UI (IIFE)
  dist/style.css       # .tk- 루팅 스타일
  fixtures/            # 결정적 이벤트 코퍼스 (demo/D1/D2/D3)
scripts/
  install.sh           # HERMES_HOME/plugins/ 설치 + config 등록
  uninstall.sh         # 제거 + config 항목 제거
  verify.sh            # 정적 검증 (파일/manifest/금지 패턴/CSS)
benchmarks/
  build_fixtures.py    # fixture 생성
  run_bench.py         # P1–P8, P12, P15a 백엔드/매핑 게이트
  results-d{1,2,3}.json # JSON 증거
e2e/
  run_all.sh           # verify + pytest (+ --perf)
  perf.e2e.mjs         # P9–P15b 실 Chromium 게이트
  helpers.mjs          # 격리 HERMES_HOME + 임시 Dashboard + seed
  results-d3.json      # JSON 증거
tests/                 # 56 tests (API/보안/WS/replay)
```
