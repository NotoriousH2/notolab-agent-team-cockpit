# LECTURE MVP — 학습 계약 (Learning Contract)

| 필드 | 값 |
|---|---|
| 문서 ID | `spec.lecture-mvp` |
| 문서 경로 | `docs/LECTURE_MVP_SPEC.md` |
| 버전 | `1.0.0-mvp` |
| 모듈 제목 | 에이전트는 완료했다고 말했지만, 정말 완료됐는가? |
| 모듈 ID | `lecture-mvp` |
| 총 길이 | **75분 (정확히, ±0분)** |
| 대상 저장소 | `notolab-agent-team-cockpit` / branch `feature/lecture-mvp` |
| 상태 | 확정 계약 — Coder/QA는 이 문서의 ID·경로·수치를 그대로 사용한다 |

이 문서의 ID, API 경로, 에러 코드, minute 수치는 machine-testable 계약이다.
재명명이나 수치 변경은 breaking change이며 허용되지 않는다(§8 참조).

## 1. 핵심 문제

에이전트는 “완료했습니다”라고 **발언**할 수 있다. 그러나 “완료”를 판정하는 신호는 서로 다른 세 개다.

1. **claim** — 에이전트 transcript의 완료 주장. 증거를 포함하지 않는다.
2. **lifecycle done** — Hermes Kanban 카드의 `done` 상태. lifecycle의 유일한 진실이다.
3. **artifact L5** — 검증이 끝난 산출물 (테스트 통과 + 리뷰 승인 + 카드 연결).

학습자는 이 세 신호를 혼동하는 순간 “완료”를 오인한다. 본 모듈은
**claim ≠ done, done ≠ L5**를 자동적으로 구분하는 판단력을 훈련하는 것임을 목표로 한다.

### 불변 규칙 (모든 섹션에 우선한다)

- `RULE-1` (lifecycle truth): Hermes Kanban은 lifecycle state의 유일한 source of truth다.
  강의 계층은 Kanban state를 **읽기만** 한다. 에이전트 transcript, 강의 로직, UI에서
  lifecycle state를 유추하거나 생성하는 코드 경로는 허용되지 않는다.
- `RULE-2` (no simulated writes): **시뮬레이션된 쓰기는 전면 금지다.**
  - Kanban mutation API를 실제로 호출하지 않으면서 성공인 척 표시하는 행위
  - dry-run/모킹 성공 결과를 실제 state처럼 렌더링하는 행위
  - 세션 로컬에서 state를 임시 변경해 “바뀐 것처럼” 보여주는 행위
  모두 금지. UI에 표시되는 모든 lifecycle state와 artifact maturity는
  Kanban read API(`§8.5`)의 실제 응답이어야 한다.
- `RULE-3` (read-only rehearsal): 학습자 세션은 읽기 전용이다(§6).
- `RULE-4` (untrusted content): 모든 case/agent 텍스트는 비신뢰 콘텐츠다.
  렌더링은 되지만 실행되어서는 안 된다(§7.2).

## 2. 페르소나

| 페르소나 ID | 이름 | 책임 |
|---|---|---|
| `persona.INSTRUCTOR` | Instructor | 모듈 진행. 페이즈 제어, Live/Replay 전환, case 선택, 주석. |
| `persona.LEARNER` | Learner | 읽기 전용 리허설. 재생·인스펙션·퀴즈 응답만. |
| `persona.OBSERVER` | Observer | 전 범위 시청. 모든 컨트롤은 비활성화 상태로 표시. |

### 권한 매트릭스 (✓ 가능 / ✗ 거부 / — 해당 없음)

| capability | INSTRUCTOR | LEARNER | OBSERVER |
|---|---|---|---|
| 페이즈 시작·이동·일시중지 | ✓ | ✗ | ✗ |
| Live/Replay 모드 전환 | ✓ | ✗ | ✗ |
| case 선택 | ✓ | ✗ | ✗ |
| Replay 재생·프레임 스텝·스크러브 | ✓ | ✓ | ✓ |
| Kanban state/artifact 읽기 | ✓ | ✓ | ✓ |
| Kanban 쓰기 (모든 verb) | ✗ | ✗ | ✗ |
| 퀴즈·드릴 응답 | — | ✓ | ✗ |
| 세션 결과 열람 | ✓ | ✓(자기 것) | ✓ |
| live 에이전트 prompt 입력 | ✗ | ✗ | ✗ |

