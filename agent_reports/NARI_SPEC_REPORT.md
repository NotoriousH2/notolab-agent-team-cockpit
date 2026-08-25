# Nari Spec Report — t_07ce2c58 (Teaching Cockpit 계약 정의)

- 작성: Nari Spec Critic <nari@notolab.local>
- 작업 공간: /home/notorioush2/notolab-agent-team-cockpit (branch `main`)
- run 4 baseline: HEAD `b10d187cb1e936d8930ccdc4afa0b55891c7f018` (run 2 커밋), 작성 전 `git status --porcelain` = empty (clean) 확인
- 범위: 스펙 단계 산출물 4건만 수정. 구현 코드 0, Hermes core/번들 플러그인 0 수정.

## 1. 이번 라운드 목적 (coco review round 1 corrections 5건 1:1 반영)

| # | Coco 지적 | 반영 위치 | 반영 내용 |
|---|---|---|---|
| C1 | `review_requested`만으론 L2 독립 리뷰 승인 불가 | SPEC §9 L2 행 + **신규 §9.1**, PROTOCOL §3 매핑 표+주석, §7 테스트 | canonical 판정식 `L2_approved(run) := outcome=completed AND profile=bori AND (metadata.approval=manual OR metadata.source_status=review)`. 이벤트는 과정 신호로만 취급, `review_approved` 매핑/티어(tier 2), L5 의존, 양성 3/음성 3 + 매핑 1 테스트 확정 |
| C2 | run 종료 후보의 source_order/raw_id 미정의 → 결정론 공백 | PROTOCOL §2 정렬 키, §4-4, §7 | run 종료 후보 = `(ended_at, source_order=2, raw_id=task_runs.id)`. event=0/comment=1/run_end=2 상수, 소스 간 동일 ts는 source_order가, 동일 run 내는 run id 오름차순. 충돌 테스트 2종(`test_sort_key_collisions`) 확정 |
| C3 | XSS 계약 충돌(태그 제거 vs 문자 그대로) | SPEC S1, E4, PROTOCOL §5 | 단일 계약 확정: scrub은 제어 문자 치환+시크릿 마스킹만 수행하고 마크업 문자열은 **원문 보존**, 렌더 안전성은 React 텍스트 노드 escaping에 위임. S1/E4/PROTOCOL §5가 동일한 계약(assertion 일치)으로 재작성 |
| C4 | S4의 "500자 이상"만 금지 → 짧은 시크릿 누락 | SPEC S4 | (a) 주입된 sentinel 시크릿 원문 부분 문자열이 어떤 응답(모든 GET JSON + WS)에 1회라도 등장하면 **길이 무관 hard fail**, (b) 민감 키(`password/secret/api_key/api-key/token/private_token/authorization`) 재귀적 `<masked>` 규칙(대소문자 무시, 중첩 dict/list), (c) 세션 토큰 0건. 테스트 fixture는 64자/8자/24자 3종 |
| C5 | P12가 "1×=250ms 틱"이라면서 ≥60 events/s 게이트 — 모순 | PERF §2 P12/P14 + paced/unpaced 분리 문단, SPEC §15 요약 | 1×/2×/4× paced 재생(250ms 틱, 정의상 ~4 seq/s)은 UX 페이스로 처리량 게이트에서 분리. P12 = unpaced Python `build_conversation` 단일 호출 p95 ≤ 200ms(D3, 반복 5회), 신규 P14 = unpaced D3 풀 렌더 p95 ≤ 3s. SPEC §15의 "≥60 events/s" 문구 제거 |

## 2. 산출물 (이번 커밋에 정확히 4파일, 전부 수정)

| 파일 | 내용 | 크기(바이트) |
|---|---|---|
| `SPEC.md` | 플러그인 레이아웃·인증 API·데이터 모델·상태 기계·증거 계층(+§9.1 L2 판정식)·휴먼 컨트롤·접근성·보안 하드페일 S1~S7·테스트+E2E·install/uninstall·성능 인용·검증 명령·allowlist·R1~R14 | 41,567 |
| `TEACHING_EVENT_PROTOCOL.md` | ConversationEvent 스키마(정렬 키 3원수 확정)·매핑 표 22행(review_approved 포함)·구성 알고리즘(중복 금지)·텍스트 정규화·결정론 예시·테스트 계약 | 9,804 |
| `PERFORMANCE_CONTRACT.md` | D1/D2/D3 데이터셋+kind 분포, P1~P14 임계(paced/unpaced 분리), p95 방법, 정확 명령 | 6,521 |
| `agent_reports/NARI_SPEC_REPORT.md` | 본 문서 | (작성 시점) |

