# Teaching Cockpit 강의 가이드

## 1. 강의 개요

Teaching Cockpit은 멀티에이전트 작업을 단순한 채팅이나 상태판이 아니라, **작업 생명주기·대화·검증 증거를 분리하여 관찰하고 설명하는 교육용 관제 모델**이다.

이 강의에서는 다음 원칙을 일관되게 유지한다.

- Kanban은 작업 생명주기의 진실을 보여주는 **관제실**이다.
- Discord는 에이전트와 사람이 소통하는 **대화 무대**다.
- GitHub는 결과물과 검증 기록을 남기는 **증거 저장소이자 품질 게이트**다.
- 상태값과 자연어 보고만으로 완료를 선언하지 않는다.
- 실패, 재시도, 차단, 회수 이력도 삭제하지 않고 감사 추적으로 보존한다.
- 실제 fixture에서 관측한 순서와 이상적인 계약 시나리오를 구분한다.
- paced 재생 성능과 unpaced 처리량 성능을 절대 혼합하지 않는다.

---

## 2. 학습목표

강의가 끝나면 학습자는 다음 여섯 가지를 수행할 수 있다.

1. Kanban, Discord, GitHub의 역할을 관제·대화·증거 및 품질 게이트의 3계층으로 구분할 수 있다.
2. `[PLAN]`, `[DECISION]`, `[UPDATE]`, `[HANDOFF]` 메시지를 목적에 맞게 작성하고 공개하면 안 되는 raw reasoning과 구분할 수 있다.
3. `review_requested`, reviewer run, `completed`, `done`의 차이를 evidence ladder 관점에서 설명할 수 있다.
4. `timeout`, `gave_up`, `reclaim`, `blocked`, `retry` 이력을 삭제하지 않고 audit trail로 해석할 수 있다.
5. demo-lecture fixture의 실제 이벤트 순서를 이상적인 계약 시나리오와 혼동하지 않고 재생·설명할 수 있다.
6. 데스크톱, 390px 모바일 폭, hostile markup, 콘솔 오류 및 성능 모드를 포함한 데모 검증 체크리스트를 수행할 수 있다.

---

## 3. Teaching Cockpit의 3계층

| 계층 | 비유 | 핵심 역할 | 강의에서 확인할 질문 |
|---|---|---|---|
| Kanban | 관제실 | 작업 생명주기의 진실을 읽는 read-only cockpit | 현재 작업은 어떤 상태이며 어떤 전이를 거쳤는가? |
| Discord | 대화 무대 | 계획, 결정, 진행 상황, 인수인계를 사람이 읽을 수 있는 형태로 공개 | 무엇을 하기로 했고, 무엇이 바뀌었으며, 누가 다음 행동을 맡는가? |
| GitHub | 증거·품질 게이트 | 결과물, 변경 내용, 리뷰 및 검증 증거를 연결 | 완료 주장을 뒷받침하는 결과물과 품질 게이트가 존재하는가? |

### 3.1 Kanban: lifecycle truth

Kanban은 꾸며낸 성공 서사를 보여주는 화면이 아니다. 작업의 실제 생명주기를 읽는 **lifecycle truth**다.

강의에서는 다음을 강조한다.

- 현재 상태만 보지 말고 상태 전이 이력을 함께 읽는다.
- 성공 상태뿐 아니라 `blocked`, `timeout`, `gave_up`, `reclaim`, `retry`도 작업의 진실이다.
- 실패 이력을 지우고 성공 상태만 남기면 관제 화면은 audit trail 역할을 잃는다.
- cockpit은 작업을 임의로 성공 처리하는 장소가 아니라, 이미 발생한 이벤트와 증거를 읽는 **read-only cockpit**으로 설명한다.

### 3.2 Discord: 대화 무대

Discord는 모든 내부 사고를 덤프하는 장소가 아니다. 협업자가 다음 행동을 이해할 수 있도록 정리된 메시지를 공개하는 무대다.

좋은 메시지는 다음을 분명히 한다.

- 지금 무엇을 하려는가?
- 무엇을 결정했는가?
- 무엇이 변했는가?
- 누가 무엇을 이어받아야 하는가?
- 어떤 증거를 확인해야 하는가?

### 3.3 GitHub: 증거와 품질 게이트

GitHub는 “끝났다”는 말을 보관하는 장소가 아니라, 완료 주장을 검증할 수 있는 증거와 품질 게이트를 연결하는 계층이다.

- 상태 라벨만으로 품질 승인을 대신하지 않는다.
- `review_requested`는 리뷰 요청이지 승인이 아니다.
- reviewer run의 완료 provenance가 있어야 L2 승인으로 설명할 수 있다.
- `done`이라는 단어 하나만으로는 L5 증거가 되지 않는다.
- 증거가 생성되지 않은 데모에서는 생성된 것처럼 말하지 않는다.

