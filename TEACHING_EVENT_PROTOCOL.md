# Teaching Event Protocol — NotoLAB Agent Team Cockpit v1

- 소유자: Nari. `SPEC.md` §6/§7/§13.1과 함께 실행 계약이다.
- 목적: Kanban 원본 이벤트/댓글/런을 **결정론적 ConversationEvent 시퀀스**로 매핑하는 pure function을 JS/Python 공용 계약으로 고정한다.

## 1. 입력 (원본 레코드)

- `RawEvent`: `{"id","task_id","run_id","kind","payload","created_at"}` — 커널 `task_events` 원본.
- `Comment`: `{"id","task_id","author","body","created_at"}` — 커널 `task_comments` 원본.
- `Run`: `task_runs` 원본 (SPEC §5.4).

## 2. ConversationEvent 스키마 (출력, 확정)

```json
{
  "seq": 42,
  "ts": 1787670000,
  "task_id": "t_07ce2c58",
  "tier": 1,
  "speaker": "nari",
  "speaker_label_ko": "나리",
  "kind": "decision",
  "title_ko": "결정: …",
  "body_ko": "…(≤500자, scrubbed)",
  "badge_ko": "실행 기록",
  "refs": [{"run_id": 3}, {"comment_id": 17}]
}
```

- `seq`: 0부터 연속. 정렬 키 = `(ts, source_order, raw_id)` — `source_order`: event=0, comment=1 (동일 ts면 커널 이벤트가 먼저). `raw_id` = 이벤트/댓글 원본 id.
- `speaker`: `tasks.assignee`(run 시작 후) 또는 이벤트 payload의 profile 필드, 없으면 `system`. `speaker_label_ko`는 SPEC §11.1 표.
- `tier`: 해당 레코드 출처의 증거 계층 (SPEC §9, 0..5). 매핑 표 §3의 `tier` 열.
- `body_ko`: §5 scrub 규칙 적용 후 500자 절단 (절단 시 `…` 부호 1자).
- `refs`: 관련 원본 id 목록 (최대 5).

## 3. 매핑 표 (canonical, case-by-case)