## 3. Read-back 검증 (run 4, 주장 → 증거 매핑)

PASS 표기는 read-back/스캔 결과를 실제로 관찰한 항목에만 부여한다.

- [x] **V1** 산출물 4건 비어 있지 않음 — `os.path.getsize` 재측정: SPEC 41567 / PROTOCOL 9804 / PERF 6521 / REPORT 이 파일.
- [x] **V2** C1 반영 증거 — SPEC §9 L2 행에 "§9.1 판정식" 인용, SPEC §9.1 섹션 존재(양성 3/음성 3/매핑 1 테스트), PROTOCOL §3에 `review_approved` 매핑 행 + "L2 승인 이벤트" 주석 + kind 결정 순서(1)~(3), §7 테스트 계약 L2 판정식 5케이스. `grep -c review_approved PROTOCOL` = 4.
- [x] **V3** C2 반영 증거 — PROTOCOL §2/§4에 `(created_at/ended_at, 0|1|2, task_events.id|task_comments.id|task_runs.id)` 3원수 정렬, run id 충돌·동일 ts run 2건 tie-break, §7 `test_sort_key_collisions` (a)(b) 두 케이스.
- [x] **V4** C3 반영 증거 — PROTOCOL §5-4 "HTML 태그를 제거하지 않는다" + SPEC S1 "원문 보존 … React escaping 위임" + E4 "API가 반환한 scrubbed 문자열과 byte-동일" 3지점 계약 일치(거꾸로 방향의 문구 0건 — `HTML 태그 전체 제거` 패턴 grep 0건).
- [x] **V5** C4 반영 증거 — SPEC S4에 "길이 무관 즉시 hard fail" + 재귀 마스킹 규칙 + 64/8/24자 fixture, 구 "500자 이상" 문구 grep 0건.
- [x] **V6** C5 반영 증거 — PERF §2 P12(p95 ≤ 200ms unpaced)/P14(p95 ≤ 3s) + "Paced/unpaced 분리 (확정)" 문단, SPEC §15 요약에 P12/P14 인용, "60 events/s" grep = 4파일 0건.
- [x] **V7** 교차참조 정합 — SPEC §9 L5 "L2 승인" → §9.1, PROTOCOL §3 "SPEC §9.1" 인용, PERF "SPEC §7.2" 인용, SPEC §15 "PERF §2" 인용 모두 방향 일치.
- [x] **V8** leftover 스캔 — 비한자/외래어(讲解/口令/avanzar 등) grep 3파일 = 0건, "60 events/s"/"500자 이상"/"HTML 태그 전체 제거" = 0건.
- [x] **V9** `git diff --check` 커밋 전 exit 0 확인.
- [x] **V10** 범위 정합 — worktree 변경 파일 3건(SPEC/PROTOCOL/PERF) + 본 REPORT만, `git status --porcelain` = M 4파일 외 0.
- [x] **V11** 구현 금지 준수 — dashboard/·tests/·scripts/ 생성 0, Hermes core/번들 플러그인 0 수정.

## 4. 리스크 (구현/리뷰 단계 감시)

- T1~T5 (SPEC §21) 그대로. 추가: L2 판정식은 run metadata의 `source_status`/`approval` 키가 커널 parked-approval 합성 metadata 형식(`{source_status: review, approval: manual}`)과 문자열 일치 전제 — 구현 시 실제 커널 run.metadata 키를 fixture로 고정.
- unpaced P12/P14는 paced UX와 무관 — 1× 재생이 느려 보여도 게이트와 무관(§7.2 결정론 우선).
- S4(a)의 sentinel 스캔은 테스트가 주입한 시크릿값을 응답 JSON+WS 프레임 전량에서 부분 문자열 매칭 — 런타임 성능 영향 없음(테스트 한정).

## 5. 다음 단계 (Coco round 2 리뷰)

- `t_294c9e0b` (Kongyi 구현)은 §19 allowlist 외 파일 금지 — allowlist는 이번 라운드 미변경.
- 수락: Bori 독립 리뷰 → Coco final acceptance (A1~A12, SPEC §18).
