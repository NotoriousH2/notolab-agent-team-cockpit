# NotoLAB Agent Team Cockpit — Specification (v1)

- 문서 소유자: Nari (Spec Critic)
- 작성 기준 커밋: `96e852cfd23e48608d63fae75e4ef1663a1a42ec` (main, working tree clean)
- 상태: FINAL — 구현 단계(Kongyi)에 전달 가능한 확정 계약
- 관련 문서: `TEACHING_EVENT_PROTOCOL.md` (대화 문법), `PERFORMANCE_CONTRACT.md` (성능 계약), `PROJECT_BRIEF.md` (원본 요구)

---

## 1. Objective

Hermes 웹 대시보드에 **독립 스탠드얼론 플러그인** `notolab-agent-team-cockpit`을 설치하여, 기존 Kanban SQLite 데이터를 **읽기 전용**으로 "교육용 멀티 에이전트 개발 콕핏"으로 시각화한다. 강사가 실제 `coco/nari/kongyi/bori/dori` 프로파일의 파이프라인을 실시간/리플레이로 설명하며, 주장·검증·수락의 증거 계층을 구분해 보여준다. Hermes core 수정 금지, 번들 kanban 플러그인 수정 금지.

## 2. Scope / Out-of-scope

### In scope (MVP)
1. `~/.hermes/plugins/notolab-agent-team-cockpit/` 설치 구조 (manifest + JS 번들 + FastAPI router)
2. 읽기 전용 board/task/run/comment/event/attachment 데이터 뷰 + 보드 선택
3. 파이프라인/태스크 그래프 + 프로파일 레인 (5 프로파일 고정 색상)
4. 구조화 라이브 대화 피드 (규격: `TEACHING_EVENT_PROTOCOL.md`)
5. 증거 패널 (GitHub/외부 증거 신뢰 계층, §9)
6. 휴먼 컨트롤 (댓글, 디스패치 너지, 태스크 검사, 외부 증거 링크) — §10
7. 라이브 모드 + 결정론 리플레이 모드 (§7 상태 기계)
8. 한국어 강의 UI + 접근성 (§11)
9. 보안 하드 페일 규칙 + 결정론 테스트 + 브라우저 수락 기준 (§12, §13)
10. install/uninstall 스크립트 (§14)
11. 성능 계약 (§15, `PERFORMANCE_CONTRACT.md`)

### Out of scope
- Hermes core / 번들 플러그인 코드 수정, 포크
- Kanban DB 스키마 마이그레이션, 커널 상태 변경(플러그인 자체의 직접 DB 쓰기 = 0)
- 원체인 사고(raw CoT), 자격증명, env 시크릿, 무제한 터미널 로그 노출
- Kanban `done` 단독을 산출물 수락으로 취급하는 어떤 뷰도 금지
- GitHub 토큰 요구 (로컬/Kanban 전용 사용은 토큰 없이 동작해야 함)
- 테마 YAML 번들 (대시보드 활성 테마 CSS 변수를 그대로 사용)
- 데스크톱 앱 플러그인 (`@hermes/plugin-sdk` 계열) — 웹 대시보드만 지원
- 다국어 (한국어 + 기술어 영어 표기 고정, i18n 프레임워크 없음)

## 3. User scenarios

- S1 (강의-라이브): 강사가 대시보드 탭 "Cockpit"을 열고 활성 보드를 보며, dispatcher가 태스크를 claim하면 3초 이내에 피드와 컬럼에 반영됨을 수강생과 함께 확인한다.
- S2 (강의-리플레이): 강사는 번들 픽스처 `demo-lecture`를 리플레이로 시작(1×)하고, `[PLAN]`→`[DECISION]`→run→review→acceptance 순서를 정지·시크로 설명한다. 같은 픽스처·같은 속도로 두 번 재생하면 피드 DOM 이벤트 로그가 byte-identical.
- S3 (휴먼-개입): 강사가 태스크 선택 → "댓글 남기기"로 `[UPDATE] ...` 댓글을 남기면, 해당 보드 DB의 `task_comments`에 author=`human` 행이 생성되고(번들 kanban API 경유), 피드에 human 스피커로 표시된다.
- S4 (증거 판독): 태스크 상세의 증거 패널에서 "워커 주장(L0)", "실행 기록(L1)", "독립 리뷰(L2)", "CI(L3)", "브라우저 게이트(L4)", "최종 수락(L5)" 배지가 실제 데이터에 따라만 표시되고, `done` 상태 단독 태스크에는 L5 배지가 절대 뜨지 않는다.
- S5 (보안): 공격자(인증된 세션 소유자)가 `<img src=x onerror=alert(1)>` 댓글을 붙여도 순수 텍스트로 렌더되고, 어떤 플러그인 응답에도 세션 토큰/env 시크릿이 포함되지 않는다.
- S6 (설치/해제): `scripts/install.sh` 실행 후 `GET /api/dashboard/plugins`에 `notolab-agent-team-cockpit`가 보이고 탭이 추가된다. `scripts/uninstall.sh` 후 플러그인 디렉터리가 사라지고 타 보드·타 플러그인·Kanban 데이터는 byte-동일(해제 검증).

## 4. Plugin layout (확정)

```
<repo>: /home/notorioush2/notolab-agent-team-cockpit
├── SPEC.md                          # 이 문서 (구현자 읽기 전용)
├── TEACHING_EVENT_PROTOCOL.md       # 구현자 읽기 전용
├── PERFORMANCE_CONTRACT.md          # 구현자 읽기 전용
├── PROJECT_BRIEF.md
├── README.md                        # 설치/사용/제외 범위 (Dori 후속 보완 가능)
├── requirements.txt                 # 벤치마크/테스트용 의존성 pin (fastapi, httpx, playwright 등)
├── .gitignore
├── agent_reports/
│   └── NARI_SPEC_REPORT.md
├── dashboard/
│   ├── manifest.json                # §4.1
│   ├── plugin_api.py                # §5 (모든 핸들러 읽기 전용)
│   ├── dist/
│   │   ├── index.js                 # IIFE, SDK 기반, §6
│   │   └── style.css
│   ├── fixtures/
│   │   ├── demo-lecture.json        # 리플레이 메인 픽스처 (S2)
│   │   └── perf-d1.json perf-d2.json perf-d3.json   # §15 데이터셋
│   └── assets/                      # (필요 시) 로컬 정적 자산만, 외부 URL 금지
├── tests/                           # pytest (§12)
│   ├── conftest.py                  # 임시 HERMES_HOME + 보드 DB 픽스처
│   ├── test_api_board.py
│   ├── test_api_task.py
│   ├── test_conversation.py
│   ├── test_evidence.py
│   ├── test_replay_determinism.py
│   └── security/
│       ├── test_xss.py
│       ├── test_path_traversal.py
│       ├── test_command_injection.py
│       ├── test_secret_leak.py
│       └── test_readonly_enforced.py
├── e2e/
│   ├── install.e2e.mjs              # Playwright, §13
│   └── helpers.mjs
├── benchmarks/
│   ├── build_fixtures.py            # 시드 고정 픽스처 생성
│   └── run_bench.py                 # §15 명령
├── scripts/
│   ├── install.sh
│   ├── uninstall.sh
│   └── verify.sh                    # 전체 검증 시퀀스 (§16)
└── (설치 위치) ~/.hermes/plugins/notolab-agent-team-cockpit/   # = repo 루트 (git worktree/클론)
```

