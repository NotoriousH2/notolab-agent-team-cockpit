# Nari Spec Report — t_c7ffaa65 (Coco round-2 findings 반영: C1 판정식, C5 P15 게이트 복원, R3 커밋)

- 작성: Nari Spec Critic <nari@notolab.local>
- 작업 공간: /home/notorioush2/notolab-agent-team-cockpit (branch `main`)
- run 5 baseline: round-1 커밋 `9871db109187aa800abb096a26b1a6ee44ba81f0` ("spec: rework L2 predicate, run ordering, XSS/secret contracts, P12 paced/unpaced split (coco review round 1)")
- R3 계약 커밋 SHA (3 계약파일, 커밋 직후 `git rev-parse HEAD` 실측 40자 전체): 5409ba10be94b7acd9d31e973a6b2189dbd7dac2
  - 본 리포트는 위 커밋 직후의 follow-up 커밋에 포함된다(자기 SHA는 파일 내 기입이 불가능 — 커널 git 한계). 검증: `git show <위 SHA>` = SPEC/PROTOCOL/PERF 3파일 수정만, 최종 HEAD = 본 리포트 커밋.
- 범위: 스펙 단계 산출물 4건만 수정 (SPEC.md, TEACHING_EVENT_PROTOCOL.md, PERFORMANCE_CONTRACT.md, 본 리포트). 구현 코드 0, Hermes core/번들 플러그인 0 수정.

## 1. 목적

Coco round-2 findings(수정 3건)를 1:1 반영한다: **C1** L2 승인 판정식을 kernel 실측 근거에 기반한 **프로파일 비의존** 판정식으로 교정, **C5** unpaced 처리량 게이트 **≥ 60 events/s** 복원, **R3** 검증 가능한 SHA를 가진 새 커밋으로 산출물 확정.

## 2. 반영 (Coco 지적 → 반영 위치 1:1)

| # | Coco 지적 | 반영 위치 | 반영 내용 |
|---|---|---|---|
| C1 | round-1 판정식 `profile == "bori"` 하드코딩 + task_runs.metadata 단독 의존 — kernel의 실제 provenance 기록 방식과 불일치 | SPEC §9 L2 행, §9.1, §9 L5 행, §17 R9, §19 allowlist; PROTOCOL §3 매핑 주석, §7 테스트 | canonical 판정식 교체: `L2_approved(run) := run.outcome=="completed" AND (review_claimed(run) OR parked_manual_approval(run))`. `review_claimed` = `task_events(kind='claimed', run_id=run.id)` payload의 `source_status=="review"` (kernel `claim_review_task`, kanban_db.py L4821-4825 실측). `parked_manual_approval`만 run.metadata `{source_status:"review", approval:"manual"}`. `profile` 비교 0건 — reviewer는 어떤 프로필, `run.profile`은 표시 전용. 근거 문단 + 양성2/음성6/매핑2 = 10케이스 테스트 목록 (SPEC §9.1) |
| C5 | "P12 p95 ≤ 200ms"만 남기고 ≥60 events/s 처리량 게이트가 사라짐 (1× paced ~4 events/s와 혼동) | PERF §2 P12/P14/P15 행, paced/unpaged 분리 문단, SPEC §15 요약 | **P15 = unpaced 처리량 게이트 ≥ 60 events/s** 복원. 서브게이트 2종: P15a(매핑, run_bench), P15b(렌더, Playwright) — 각각 `rate = N_out/(t_end−t_start)`, warmup 1 + 반복 5, **min(5회) ≥ 60**. N_out 결정론 불변식(49,600 ≤ N_out ≤ 52,500, 픽스처 `expected_conversation.json` 길이 == run_bench N_out assert, 불일치 = FAIL). P12(p95 ≤ 200ms)/P14(p95 ≤ 3s)는 레이턴시 상한으로 병존. SPEC §15 요약에 P15 인용 복원 |
| R3 | dirty worktree 방치(미커밋) — 검증 불가 | git | 본 커밋 생성. SHA는 §0의 `git rev-parse HEAD` 문자 그대로, 커밋 후 read-back으로 검증 |

부수 정정 (검출 즉시 반영):
- SPEC §9.1 테스트 카운트 "최소 11케이스" → **최소 10케이스** (열거 P1,P2,N1~N6,M1,M2 = 10과 1:1, 과대 표기 제거).
- PROTOCOL §7의 stale L2 테스트 목록(round-1의 bori 고정 5케이스 잔존) → SPEC §9.1의 10케이스와 1:1로 동기화.
- 외부 병렬 편집 충돌: PERF §2에 P15 행 2건 중복(본 run의 복원행 + 외부 삽입행) → 1행으로 병합 (더 엄격한 min(5회) 게이트 + 정확 타이밍/N_out 불변식 채택).

## 3. Read-back 검증 (run 5 — 모든 항목 관찰한 실측 grep/read-back)

