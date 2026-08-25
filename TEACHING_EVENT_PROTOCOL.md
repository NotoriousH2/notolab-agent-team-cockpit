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

- `seq`: 0부터 연속. 정렬 키 = `(ts, source_order, raw_id)`. `source_order`(고정 상수): **event=0, comment=1, run_end=2** (동일 ts면 커널 이벤트 → 댓글 → run 종료 후보 순). `raw_id`는 **원본 소스별 int id**: event 후보=원본 event의 `task_events.id`, comment 후보=원본 comment의 `task_comments.id`, **run 종료 후보=그 run의 `task_runs.id`** (run 후보만 source_order=2를 갖는 것이므로 run id와 event/comment id가 동시점에 충돌해도 source_order가 먼저 분리하고, run 종료 2건이 동일 ts이면 run id 오름차순). 3종 모두 int라 타입 혼합 비교가 없으며, (ts, source_order)가 같으면 raw_id 오름차순이 최종 tie-break → 어떤 입력 순서에서도 byte-identical.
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
| run 종료 (task_runs) + L2 승인 판정식(SPEC §9.1)=True | `review_approved` | 2 | 리뷰 승인 ({profile}) | summary (스크럽) |
| run 종료 (outcome=completed) + 판정식=False | `completed` | 0 | 런 완료: {summary 120자} | summary (L0 워터마크) |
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
- **L2 승인 이벤트**: `review_requested`/`changes_requested`는 tier 2(독립 리뷰 티어)의 *과정 신호*일 뿐 **승인이 아니다**. 승인은 SPEC §9.1 canonical 판정식(`task_runs` 원천: **completed + run-linked review provenance** — claimed 이벤트 `source_status=review` 또는 parked manual metadata; 프로파일 무관)이 True인 run 종료 후보만 `review_approved`로 매핑한다.
- run 종료 후보의 kind 결정 순서(고정): (1) §9.1 판정식=True → `review_approved`(tier 2); (2) outcome=completed → `completed`(tier 0); (3) 그 외 outcome → `run_failed`(tier 1).

## 4. 구성 알고리즘 (순서 고정)

1. 입력: 같은 보드의 {events, comments, runs, tasks} 전체 (스냅샷).
2. 레코드 평탄화: 각 RawEvent → §3 후보 1건, 각 Comment → §3 후보 1건, 각 run → 종료 후보 1건. **중복 금지 규칙**: (a) `kind=commented` RawEvent는 후보를 **발행하지 않는다** — 해당 댓글은 Comment 레코드 1건이 유일한 후보 원천(본문 접두어 판별이 가능하려면 Comment 원본이 필요). (b) run 종료(`completed`/`run_failed`) 후보는 `task_runs` 행이 유일한 원천 — `task_events`에 outcome 계열 이벤트(`completed`, `timed_out`, `crashed`…)가 존재하더라도 run 행과 대응되는 종료 후보를 중복 발행하지 않는다 (run_id로 대응 판정, run_id 불일치/없으면 event 후보는 `system` fallback).
3. `ts` = `created_at` (run 종료는 `ended_at`, null이면 `started_at`).
4. 각 후보에 `(ts, source_order, raw_id)`를 계산: event→(created_at, 0, task_events.id), comment→(created_at, 1, task_comments.id), run 종료→(ended_at, 2, task_runs.id). 이 튜플 정렬 → `seq` = 0..N-1 부여. §2의 정렬 키 정의 적용: source_order=event 0 < comment 1 < run_end 2, raw_id=int(id) — run 후보의 key는 run 행의 int id이므로 (ts, source_order, raw_id) 3원수가 전 입력에서 유일하게 확정되고, 소스 간 id 동일(예: event id=5, comment id=5, run id=5, 동일 ts)이면 source_order가, run 내부 동일 ts면 raw_id가 결정하여 어떤 입력 순서에서도 byte-identical.
5. `speaker`/`tier`/`title_ko`/`body_ko`/`badge_ko`/`refs` 채움 (badge_ko = tier 레이블: L0 "워커 주장", L1 "실행 기록", L2 "독립 리뷰", L3 "CI", L4 "브라우저 게이트", L5 "최종 수락").
6. 출력: `ConversationEvent[]` (JSON 직렬화 `ensure_ascii=False`, 키 순서 고정: seq,ts,task_id,tier,speaker,speaker_label_ko,kind,title_ko,body_ko,badge_ko,refs).

## 5. 텍스트 정규화 규칙 (모든 자유 텍스트, 순서 고정)

1. 제어 문자 (U+0000–U+001F, U+007F)를 단일 공백 ` `로 치환 (`\t\n` 포함).
2. 시크릿 패턴 마스킹: `(Bearer|token|secret|api[_-]?key|password)\s*[:=]\s*\S+` → `\1: <masked>` (값은 모두 제거).
3. 500자 절단.
4. **HTML 태그를 제거하지 않는다**: `<`, `>`, 마크업 전체를 순수 텍스트로 보존한다. 렌더 안전성은 텍스트 노드 escaping에 **전적으로** 위임(SPEC §5.2, §12 S1, E4) — API/ConversationEvent는 마크업을 재해석하지 않고, 프론트엔드는 `innerHTML`/`dangerouslySetInnerHTML` 경로를 갖지 않는다. (예: `<img src=x onerror=alert(1)>` 입력 → API/피드 출력은 문자열 그대로.)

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

- `tests/test_conversation.py`는 §3의 **모든 행**을 fixture로 검증 (최소 23 케이스: 22 매핑 — `review_approved` 포함 — + unknown fallback).
- L2 판정식 테스트(SPEC §9.1, **프로파일 비의존** — 판정식에 `profile` 비교 없음): (양성 P1) bori가 **아닌** 리뷰어(coco, metadata=null) + run-linked claimed 이벤트 `source_status="review"`, (양성 P2) parked manual 합성 metadata `{source_status:"review", approval:"manual"}`, (음성 N1) `review_requested`+`changes_requested`만, (음성 N2) provenance 없는 completed run, (음성 N3) metadata 파싱 실패, (음성 N4) `source_status="review"`만(approval 없음), (음성 N5) review claim 있으나 outcome=blocked, (음성 N6) 다른 run_id의 claimed만, (매핑 M1) `review_approved`+`review_requested` 각 1건(중복 금지), (매핑 M2) P1/P2 동일 kind·티어 → `tests/test_evidence.py::test_l2_predicate_*` (최소 10케이스, SPEC §9.1 목록과 1:1).
- 정렬 키 충돌 테스트: (a) 동일 ts에 event/comment/run_end 3종이 id를 공유해도 순서 event→comment→run_end 고정, (b) 동일 ts의 run 종료 2건 → run id 오름차순 → `tests/test_conversation.py::test_sort_key_collisions`.
- JS/Python 동등성: `benchmarks/build_fixtures.py`가 Python 구현으로 ConversationEvent를 생성해 fixture에 `expected_conversation.json`로 동봉; JS 단에서 재생 파이프라인과 비교 (E3, SPEC §13.2).