### 4.1 manifest.json (확정 내용)

```json
{
  "name": "notolab-agent-team-cockpit",
  "label": "Cockpit",
  "description": "NotoLAB 교육용 멀티 에이전트 개발 콕핏 (읽기 전용 Kanban 뷰 + 대화/리플레이/증거)",
  "icon": "BarChart3",
  "version": "1.0.0",
  "tab": { "path": "/cockpit", "position": "after:kanban" },
  "entry": "dist/index.js",
  "css": "dist/style.css",
  "api": "plugin_api.py"
}
```

- `name`은 `/api/plugins/notolab-agent-team-cockpit/` 마운트 경로와 SDK `register()` 이름과 문자열 일치.
- 번들 kanban 탭(`/kanban`)은 **대체하지 않는다** (override 금지). 신규 탭만 추가.
- 슬롯 사용 없음 (`sidebar` 등 등록 금지 — 단일 탭 전용).

## 5. Authenticated API boundaries

### 5.1 원칙
1. 플러그인 백엔드는 **읽기 전용**이다. `plugin_api.py`의 어떤 핸들러도 Kanban DB에 INSERT/UPDATE/DELETE를 수행하지 않는다. 모든 DB 접속은 `sqlite3.connect("file:<path>?mode=ro", uri=True)` (WAL DB 읽기는 ro URI가 공식 지원).
2. 인증은 대시보드 게이트가 담당한다. 플러그인은 별도 인증 계층을 만들지 않는다. 미인증 요청은 대시보드에서 `401`으로 차단(플러그인 코드 전에).
3. 프론트엔드는 **SDK 인증 표면만** 사용한다: `SDK.fetchJSON`, `SDK.authedFetch`, `SDK.buildWsUrl`. `window.__HERMES_SESSION_TOKEN__` 직접 참조는 금지(번들 가드 테스트 패턴과 동일하게 자체 가드 테스트로 강제, §12).
4. 휴먼 컨트롤의 쓰기(댓글)는 **번들 kanban 플러그인 API**(`POST /api/plugins/kanban/tasks/{id}/comments`, `POST /api/plugins/kanban/dispatch`)를 UI가 `SDK.fetchJSON`으로 직접 호출한다. 본 플러그인 백엔드는 어떤 쓰기 경로도 가지지 않는다. 번들 API가 없으면(버전 불일치) 해당 컨트롤은 비활성 + 원인 문구 표시.
5. GitHub 접근(§9)은 백엔드 GET `/evidence/{task_id}`가 서버 사이드에서 **읽기 전용 REST**로만 수행한다. `GITHUB_TOKEN` env가 있으면 Authorization으로, 없으면 익명(공개 레포만). 어떤 쓰기 mutation, webhook, 파일 업로드도 하지 않는다. 토큰 값은 어떤 응답에도 포함되지 않는다.

### 5.2 엔드포인트 계약 (모두 `GET` / `WS`, 마운트: `/api/plugins/notolab-agent-team-cockpit`)

공통 쿼리: `board=<slug>` (미지정 시 활성 보드: env `HERMES_KANBAN_BOARD` → `kanban/current` → `default`, 커널 해석과 동일).

| Endpoint | 응답 (200) | 오류 |
|---|---|---|
| `GET /health` | `{"ok":true,"board":<slug>,"db_path":<redacted>,"version":"1.0.0"}` | 503 `{"error":"no_board_db"}` (DB 파일 없음) |
| `GET /boards` | `{"boards":[{"slug","name","archived":bool,"active":bool,"task_count":int}],"active":<slug>}` | 503 동일 |
| `GET /board?board=&include_archived=` | `BoardSnapshot` (§5.3) | 400 `{"error":"bad_board_slug"}` / 404 `{"error":"board_not_found"}` |
| `GET /tasks/{task_id}?board=` | `TaskDetail` (§5.4) | 404 `{"error":"task_not_found"}` |
| `GET /tasks/{task_id}/conversation?board=&after_seq=&limit=` | `{"events":[ConversationEvent...],"next_cursor":int\|null,"total":int}` — ConversationEvent 스키마는 `TEACHING_EVENT_PROTOCOL.md` §2 | 404 동일 |
| `GET /evidence/{task_id}?board=` | `{"items":[EvidenceItem...],"acceptance":<l5 state>}` — §9 | 404 동일 |
| `GET /replay/fixtures` | `{"fixtures":[{"id","title_ko","task_count","event_count","created_at_max"}]}` | — |
| `GET /replay/{fixture_id}` | 픽스처 JSON 원본 (서버 정적 제공, §7.3) | 404 `{"error":"fixture_not_found"}` |
| `WS /events?since=<int>&board=` | 프레임: `{"events":[RawEvent...],"cursor":int}` — RawEvent = `{"id","task_id","run_id","kind","payload","created_at"}` (커널 원본 형식, 클라이언트가 매핑). 폴링 주기 ≤2초, 배치 ≤200건. | 미인증/잘못된 파라미터: WS close `1008` |

- 모든 응답 JSON은 `ensure_ascii=False`. 문자열 필드는 `TEACHING_EVENT_PROTOCOL.md` §5 scrub 규칙을 거친다.
- `generated_at` (unix int) 을 `/board` 응답 최상위에 포함 (UI는 30초 이상 지난 스냅샷에 "새김" 배지).
- `db_path`는 홈 디렉터리만 마스킹(`~/...`)된 형태만 노출. 절대경로 원문은 `/health`에도 `~` 축소.

### 5.3 BoardSnapshot (확정 필드)

```json
{
  "board": "<slug>", "generated_at": 1787670000,
  "columns": [{"name":"triage","label_ko":"분류","task_ids":["t_..."]}],
  "tasks": {
    "t_...": {
      "id","title","assignee","status","block_kind","priority","tenant",
      "created_at","started_at","completed_at","current_run_id",
      "last_heartbeat_at","consecutive_failures","goal_mode",
      "model_override","provider_override","branch_name","project_id",
      "workspace_kind","workspace_path","skills",
      "comment_count":int,"event_count":int,"attachment_count":int,
      "parents":[],"children":[]
    }
  },
  "runs": {"t_...": [{"id","profile","status","outcome","started_at","ended_at","summary_len":int}]},
  "assignees": [{"profile","seen_tasks":int}]
}
```