---

## 4. 공개 메시지 규약

### 4.1 `[PLAN]`

앞으로 수행할 작업과 범위를 공개한다.

포함할 내용:

- 목표
- 수행 범위
- 예상 단계
- 확인할 증거
- 알려진 제약

예시:

> `[PLAN]` fixture 이벤트를 순서대로 재생하고, 작업 상태와 대화 이벤트가 어떻게 연결되는지 확인한다.

### 4.2 `[DECISION]`

여러 선택지 가운데 채택한 결정을 공개한다.

포함할 내용:

- 결정한 사항
- 결정의 적용 범위
- 후속 행동
- 필요한 경우 간결한 근거

예시:

> `[DECISION]` Kanban을 lifecycle truth로 사용하고, Discord 메시지는 설명 계층으로만 해석한다.

### 4.3 `[UPDATE]`

진행 중 발생한 상태 변화나 새 사실을 공유한다.

포함할 내용:

- 이전 상태
- 현재 상태
- 변경 원인
- 다음 확인 사항

예시:

> `[UPDATE]` 작업이 `blocked`에서 `unblocked`로 전환되었다. 차단 이력은 삭제하지 않고 audit trail에 남긴다.

### 4.4 `[HANDOFF]`

다른 에이전트나 사람이 이어서 수행할 수 있도록 현재 맥락을 전달한다.

포함할 내용:

- 완료한 범위
- 미완료 범위
- 현재 상태
- 필요한 입력
- 확인해야 할 증거
- 다음 책임자 또는 다음 행동

예시:

> `[HANDOFF]` 구현 run은 완료되었지만 리뷰 승인은 확인되지 않았다. reviewer run provenance를 확인한 뒤 승인 여부를 판단한다.

### 4.5 공개하면 안 되는 내용

다음 내용은 Discord나 강의 화면에 공개하지 않는다.

- raw reasoning
- 숨겨진 내부 사고 과정
- credential
- secret
- 인증 토큰이나 비밀 값
- 불필요한 내부 디버그 덤프

공개 메시지는 내부 사고의 원문이 아니라, 협업에 필요한 **결정·상태·증거·다음 행동의 요약**이어야 한다.

---

## 5. Evidence Ladder: L0–L5

Evidence ladder는 “완료했다”는 주장과 실제 검증 수준을 구분하기 위한 강의 도구다. 각 단계는 앞 단계보다 더 강한 증거를 요구한다.

| 수준 | 강의용 의미 | 대표 확인 항목 | 강의 시 주의점 |
|---|---|---|---|
| L0 | 주장만 존재 | `done`, “완료”, 성공 보고 | 자연어 주장만으로는 검증되지 않는다. |
| L1 | 작업 활동 또는 상태 이벤트가 존재 | run, 상태 전이, 공개 업데이트 | 활동이 있었다는 사실과 품질 승인을 구분한다. |
| L2 | 완료된 reviewer run provenance로 승인이 확인됨 | reviewer run의 완료 이력과 출처 | `review_requested`만으로 L2 승인을 선언하지 않는다. |
| L3 | 생명주기와 예외 이력이 감사 가능하게 연결됨 | `blocked`, `timeout`, `gave_up`, `reclaim`, `retry` 이력 | 실패 이력을 삭제하면 증거 수준을 높게 평가할 수 없다. |
| L4 | 결과물이 GitHub의 증거 및 품질 게이트와 연결됨 | 변경 결과, 리뷰, 검증 가능한 GitHub 기록 | GitHub 증거가 생성되지 않았다면 L4를 주장하지 않는다. |
| L5 | 상태·리뷰·감사 이력·결과 증거가 함께 검증된 최종 수준 | Kanban lifecycle, reviewer provenance, audit trail, GitHub 증거의 일관성 | `done` 단독 표시는 절대 L5가 아니다. |

### 5.1 리뷰 상태 판독 규칙

- `review_requested`는 **승인 요청**이다.
- `review_requested` 자체는 승인이 아니다.
- L2 승인은 **completed reviewer run provenance**로 판정한다.
- 구현 run의 `completed`와 reviewer run의 `completed`를 구분한다.
- `changes_requested`가 있으면 승인으로 해석하지 않는다.
- `done`이라는 단어만 존재하는 경우 L5로 올리지 않는다.
- 강사는 “상태가 무엇인가?”보다 “그 상태를 뒷받침하는 provenance가 무엇인가?”를 먼저 질문한다.

---

## 6. Audit Trail 수업

### 6.1 핵심 원칙

감사 추적은 성공 기록만 모아 놓은 로그가 아니다. 작업이 어떻게 실패하고, 멈추고, 회수되고, 다시 시도되었는지까지 보여줘야 한다.