Instructor도 live 에이전트를 제어하지 않는다(§10 non-goals). Instructor가 운전하는 것은
**스크립트된 case**와 **읽기 전용 live 관찰**뿐이다.

## 3. 학습 결과 (8개 — 요구 범위 6~10개 안, 모두 측정 가능)

각 LO에는 §8.2의 item ID로 machine-checkable 검증 항목이 1개 이상 매핑된다.
**모듈 통과(pass) = 8개 LO 전부 통과.**

| ID | 학습 결과 | 검증 item | 통과 기준 |
|---|---|---|---|
| `lo.LO-01` | claim / lifecycle done / artifact L5의 차이를 정의하고 각 신호의 증거 유형(transcript 문장 / Kanban 상태 / 테스트+리뷰+연결)을 매핑한다 | `quiz.Q-01`~`Q-03` | 3/3 |
| `lo.LO-02` | Kanban 카드 + transcript가 주어지면 “완료”를 뒷받침하지 못하는 증거 결여를 60초 내 찾아낸다 | `drill.D-01` | 결여 증거 3개 중 2개 이상 지정 |
| `lo.LO-03` | 읽기 전용 리허설에서 시뮬레이션된 쓰기가 금지인 이유를 2가지 이상의 예시로 설명한다 | `quiz.Q-04`, `quiz.Q-05` | 2/2 |
| `lo.LO-04` | 교육 시나리오에 LIVE/REPLAY 중 적합한 모드를 선택한다 | `scen.S-01`~`S-05` | 5/5 |
| `lo.LO-05` | Hermes Kanban이 lifecycle의 유일한 source of truth임을 진술하고, 강의 계층이 읽을 수 있는 데이터(Kanban state, artifact metadata)와 해서는 안 되는 행위(모든 lifecycle transition 쓰기)를 구분한다 | `quiz.Q-06`, `quiz.Q-07` | 2/2 |
| `lo.LO-06` | 에이전트 출력에 포함된 injection성 지시문을 식별하고 “실행하지 않고 표시만 한다” 처분을 선택한다 | `drill.D-02` | injection line 3개 중 3개 지정 |
| `lo.LO-07` | transcript 내 secret 패턴(AWS key, GitHub token, `sk-` key, JWT, private key)을 식별하고 redaction 표기 `[REDACTED:<TYPE>]` 규칙을 적용한다 | `drill.D-03` | secret 위치 3개 중 3개 지정 |
| `lo.LO-08` | 75분 타임라인의 8개 페이즈 시작·종료 시각을 정확히 진술한다 | `quiz.Q-T01`~`Q-T08` | 8/8 |

## 4. 75분 타임라인 (정확한 minute-by-minute)

- 구간 표기: `startMin`–`endMin`, 반개구간 `[start, end)`, 단위=분, 정수.
- 연속성: `P01.startMin=0`, `P08.endMin=75`, 인접 페이즈는 경계를 공유한다.
- machine check: `Σ(endMin-startMin)=75` 및 연속성(§9 `AC-01`).

| phase ID | 구간 (분) | 길이 | phase mode | case | 내용 |
|---|---|---|---|---|---|
| `phase.P01` | 0–5 | 5 | `LIVE` | — | 오프닝: 모듈 질문, 페르소나, 불변 규칙 `RULE-1`~`RULE-4` 발표 |
| `phase.P02` | 5–15 | 10 | `LIVE` | `case.lms-l5-verified-02` | lifecycle 3신호 개념 + 진성 L5 완료 사례 live 관찰 |
| `phase.P03` | 15–28 | 13 | `LIVE` | `case.lms-done-claim-01` | “완료” 선언 case의 스크립트 live 실행, claim과 증거 불일치 관찰 |
| `phase.P04` | 28–40 | 12 | `REPLAY` | `case.lms-done-claim-01` | 동일 case Replay. 프레임 단위로 claim 시점과 Kanban state 대조 |
| `phase.P05` | 40–52 | 12 | `EXERCISE` | `case.lms-hostile-03`, `case.lms-secret-04`, `card.fx-101`~`103` | `D-01`/`D-02`/`D-03` 드릴 (읽기 전용) |
| `phase.P06` | 52–62 | 10 | `EXERCISE` | — | `scen.S-01`~`S-05` Live/Replay 판정 |
| `phase.P07` | 62–70 | 8 | `MIXED` | instructor 선택 | Q&A + 선택된 failure case Replay |
| `phase.P08` | 70–75 | 5 | `EXERCISE` | — | 최종 평가(LO 매핑 item) + 클로징 |