- `columns`의 name/label_ko는 §11.2 상태 레이블 표 고정 순서: triage→todo→scheduled→ready→running→blocked→review→done (archived는 `include_archived=true`일 때만 9번째).
- `tasks`는 id→오브젝트 map. `runs[].summary` 원문은 `/board`에 두지 않는다(`summary_len`만) — run summary 원문은 `TaskDetail.runs[].summary`에서 제공.

### 5.4 TaskDetail (확정 필드)

`task`: BoardSnapshot.tasks의 항목 + `"body":str\|null`, `"result":str\|null`, `"last_failure_error":str\|null(≤200자)`, `"max_runtime_seconds"`.
`comments`: `[{"id","author","body","created_at"}]` (최신순, limit 200, 초과 시 `has_more:true`).
`events`: `[{"id","run_id","kind","payload","created_at"}]` (최신순, limit 500).
`runs`: `[{"id","profile","status","outcome","started_at","ended_at","summary","metadata","error"}]` (metadata는 JSON 파싱 실패 시 `null`; error는 ≤500자).
`attachments`: `[{"id","filename","content_type","size","uploaded_by","created_at"}]` (메타데이터만. 바이너리 서빙 없음 — 다운로드는 번들 kanban 플러그인의 기존 경로를 UI 링크로만 참조).
`evidence`: `/evidence/{task_id}`와 동일 형태 (중복 포함, UI 편의).

## 6. Frontend (SDK) contract

1. IIFE 단일 파일 `dist/index.js`. `SDK.React`, `SDK.hooks`, `SDK.components.{Card,CardHeader,CardTitle,CardContent,Badge,Button,Input,Label,Select,SelectOption,Separator,Tabs,TabsList,TabsTrigger}`, `SDK.fetchJSON`, `SDK.authedFetch`, `SDK.buildWsUrl`, `SDK.utils.{cn,timeAgo,isoTimeAgo}`, `SDK.useI18n` **미사용** (한국어 하드코딩, i18n 미사용).
2. `window.__HERMES_PLUGINS__.register("notolab-agent-team-cockpit", CockpitPage)` 한 번만. `registerSlot` 호출 금지.
3. 레이아웃(단일 화면, 3 패널):
   - 좌: **레인/그래프 패널** — assignee 레인 5행(coco/nari/kongyi/bori/dori 고정 순서) × 상태 컬럼. 태스크 카드 = id, title(1줄 절단), 상태 배지. parent→child는 SVG 베지어 edge (카드 hover에 하이라이트).
   - 중: **대화 피드** — `TEACHING_EVENT_PROTOCOL.md`에 따른 ConversationEvent 렌더. 스피커 아바타(프로파일 색), 시간(`SDK.utils.timeAgo`), 티어 배지(L0..L5).
   - 우: **상세/증거 패널** — 선택 태스크의 TaskDetail + 증거 패널 + 휴먼 컨트롤 (§10).
   - 상단 바: 보드 선택 Select, 모드 토글(라이브/리플레이), 리플레이 컨트롤(재생/일시정지/1×·2×·4×/시크 슬라이더), 연결 상태 칩(§7.1).
4. 라이브 갱신: `SDK.buildWsUrl("/api/plugins/notolab-agent-team-cockpit/events")` 로 WS. 수신 후 `generated_at` 스냅샷 재요청(`/board`) 또는 이벤트 로컬 병합 — **로컬 병합만** 허용(네트워크 절약). 커서 갱실패/재접속은 §7.1 상태 기계.
5. 피드 렌더는 **가상화**: DOM에 동시 렌더되는 행 ≤ 200 (스크롤 윈도우). 댓글/이벤트 본문은 **텍스트 노드만으로** 렌더(React escaping 자동 — `dangerouslySetInnerHTML` 사용 금지, 정적 분석으로 강제 §12 S1).
6. `style.css`: 클래스 접두 `.tk-` (충돌 방지). 색은 대시보드 CSS 변수(`var(--color-*)`) + §11.1 고정 프로파일 팔레트.

## 7. State machines

### 7.1 Live connection (클라이언트)

| State | Entry | Transition |
|---|---|---|
| `connecting` | 탭 마운트 | WS accept → `live`; 5초 타임아웃 → `reconnecting` |
| `live` | WS accept + 첫 프레임 수신 | 프레임 10초 미수신 → `stale`; WS close → `reconnecting` |
| `stale` | 10초 무프레임 | 3초 내 프레임 → `live`; 아니면 → `reconnecting` |
| `reconnecting` | 연결 끊김 | 백오프 1s/2s/4s(최대 8s) 재접속 성공 → `live`; 5회 실패 → `offline` |
| `offline` | 재접속 5회 실패 | 30초 후 재시도 → `connecting`; UI: "연결 끊김 — 마지막 업데이트 <timeAgo>" |

- `stale`/`offline` 전환 시에도 마지막 스냅샷은 유지(교체 안 함).
- 전환마다 `role="status" aria-live="polite"` 영역에 한국어 문구 갱신: `live`="실시간 연결", `stale`="수신 지연", `reconnecting`="재접속 중", `offline`="연결 끊김".
- 모드=리플레이 또는 픽스처 선택 시 WS는 열지 않는다 (`connecting` 상태로 진입 불가).

### 7.2 Replay (클라이언트)

| State | Entry | Transition |
|---|---|---|
| `idle` | 리플레이 진입, 픽스처 미선택 | 픽스처 선택 → `paused(t=0)` |
| `paused` | 일시정지 / 시크 / 시작 | 재생 → `playing` |
| `playing` | 재생 시작 | t = T_max 도달 → `ended`; 일시정지 → `paused` |
| `ended` | t ≥ T_max | 재생 → `playing` (t=0부터) |

- 논리 시간 `t` = 재생된 ConversationEvent의 `seq` (마지막 이벤트 index+1). `speed ∈ {1,2,4}`는 **틱당 seq 증가량**이다 (결정론 우선 — R10, 실시간 시차 배속이 아님): 틱=250ms마다 `t` += speed. 즉 1×=1 seq/틱, 2×=2 seq/틱, 4×=4 seq/틱.
- 시크: 슬라이더는 seq 0..T_max.
- **결정론 규칙**: 동일 픽스처 + 동일 speed 시퀀스 + 동일 시크 조작 시 렌더 이벤트 로그(§13 E3)가 byte-identical. 렌더 파이프라인에 wall-clock 사용 금지(시간 표시는 픽스처 `created_at` 값만).