삭제하지 말아야 할 이력:

| 이벤트 | 강의에서 설명할 의미 |
|---|---|
| `timeout` | 정해진 시간 안에 run이 끝나지 않았다는 사실 |
| `gave_up` | 해당 run 또는 시도가 더 진행되지 않았다는 사실 |
| `reclaim` | 멈추거나 소유권을 잃은 작업을 다시 회수한 사실 |
| `blocked` | 외부 조건이나 선행 작업 때문에 진행할 수 없었던 사실 |
| `retry` | 실패 또는 중단 이후 다시 시도한 사실 |

### 6.2 수업 진행 방법

1. 현재의 성공 상태만 먼저 보여준다.
2. 학습자에게 “이 작업은 처음부터 정상적으로 완료되었는가?”라고 질문한다.
3. 전체 audit trail을 연다.
4. `blocked`, `timeout`, `gave_up`, `reclaim`, `retry` 이력을 찾는다.
5. 각 이벤트가 다음 상태에 어떤 맥락을 제공하는지 설명한다.
6. 실패 이벤트를 제거하면 어떤 잘못된 결론이 생기는지 토론한다.
7. 최종 상태와 전체 생명주기 이력을 함께 읽어야 한다는 원칙으로 마무리한다.

### 6.3 금지되는 설명 방식

- 실패 이력을 지운 뒤 매끄러운 성공 서사로 재구성하지 않는다.
- `retry` 성공을 최초 시도 성공처럼 설명하지 않는다.
- `reclaim` 이후의 완료를 단일 run의 연속 실행처럼 설명하지 않는다.
- `blocked`가 해소되었다고 해서 최초 차단 사실을 삭제하지 않는다.
- `gave_up` 이력이 있는 run을 단순히 “완료되지 않음”으로 축약하지 않는다.

---

## 7. demo-lecture 실제 Fixture

### 7.1 Fixture 규모

demo-lecture의 실제 fixture는 다음과 같다.

| 항목 | 실제 수량 |
|---|---:|
| Tasks | 5 |
| Runs | 5 |
| Comments | 3 |
| Input events | 56 |
| Conversation events | 63 |

### 7.2 실제 conversation event 순서

| Sequence | 실제 이벤트 |
|---:|---|
| seq0 | `evidence_accept` |
| seq1 | `PLAN` |
| seq2 | `DECISION` |
| seq3 | `blocked` |
| seq4 | `unblocked` |
| seq5 | `completed` |
| seq6 | `review_requested` |
| seq7 | `changes_requested` |
| seq8 | `spawned` |
| seq9–58 | `heartbeat` |
| seq59–62 | `completed` |

### 7.3 실제 Fixture와 이상적 계약 시나리오의 구분

이 순서는 **demo-lecture fixture에서 실제로 관측되는 순서**다. 이를 이상적인 계약 시나리오로 해석하거나, 모든 실행이 따라야 할 표준 순서로 일반화해서는 안 된다.

강의에서는 두 영역을 명확히 분리한다.

#### 실제 fixture

- 주어진 이벤트를 sequence 그대로 읽는다.
- `evidence_accept`가 seq0에 있다는 사실을 그대로 설명한다.
- `review_requested` 다음에 `changes_requested`가 있다는 사실을 숨기지 않는다.
- seq9–58의 heartbeat 구간을 생략하여 다른 실행처럼 보이게 만들지 않는다.
- 마지막의 여러 `completed` 이벤트를 각각의 provenance와 연결해 해석한다.

#### 이상적 계약 시나리오

- 교육 목적의 규범적 흐름을 설명하기 위한 별도 모델이다.
- 실제 fixture 순서를 이상적 흐름의 증거로 사용하지 않는다.
- fixture에 없는 전이나 증거를 실제로 존재한 것처럼 추가하지 않는다.
- 실제 관측과 교육용 기대를 같은 타임라인에 섞지 않는다.

강사는 항상 다음 문장을 기준으로 설명한다.

> “지금 보는 것은 fixture에서 실제로 발생한 순서이며, 이상적인 계약 흐름을 의미하지 않습니다.”

---

## 8. 재생 모드와 성능 해석

### 8.1 Paced 1x

- tick 간격: **250ms**
- 기대 표시 속도: **약 4 events/s**
- 목적: 사람이 이벤트 전이를 따라가며 설명하는 강의 및 시각적 재생

### 8.2 Unpaced

- 성능 기준: **P15 ≥ 60 events/s**
- 목적: 지연 없이 처리할 때의 처리량 검증
- 실측값:
  - **P15a: 472286.8 events/s**
  - **P15b: 27571.9 events/s**