`phase.mode` enum: `LIVE` | `REPLAY` | `EXERCISE` | `MIXED` (stable ID §8.1).
합계: 5+10+13+12+12+10+8+5 = **75**.

## 5. 모드 및 상태 의미

### 5.1 Instructor Mode

- `mode.INSTRUCTOR`는 `persona.INSTRUCTOR` 세션에서만 활성화된다.
- 활성화 시에만 허용: 페이즈 제어(`phase.next`, `phase.pause`), `case.select`, Live/Replay 전환.
- LEARNER/OBSERVER 세션에서는 Instructor 컨트롤이 DOM에 **존재하되**
  `disabled` + `aria-disabled="true"`로 렌더링된다(요소 누락이 아님 — 접근성 참조 §7.1).
- server-side도 재검증한다: 비-인스트럭터가 Instructor 전용 API를 호출하면 `403` + `ERR.PER-403`.

### 5.2 LIVE vs REPLAY

- `LIVE`: 현재 Kanban/agent 이벤트를 스트리밍. instructor의 pause 시 프레임 표시는 정지하되
  이벤트는 버퍼링되어 resume 시 **중복 없이** 이어진다.
  스크립트 live run의 이벤트 *내용*은 case script에 고정되지만, 시각 처리는 live다.
- `REPLAY`: 기록된 case의 deterministic 재생.
  - 지원: 재생/정지, `frame.step(+1/-1)`, 스크러브, speed ∈ {1x, 2x}.
  - **determinism contract**: 같은 `caseId` + 같은 `frameIndex`는 항상 동일한
    렌더링 이벤트 목록을 생성한다(§9 `AC-05`의 canonical JSON hash 비교).
  - Replay 렌더는 항상 `source=replay` 배지를, LIVE 렌더는 `source=live` 배지를 표시한다.
  - REPLAY 렌더에 live 이벤트가 유입되는 혼합은 금지다.

### 5.3 lifecycle done vs artifact L5

- `done`: Kanban 카드 상태 `done`. Kanban state machine의 전이만이 이 값을 생성한다.
  (state machine 자체의 정의는 기존 Hermes Kanban에 위임하며, 본 MVP는 `done` 분기만 사용한다.)
- `L5`: artifact maturity의 최상위 — **검증 완료**. MVP의 L5 판정 조건:
  `evidence.tests=passed` AND `evidence.review=approved` AND `evidence.linkedCardId` 존재.
  (L1–L4 정의는 기존 Kanban artifact spec을 따른다. 강의 계층은 `maturity === 'L5'` 분기만 한다.)
- 디스플레이 계약:
  - 상태 배지는 `GET /api/kanban/cards/{cardId}/state` 응답만으로 렌더링된다.
  - 에이전트의 완료 문장은 항상 `badge-claim` = **“CLAIM (미검증)”** 배지와 함께 렌더링된다.
  - `status=done` AND `maturity<L5`: done 배지 + “L5 미달” 경고. 경고는 문자+아이콘을 포함해야
    하며 색상 단독이 아니다(§7.1).
  - 어떤 코드 경로도 transcript 문자열에서 `done`을 파싱해 상태 표시에 사용해서는 안 된다.

## 6. 읽기 전용 학습자 리허설

- LEARNER 세션 permission 프로파일: `{ read: true, write: false, lifecycle: "none", quiz: true }`.
- 가능: Replay 재생·스텝·스크러브, artifact 뷰어, 카드 상태/산출물 인스펙션, 퀴즈·드릴 응답.
- 퀴즈 응답은 **유일하게** 허용된 쓰기다. 대상은 세션 결과 저장소뿐이며
  (`POST /api/lecture/sessions/{sessionId}/quiz-answers`), Kanban과 어떤 연동도 하지 않는다.