| 원본 kind / 출처 | ConversationEvent.kind | tier | title_ko (형식) | body_ko (내용) |
|---|---|---|---|---|
| `created` | `created` | 1 | 생성: {title 80자} | task.title |
| `assigned` | `assigned` | 1 | 담당 지정: {payload.assignee} | — |
| `started`/`claimed` | `claimed` | 1 | 런 시작 (run #{run_id}) | — |
| `spawned` | `spawned` | 1 | 워커 스폰 (pid {payload.pid}) | — |
| `heartbeat` | `heartbeat` | 1 | 하트비트 | payload.note (없으면 "진행중") |
| `commented` + `[PLAN]` 댓글 | `plan` | 0 | [PLAN] | 댓글 body |
| `commented` + `[DECISION]` | `decision` | 0 | [DECISION] | 댓글 body |
| `commented` + `[UPDATE]` | `update` | 0 | [UPDATE] | 댓글 body |
| `commented` + `[HANDOFF]`/`[FINDING]` | `handoff` | 0 | [HANDOFF]/[FINDING] | 댓글 body |
| `commented` (접두어 없음) | `comment` | 0 | 댓글: {author} | body |
| `commented` + `evidence:ci <url>` | `evidence_ci` | 3 | 외부 증거: CI | url (정규화) |
| `commented` + `evidence:browser <url>` | `evidence_browser` | 4 | 외부 증거: 브라우저 게이트 | url |
| `commented` + `evidence:accept <url>` | `evidence_accept` | 5 | 수락 증거 | url |
| `blocked` | `blocked` | 1 | 막힘: {block_kind label_ko} | task.result (block reason) |
| `unblocked` | `unblocked` | 1 | 해제 | — |
| `completed` (run, outcome=completed) | `completed` | 0 | 런 완료: {summary 120자} | summary (L0 워터마크) |
| `completion_blocked_hallucination` | `hallucination` | 1 | 완성 차단: 환각 참조 | payload.phantom_cards |
| `review_requested` | `review_requested` | 2 | 리뷰 요청 (reviewer: {payload.reviewer}) | payload.summary |
| `changes_requested` | `changes_requested` | 2 | 리뷰 반려 | payload.reason |
| `reclaimed` | `reclaimed` | 1 | 재수집 (재시도) | — |
| `timed_out`/`crashed`/`spawn_failed`/`gave_up` (run outcome) | `run_failed` | 1 | 런 실패: {outcome} | error (≤200자) |
| `archived` | `archived` | 1 | 보관 | — |
| 기타/미확인 kind | `system` | 1 | {kind} (원문) | payload JSON의 문자열 값만 (스크럽) |

- 댓글의 `[PREFIX]` 판별: body의 **첫 라인**이 `[PLAN]` `[DECISION]` `[UPDATE]` `[HANDOFF]` `[FINDING]` 중 하나로 시작 (대문자 고정, 공백 허용).
- `evidence:<source> <url>` 판별: 첫 라인이 `evidence:ci|browser|accept` + 공백 + URL (SPEC §9.2 정규화 통과해야 매핑, 아니면 일반 `comment`).
- run 종료 이벤트는 `task_runs` 행(outcome, ended_at)에서 생성 — `task_events`의 `completed`가 없어도 run 행이 있으면 `completed`/`run_failed`를 발행(결정론: run 기반).

## 4. 구성 알고리즘 (순서 고정)

1. 입력: 같은 보드의 {events, comments, runs, tasks} 전체 (스냅샷).
2. 레코드 평탄화: 각 RawEvent → §3 후보 1건, 각 Comment → §3 후보 1건, 각 run → 종료 후보 1건. **중복 금지 규칙**: (a) `kind=commented` RawEvent는 후보를 **발행하지 않는다** — 해당 댓글은 Comment 레코드 1건이 유일한 후보 원천(본문 접두어 판별이 가능하려면 Comment 원본이 필요). (b) run 종료(`completed`/`run_failed`) 후보는 `task_runs` 행이 유일한 원천 — `task_events`에 outcome 계열 이벤트(`completed`, `timed_out`, `crashed`…)가 존재하더라도 run 행과 대응되는 종료 후보를 중복 발행하지 않는다 (run_id로 대응 판정, run_id 불일치/없으면 event 후보는 `system` fallback).
3. `ts` = `created_at` (run 종료는 `ended_at`, null이면 `started_at`).
4. `(ts, source_order, raw_id)` 정렬 → `seq` = 0..N-1 부여.
5. `speaker`/`tier`/`title_ko`/`body_ko`/`badge_ko`/`refs` 채움 (badge_ko = tier 레이블: L0 "워커 주장", L1 "실행 기록", L2 "독립 리뷰", L3 "CI", L4 "브라우저 게이트", L5 "최종 수락").
6. 출력: `ConversationEvent[]` (JSON 직렬화 `ensure_ascii=False`, 키 순서 고정: seq,ts,task_id,tier,speaker,speaker_label_ko,kind,title_ko,body_ko,badge_ko,refs).

## 5. Scrub 규칙 (모든 자유 텍스트, 순서 고정)

1. HTML 태그 전체 제거: `<[^>]*>` → `` (정규, 2회 반복 — 중첩).
2. 제어 문자 (U+0000–U+001F, U+007F) 제거. `\t\n`은 ` `로.
3. 시크릿 패턴 마스킹: `(Bearer|token|secret|api[_-]?key|password)\s*[:=]\s*\S+` → `\1: <masked>` (값은 모두 제거).
4. 500자 절단.
5. scrub 후 잔여 `javascript:`/`data:` URL은 `href`가 아니므로 그대로 텍스트 (렌더가 텍스트 노드라 안전).

## 6. 결정론 검증 예시 (fixture `demo-lecture` 기준)

- 입력: task A 이벤트 3건 (created ts=100, claimed ts=101, spawned ts=102), 댓글 1건 (ts=101, body=`[DECISION] 스코프 확정`, id=7), run 1건 (outcome=completed, ended_at=110, summary=`done`).
- 출력 시퀀스 (정확):
  1. `seq=0 kind=created ts=100`
  2. `seq=1 kind=claimed ts=101` (event 우선, source_order=0)
  3. `seq=2 kind=decision ts=101 speaker=nari tier=0` (동일 ts, source_order=1)
  4. `seq=3 kind=spawned ts=102`
  5. `seq=4 kind=completed ts=110 tier=0` (run 종료)
- 동일 입력은 어떤 실행 환경에서도 이 배열과 byte-identical JSON.

## 7. 테스트 계약

- `tests/test_conversation.py`는 §3의 **모든 행**을 fixture로 검증 (최소 21 케이스: 20 매핑 + unknown fallback).
- JS/Python 동등성: `benchmarks/build_fixtures.py`가 Python 구현으로 ConversationEvent를 생성해 fixture에 `expected_conversation.json`로 동봉; JS 단에서 재생 파이프라인과 비교 (E3, SPEC §13.2).
