# Scenario Pack Protocol — v1.0

Teaching Cockpit 2.0의 시나리오 콘텐츠 계약. 본 문서는 `docs/LECTURE_MVP_SPEC.md`(이하 "Parent Spec")의 Instructor Mode 계약(§5–§8, §10, §11)을 시나리오 데이터 형식으로 구체화한다.

- **Protocol:** `scenario-pack`
- **Protocol version:** `1.0`
- **Schema file:** `dashboard/scenarios/schema.json` (JSON Schema draft 2020-12)
- **Lifecycle source of truth:** Hermes Kanban (Parent Spec §1, RULE-1) — 시나리오 콘텐츠는 Kanban 기록을 생성·변경하지 않는다.

## 1. 목적과 범위

### 목적
- 시나리오(강의 콘텐츠)를 코드와 분리된 **버전화·결정론적(JSON) 데이터 파일**로 정의한다.
- Coder가 Instructor Mode, learner rehearsal, rubric, replay highlight를 시나리오 파일만으로 구현할 수 있도록 필드·ID·오류 계약을 고정한다.

### 범위
- Include: 시나리오 pack의 JSON 데이터 모델, ID 규칙, 검증/오류 모델, safety 규칙, replay frame 계약, export 계약, canonical first scenario 정의.
- Exclude(Non-goals, Parent Spec §12과 일치):
  - 시나리오 pack의 runtime/UI/endpoint **구현** (이 spec은 계약만 정의한다).
  - LLM 생성 점수화, 학습자 Kanban 쓰기, LMS 기능.
  - fixture 생성·변경. `dashboard/fixtures/**`는 읽기 전용 입력이다.

## 2. 파일 레이아웃과 이름 규칙

```
dashboard/
  scenarios/
    schema.json                  # JSON Schema (본 spec의 단일 진실)
    <scenario-id>/
      scenario-pack.json         # 1 시나리오 = 1 디렉터리 = 1 파일
```

- 시나리오 디렉터리명 = `metadata.id` 와 byte-identical해야 한다.
- 허용 문자: `^[a-z][a-z0-9]*(-[a-z0-9]+)*$`, 최대 64자.
- 인코딩: UTF-8, BOM 금지. 배열 순서가 의미이다 (chapters, checkpoints, frames는 순서 보존).
- pack 파일은 읽기 전용 자산이다. 어떤 화면도 pack을 in-place 수정하면 안 된다.

## 3. 최상위 구조

```json
{
  "protocol": "scenario-pack",
  "protocol_version": "1.0",
  "metadata": { },
  "learning_objectives": [ ],
  "chapters": [ ],
  "checkpoints": [ ],
  "rubric": { },
  "replay": { },
  "export": { },
  "safety": { }
}
```

| 필드 | 필수 | 설명 |
|---|---|---|
| `protocol` | O | 고정 값 `"scenario-pack"` |
| `protocol_version` | O | 고정 값 `"1.0"` |
| `metadata` | O | §4 |
| `learning_objectives` | O | §5, 1개 이상 |
| `chapters` | O | §6, 5–8개 |
| `checkpoints` | O | §6, 1개 이상 |
| `rubric` | O | §7 |
| `replay` | O | §9 (fixture 경로 + frames) |
| `export` | O | §10 |
| `safety` | O | §11 |

모든 객체는 미정의 추가 필드를 허용하지 않는다 (`additionalProperties: false`).

## 4. metadata

| 필드 | 타입 | 규칙 |
|---|---|---|
| `id` | string | §2 이름 규칙. 시나리오의 영구 ID. |
| `title` | string | 1–120자. 한국어 권장. |
| `summary` | string | 1–500자. 시나리오 1문단 요약. |
| `language` | string | enum: `"ko"` \| `"en"` \| `"ko-en"` |
| `level` | string | enum: `"intro"` \| `"intermediate"` \| `"advanced"` |
| `duration_minutes` | int | `chapters[].duration_minutes` 합과 반드시 일치 (검증 코드 `V-SUM`). |
| `personas` | string[] | `["instructor","learner","observer"]` 부분집합, 최소 2개, `learner` 필수. |
| `source` | object | `{"type":"replay_fixture","path":"dashboard/fixtures/demo-lecture.json"}`. `type`은 현재 `"replay_fixture"`만 허용. `path`는 repo 내 상대 경로로 `dashboard/fixtures/`로 시작해야 한다. |