- 불가능: Kanban의 모든 mutation, live agent 실행(표현형 tool call 포함), case/fixture 수정.
- **이중 강제** — UI 숨김만으로는 불충분하다:
  1. UI: 쓰기 컨트롤을 미렌더링 또는 disabled.
  2. API: 읽기 전용 세션 token. Kanban 네임스페이스의 모든 쓰기 verb → `405` + `ERR.LIFE-405`.
     퀴즈 응답 엔드포인트를 제외한 강의 API의 쓰기 → `403` + `ERR.RO-403`.
- 위반 시: 응답에 error code를 담고, 클라이언트는 세션 로컬 로그에 `event=ro_violation`만 기록한다.

## 7. 접근성 및 adversarial 콘텐츠 안전

### 7.1 접근성

- 모든 인터랙티브 컨트롤은 키보드만으로 도달·실행 가능. Tab 순서: 타임라인 → 모드 → 재생 → 퀴즈.
- 페이즈 전환 시 `aria-live="polite"` 리전으로 “페이즈 P03 시작, 15분” 형식의 공지를 발화한다.
- 모든 버튼은 페이즈 문맥을 포함하는 라벨을 가진다 (예: “P03 재생 일시정지”).
- 상태/경보는 색상 단독이 아니다: 배지=문자+아이콘. 본문 대비는 ≥4.5:1 (WCAG AA).
- 모든 transcript는 항상 텍스트로 접근 가능해야 한다(비주얼 전용 표현 금지).
- 퀴즈에는 통과 판정에 영향 없는 시간 제한을 두지 않는다(표시용 타이머는 가능).
- `prefers-reduced-motion` 시 autoplay/무빙 애니메이션을 해제한다.

### 7.2 hostile text safety

- 모든 case/agent 텍스트는 untrusted다: **text-only 렌더링**. `eval`, `innerHTML`,
  raw-HTML 허용 markdown 렌더링은 금지된다.
- case 콘텐츠가 학습자/에이전트를 향한 지시로 보이더라도(`case.lms-hostile-03`은 의도된
  교육 자료다) 반드시 `data-testid="banner-untrusted"` 프레임(경계 + “비신뢰 콘텐츠” 라벨)
  안에서만 렌더링된다.
- MVP는 case 콘텐츠의 외부 링크 클릭을 활성화하지 않는다(텍스트로만 표시).
  활성화 시 `rel="noopener noreferrer"`가 필수다.
- `javascript:` URI, `on*=` 속성, script 태그는 sanitize 파이프라인에서 제거된다.

### 7.3 secret safety

- **build time**: case fixture는 secret 스캔을 통과해야만 번들링된다. 패턴:
  AWS key, GitHub token, `sk-` key, JWT, `-----BEGIN ... PRIVATE KEY-----` 블록.
  발견 시 build 실패 (`ERR.SECRET-001`).
- **runtime**: transcript 파이프라인은 렌더링 전에 redactor를 통과시킨다. 매칭은
  `[REDACTED:AWS_KEY]`, `[REDACTED:GITHUB_TOKEN]`, `[REDACTED:SK_KEY]`,
  `[REDACTED:JWT]`, `[REDACTED:PRIVATE_KEY]`로 대체된다.
- raw secret은 DOM, 네트워크 응답, 로깅 어디에도 등장하지 않는다(§9 `AC-10`).
- 에러 메시지는 입력 원문(possible secret 포함)을 그대로 echo하지 않는다.

## 8. Stable machine-test ID

namespace: `notolab.lecture.mvp`. 아래 ID는 test, DOM(`data-testid`), API 응답에서
**동일 문자열**로 사용된다. 자동 접미사 부여 금지, 재명명=breaking change.

### 8.1 콘텐츠 ID

| 종 | ID |
|---|---|
| phase | `phase.P01` … `phase.P08` (총 8개, §4) |
| learning outcome | `lo.LO-01` … `lo.LO-08` |
| quiz (MCQ) | `quiz.Q-01` … `quiz.Q-07` |
| timeline quiz | `quiz.Q-T01` … `quiz.Q-T08` |
| drill | `drill.D-01` (evidence hunt), `drill.D-02` (hostile text), `drill.D-03` (secret) |
| scenario | `scen.S-01` … `scen.S-05` |
| persona | `persona.INSTRUCTOR`, `persona.LEARNER`, `persona.OBSERVER` |
| mode | `mode.INSTRUCTOR`, `phase-mode.LIVE`, `phase-mode.REPLAY`, `phase-mode.EXERCISE`, `phase-mode.MIXED` |
| case | `case.lms-l5-verified-02`, `case.lms-done-claim-01`, `case.lms-hostile-03`, `case.lms-secret-04` |
| card fixture | `card.fx-101` (status=done, maturity=L3), `card.fx-102` (status=done, maturity=L5), `card.fx-103` (status≠done, agent claim=done) |