### 8.3 절대 혼합 금지

Paced와 unpaced의 수치는 같은 의미가 아니다.

- paced 1x의 약 4 events/s는 의도적인 250ms tick의 결과다.
- unpaced P15는 처리량 검증 수치다.
- paced 재생 속도를 unpaced 성능 실패로 해석하지 않는다.
- unpaced 처리량을 사람이 보는 재생 속도로 설명하지 않는다.
- P15a와 P15b를 paced 1x 결과로 표기하지 않는다.
- 하나의 차트나 문장에서 두 모드를 비교할 경우 반드시 모드와 측정 목적을 분리해 표시한다.

권장 표기:

| 모드 | 조건 | 결과 | 해석 |
|---|---|---:|---|
| Paced 1x | 250ms tick | 약 4 events/s | 강의용 재생 속도 |
| Unpaced P15a | 지연 없는 처리량 측정 | 472286.8 events/s | 처리량 검증 |
| Unpaced P15b | 지연 없는 처리량 측정 | 27571.9 events/s | 처리량 검증 |

---

## 9. 45분 Live 강의 스크립트

### 0–5분: 문제 제기와 학습목표

강사 멘트:

> “멀티에이전트 시스템에서 가장 위험한 순간은 에이전트가 실패했을 때가 아니라, 증거 없이 성공했다고 믿을 때입니다. 오늘은 Kanban, Discord, GitHub를 분리해서 보고, 완료 주장과 검증된 완료를 구분하겠습니다.”

진행:

1. 여섯 개 학습목표를 제시한다.
2. “`done`을 보면 무엇을 추가로 확인해야 하는가?”라고 질문한다.
3. 오늘의 핵심 원칙을 제시한다.
   - lifecycle truth
   - read-only cockpit
   - provenance
   - audit trail
   - evidence ladder

### 5–11분: 3계층 구조 설명

화면 또는 보드에 다음 구조를 제시한다.

- Kanban = 관제실
- Discord = 대화 무대
- GitHub = 증거·품질 게이트

강사 멘트:

> “Discord에서 ‘완료’라고 말한 것과 Kanban에서 작업이 완료 상태인 것, 그리고 GitHub에서 검증 가능한 증거가 있는 것은 서로 다른 사실입니다.”

확인 질문:

- 작업 상태의 진실은 어디에서 읽는가?
- 협업 메시지는 어디에서 읽는가?
- 결과와 품질 승인은 어디에서 확인하는가?

### 11–18분: 공개 메시지 규약

`[PLAN]`, `[DECISION]`, `[UPDATE]`, `[HANDOFF]`를 차례로 설명한다.

실시간 활동:

1. 모호한 메시지 “진행 중입니다”를 제시한다.
2. 학습자에게 `[UPDATE]` 형식으로 바꾸게 한다.
3. “리뷰 부탁합니다”를 `[HANDOFF]` 형식으로 확장한다.
4. raw reasoning과 협업용 요약의 차이를 설명한다.
5. credential과 secret은 화면, 메시지, 예시에 절대 포함하지 않는다고 강조한다.

### 18–26분: Fixture 이벤트 재생

fixture 규모를 먼저 제시한다.

- 5 tasks
- 5 runs
- 3 comments
- 56 input events
- 63 conversation events

이후 paced 1x로 재생한다.

강사 설명 순서:

1. seq0 `evidence_accept`
2. seq1 `PLAN`
3. seq2 `DECISION`
4. seq3 `blocked`
5. seq4 `unblocked`
6. seq5 `completed`
7. seq6 `review_requested`
8. seq7 `changes_requested`
9. seq8 `spawned`
10. seq9–58 `heartbeat`
11. seq59–62 `completed`

강사 멘트:

> “이 순서는 실제 fixture의 순서입니다. 이상적인 계약 시나리오라고 가정하면 안 됩니다.”

관찰 질문:

- `completed` 뒤에 왜 `review_requested`가 존재하는가?
- `review_requested` 뒤의 `changes_requested`는 승인 판단에 어떤 영향을 주는가?
- heartbeat 구간을 제거하면 어떤 맥락이 사라지는가?

### 26–33분: Evidence Ladder와 리뷰 판독

L0–L5 표를 제시한다.

강조할 문장:

- `review_requested`는 승인이 아니다.
- completed reviewer run provenance로 L2 승인을 판단한다.
- 구현 완료와 리뷰 완료를 구분한다.
- `done` 단독은 L5가 아니다.
- GitHub 증거가 생성되지 않았다면 존재한다고 설명하지 않는다.

짧은 판별 활동:

| 사례 | 학습자에게 물을 질문 |
|---|---|
| “done” 메시지만 있음 | L5로 볼 수 있는가? |
| `review_requested`가 있음 | 승인이 완료되었는가? |
| reviewer run이 completed임 | 어떤 provenance를 확인해야 하는가? |
| `changes_requested`가 있음 | 승인으로 해석할 수 있는가? |

### 33–40분: Audit Trail 수업

`timeout`, `gave_up`, `reclaim`, `blocked`, `retry`를 설명한다.

강사 멘트:

> “실패 이력은 화면을 지저분하게 만드는 노이즈가 아니라, 왜 최종 상태를 신뢰할 수 있는지 판단하게 해 주는 증거입니다.”

활동:

1. 실패 이력이 포함된 생명주기를 보여준다.
2. 실패 이벤트를 가린 버전을 비교한다.
3. 두 버전에서 가능한 결론이 어떻게 달라지는지 질문한다.
4. 현재 상태와 전체 이력을 함께 읽는 방법을 정리한다.

### 40–45분: 성능, 화면 검증, 마무리

성능 구분:

- paced 1x: 250ms tick, 약 4 events/s
- unpaced: P15 ≥ 60 events/s
- P15a: 472286.8 events/s
- P15b: 27571.9 events/s

강사 멘트:

> “paced와 unpaced는 목적이 다릅니다. 약 4 events/s와 P15 처리량을 한 성능 결론에 섞지 마십시오.”

마지막으로 확인한다.

- 데스크톱 화면
- 390px 화면
- hostile markup
- 콘솔 오류
- fixture 수량과 순서
- evidence provenance
- 데모 한계

종료 질문:

> “이 화면에서 가장 강한 완료 증거는 무엇이며, 아직 부족한 증거는 무엇입니까?”

---

## 10. 30분 Replay 강의 스크립트

Replay 강의는 상호작용을 줄이고, 실제 fixture와 증거 판독에 집중한다.

### 0–4분: 핵심 모델 소개

- Kanban = 관제실
- Discord = 대화 무대
- GitHub = 증거·품질 게이트
- Kanban은 lifecycle truth를 읽는 read-only cockpit

강사 멘트:

> “대화, 상태, 증거를 하나로 합치지 않는 것이 오늘 강의의 출발점입니다.”

### 4–9분: 메시지 규약

다음을 짧게 설명한다.

- `[PLAN]`: 수행 계획
- `[DECISION]`: 채택한 결정
- `[UPDATE]`: 상태 변화
- `[HANDOFF]`: 다음 수행자에게 넘기는 맥락

주의:

- raw reasoning은 공개하지 않는다.
- credential과 secret을 포함하지 않는다.
- 공개 메시지는 행동 가능한 요약이어야 한다.

### 9–16분: 실제 Fixture 재생

fixture 규모를 제시한다.

- 5 tasks
- 5 runs
- 3 comments
- 56 input events
- 63 conversation events

실제 순서를 재생한다.

- seq0 `evidence_accept`
- seq1 `PLAN`
- seq2 `DECISION`
- seq3 `blocked`
- seq4 `unblocked`
- seq5 `completed`
- seq6 `review_requested`
- seq7 `changes_requested`
- seq8 `spawned`
- seq9–58 `heartbeat`
- seq59–62 `completed`

반드시 다음을 명시한다.

> “실제 fixture의 관측 순서와 이상적인 계약 시나리오는 별개입니다.”

### 16–22분: Evidence Ladder와 Audit Trail

Evidence ladder의 핵심만 판독한다.

- L0: 주장
- L1: 활동 및 상태 이벤트
- L2: completed reviewer run provenance
- L3: 감사 가능한 생명주기
- L4: GitHub 증거 및 품질 게이트 연결
- L5: 상태·리뷰·감사 이력·결과 증거의 종합 검증

강조:

- `review_requested`는 승인 아님
- `done` 단독은 L5 아님
- `timeout`, `gave_up`, `reclaim`, `blocked`, `retry` 삭제 금지

### 22–26분: 성능 해석

- paced 1x = 250ms tick, 약 4 events/s
- unpaced P15 기준 = 60 events/s 이상
- P15a = 472286.8 events/s
- P15b = 27571.9 events/s
- 두 모드를 절대 혼합하지 않음

### 26–30분: UI 검증과 한계

확인:

- desktop
- 390px
- hostile markup
- console error
- 수량과 순서
- provenance 표시
- 생성되지 않은 증거의 명시

마지막 문장:

> “Teaching Cockpit의 목적은 성공을 연출하는 것이 아니라, 작업 생명주기와 증거 수준을 정직하게 읽는 것입니다.”

---

## 11. 화면 및 안정성 체크리스트

### 11.1 Desktop