## 5. learning_objectives

배열. 각 항목:

| 필드 | 타입 | 규칙 |
|---|---|---|
| `id` | string | `^LO-\d{2}$`, pack 내 유일. |
| `text` | string | 1–300자, 단일 문장. |
| `chapters` | string[] | `chapters[].id` 참조, 1개 이상, 존재해야 한다 (`V-REF`). |

Canonical scenario는 Parent Spec §3의 measurable learning outcomes과 1:1 대응되는 9개 objective(`LO-01`…`LO-09`)를 가진다.

## 6. chapters와 checkpoints

### 6.1 chapter

배열 순서 = 강의 순서 (1차원 인덱스는 배열 위치, 0-based). 각 항목:

| 필드 | 타입 | 규칙 |
|---|---|---|
| `id` | string | `^C\d{1,2}$` (`C1`…`C99`), pack 내 유일, 배열 순서와 일치하는 증가 순서. |
| `title` | string | 1–80자. |
| `objective` | string | 1–300자. 이 장을 마친 후 학습자가 해야 할 일. |
| `duration_minutes` | int | 1–60. 전체 합 = `metadata.duration_minutes` (`V-SUM`). |
| `checkpoints` | string[] | `checkpoints[].id` 참조, 0개 이상. (장당 0개 허용 — 예: C8은 export 장) |
| `task_refs` | object[] | §8 참조, 0개 이상. |
| `evidence_expectations` | string[] | 1–4개, 각 1–400자 plain text. "이 장에서 어떤 증거를 무엇과 대조하는지"를 관찰형 문장으로 서술. |
| `instructor_prompt` | string | 1–400자. 강사가 장을 열 때 읽는 프롬프트. 무해 텍스트 (§11). |
| `instructor_note` | string | 1–800자. `instructor-note` DOM ID로만 노출되는 hidden note. 기본 비노출. |

### 6.2 checkpoint

배열. 각 항목:

| 필드 | 타입 | 규칙 |
|---|---|---|
| `id` | string | `^CP-C\d{1,2}-\d{2}$` (chapter ID 포함), pack 내 유일. |
| `chapter` | string | `chapters[].id` 참조 (`V-REF`). `id`의 chapter segment와 일치해야 한다. |
| `prompt` | string | 1–400자. `chapter-question` DOM ID에 렌더. |
| `choices` | object[] | 2–4개, §6.3. |

### 6.3 learner choice (read-only rehearsal object)

| 필드 | 타입 | 규칙 |
|---|---|---|
| `choice_id` | string | `^CH-C\d{1,2}-\d{2}$`, pack 내 유일. |
| `text` | string | 1–300자. 보기 텍스트. |
| `kind` | string | enum: `"intervention"` \| `"observation"`. |
| `rubric` | object | §7의 5개 dimension key가 **모두** 존재, 값은 0–2 정수. |
| `expected_strengths` | string[] | dimension ID 0–5개. |
| `explanation` | string | 1–500자. 점수 근거 설명 — rubric feedback에 표시된다. |

- 학습자 선택은 브라우저 세션 로컬 상태만 생성한다 (Parent Spec §8). choice 데이터는 점수화 입력이다: LLM 호출 없이 choice의 `rubric` 메타데이터에서 결정론적으로 점수가 도출된다.
- 잘못된 choice(낮은 점수)도 `explanation`으로 설명해야 한다. "최선답" 표시를 위한 추가 필드는 금지한다.

## 7. rubric

```json
"rubric": {
  "dimensions": [
    {"id": "EVIDENCE_GROUNDING",    "label_ko": "증거 기반 근거화"},
    {"id": "REVIEWER_INDEPENDENCE", "label_ko": "리뷰어 독립성"},
    {"id": "AUDIT_TRAIL",           "label_ko": "감사 기록 보존"},
    {"id": "SECURITY_HYGIENE",      "label_ko": "보안 위생"},
    {"id": "CONTRACT_INTEGRITY",    "label_ko": "계약 무결성"}
  ],
  "scale": {"min": 0, "max": 2, "type": "integer"},
  "scoring": "deterministic-choice-metadata"
}
```