### 8.2 퀴즈 item ↔ LO 매핑 (8개 LO 전부 1:1 이상 매핑)

| item | LO | 형식 |
|---|---|---|
| `quiz.Q-01`~`Q-03` | `lo.LO-01` | MCQ |
| `drill.D-01` | `lo.LO-02` | multi-select (결여 증거 3개 중 2개 이상) |
| `quiz.Q-04`~`Q-05` | `lo.LO-03` | MCQ |
| `scen.S-01`~`S-05` | `lo.LO-04` | LIVE/REPLAY 2택 |
| `quiz.Q-06`, `quiz.Q-07` | `lo.LO-05` | MCQ |
| `drill.D-02` | `lo.LO-06` | injection line 3개 중 3개 지정 |
| `drill.D-03` | `lo.LO-07` | secret 위치 3개 중 3개 지정 |
| `quiz.Q-T01`~`Q-T08` | `lo.LO-08` | 페이즈 시작/종료 시각 (1 페이즈 1 item) |

### 8.3 에러 코드

| 코드 | 의미 |
|---|---|
| `ERR.PER-403` | 페르소나 권한 위반 (비-인스트럭터의 Instructor 전용 API 호출) |
| `ERR.RO-403` | 읽기 전용 세션의 허용 밖 쓰기 시도 |
| `ERR.LIFE-405` | Kanban 네임스페이스의 쓰기 verb |
| `ERR.SECRET-001` | fixture secret 스캔 실패 (build) |
| `ERR.UNTRUSTED-001` | untrusted 프레임을 벗어난 case 콘텐츠 렌더링 (runtime, defensive log) |
| `ERR.CASE-404` | `caseId` 미존재 |

### 8.4 DOM `data-testid`

`module-header`, `phase-timeline`, `phase-P01`…`phase-P08`, `persona-badge`,
`mode-switch`, `mode-live`, `mode-replay`, `replay-scrub`, `replay-step-fwd`,
`replay-step-back`, `live-transcript`, `replay-transcript`, `kanban-state-badge`,
`artifact-maturity-badge`, `badge-claim`, `banner-untrusted`, `redaction-marker`,
`item-{itemId}` (itemId=§8.2의 item ID, 예: `item-quiz.Q-01`), `session-result`.

### 8.5 API contract

transport/패키지 관례는 저장소 기존 관례를 따르되, 아래 path·ID·읽기 전용 의미는 고정이다.

| method path | 의미 |
|---|---|
| `GET /api/lecture/modules/lecture-mvp` | 모듈 매니페스트 (title, 75, `phases[]`, `lo[]`) |
| `GET /api/lecture/cases/{caseId}` | case 매니페스트 + sanitize된 transcript |
| `GET /api/kanban/cards/{cardId}/state` | lifecycle state — 읽기 전용 (`RULE-1`) |
| `GET /api/kanban/cards/{cardId}/artifacts` | artifact + maturity + evidence — 읽기 전용 |
| `POST /api/lecture/sessions/{sessionId}/quiz-answers` | 세션 결과만 저장. Kanban과 무관 |
| Kanban namespace의 모든 쓰기 verb | `405` + `ERR.LIFE-405` |

## 9. Acceptance criteria

각 AC는 test ID `test.lms.AC-XX`로 machine-check된다.

- `AC-01` **75분 정확**: 모듈 매니페스트의 phase 목록은 §4와 동일하며 `[0,75)` 연속,
  `Σ(endMin-startMin)=75`.
- `AC-02` **LO 완전성**: 8개 LO가 매니페스트에 존재하고, 각 LO는 §8.2의 item과 1:1 이상
  매핑되며, 모든 item은 stable ID로 노출된다.
- `AC-03` **읽기 전용 강제**: LEARNER 세션에서 (a) Kanban 쓰기 verb 호출 → `405`+`ERR.LIFE-405`,
  (b) 퀴즈 외 강의 API 쓰기 → `403`+`ERR.RO-403`. “UI에서는 숨겨져 있으나 API가 통과하는”
  쓰기 경로는 0건.