| # | 검증 | 증거 (실측) |
|---|---|---|
| V1 | C1 판정식 존재·프로파일 비의존 | SPEC §9.1 (L273-310): `L2_approved`, `review_claimed`, `parked_manual_approval` 정의 + kanban_db.py L4821-4825 근거 문단. `grep 'profile == "bori"'` = SPEC/PROTOCOL/PERF 3파일 합산 **0건**. `grep 'review_claimed'` SPEC = 2(정의+판정식 본체) |
| V2 | C1 L2/L5/allowlist/R9 일관 | SPEC L264(L2 행 "프로파일 비의존" 인용), L267(L5 = done + §9.1 run ≥1 + accept; "done 단독은 절대 L5가 아님"), L506(allowlist: L2 승인 주체=§9.1 비의존, 수락=coco만), L520(R9 행). `grep '9\.1'` SPEC=7, PROTOCOL=5 |
| V3 | C1 테스트 1:1 | SPEC §9.1 열거 10케이스(양성 P1=bori가 **아닌** 리뷰어 coco + run-linked claimed 이벤트, P2 parked, N1~N6, M1~M2) — `\(양성 P[12]\)|\(음성 N[1-6]\)|\(매핑 M[12]\)` 카운트 SPEC=**10**, PROTOCOL §7=**10** (1:1 일치) |
| V4 | C5 P15 복원 | PERF L61: P15 행 1건 — "min(5회 반복) ≥ 60 events/s (P15a·P15b 각각)", N_out 불변식 49,600≤N_out≤52,500 + assert. PERF '60 events/s' = 3건(P15 행·분리 문단), SPEC §15 요약 1건(P15 인용). P12 p95≤200ms(L58), P14 p95≤3s(L60) 병존 |
| V5 | 산출물 무결성 | 크기(바이트): SPEC 43,952 / PROTOCOL 10,389 / PERF 8,554 / REPORT = 본 커밋 시점. `git diff --check` exit 0. CJK(한자) 스캔 3파일 = 0건 |
| V6 | 범위 정합 | `git status --porcelain` = M 3계약파일 + M REPORT 외 0. dashboard/·tests/·benchmarks/·scripts/ 생성 0, Hermes core/번들 플러그인 0 수정 |
| V7 | 커밋 SHA 검증 (R3) | 계약 커밋(3파일) 생성 직후 `git rev-parse HEAD` 실측 40자 SHA를 §0에 문자 그대로 기입, `git show <SHA>`로 3계약파일 diff만 포함됨 확인. 최종 HEAD = 리포트 follow-up 커밋 |

## 4. 리스크 / 한계 (구현·리뷰 단계 감시)

- **N_out 상한 M_run**: run 종료 후보 2,500 중 run_id가 실제 task_runs 행과 대응하는 outcome 이벤트(M_run, 0≤M_run≤2,500)만큼 이벤트 후보에서 중복 억제 → N_out=52,500−M_run ∈ [49,600, 52,500]. 정확 값은 커밋된 D3 픽스처 `expected_conversation.json` 길이가 canonical이며, `run_bench.py`가 매 실행 assert(불일치=결정론 깨짐=FAIL). 구현 시 `build_fixtures.py`가 이 불변식을 고정.
- L2 판정식은 `task_events`의 `payload` JSON에 `source_status` 키가 실재함을 전제 (kernel L4821-4825 실측 근거; 구현 fixture로 재고정).
- P15b는 virtualized feed에서 DOM settle(MutationObserver 250ms 무변화) 기준 — settle 판정 구현이 rate에 영향을 주므로 e2e에서 P14와 같은 시크 조작 재사용.
- T1~T5 (SPEC §21) 유지. allowlist(§19)는 이번 라운드 미변경 — 구현 태스크 `t_294c9e0b`은 allowlist 외 파일 생성 금지.

## 5. QA 체크리스트 (독립 검증자용)

- [ ] SPEC §9.1 판정식 3개식(`L2_approved`/`review_claimed`/`parked_manual_approval`)이 §9 L2·L5 행, §17 R9, §19 allowlist, PROTOCOL §3·§7과 문자 계약이 일치하는가 (profile 비교 0건)
- [ ] `grep -c 'profile == "bori"'` 3계약파일 = 0인가
- [ ] PERF P15가 정확히 1행인가, min(5회) ≥ 60 events/s + P15a/P15b 타이밍(t_start/t_end) + N_out 불변식(49,600~52,500) + assert 문구가 모두 있는가
- [ ] SPEC §15 요약이 P15 ≥ 60 events/s를 인용하고 P12/P14 레이턴시와 병존하는가
- [ ] SPEC §9.1 테스트 열거 10케이스 == PROTOCOL §7 열거 10케이스 (1:1, bori 고정 표현 0건)인가
- [ ] `git diff --check` exit 0, `git status --porcelain` = 4 M파일(3계약+REPORT) 외 0인가
- [ ] 커밋 SHA가 리포트 §0와 `git rev-parse HEAD`와 일치하는가