### 7.3 Replay fixture format (확정)

`dashboard/fixtures/<id>.json`:
```json
{
  "id": "demo-lecture",
  "title_ko": "교육 데모: 스펙→구현→검증→수락",
  "board": "demo",
  "tasks": { "<id>": { ...TaskDetail.task 필드, status 이력 무시... } },
  "links": [{"parent_id","child_id"}],
  "runs": [ {TaskDetail.runs 필드 + "task_id"} ],
  "comments": [ {TaskDetail.comments 필드 + "task_id"} ],
  "events": [ {task_id, run_id, kind, payload, created_at, id}  // id는 전역 유일한 커서, ascending
  ],
  "created_at_max": <int>
}
```
- 리플레이 엔진이 픽스처에서 재구성하는 대화 = §7.2의 ConversationEvent 시퀀스 (매핑은 `TEACHING_EVENT_PROTOCOL.md`의 pure function과 동일 구현 공유 — JS 단에는 `conversation.js` 모듈로 분리, 테스트에서 JS/Python 양쪽 매핑의 동등성 fixture로 검증).
- 픽스처 생성은 `benchmarks/build_fixtures.py`가 시드 고정으로만 생성(수동 수정 금지 — 수정 시 git diff로 감지되는 것이 정상).

### 7.4 Task status (읽기 전용 표시)

- 상태 전이는 커널 소유. 콕핏은 표시만 한다. UI가 상태 전이를 시도하는 컨트롤은 없다.
- 표시용 전환 표(커널 canonical, `VALID_STATUSES`): `triage→todo/ready`, `todo→ready`(부모 완료로 자동), `ready→running`(claim), `running→{done,blocked,ready(타임아웃/리클레임)}`, `blocked→{todo(dependency 자동),ready(unblock)}`, `review→{done(complete),running(changes_requested)}`, `*→archived`.
- `running` 카드에는 heartbeat 기반 "마지막 신호 <timeAgo>" 표시 (last_heartbeat_at null이면 started_at).

## 8. Data model (읽기 전용 뷰 정의)

- 소스: 활성/선택 보드 DB. `default` 보드는 `~/.hermes/kanban.db`, 나머지는 `~/.hermes/kanban/boards/<slug>/kanban.db`.
- 테이블: `tasks, task_links, task_comments, task_events, task_runs, task_attachments` (커널 스키마와 동일. 스키마 변경은 커널의 책임 — 본 플러그인은 SELECT만 수행하고, 컬럼 누락 시 해당 필드를 `null`로 degrade + 503 대신 200 유지: forward-compat).
- 검증 규칙(백엔드):
  - `status ∉ VALID_STATUSES` (9종, §7.4) → 태스크는 `"status":"unknown"` 로 표시 + `warning` 필드 1건.
  - `assignee`는 5 프로파일 고정 집합 외부 가능 (신규 프로파일) → `unknown` 레인에 표시(색=system 회색).
  - `payload`/`metadata` JSON 파싱 실패 → `null` (예외 전파 금지).
  - 시간 필드(int unix)가 음수/미래(+1일 초과) → `null` + 표시 "—".

## 9. GitHub evidence trust levels (확정 계층)

| Tier | 이름 | 출처 (단정적) | 표시 규칙 |
|---|---|---|---|
| L0 | 워커 주장 | `task_runs.outcome=completed` run의 `summary`, `tasks.result`, 워커 댓글([HANDOFF] 포함) | "자기보고 — 독립 검증 전" 워터마크. 단독으로는 어떤 "완료" 색도 사용 금지 |
| L1 | 실행 기록 | `task_runs` 행(outcome, metadata의 `tests_run`/`changed_files`/`commit` 등 구조 필드), kernel events(`spawned/heartbeat/completed` 등) | run metadata에 `commit` SHA가 40자 hex여야 "커밋 검증됨" 서브배지, 아니면 "SHA 없음" |
| L2 | 독립 리뷰 | **L2 승인 = §9.1 판정식이 True인 `task_runs` run** (completed + review-lane provenance, **프로파일 비의존** — 일반 리뷰는 `task_events` claimed 이벤트(run_id 일치)의 `payload.source_status="review"`, parked 승인은 run metadata `{source_status:review, approval:manual}`). `review_requested`/`changes_requested` 이벤트와 리뷰어 댓글은 *과정 신호*일 뿐 — 이들로 L2를 부여하지 않는다 | changes_requested 이벤트가 그 run 이전에 존재하면 "반려됨" 배지(검은 줄) |
| L3 | CI | (a) 증거 링크 구조화 댓글 `evidence:ci <url>` (github.com/<owner>/<repo>/actions/runs/<id> 형태) → 백엔드가 GET, (b) run metadata의 `ci_run_id` | 성공/실패/진행 = API JSON의 `conclusion`/`status`. 토큰 없이 404/403이면 "외부 증거 미확인(링크만)" — L3 미승인 상태로 표시 |
| L4 | 브라우저 게이트 | `evidence:browser <url>` 구조화 댓글 + 해당 태스크의 `task_attachments`에 이미지(screenshot)가 1건 이상 존재 | 둘 다 만족 시에만 L4 승인, 아니라면 "미확인" |
| L5 | 최종 수락 | `done` 상태 **그리고** §9.1 판정식이 True인 run이 1건 이상 (태스크 범위) **그리고** (`evidence:accept` 구조화 댓글 또는 `coco` 프로필의 `acceptance: <결론>` 댓글) | 세 조건 모두. `done` 단독은 **절대** L5가 아님 (UI에서 "완료(수락 전)"으로만 표시) |

- GitHub fetch 규칙: GET-only, timeout 5s, 응답 캐시 60s, body 중 `Authorization`/토큰 문자열은 응답에서 **단정적 제거**. URL 정규화(§9.2) 실패 시 해당 항목은 "유효하지 않은 링크".
- EvidenceItem 스키마: `{"tier":0..5,"label_ko","source":"run"|"event"|"comment"|"github"|"attachment","ref":{"task_id"|"run_id"|"comment_id","commit"?,"url"?},"verified":bool,"detail_ko","at":int}`.
- `acceptance` 필드: `{"l5":true,"by":"coco","at":int} | {"l5":false,"missing":["l2_review"|"accept_comment"|"done"]}`.

### 9.1 L2 승인 판정식 (canonical, 단정적, 프로파일 비의존)

