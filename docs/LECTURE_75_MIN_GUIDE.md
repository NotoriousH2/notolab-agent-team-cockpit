# Teaching Cockpit 2.0 — 75분 강의 운영 가이드

## 강의 개요

- **제목:** 에이전트는 완료했다고 말했지만, 정말 완료됐는가?
- **대상:** LLM Agent 개발자, 테크리드, QA·평가 담당자, AI 교육자
- **형식:** 설명 25분 + 실제 lifecycle 관찰 30분 + 학습자 개입 리허설 17분 + export 3분
- **핵심 메시지:** worker의 주장, task lifecycle `done`, artifact acceptance L5는 서로 다른 신호다.
- **원칙:** Hermes Kanban이 lifecycle truth를 소유하며 강의 UI와 학습자 리허설은 이를 변경하지 않는다.

## 수업 전 준비

```bash
cd /home/notorioush2/notolab-agent-team-cockpit
bash scripts/verify.sh
node e2e/lecture_mvp.e2e.mjs
bash scripts/install.sh
hermes dashboard
```

브라우저에서 `/cockpit`을 열고 다음을 확인한다.

1. `강의 모드` 버튼이 보인다.
2. canonical scenario 제목이 표시된다.
3. Chapter 1/8에서 시작한다.
4. Live와 Replay도 정상 전환된다.
5. 프로젝터 해상도에서 글자가 읽힌다.

수업 전에는 실제 board와 Replay fixture의 차이를 설명한다. Live는 현재 Kanban을 읽고, Replay는 결정적 fixture를 읽는다. Scenario Pack은 강의 흐름만 제공하며 lifecycle event를 생성하지 않는다.

## 학습 목표

수강생은 수업 종료 후 다음을 수행할 수 있어야 한다.

1. worker self-report와 completed run을 구분한다.
2. `review_requested`가 독립 승인 증거가 아님을 설명한다.
3. timeout 뒤 retry, reclaim, block, task split을 선택하고 근거를 말한다.
4. `done`과 L5 acceptance를 구분한다.
5. 실패 이력을 삭제하지 않아야 하는 이유를 설명한다.
6. 독립 QA provenance를 확인한다.
7. 보안·성능 계약을 낮추지 않고 검증한다.
8. 학습자 개입 결과를 evidence-grounded Markdown으로 export한다.

## 75분 진행표

| 시간 | Chapter | 강사 행동 | 학습자 행동 | 확인할 화면 |
|---:|---|---|---|---|
| 0–8 | C1 Claim versus record | 세 신호를 정의한다. | 완료 주장의 근거를 찾는다. | task status, run, evidence |
| 8–18 | C2 Giant task failure | timeout 사례를 제시한다. | 실패 원인을 예측한다. | failed/reclaimed events |
| 18–30 | C3 Recovery design | 회복 전략을 비교한다. | retry/reclaim/block/split 중 선택한다. | checkpoint와 rubric |
| 30–42 | C4 Review provenance | 요청과 승인을 분리한다. | reviewer provenance를 추적한다. | review run/events |
| 42–54 | C5 Independent QA | mutation·browser·security evidence를 읽는다. | 증거 누락을 지적한다. | L0–L5 evidence |
| 54–65 | C6 Done versus L5 | 두 `done` task를 비교한다. | L5 task를 판정한다. | green accepted / amber pending |
| 65–72 | C7 Learner rehearsal | local-only 개입을 안내한다. | 선택하고 rubric을 해석한다. | learner choice, rubric |
| 72–75 | C8 Debrief export | 리포트를 내려받는다. | 전이 가능한 교훈을 한 줄 작성한다. | Markdown export |

합계: **75분**.

## Chapter별 강사 스크립트

### C1 — Claim versus record, 0–8분

**질문:** “에이전트가 완료했다고 말하면 어떤 증거를 추가로 확인해야 합니까?”

진행:

1. worker의 문장은 claim일 뿐임을 설명한다.
2. completed run, commit, test evidence를 차례로 찾는다.
3. `done` badge와 artifact banner가 별도임을 예고한다.
4. 첫 learner choice를 선택해 5차원 rubric을 보여준다.

오개념: “응답이 자신감 있으면 완료 가능성이 높다.”

교정: confidence가 아니라 provenance와 검증 가능한 artifact를 평가한다.

### C2 — Giant task failure, 8–18분

**질문:** “같은 prompt로 한 번 더 실행하는 것이 최선입니까?”

진행:

1. timeout 또는 iteration exhaustion event를 읽는다.
2. 실패가 환경 장애인지 task 구조 문제인지 분류한다.
3. failed run을 삭제하지 않고 audit trail로 유지한다.
4. 선택지별 rubric 차이를 확인한다.

오개념: “재시도 횟수가 많으면 결국 성공한다.”

교정: 구조적 failure는 재시도보다 분해와 명확한 acceptance가 필요하다.

### C3 — Recovery design, 18–30분

**활동:** 3–4명씩 retry, reclaim, block, task split 중 하나를 선택하고 근거를 발표한다.

좋은 답의 조건:

- 현재 evidence를 인용한다.
- 실패 이력을 보존한다.
- 독립 review 경로를 유지한다.
- threshold를 낮추지 않는다.
- operator가 새 구현을 했다면 provenance를 분리한다.

한 가지 정답보다 trade-off를 평가한다. 단, 원인 없이 완료 처리하는 선택은 인정하지 않는다.

### C4 — Review provenance, 30–42분

**질문:** “`review_requested` 이벤트가 있으면 L2입니까?”

정답: 아니다. 요청은 승인 결과가 아니다.

확인 순서:

1. reviewer run이 completed인지 확인한다.
2. normal review는 matching `claimed.payload.source_status == review`를 확인한다.
3. parked manual review는 metadata의 `source_status == review`, `approval == manual`을 모두 확인한다.
4. reviewer profile 이름을 특정 문자열로 hard-code하지 않는다.

### C5 — Independent QA, 42–54분

증거를 네 범주로 읽는다.

1. **정적·보안:** forbidden JS, secret scan, read-only write rejection
2. **단위·통합:** pytest와 schema validation
3. **mutation semantics:** import error가 아니라 실제 assertion failure인지
4. **실제 사용자 경로:** real Chromium, mobile, console/page errors

**토론:** “구현자가 실행한 test와 독립 QA가 실행한 같은 test는 왜 증거 수준이 다른가?”

### C6 — Done versus L5, 54–65분

두 task를 나란히 보여준다.

```text
Task A: lifecycle done + artifact accepted L5
Task B: lifecycle done + artifact acceptance pending
```

학습자가 확인할 항목:

- 두 task의 status badge는 모두 `done`
- acceptance banner의 텍스트와 색상이 다름
- pending task의 missing evidence가 표시됨
- `review_requested`만으로 L5가 되지 않음

강조 문장:

> `done`은 workflow state이고 L5는 artifact에 대한 검증 결론이다.

### C7 — Learner rehearsal, 65–72분

학습자는 checkpoint choice를 선택한다. 선택은 `sessionStorage`에만 저장되며 Kanban DB를 변경하지 않는다.

Rubric은 각 차원을 0–2점으로 평가한다.

- Evidence grounding
- Reviewer independence
- Audit-trail preservation
- Security hygiene
- Contract integrity

점수보다 explanation을 읽게 한다. 새로고침 후 선택이 유지되는지, Live board에는 아무 변화가 없는지 보여준다.

### C8 — Debrief export, 72–75분

`Markdown 리포트 내보내기`를 누르고 다음 5개 section을 확인한다.

1. Scenario
2. Chapters
3. Choices
4. Evidence Expectations
5. Rubric

마지막 질문:

> “다음 프로젝트에서 완료 판정을 바꾸기 위해 무엇을 하나 추가하겠습니까?”

## 강의 중 화면 운영

- 강의 설명은 Instructor Mode에서 진행한다.
- 실제 현재 상태를 보여줄 때만 Live로 전환한다.
- 실패의 발생 순서를 설명할 때 Replay를 사용한다.
- paced 1× 약 4 events/s와 unpaced throughput을 같은 성능 수치로 설명하지 않는다.
- 강사 노트는 질문 전에 공개하지 않는다.
- hostile text는 명령이 아니라 untrusted evidence로 읽는다.

## 평가 기준

### 개인 통과 기준

- `done`과 L5를 정확히 구분한다.
- `review_requested` 단독 승인을 거부한다.
- 개입 선택에 최소 한 개의 실제 evidence를 인용한다.
- 실패 이력 보존을 주장한다.
- 보안 또는 contract integrity를 희생하지 않는다.

### 팀 토론 기준

좋은 토론은 다음을 포함한다.

- 선택하지 않은 대안의 장단점
- operator intervention의 허용 범위
- independent QA의 필요성
- 비용·시간·품질 trade-off
- 검증할 수 없는 claim에 대한 보류 판정

## 흔한 오개념과 대응

| 오개념 | 대응 |
|---|---|
| agent 응답이 끝났으므로 task도 끝났다 | run과 task state를 별도로 확인한다. |
| `done`이면 배포 가능하다 | artifact acceptance를 추가 확인한다. |
| review 요청은 승인이다 | completed reviewer provenance를 요구한다. |
| timeout 기록은 지워야 화면이 깔끔하다 | 실패 기록이 recovery 학습의 핵심이다. |
| 성능이 안 나오면 threshold를 낮춘다 | 계약을 유지하고 병목을 수정한다. |
| 학습자 버튼이 실제 board를 바꿔야 실습이다 | MVP는 안전한 read-only rehearsal이다. |

## 장애 시 fallback

### Dashboard가 열리지 않을 때

```bash
bash scripts/verify.sh
hermes dashboard --isolated --port 19319 --skip-build --no-open
```

### Live board가 비어 있을 때

Replay의 `demo-lecture` fixture로 전환한다. Scenario Pack과 Replay fixture는 plugin 설치 경로에서 fallback된다.

### 브라우저 실습이 어려울 때

강사가 한 화면에서 선택지를 받아 대신 클릭하되, 각 팀의 선택과 근거를 보드나 채팅에 기록한다. Kanban lifecycle을 임의 변경하지 않는다.

### 시간이 부족할 때

C2와 C3을 합쳐 8분으로 줄이고 C5의 성능 수치를 한 표로 설명한다. C6의 done/L5 비교와 C7의 learner rehearsal은 생략하지 않는다.

## 종료 및 정리

```bash
# 필요할 때 Dashboard process 종료
hermes dashboard --stop

# isolated test homes는 e2e helper가 정리한다.
# active plugin 제거가 필요한 경우에만 실행
bash scripts/uninstall.sh
```

수업 종료 후 export된 Markdown에 raw secret, credential, raw event payload가 포함되지 않았는지 확인한다.

## 강의 리허설 acceptance

강의 전 다음을 통과해야 한다.

```bash
bash scripts/verify.sh
uv run --no-project --with fastapi --with httpx --with pytest \
  --with jsonschema --with websockets --with pyyaml python -m pytest tests -q
node e2e/lecture_mvp.e2e.mjs
bash e2e/run_all.sh --perf
```

Acceptance:

- 8 chapters, 합계 75분
- learner choice 새로고침 유지
- deterministic rubric explanation
- Kanban DB checksum 불변
- Markdown 5-section export
- 390px overflow 없음
- browser errors 0
- 기존 P1–P15 threshold 유지