- [ ] 3계층의 역할이 시각적으로 구분되는가?
- [ ] Kanban의 작업 상태와 전이 이력을 읽을 수 있는가?
- [ ] task, run, comment가 서로 혼동되지 않는가?
- [ ] sequence 번호와 이벤트 이름이 함께 표시되는가?
- [ ] `blocked`, `changes_requested`, `completed`가 구분되는가?
- [ ] heartbeat 구간이 전체 흐름을 가리지 않는가?
- [ ] provenance를 확인할 수 있는 정보가 잘리지 않는가?
- [ ] paced와 unpaced 결과가 별도 영역에 표시되는가?

### 11.2 390px

- [ ] 가로 스크롤 없이 핵심 상태를 읽을 수 있는가?
- [ ] 긴 이벤트 이름이 다른 정보를 덮지 않는가?
- [ ] sequence 번호가 잘리지 않는가?
- [ ] task와 run의 관계가 작은 화면에서도 구분되는가?
- [ ] 버튼과 상태 라벨이 겹치지 않는가?
- [ ] 표가 읽을 수 있는 형태로 축소되거나 재배치되는가?
- [ ] `[PLAN]`, `[DECISION]`, `[UPDATE]`, `[HANDOFF]`가 식별되는가?
- [ ] GitHub 증거가 없는 상태를 오해하게 만드는 표시가 없는가?

### 11.3 Hostile markup

hostile markup은 화면에 주입되거나 표시되는 비정상적·공격적인 마크업을 안전하게 다루는지 확인하기 위한 항목이다.

- [ ] 마크업이 레이아웃을 임의로 변경하지 않는가?
- [ ] 이벤트 텍스트가 실행 가능한 UI로 변하지 않는가?
- [ ] 태그 형태의 입력이 구조를 깨뜨리지 않는가?
- [ ] 긴 문자열이 카드나 표의 경계를 넘지 않는가?
- [ ] 이벤트 내용과 애플리케이션 UI가 명확히 구분되는가?
- [ ] 비밀 값이나 인증 정보가 예시 데이터에 포함되지 않는가?

### 11.4 Console error

- [ ] 초기 로딩 중 콘솔 오류가 없는가?
- [ ] fixture 로딩 후 콘솔 오류가 없는가?
- [ ] paced 재생 시작·정지 중 콘솔 오류가 없는가?
- [ ] unpaced 실행 중 콘솔 오류가 없는가?
- [ ] desktop과 390px 전환 중 콘솔 오류가 없는가?
- [ ] hostile markup 표시 중 콘솔 오류가 없는가?
- [ ] 마지막 이벤트 이후 오류 없이 종료되는가?

---

## 12. 강사 데모 체크리스트

### 12.1 데모 전

- [ ] 강의 목표 여섯 개를 확인한다.
- [ ] Kanban, Discord, GitHub의 3계층 설명 순서를 준비한다.
- [ ] Kanban을 lifecycle truth 및 read-only cockpit으로 설명할 문장을 준비한다.
- [ ] fixture가 5 tasks, 5 runs, 3 comments인지 확인한다.
- [ ] fixture가 56 input events, 63 conversation events인지 확인한다.
- [ ] seq0–62의 실제 순서를 준비한다.
- [ ] paced 1x가 250ms tick임을 확인한다.
- [ ] unpaced P15 기준과 P15a, P15b 실측값을 별도로 준비한다.
- [ ] desktop 화면을 확인한다.
- [ ] 390px 화면을 확인한다.
- [ ] hostile markup 표시를 확인한다.
- [ ] 콘솔 오류 여부를 확인한다.
- [ ] credential이나 secret 값이 화면과 예시에 없는지 확인한다.
- [ ] 생성하지 않은 스크린샷이나 GitHub 증거를 생성했다고 표현하지 않도록 한계 문구를 준비한다.

### 12.2 데모 중

- [ ] 실제 fixture와 이상적인 계약 시나리오를 구분해서 말한다.
- [ ] 이벤트를 sequence 순서대로 설명한다.
- [ ] seq9–58 heartbeat 구간을 임의로 삭제하거나 다른 이벤트로 축약하지 않는다.
- [ ] `review_requested`를 승인으로 표현하지 않는다.
- [ ] completed reviewer run provenance를 L2 승인 기준으로 설명한다.
- [ ] `done` 단독을 L5로 표현하지 않는다.
- [ ] `blocked`와 `unblocked`를 모두 보여준다.
- [ ] `changes_requested`를 숨기지 않는다.
- [ ] `timeout`, `gave_up`, `reclaim`, `blocked`, `retry` 이력 보존 원칙을 설명한다.
- [ ] paced와 unpaced 성능 수치를 혼합하지 않는다.
- [ ] raw reasoning을 공개하지 않는다.
- [ ] 외부 증거가 없는 부분은 없다고 명시한다.

### 12.3 데모 후