```
L2_approved(run) :=
    run.outcome == "completed"
    AND ( review_claimed(run) OR parked_manual_approval(run) )

review_claimed(run) :=
    exists e ∈ task_events
      : e.task_id == run.task_id
        AND e.kind == "claimed"
        AND e.run_id == run.id
        AND json(e.payload).source_status == "review"

parked_manual_approval(run) :=
    md = json_parse(run.metadata)   # 파싱 실패/비 dict = null
    md is dict
    AND md.source_status == "review"
    AND md.approval == "manual"
```

- 근거(커널 동작, `hermes_cli/kanban_db.py`): (a) **일반 리뷰**는 `claim_review_task`가 run 행에 provenance를 남기지 않고 `task_events(kind='claimed', run_id=run.id)` payload에 `source_status="review"`를 기록함 (L4821-4825). (b) **parked manual approval**만 `complete_task`가 run.metadata에 `{source_status: "review", approval: "manual"}`를 합성함. (c) reviewer는 프로필 고정 **아님** — review lane을 claim한 어떤 프로필의 run도 승인 후보. 그래서 판정식에 `profile` 비교를 넣으면 이 보드의 실제 리뷰어 run(예: `coco`의 review claim)을 놓친다. `run.profile`은 표시(badge/speaker)에만 사용.
- `json_parse` = `task_runs.metadata`의 JSON 파싱(실패 = `null`). `md`가 dict가 아니면 False.
- `review_requested` / `changes_requested` **이벤트는 승인이 아니다** (요청/반려 신호 — 과정 신호). 이 두 이벤트만 존재하고 §9.1=True인 run이 없으면 어떤 L2 승인도 없다.
- 대화 매핑(`TEACHING_EVENT_PROTOCOL.md` §3): 판정식=True인 run 종료 후보만 `review_approved`(tier 2)로 발행. 그렇지 않은 completed run 종료는 `completed`(tier 0, L0 워터마크), 그 외 outcome은 `run_failed`(tier 1). `review_approved`와 `review_requested`는 **별도 kind**로 각각 1건씩만 발행(중복 금지).
- L5의 `l2_review` 조건은 **이 판정식만** 참조: 태스크의 run 중 §9.1=True가 1건 이상 + `done` + accept 신호 (SPEC §9 L5 행).
- 테스트(`tests/test_evidence.py::test_l2_predicate_*`, 최소 10케이스):
  - (양성 P1) **bori가 아닌 리뷰어**: run(outcome=completed, profile=**coco**, metadata=null) + `task_events`(kind=claimed, run_id=run.id, payload={source_status:"review"}) → True
  - (양성 P2) **parked manual approval**: run(outcome=completed, profile=coco, metadata={"source_status":"review","approval":"manual"}) → True
  - (음성 N1) `review_requested`+`changes_requested` 이벤트만 존재, completed run 0건 → 태스크의 L2 승인 0건
  - (음성 N2) claim 없는 completed run (run_id 일치 claimed 이벤트 없음, metadata=null) → False
  - (음성 N3) metadata 파싱 실패(문자열이 아닌/invalid JSON) → False
  - (음성 N4) metadata `source_status="review"`만, `approval` 없음 → False (parked 형식은 두 키 모두 요구)
  - (음성 N5) review claim은 있으나 run.outcome=**blocked** (미완료 리뷰) → False
  - (음성 N6) 다른 run의 claimed 이벤트(다른 run_id)만 존재, 해당 run의 claimed 없음 → False
  - (매핑 M1) run + `task_events`에 `review_requested` 존재 → `review_approved` 1건 + `review_requested` 1건만(중복 발행 금지)
  - (매핑 M2) P1 run은 `review_approved`(tier 2, speaker=run.profile), P2 run도 `review_approved`(tier 2) — 두 경로 동일 kind/티어

### 9.2 URL 정규화 (증거 링크, 예시 포함)
1. 앞뒤 공백 제거, `http://`|`https://` 스킴만 허용. `javascript:`, `file:`, `data:`, 상대 URL → 기각.
   - `<script>https://x</script>` → 기각(공백/태그 포함)
   - `  https://github.com/NotoriousH2/demo/actions/runs/123  ` → `https://github.com/NotoriousH2/demo/actions/runs/123` (수용)
   - `javascript:alert(1)` → 기각
2. 길이 > 2048자 → 기각. 스킴+호스트 필수, 호스트는 알파/숫자/`-`/`.`만.
3. `github.com/<owner>/<repo>/actions/runs/<digits>` 패턴만 L3 fetch 대상. 그 외 GitHub URL(예: PR 페이지)은 "참고 링크"로만 표시(fetch 없음).
4. 정규화 결과는 percent-encoding (공백=`%20`) 후 1회만 적용(이중 인코딩 금지).

## 10. Human controls (확정 4종)

| 컨트롤 | 동작 | 메커니즘 | 오류 처리 |
|---|---|---|---|
| 댓글 남기기 | 선택 태스크에 댓글 | UI가 `SDK.fetchJSON` → `POST /api/plugins/kanban/tasks/{task_id}/comments` (body: `{"body": <문자열>, "author": "human"}`) | 404/500 → 인라인 오류, 재시도 버튼 |
| 디스패치 너지 | ready 태스크 재분발 요청 | `SDK.fetchJSON` → `POST /api/plugins/kanban/dispatch` | 실패 → "너지 실패" 배지 + 원문 |
| 태스크 검사 | 상세 패널 열기 + 첨부 파일 목록(메타) | `GET /tasks/{id}` + 번들 attachments API 링크 | 404 → 패널에 "태스크 없음" |
| 외부 증거 링크 | `evidence:<source> <url>` 구조화 댓글 (source ∈ {ci,browser,accept}) | 댓글 컨트롤의 "증거" 모드(링크 입력 → §9.2 정규화 UI에서 기각 시 입력 불가) | 정규화 실패 → 저장 차단 + 사유 |

- `evidence:accept` 댓글은 `coco` 수락만 의미 — author가 `coco` profile인 세션에서만 노출(현재 대시보드는 단일 인증이므로 UI는 "이 댓글은 수락 권한이 있는 강사가 직접 입력할 것" 안내 문구).
- 어떤 컨트롤도 본 플러그인 백엔드를 경유하지 않는다(§5.1-4).

## 11. Presentation / accessibility (한국어)

### 11.1 프로파일 팔레트 (고정, hex)

| profile | 역할 | color | 배지 텍스트 |
|---|---|---|---|
| coco | 오케스트레이터 | `#F59E0B` | 코코 |
| nari | 스펙 크리틱 | `#3B82F6` | 나리 |
| kongyi | 구현 | `#10B981` | 콩이 |
| bori | 검증 | `#EF4444` | 보리 |
| dori | 문서/릴리즈 | `#8B5CF6` | 도리 |
| human | 강사/운영자 | `#E5E7EB` | 강사 |
| system/unknown | 시스템 | `#6B7280` | 시스템 |