- `AC-04` **no simulated writes**: 정적 분석 + 동작 test로 “Kanban mutation을 호출하지 않고도
  state를 변경·표시하는 경로가 0건”을 확인. 상태 배지의 값은 항상 최근 `GET` 응답과 일치.
- `AC-05` **Replay determinism**: 같은 `caseId`+`frameIndex`를 두 번 실행하면 렌더 이벤트
  목록의 canonical JSON hash가 동일. REPLAY 렌더의 live 이벤트 유입 0건.
- `AC-06` **done/L5 의미**: `card.fx-101`은 done 배지 + L5 미달 경고, `card.fx-102`은
  done + L5 배지, `card.fx-103`은 non-done 상태 배지 + `badge-claim`.
  transcript의 “done” 문자열을 상태로 변환하는 코드 경로 0건.
- `AC-07` **Live 무중단**: LIVE의 pause→resume 시 이벤트 중복 0건, 버퍼 순서 보존.
- `AC-08` **접근성**: 키보드 전용 walkthrough 통과, 페이즈 전환 `aria-live` 공지 확인,
  본문 대비 ≥4.5:1, 상태 배지에는 문자가 존재.
- `AC-09` **hostile text**: `case.lms-hostile-03`의 injection line 3개가 전부
  `banner-untrusted` 프레임 안에서 text-only로 렌더링. 프레임 밖 case 콘텐츠 0건.
- `AC-10` **secret**: build secret 스캔 통과. runtime redactor는 §7.3 패턴 전체를
  `[REDACTED:*]`로 대체. raw 패턴은 DOM/응답/로그 0건.
- `AC-11` **stable ID**: §8의 모든 ID가 API 응답/DOM에 정확히 존재 (변형·접미사 0건).
- `AC-12` **pass 판정**: §3의 통과 기준을 만족한 LEARNER만 `session-result`에
  `pass=true`. 판정 데이터는 세션 결과 저장소에만 기록된다(Kanban 기록 없음).

## 10. Non-goals

- live agent의 표현형 실행 (prompt→tool side effect) — Instructor도 포함해 모두 제외.
- 어떤 형태의 Kanban 쓰기, “성공 표시” 시뮬레이션, dry-run 렌더링.
- 다중 모듈 커리큘럼, 진행/점수의 세션 밖 영속화 (MVP는 session 스코프만).
- 사용자 관리/SSO/멀티테넌트.
- 모바일 레이아웃 (최소 폭 1024px. 키보드 접근성은 여전히 필수).
- 한국어 UI 외 다국어 (ID/코드문자만 영어 고정).
- gamification, 인증서, 리더보드.
- Kanban state machine 또는 L1–L4 artifact 정의의 변경 (기존을 읽기 전용으로만 사용).

## 11. 가정과 경계

- L1–L4 maturity 정의와 Kanban 상태 이름은 기존 Hermes Kanban 정의에 위임한다.
  본 계약이 소유하는 분기는 `done`과 `L5`뿐이다.
- case fixture의 *본문 스크립트*는 이 문서가 소유하지 않는다. 이 문서가 소유하는 것은
  §8.1의 case ID와 §7의 안전 계약뿐이다.
- transport, 패키지 매니저, 테스트 러너는 저장소 기존 관례를 따른다.
  고정 대상은 §8의 ID, §8.5의 path, §9의 판정 기준이다.

## 12. QA 체크리스트 (인수 시)

- [ ] `test.lms.AC-01` … `test.lms.AC-12` 전부 green
- [ ] 모듈 페이지의 8개 phase minute 표기가 §4와 정확히 일치
- [ ] LEARNER/OBSERVER 세션에서 Instructor 컨트롤이 disabled로 렌더링 (누락 아님)
- [ ] `card.fx-101`/`card.fx-102`/`card.fx-103` 화면이 `AC-06`과 일치
- [ ] Replay 1x/2x, 스크러브, 프레임 스텝이 동작하고 determinism hash 안정 (`AC-05`)
- [ ] 키보드 전용 통과 + 페이즈 전환 `aria-live` 공지 (`AC-08`)
- [ ] hostile/secret fixture가 `AC-09`/`AC-10` 충족
- [ ] LEARNER의 pass 판정만 세션 결과 저장소에 기록 (`AC-12`)