- [ ] 학습자에게 3계층 역할을 다시 설명하게 한다.
- [ ] `review_requested`와 승인 차이를 확인한다.
- [ ] L2 승인에 필요한 provenance를 질문한다.
- [ ] `done`이 왜 L5가 아닌지 질문한다.
- [ ] audit trail에서 실패 이력을 삭제하면 안 되는 이유를 확인한다.
- [ ] fixture 실제 순서와 이상적 계약 흐름의 차이를 확인한다.
- [ ] paced와 unpaced의 목적 차이를 확인한다.
- [ ] 콘솔 오류 여부를 다시 확인한다.
- [ ] 데모 중 생성된 것으로 오해할 수 있는 증거 표현이 없었는지 점검한다.
- [ ] 알려진 한계를 명시하고 강의를 종료한다.

---

## 13. 토론 질문

1. Discord에 `[UPDATE] done`만 남아 있다면 어떤 증거가 추가로 필요한가?
2. Kanban의 현재 상태가 `completed`여도 전체 audit trail을 확인해야 하는 이유는 무엇인가?
3. `review_requested`를 승인으로 오해하면 어떤 품질 문제가 발생할 수 있는가?
4. completed 구현 run과 completed reviewer run은 어떻게 구분해야 하는가?
5. `changes_requested` 이후 새 run이 생성되었다면 어떤 provenance를 따라가야 하는가?
6. `timeout`이나 `gave_up` 이력을 삭제하면 최종 완료 상태의 해석이 어떻게 달라지는가?
7. `reclaim`과 `retry`는 동일한 사건인가, 아니면 서로 다른 생명주기 정보인가?
8. 실제 fixture의 이벤트 순서를 이상적인 계약 순서로 가르치면 어떤 오해가 생기는가?
9. paced 1x의 약 4 events/s와 unpaced P15 수치를 직접 비교하면 왜 잘못된 결론이 나오는가?
10. GitHub 증거가 생성되지 않은 데모에서 L4 또는 L5를 주장할 수 있는가?
11. 390px 화면에서 provenance가 잘리면 관제 기능에 어떤 문제가 생기는가?
12. hostile markup을 단순한 디자인 문제가 아니라 증거 무결성 문제로도 봐야 하는 이유는 무엇인가?

---

## 14. 실습 과제

### 과제 1. 3계층 분류

다음 항목을 Kanban, Discord, GitHub 중 하나에 배치하고 이유를 작성한다.

- 작업 상태 전이
- `[DECISION]` 메시지
- reviewer run provenance
- `blocked` 이력
- 결과물 검증 증거
- `[HANDOFF]` 메시지

완료 기준:

- 세 계층의 역할이 중복 없이 설명되어야 한다.
- Kanban을 lifecycle truth로 설명해야 한다.
- GitHub를 증거·품질 게이트로 설명해야 한다.

### 과제 2. 메시지 변환

다음 문장을 공개 메시지 규약에 맞게 다시 작성한다.

- “해볼게요.”
- “이걸로 하죠.”
- “문제가 생겼어요.”
- “다음 사람이 보면 됩니다.”

각 문장을 `[PLAN]`, `[DECISION]`, `[UPDATE]`, `[HANDOFF]`로 변환한다.

완료 기준:

- raw reasoning을 포함하지 않는다.
- 다음 행동을 이해할 수 있어야 한다.
- credential이나 secret 값을 포함하지 않는다.

### 과제 3. Evidence Ladder 판독

다음 사례의 증거 수준과 부족한 증거를 작성한다.

1. Discord에 `done`만 존재한다.
2. Kanban에 `completed` 상태가 존재한다.
3. `review_requested` 이벤트가 존재한다.
4. completed reviewer run provenance가 존재한다.
5. audit trail과 GitHub 품질 게이트까지 연결되어 있다.

완료 기준:

- `review_requested`를 승인으로 처리하지 않는다.
- completed reviewer run provenance를 L2 승인과 연결한다.
- `done` 단독을 L5로 판정하지 않는다.

### 과제 4. Audit Trail 복원

다음 이벤트를 삭제하지 않고 생명주기 설명문을 작성한다.

- `blocked`
- `timeout`
- `gave_up`
- `reclaim`
- `retry`
- `completed`

완료 기준:

- 실패 이력을 성공 서사로 덮지 않는다.
- 각 이벤트가 다음 상태와 어떻게 연결되는지 설명한다.
- 최종 상태와 전체 이력을 함께 제시한다.

### 과제 5. Fixture 타임라인 주석

demo-lecture의 실제 순서에 강의용 주석을 붙인다.