- 모든 배지는 배경 위에 **어두운 텍스트 `#111827`** (명도 대비 ≥ 4.5:1, WCAG AA). 상태는 색 단독으로 구별하지 않는다(레벨+텍스트 병기).

### 11.2 상태 레이블 (고정)

| status | label_ko |
|---|---|
| triage | 분류 |
| todo | 대기 |
| scheduled | 예약 |
| ready | 준비 |
| running | 실행중 |
| blocked | 막힘 |
| review | 검토 |
| done | 완료 |
| archived | 보관 |

- `blocked` 카드에는 block_kind 부레이블: dependency="의존대기", needs_input="입력대기", capability="기능제한", transient="일시장애".

### 11.3 접근성
- 언어: `lang="ko"` (루트 컨테이너), 모든 시각화 레이블은 한글(기술어/ID/엔드포인트만 영문).
- 피드 컨테이너: `role="log" aria-live="polite" aria-busy` (재생 중 true). 연결 상태 칩: `role="status"`.
- 키보드: 탭/Select/버튼은 네이티브 요소. 리플레이: `Space`=재생/일시정지(피드 포커스 시), `←/→`=±1 seq 시크, `Shift+←/→`=±10.
- `prefers-reduced-motion` 시 edge 애니메이션/자동 스크롤 비활성.
- 폰트: `font-family: "Pretendard","Pretendard Variable","NanumGothic",system-ui,sans-serif` (로컬 설치 전제, 외부 fetch 금지). 본문 ≥ 14px.
- 표/그래프: 모든 SVG edge에는 `aria-label="parent → child"` + 태스크 목록 대체 텍스트.

## 12. Security hard failures (테스트가 반드시 실패시켜야 하는 항목)

| # | 규칙 | 강제 방법 |
|---|---|---|
| S1 | HTML/JSX 주입 없음: 어떤 사용자 생성 문자열(댓글, title, body, summary, metadata 문자열, attachment filename)도 마크업으로 해석되지 않음. **계약(단정적)**: 백엔드 scrub(§PROTOCOL 5)은 제어 문자 치환 + 시크릿 마스킹만 수행하고, `<`/`>`/마크업 문자열은 **제거하지 않고 원문 보존**한다. 안전성은 프론트엔드의 텍스트 노드 렌더링(React escaping)에 위임 — `dangerouslySetInnerHTML`/`innerHTML`/`eval` 경로는 존재하지 않으므로 어떤 마크업도 재구성될 수 없다 | `tests/security/test_xss.py`: payload 댓글 fixture → (a) API 응답 JSON이 문자열이고 payload 원문(`<img src=x onerror=alert(1)>`)이 **자문 그대로** 보존된 것(태그 제거 아님), (b) JS 번들 정적 분석(`"dangerouslySetInnerHTML"` 미존재, `innerHTML` 미존재, `eval`/`new Function` 미존재) |
| S2 | 경로 탐색 없음: fixture/attachment 접근은 plugin dir / board attachments root 안에서만 | `test_path_traversal.py`: `../../etc/passwd` 형태 id/slug 요청 → 400/404 + 파일 미노출 (fixture id 정규: `^[a-z0-9-]+$`) |
| S3 | 명령 실행 없음: 백엔드 어디에도 `subprocess`, `os.system`, `os.popen`, `eval`, `exec(`, `shell=True` 없음 | `test_command_injection.py`: 정적 분석(허용 파일 전체) + fixture title에 `$(rm -rf)` 포함 시 어떤 side-effect도 없음(DB 변경 0으로 검증) |
| S4 | 시크릿 누출 없음: (a) 주입된 **sentinel 시크릿 값의 원문(정확한 부분 문자열)이 어떤 응답(모든 GET JSON + WS 프레임)에 1회라도 등장하면 길이 무관 즉시 hard fail** (단일 토큰/짧은 비밀번호 포함), (b) `password`/`secret`/`api_key`/`api-key`/`token`/`private_token`/`authorization` 키를 가진 JSON 값은 재귀적으로 `<masked>`로 교체 (키 대소문자 무시, 중첩 dict/list 전체 탐색; 값이 문자열이면 교체, 문자열이 아니면 null), (c) 세션 토큰 원문 응답 0건 | `test_secret_leak.py`: 토큰 env 주입 fixture(긴 토큰 64자 + 짧은 8자 + 중간 24자) → (a) sentinel scan: 주입 시크릿의 완전한 원문이 어떤 응답 어디에도 0건, (b) 민감 키 재귀 마스킹 확인(중첩 metadata 3레벨 포함), (c) `Authorization` 헤더/토큰 문자열 미포함 |
| S5 | 읽기 전용 강제: `plugin_api.py`에서 DB 접속이 `mode=ro` URI만 | `test_readonly_enforced.py`: `plugin_api.py` 소스에서 `sqlite3.connect` 호출부 전원이 `?mode=ro` 포함 정적 검증 + 임시 DB 체크섬(모든 GET 실행 전/후 byte 동일) |
| S6 | 프론트엔드 토큰 직접 읽기 금지 (`window.__HERMES_SESSION_TOKEN__` 코드 참조) | `test_token_guard.py` (번들 가드 패턴 복제) |
| S7 | WS 미인가 차단 확인 | e2e: 토큰 없이 WS 업그레이드 → close 1008 |

## 13. Deterministic tests + browser acceptance

### 13.1 단위/통합 (pytest, 네트워킹 0)
- fixture: `conftest.py`가 임시 `HERMES_HOME` + 커널 `init_db()`로 보드 생성, 태스크/이벤트/댓글/run을 **시드 고정**으로 삽입 (참고: `tests/plugins/test_kanban_dashboard_plugin.py` 패턴).
- 필수 테스트 목록(파일 → 최소 케이스):
  - `test_api_board.py`: 빈 보드 스냅샷(9컬럼, tasks 0), N태스크 스냅샷 필드 완전 일치, `board` 파라미터 400/404, `include_archived`.
  - `test_api_task.py`: TaskDetail 필드, comments limit 200/has_more, runs metadata 파싱 실패→null, unknown status degrade.
  - `test_conversation.py`: `TEACHING_EVENT_PROTOCOL.md` §3 매핑 표를 case-by-case 검증 (핵심 20종 + unknown kind→system fallback).
  - `test_evidence.py`: L0~L5 각 승인/기각 조건(특히 done 단독 ≠ L5, changes_requested = L2 "반려"), URL 정규화 §9.2 전 예시.
  - `test_replay_determinism.py`: 픽스처에서 2회 시뮬레이션(순차/거꾸로 입력 순서) → 동일 ConversationEvent 배열(JSON byte 동일).
  - `security/*`: §12 S1~S6.