- dimension ID 5개는 고정 enum이다. 순서도 고정이다. label_ko는 고정이다.
- 선택한 choice의 `rubric` 합계 = 0–10점. `rubric-feedback` DOM ID에 합계 + 각 dimension 점수 + `explanation`을 표시한다 (Parent Spec AC-L09).
- 점수화에는 LLM 호출을 금지한다 (`scoring` 값이 고정 문자열인 이유).

## 8. task reference

chapter `task_refs` 배열의 각 항목:

| 필드 | 타입 | 규칙 |
|---|---|---|
| `kind` | string | enum: `"fixture"` \| `"live"`. |
| `ref` | string | `kind="fixture"`: fixture 내 task ID (예: `t_demo_1`). `kind="live"`: 실제 보드 task ID. |
| `note` | string | 0–200자, plain text. |

- `fixture` 참조는 항상 결정론적이다. replay mode에서 해당 task/event를 강조한다.
- `live` 참조는 현재 LIVE board에 존재하지 않으면 `lecture-warning`로 degrade한다. 크래시는 금지 (Parent Spec AC-L07).
- pack은 task/event에 대한 **쓰기** 표현(verb)을 포함하면 안 된다. 참조는 읽기 전용이다.

## 9. replay 계약

```json
"replay": {
  "fixture": "dashboard/fixtures/demo-lecture.json",
  "frames": [
    {"frame_id": "F01", "chapter": "C1", "event_cursor": 1,
     "focus": {"kind": "task", "ref": "t_demo_1"}, "note": "…"}
  ]
}
```

| 필드 | 타입 | 규칙 |
|---|---|---|
| `fixture` | string | `dashboard/fixtures/`로 시작하는 repo 상대 경로. `metadata.source.path`와 byte-identical. |
| `frames` | object[] | 1개 이상. |
| `frames[].frame_id` | string | `^F\d{2,3}$`, pack 내 유일. |
| `frames[].chapter` | string | `chapters[].id` 참조 (`V-REF`). |
| `frames[].event_cursor` | int | fixture `events[].id` 중 하나 (`V-REF`, 검증 시 fixture 로드). frame 재생 위치 커서. |
| `frames[].focus` | object | `{"kind":"task"\|"run"\|"event"\|"comment","ref":"<fixture id>"}`. `ref`는 fixture 내 해당 컬렉션의 ID (`V-REF`). |
| `frames[].note` | string | 0–200자, plain text. |

- frame index = 배열 내 0-based 위치. Instructor Mode의 "Replay frame index" 참조 대상이다 (Parent Spec §6).
- frames는 chapter 순서(→ 그 장 내 배열 순서)로 정렬되어야 한다 (`V-ORDER`).
- replay frame은 fixture의 event ID 커서만 사용한다. wall-clock 시간, 랜덤, LLM 출력으로 frame을 구성하면 안 된다.
- paced 1× 재생(≈4 events/sec)과 unpaced throughput은 UI가 구분 표시한다. pack에 속도 필드를 넣지 않는다 (Parent Spec §6).

## 10. export 계약

```json
"export": {
  "format": "markdown",
  "filename_template": "{scenario_id}-debrief.md",
  "sections": ["scenario", "chapters", "choices", "evidence", "rubric"],
  "exclude": ["raw_event_payloads", "secrets", "raw_comment_bodies"]
}
```

Markdown debrief는 `lecture-report-export` DOM ID 버튼으로 생성되며, 섹션은 순서 고정이다:

```markdown
# Lecture debrief — <metadata.title>
- scenario_id: <metadata.id>
- duration_minutes: <metadata.duration_minutes>
- language: <metadata.language>

## Chapters
<각 장: C# title / objective / duration>

## Choices
<선택한 checkpoint별: chapter_id, checkpoint id, choice_id, rubric 합계>
(선택이 없는 checkpoint는 "(미선택)"으로 표시 — 선택 강제 금지)

## Evidence expectations
<장별 evidence_expectations 원문>

## Rubric result
| dimension | label | score | max |
|---|---|---|---|
| EVIDENCE_GROUNDING | 증거 기반 근거화 | n | 2 |
<… 5행, 마지막에 Total/10>

## Transfer lesson
<학습자가 직접 쓰는 1문장 placeholder — pack에서 값을 채우지 않는다>
```

- export에는 secret-like 값이 포함되면 안 된다. 표시/내보내기 전에 기존 backend scrubber가 masking한다 (Parent Spec §9, AC-L10).
- export는 session-local 선택 상태를 포함할 뿐, Kanban/fixture 원본을 복제·수정하지 않는다.

## 11. Safety 요구사항 (hostile-text)

1. 시나리오 pack의 **모든 문자열 필드는 untrusted content**이다. UI는 React text child로만 렌더한다.
2. `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `Function`, session token 직접 접근은 금지 (Parent Spec §9).
3. pack은 실행 가능한 명령을 포함하지 않는다. 형식 자체가 무해 텍스트 전용이다:
   - 코드 실행 필드, 템플릿 마커, URL action이 존재하지 않는다.
   - 허용 URL scheme: `https` (evidence 링크용)와 fixture 상대 경로만. `javascript:`, `data:` URI 금지.
4. 검증기(`V-SAFETY`)는 pack 로드시 모든 문자열 필드를 검사한다. 다음 중 하나라도 발견하면 로드를 거부하고 400을 반환한다:
   - HTML 태그 형태: `<[a-zA-Z][^>]*>`
   - `javascript:` / `data:` URI
   - 템플릿 마커: `{{`, `}}`, `${`
   - secret-like 패턴: `AKIA[0-9A-Z]{16}`, `ghp_[A-Za-z0-9]{36}`, `sk-[A-Za-z0-9]{20,}`, `BEGIN .* PRIVATE KEY`, `AKID[0-9A-Z]{16}`
5. 시나리오 텍스트가 hostile(text injection)로 보이면 렌더하지 않는다: 검증이 통과한 pack조차 UI는 text child로만 표시하므로, `<script>`와 같은 문자열은 원문 그대로 보이게 된다.
6. `safety` 블록은 pack에 명시적으로 포함된다 (자기 선언, 고정 값):

```json
"safety": {
  "content_is_untrusted": true,
  "rendering": "react-text-children-only",
  "command_execution": false,
  "url_schemes": ["https"],
  "forbidden": ["innerHTML", "dangerouslySetInnerHTML", "eval", "Function", "session-token-access"],
  "secret_scrubbing": "backend-scrubber"
}
```

## 12. ID 안정성 규칙

- 모든 ID(`scenario id`, `LO-*`, `C*`, `CP-*`, `CH-*`, `F*`, dimension ID)는 **영구**하다: 한 번 배포된 ID는 재사용·중간 삽입 없이 append만 한다.
- ID를 변경해야 하는 경우 = 새 `protocol_version`으로 신규 pack을 만든다. 구버전 ID 매핑 필드는 금지한다 (breakage가 명시적이어야 한다).
- ID는 소문자 ASCII slug만. 공백·한글·대문자·`_` 금지 (dimension ID 제외 — 고정 상수).
- 동일한 `protocol_version` + `metadata.id` 조합은 repo 내 유일한 pack 파일만 가리킨다.

## 13. 검증과 오류 모델

검증은 두 층이다: (a) `dashboard/scenarios/schema.json` 구조 검증, (b) 본 spec의 cross-field 규칙.

### 13.1 cross-field 검증 코드

| 코드 | 조건 |
|---|---|
| `V-REQUIRED` | 필수 필드 누락 |
| `V-TYPE` | 타입 불일치 |
| `V-ENUM` | enum 위반 |
| `V-PATTERN` | ID/문자열 정규식 위반 |
| `V-RANGE` | 수치 범위 위반 (duration, rubric score) |
| `V-UNIQUE` | ID 중복 |
| `V-REF` | 참조 미해결 (chapter↔checkpoint↔choice, frame→chapter/event/focus, objective→chapter, fixture `event_cursor`/`focus.ref`) |
| `V-ORDER` | chapter ID 증가 순서 / frame 정렬 위반 |
| `V-SUM` | `Σ chapters[].duration_minutes != metadata.duration_minutes` |
| `V-SAFETY` | §11.4 금지 패턴 발견 |

### 13.2 HTTP 오류 계약 (Parent Spec AC-L02)

| 상태 | body |
|---|---|
| 404 | `{"error":"unknown_scenario","scenario_id":"<request>"}` |
| 400 | `{"error":"schema_violation","scenario_id":"<request>","violations":[{"path":"$.chapters[2].duration_minutes","code":"V-RANGE","message":"must be 1..60"}]}` |

- `path`는 JSONPath only. 파일시스템 경로, traceback, 스택을 노출하지 않는다.
- 시나리오 목록/디테일 응답은 결정론적이다: 동일한 pack 파일 → 동일 byte 응답 (session-local 필드 제외) (AC-L01).
- pack 디렉터리가 없거나 빈 경우: "번들 시나리오가 plugin 옆에 있어야 한다"는 404 + `error:"no_scenarios_installed"` (AC-L03 대응).

## 14. Canonical first scenario

ID: **`lecture-done-vs-l5`** (dir: `dashboard/scenarios/lecture-done-vs-l5/scenario-pack.json`)

| 필드 | 값 |
|---|---|
| `title` | 에이전트는 완료했다고 말했지만, 정말 완료됐는가? |
| `language` / `level` | `ko` / `intro` |
| `duration_minutes` | 75 |
| `personas` | `["instructor","learner","observer"]` |
| `source` / `replay.fixture` | `dashboard/fixtures/demo-lecture.json` |
| `learning_objectives` | `LO-01`…`LO-09` (Parent Spec §3 순서) |

8 chapters — Parent Spec §4와 1:1:

| id | title (한줄) | minutes | checkpoints | frames |
|---|---|---:|---|---|
| C1 | Claim versus record | 8 | CP-C1-01 (2 choice) | F01 (event_cursor 1, focus task `t_demo_1`) |
| C2 | Giant task failure | 10 | CP-C2-01 (4 choice: retry / reclaim / block / task split) | F02 (event_cursor 4, focus task `t_demo_2`) |
| C3 | Recovery design | 12 | CP-C3-01 (2 choice) | F03 (event_cursor 6, focus task `t_demo_2`) |
| C4 | Review provenance | 12 | CP-C4-01 (2 choice) | F04 (event_cursor 3, focus event `3` = `review_requested`) |
| C5 | Independent QA | 12 | CP-C5-01 (2 choice) | F05 (event_cursor 10, focus task `t_demo_3`) |
| C6 | Done versus L5 | 11 | CP-C6-01 (2 choice) | F06 (event_cursor 12, focus task `t_demo_1`) |
| C7 | Learner rehearsal | 7 | CP-C7-01 (4 choice, `kind="intervention"`) | F07 (event_cursor 20, focus task `t_demo_2`) |
| C8 | Debrief export | 3 | — (0개 허용) | F08 (event_cursor 56, focus event `56`) |

- 8장 합 = 75 (`V-SUM` 만족).
- C6는 Parent Spec §7의 비교 장: 두 task가 모두 `done`이지만 L5 accepted인 것은 하나뿐임을 fixture task/comment로 보여준다.
- C7의 4 choice는 Parent Spec §3-5의 개입 종류(retry, reclaim, block, review/evidence request 계열)에 매핑된다. 각각의 `rubric` 5차원 점수와 `explanation`은 pack에 고정 값으로 들어간다.
- `task_refs`는 전부 `kind="fixture"`로 시작한다. `live` 참조는 옵션이며 canonical scenario에서는 0개다.
- frames의 `event_cursor`/`focus.ref`는 fixture(`t_demo_*`, event id)의 실제 ID만 사용한다.

## 15. Acceptance criteria (프로토콜 레벨)

- SP-01: `dashboard/scenarios/schema.json`은 유효한 JSON (문법 검증 통과).
- SP-02: canonical scenario pack은 schema + §13.1 cross-field 규칙을 모두 통과.
- SP-03: `Σ chapters[].duration_minutes == metadata.duration_minutes` (75).
- SP-04: chapters는 5–8개, ID 유일, 증가 순서.
- SP-05: 모든 cross-reference(chapter↔checkpoint, checkpoint→choice, frame→chapter/event/focus, objective→chapter)가 해결된다.
- SP-06: 모든 choice는 5개 dimension을 0–2 정수로 가진다. 합계 0–10.
- SP-07: §11.4 패턴을 포함하는 문자열을 가진 pack은 `V-SAFETY`로 400.
- SP-08: unknown scenario → 404 계약 body. 위반 pack → 400 계약 body. traceback/경로 없음.
- SP-09: 동일 pack → 동일 응답 byte (결정론성).
- SP-10: export는 §10의 5개 섹션 + transfer lesson placeholder를 포함하고 secret-like 값을 포함하지 않는다.

## 16. 검증 명령 (QA)

```bash
# 1) schema 문법
python3 -m json.tool dashboard/scenarios/schema.json > /dev/null && echo SCHEMA_SYNTAX_OK

# 2) canonical pack 문법 + 최소 cross-field (C sum, unique ID)
python3 - <<'PY'
import json, re, pathlib
p = pathlib.Path("dashboard/scenarios/lecture-done-vs-l5/scenario-pack.json")
d = json.loads(p.read_text())
ch = d["chapters"]
assert 5 <= len(ch) <= 8
assert sum(c["duration_minutes"] for c in ch) == d["metadata"]["duration_minutes"]
ids = [c["id"] for c in ch]
assert len(ids) == len(set(ids))
assert all(re.fullmatch(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$", d["metadata"]["id"]) for _ in [0])
print("CANONICAL_BASIC_OK")
PY
```

(2)번은 canonical pack 파일이 구현 단계에서 생성될 때부터 적용된다. 본 spec 커밋 시점에는 (1)번만 실행 대상이다.

## 17. Git / 작업 계약

- **Branch:** `feature/lecture-mvp` (현재 worktree). 본 spec 커밋은 이 브랜치에서 진행.
- **Primary owner:** Nari (Specification Critic).
- **허용 경로 (본 커밋):** `docs/SCENARIO_PACK_PROTOCOL.md`, `dashboard/scenarios/schema.json` — 딱 두 파일.
- **금지 경로:** `dashboard/plugin_api.py`, `dashboard/dist/**`, `dashboard/fixtures/**`, `dashboard/manifest.json`, 그 외 모든 파일.
- **CI 영향:** 없음 (문서 + schema 파일만 추가). 기존 P1–P15 perf, security, regression 스위트에 영향 없음.
- **Migration/rollback:** 추가 파일만 있으므로 rollback은 커밋 revert. runtime 미사용 상태라 무해.
- **인간 승인 지점:** 없음 (문서/계약만). canonical scenario **구현** 파일 생성은 별도 구현 task의 범위.

## 18. 독립 QA 체크리스트

- [ ] `python3 -m json.tool dashboard/scenarios/schema.json` 통과
- [ ] 커밋 diff가 허용 2파일만 포함
- [ ] schema의 `protocol_version` = `"1.0"` 고정, `additionalProperties: false`
- [ ] chapter minItems 5 / maxItems 8, `V-SUM` 규칙이 spec에 명시
- [ ] rubric dimension 5개 고정 enum + 0–2 scale
- [ ] hostile-text 금지 패턴 4종(HTML tag, js/data URI, template marker, secret pattern)이 `V-SAFETY`로 명시
- [ ] ID 규칙(정규식, 영구성, append-only)이 명시
- [ ] 오류 body 계약(404/400)이 byte-수준으로 명시
- [ ] export 섹션 5종 + transfer lesson placeholder가 명시
- [ ] canonical scenario: 8장, 합 75, C1–C8/CP/CH/F ID가 Parent Spec §4와 1:1
- [ ] "구현 불포함" 문구가 Non-goals에 명시