- seq0 `evidence_accept`
- seq1 `PLAN`
- seq2 `DECISION`
- seq3 `blocked`
- seq4 `unblocked`
- seq5 `completed`
- seq6 `review_requested`
- seq7 `changes_requested`
- seq8 `spawned`
- seq9–58 `heartbeat`
- seq59–62 `completed`

완료 기준:

- sequence 순서를 변경하지 않는다.
- 실제 fixture와 이상적 계약 시나리오를 구분한다.
- `completed`, `review_requested`, `changes_requested`를 각각 별도로 해석한다.

### 과제 6. 성능 보고서 교정

다음 두 범주를 분리하여 보고서를 작성한다.

- paced 1x: 250ms tick, 약 4 events/s
- unpaced: P15 ≥ 60 events/s
- P15a: 472286.8 events/s
- P15b: 27571.9 events/s

완료 기준:

- paced와 unpaced를 동일 조건으로 비교하지 않는다.
- P15a와 P15b를 unpaced 실측값으로 명시한다.
- 약 4 events/s를 강의용 재생 속도로 설명한다.

### 과제 7. 화면 검증

다음 환경을 각각 확인하고 발견 사항을 기록한다.

- desktop
- 390px
- hostile markup
- console error

완료 기준:

- provenance와 sequence 정보의 가독성을 확인한다.
- 레이아웃 겹침과 잘림을 확인한다.
- hostile markup이 UI 구조를 깨뜨리지 않는지 확인한다.
- 콘솔 오류 여부를 기록한다.

---

## 15. 강의 시 자주 발생하는 오해

### 오해 1. `completed`는 항상 최종 승인이다

`completed`가 어떤 run의 완료인지 확인해야 한다. 구현 run 완료와 reviewer run 완료는 같은 의미가 아니다.

### 오해 2. `review_requested`가 있으면 리뷰가 끝났다

`review_requested`는 요청 상태다. 승인은 completed reviewer run provenance로 확인한다.

### 오해 3. `done`은 가장 높은 증거다

`done`은 자연어 또는 상태 주장일 수 있다. 단독으로는 L5가 아니다.

### 오해 4. 실패 이력은 최종 화면에서 제거해도 된다

`timeout`, `gave_up`, `reclaim`, `blocked`, `retry`는 생명주기의 일부다. 이를 삭제하면 audit trail이 훼손된다.

### 오해 5. Fixture 순서는 이상적인 워크플로다

fixture는 실제 재생 데이터다. 실제 관측 순서와 이상적인 계약 시나리오는 별도로 설명해야 한다.

### 오해 6. 약 4 events/s는 낮은 unpaced 성능이다

약 4 events/s는 paced 1x의 250ms tick에서 나온 의도된 재생 속도다. unpaced P15 처리량과 비교하지 않는다.

### 오해 7. 데모 화면에 보이면 외부 증거도 생성된 것이다

화면의 fixture와 외부 스크린샷 또는 GitHub 증거는 별개다. 생성하지 않은 증거를 생성했다고 표현하지 않는다.

---

## 16. 한계와 증거 범위

이 강의 자료의 증거 범위는 다음과 같다.

- 스크린샷은 생성하지 않았다.
- GitHub 증거는 생성하지 않았다.
- 따라서 생성되지 않은 스크린샷이나 GitHub 기록을 검증 증거로 주장해서는 안 된다.
- 외부 screenshot은 `/tmp/notolab-cockpit-evidence`에서 매 실행 재생성된다.
- `/tmp/notolab-cockpit-evidence`의 외부 screenshot은 실행 간 영구 보존을 전제로 하지 않는다.
- 이전 실행의 screenshot이 다음 실행에서도 동일하게 존재한다고 가정하지 않는다.
- 데모 전에는 해당 실행에서 재생성된 결과인지 확인해야 한다.
- 실제 fixture의 수량과 이벤트 순서는 검증된 범위 안에서만 설명한다.
- fixture에서 관측되지 않은 이벤트나 provenance를 임의로 보충하지 않는다.
- credential, secret, 인증 토큰 및 기타 비밀 값은 강의 자료, 화면, 로그, 예시에 절대 포함하지 않는다.

---

## 17. 강의 마무리 요약

Teaching Cockpit을 사용할 때는 다음 다섯 문장을 기억한다.

1. Kanban은 작업 생명주기의 진실을 읽는 read-only 관제실이다.
2. Discord는 raw reasoning이 아니라 계획, 결정, 업데이트, 인수인계를 공개하는 대화 무대다.
3. GitHub는 완료 주장을 검증하는 증거 저장소이자 품질 게이트다.
4. `review_requested`는 승인이 아니며, completed reviewer run provenance로 L2 승인을 판단한다.
5. `done` 단독은 L5가 아니고, 실패와 재시도 이력을 포함한 전체 audit trail을 보존해야 한다.