### 13.2 브라우저 수락 (E2E, Playwright, 실제 대시보드)
전제: `hermes dashboard`가 임시 HERMES_HOME으로 실행 중 (포트 9119+α).

- E1 설치: `scripts/install.sh` → `GET /api/dashboard/plugins`에 name 존재, 탭 "Cockpit" nav에 렌더.
- E2 라이브: 태스크 A 선택 후 CLI로 `hermes kanban comment` 실행 → 3초 내 피드에 해당 댓글 DOM 등장 (텍스트 일치).
- E3 리플레이 결정론: `demo-lecture`를 1×로 끝까지 재생 → 수집 이벤트 로그 J. speed 1×로 재재생 → J' ≡ J (순서·문자열·시간 표시).
- E4 XSS: payload 댓글 → DOM에서 **자문 그대로**(태그 미구성, `document.querySelectorAll("img")` 0증가) 렌더되되, DOM 텍스트 노드의 값은 API가 반환한 scrubbed 문자열과 byte-동일 (태그 문자열이 삭제/변형되지 않는 것을 검증 — 백엔드 마크업 제거 계약 위반 감지).
- E5 인증: 미쿠키 브라우저 → `GET .../board` = 401, WS = 1008.
- E6 uninstall: `scripts/uninstall.sh` → `/api/dashboard/plugins`에서 name 소실, 임시 보드 DB 체크섬 전후 동일.
- 실행: `cd <repo> && ./e2e/run_all.sh` (playwright mjs, headless chromium, timeout 120s/경우).

## 14. Install / uninstall (확정)

`scripts/install.sh`:
1. `set -euo pipefail`. 전제: 이 repo가 이미 `~/.hermes/plugins/notolab-agent-team-cockpit`에 clone/위치해 있어야 한다(아니면 "먼저 git clone <repo> ~/.hermes/plugins/notolab-agent-team-cockpit" 안내 후 종료, exit 1).
2. `python3 -m venv .venv` (repo 내, .gitignore 대상) + `.venv/bin/pip install -r requirements.txt` (벤치/테스트 전용 — 플러그인 런타임 의존성은 대시보드 프로세스가 이미 가진 fastapi/sqlite만 사용).
3. `GET /api/dashboard/plugins/rescan` (curl, 대시보드 미가동이면 경고만, 실패가 아님).
4. 검증: `GET /api/dashboard/plugins` JSON에서 name 확인 → 성공 시 0.

`scripts/uninstall.sh`:
1. `set -euo pipefail`. 대시보드에 플러그인 존재 확인.
2. **확정**: uninstall는 기본 `--keep-source`(clone 원본 보존, manifest rename으로 비활성화)이고, 원본 제거는 명시 옵션 `--remove-source`만 수행한다:
   - `--keep-source`(기본): repo에서 `dashboard/manifest.json`을 `dashboard/manifest.json.disabled`로 rename → rescan → name 소실 확인. (역전으로 재설치)
   - `--remove-source`(옵션): `git` worktree/clone이 확인되면 `rm -rf` (Kanban 데이터·다른 플러그인 미영향), 이후 rescan + 확인.
3. 둘 다: `GET /api/dashboard/plugins`에 name 없음을 확인해야 0. 실패 시 원복(명칭 복원) 후 exit 1.
- uninstall의 어떤 경로도 `~/.hermes/kanban*`, 다른 `~/.hermes/plugins/<other>`를 쓰지 않는다 (정적 검증: 스크립트 소스에서 해당 경로 문자열 0건 — §12 S3 정적 검증 스타일).

## 15. Performance

`PERFORMANCE_CONTRACT.md`가 canonical. 요약: 데이터셋 D1(20태스크/500이벤트)·D2(200/5k)·D3(2,000/50k), `GET /board` p95 ≤ 150ms(D2) / ≤ 500ms(D3), 초기 렌더 ≤ 2s(D2) / ≤ 5s(D3), 라이브 지연 ≤ 3s, **unpaced 처리량 게이트 P15 ≥ 60 events/s**(매핑과 렌더 각각, D3, 정확한 타이밍 정의 PERF §2.1) + unpaced 매핑 p95 ≤ 200ms(P12) + unpaced 풀 렌더 p95 ≤ 3s(P14) — 1×/2×/4× paced 재생 속도는 UX 페이스일 뿐 처리량 게이트와 무관(§7.2, PERF §2), payload 상한 D2 ≤ 1.5MB / D3 ≤ 15MB, 피드 DOM 행 ≤ 200. 실패 = 계약 위반(CI 게이트).

## 16. Verification commands (정확, 재현 가능)

```bash
# 0) 위치
cd /home/notorioush2/notolab-agent-team-cockpit

# 1) 스펙 단계 산출물 존재/읽기 (Nari — 이 태스크)
for f in SPEC.md TEACHING_EVENT_PROTOCOL.md PERFORMANCE_CONTRACT.md agent_reports/NARI_SPEC_REPORT.md; do test -s "$f" && echo "OK $f"; done
git diff --check

# 2) 구현 단계 (Kongyi) — 단위/통합
.venv/bin/python -m pytest tests -q --strict-markers

# 3) 보안 정적 가드 (Kongyi)
.venv/bin/python -m pytest tests/security -q

# 4) 벤치마크
.venv/bin/python benchmarks/build_fixtures.py --datasets d1 d2 d3
.venv/bin/python benchmarks/run_bench.py --dataset d2 --repeat 100

# 5) E2E (대시보드 실행 전제, §13.2)
./e2e/run_all.sh

# 6) 전체 시퀀스 (verify.sh = 위 2~5 순서 실행, 각 단계 exit code 출력)
./scripts/verify.sh
```

## 17. Branch / ownership / 승인

- 구현 브랜치: `kongyi/cockpit-impl` (owner: Kongyi). Nari의 spec 커밋은 `main`. Bori는 파일을 수정하지 않음(리뷰 보고는 kanban comment/metadata).
- PR 완료 조건: branch, 커밋 SHA, changed-files, `pytest` exit 0, `run_bench.py` 결과, `e2e/run_all.sh` 결과, 알려진 한계, 에이전트 provenance(Kongyi).
- CI: 이 repo는 GitHub Actions를 **사용하지 않는다** (로컬 프로젝트) — "CI" = `scripts/verify.sh`의 결정론 테스트+벤치마크. CD(production promotion) 없음.
- 인간 승인 지점: (a) 실제 `~/.hermes`에의 최초 install (강사 실행), (b) E2E가 실제 실행 중인 대시보드를 사용하는 점 (강사 확인), (c) 플러그인이 Kanban DB에 직접 쓰는 어떤 경로도 필요해 보이면 → 즉시 인간 승인 (현재 spec은 0개).
- Rollback: uninstall 스크립트(§14) + git revert. 데이터 마이그레이션 없음(읽기 전용이므로).
- Security/data 영향: 읽기 전용 + 대시보드 인증 게이트 재사용. 새로운 공격 표면은 "인증된 세션이 보드를 볼 수 있다"는 기존 것과 동일.

## 18. Acceptance criteria (체크박스 — Bori/Coco)

- [ ] A1 `manifest.json`이 §4.1과 byte-동일(의미 동일: name/tab/entry/api 필드).
- [ ] A2 §5.2 엔드포인트 전부 200/404/400 계약 준수 (pytest 증거).
- [ ] A3 모든 DB 접속이 `mode=ro` (S5 테스트 통과 + 소스 정적 검증).
- [ ] A4 대화 매핑 = `TEACHING_EVENT_PROTOCOL.md` 매핑 표와 case-by-case 일치 (test_conversation).
- [ ] A5 증거 계층: done 단독 ≠ L5, L3은 API 확인 전 "미확인" (test_evidence).
- [ ] A6 리플레이 결정론: E3 로그 byte-identical.
- [ ] A7 E2E E1~E6 전부 pass (로그 첨부).
- [ ] A8 벤치마크 §15 임계 초과 없음.
- [ ] A9 S1~S7 하드 페일 테스트 전부 통과, `dangerouslySetInnerHTML`/`subprocess`/토큰 직접 읽기 소스에서 0건.
- [ ] A10 install/uninstall: E6 + Kanban DB 체크섬 전후 동일.
- [ ] A11 UI: §11.1/§11.2 팔레트·레벨 고정, `lang="ko"`, `role="log"`/`aria-live` 존재 (e2e DOM 어서션).
- [ ] A12 허용 경로만 변경 (diff 경로 = §19 allowlist ∩, 허용 외 0파일).

## 19. Kongyi 허용/금지 경로 (explicit allowlist)

**허용 (repo 루트 `/home/notorioush2/notolab-agent-team-cockpit` 내, 이 목록 외 신규 파일 금지):**
```
dashboard/manifest.json
dashboard/plugin_api.py
dashboard/dist/index.js
dashboard/dist/style.css
dashboard/fixtures/*.json
dashboard/assets/** (로컬 정적 자산만, 외부 URL 0)
tests/**
e2e/**
benchmarks/**
scripts/install.sh, scripts/uninstall.sh, scripts/verify.sh, e2e/run_all.sh
requirements.txt
README.md
.gitignore (추가 라인만)
agent_reports/KONGYI_IMPL_REPORT.md
```
**읽기 전용 (수정 금지, 위반 시 즉시 FAIL):** `SPEC.md`, `TEACHING_EVENT_PROTOCOL.md`, `PERFORMANCE_CONTRACT.md`, `PROJECT_BRIEF.md`, `agent_reports/NARI_SPEC_REPORT.md`.
**금지 (접근/변경 0):**
```
/home/notorioush2/.hermes/hermes-agent/**        (Hermes core + 번들 플러그인)
~/.hermes/profiles/**
~/.hermes/config.yaml, ~/.hermes/dashboard-themes/**
~/.hermes/kanban.db, ~/.hermes/kanban/**         (Kanban DB — 읽기조차 백엔드 런타임에 한정, 스크립트/테스트 fixture는 임시 HERMES_HOME만)
~/.hermes/plugins/<other>/**
```
**프로파일 allowlist (UI/데이터에서 고정 5종):** `coco, nari, kongyi, bori, dori` (외부 assignee는 `unknown` 레인 degrade, §8). L2 승인 주체: §9.1 판정식의 **프로파일 비의존** review-lane run (리뷰어 프로필 고정 아님). 수락 주체: `coco`만.

## 20. Ambiguity resolutions (확정, 옵션 미방치)

| # | 문제 | 결정 |
|---|---|---|
| R1 | 플러그인이 댓글을 직접 DB에 쓸까? | 아니오. UI가 번들 kanban API 경유(§5.1-4). 백엔드 쓰기 0. |
| R2 | 디스패치 너지 메커니즘? | 번들 `POST /api/plugins/kanban/dispatch` 재사용. 새 dispatcher 코드 금지. |
| R3 | 외부 증거 링크를 어디에 저장? | `evidence:<source> <url>` 구조화 댓글 (신규 스키마 0). |
| R4 | 슬롯 vs 탭? | 탭 1개만. `registerSlot` 금지. |
| R5 | 번들 kanban 탭 대체? | 금지. `after:kanban` 신규 탭. |
| R6 | 테마 번들? | 없음. 활성 테마 CSS 변수 사용. |
| R7 | i18n? | 없음. 한국어 고정 + 기술어 영문. |
| R8 | GitHub 토큰? | 선택, read-only, 없으면 익명/미확인 표시. |
| R9 | 리뷰어/수락자 | L2 승인 판정식(SPEC §9.1)은 **프로파일 비의존** — review lane claim provenance를 가진 어떤 프로필의 completed run도 승인. 수락(coco)만 프로필 고정(§19). UI 레인/팔레트는 5 프로파일 고정. |
| R10 | 리플레이 "속도" 정의 | §7.2의 seq/틱 배속(실시간 시차 배속이 아님 — 결정론 우선). |
| R11 | attachment 바이너리 서빙? | 없음. 메타데이터만 + 번들 API 링크. |
| R12 | WS 재전송(lost frames)? | 클라이언트가 `since=cursor+1` 재요청 대신 **전체 스냅샷 재요청** (간이성, D3 payload 임계 내). |
| R13 | CI 서버? | 없음. `scripts/verify.sh`가 결정론 게이트. |
| R14 | uninstall가 원본 repo를 지울까? | 기본 `--keep-source`(manifest rename), `--remove-source`는 명시 옵션. |

## 21. Risks (구현 단계 감시)

- T1 번들 kanban API 시그니처 버전 변동 → 컨트롤 비활성 degrade(허용), 단 `/board`는 self-contained(직접 DB 읽기)라 UI 죽지 않음.
- T2 WAL ro 읽기 + 활성 writer 환경의 스테일 읽기 → `generated_at` + 30초 새김 배지로 완화.
- T3 대시보드 2초 register 타임아웃 → 번들 경량 유지(외부 fetch 0, 로컬 asset만).
- T4 D3 벤치마크의 `/board` p95 → tasks map 대신 id list+lazy detail (필요 시) — 구현 시 §15 초과 시 Nari 재심의.
- T5 Playwright/브라우저 부재 환경 → E2E는 "대시보드 실행 전제" 명시, 실행 불가 시 Bori가 skip 허용(보고에 기록, A7 미달성).
