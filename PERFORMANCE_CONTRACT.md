# Performance Contract — NotoLAB Agent Team Cockpit v1

- 소유자: Nari (Spec Critic). 이 문서가 성능 계약의 canonical이다. `SPEC.md` §15는 이 문서의 요약만 인용한다.
- 강제: `benchmarks/build_fixtures.py` + `benchmarks/run_bench.py`. 임계 초과 = 검증 게이트 실패 (exit 1) = A8 미달성 (Bori/Coco 수락 불가).
- 측정 환경 가정: 로컬 WSL 머신, loopback(127.0.0.1)만, headless. 벤치마크는 **임시 HERMES_HOME**으로 격리된 보드 DB + `uvicorn`(127.0.0.1:PORT)를 스스로 띄운다. 실제 `~/.hermes`는 절대 건드리지 않는다 (SPEC §19 금지 경로).

## 1. 데이터셋 (결정론, 커밋된 픽스처)

- 생성: `benchmarks/build_fixtures.py` **단독** 생성. 시드 고정 `SEED=20260826`, 생성 결과 `dashboard/fixtures/perf-d1.json`, `perf-d2.json`, `perf-d3.json`을 **git 커밋**. 수동 수정 금지 (수정 = 리뷰 FAIL).
- 모든 데이터셋은 단일 보드 `perf` (슬러그 고정). ID 체계: task `t_p{NNNN}`, run id, comment id, event id는 시드된 난수 대신 **연속 배정** (정렬 가능해야 결정론 검증이 성립).
- 텍스트 생성: title 20~80자, comment body 50~500자 (한국어 + 기술어), run summary 0~2000자, `metadata` JSON (`tests_run`, `changed_files`, `commit`=40자 hex 또는 누락 30%) — 모두 시드 PRNG 고정.
- 시간: 생성 기준 `t0=1750000000`, 각 레코드 `created_at`은 t0부터 **모노토닉 증가** (증분 1~3600s, 시드 고정). run `ended_at` ≥ `started_at` 보장.
- 태스크 상태 분포(D2 기준, D1=÷10, D3=×10): triage 10 / todo 20 / scheduled 10 / ready 30 / running 30 / blocked 30 / review 30 / done 30 / archived 10 = 200. assignee는 5 프로파일(`coco,nari,kongyi,bori,dori`)을 task id 순서로 라운드 로빈.

### 1.1 이벤트/댓글/런 수 (고정)

| 데이터셋 | tasks | comments | runs | events |
|---|---|---|---|---|
| D1 | 20 | 40 | 25 | 500 |
| D2 | 200 | 400 | 250 | 5,000 |
| D3 | 2,000 | 4,000 | 2,500 | 50,000 |

D2 이벤트 kind 분포 (D1=각 ÷10, D3=각 ×10, 합계 정확히 일치해야 함):

| kind | D2 | kind | D2 |
|---|---|---|---|
| heartbeat | 3,500 | scheduled | 20 |
| commented | 400 | timed_out | 20 |
| created | 200 | crashed | 10 |
| claimed | 200 | gave_up | 10 |
| spawned | 200 | archived | 10 |
| completed | 250 | blocked | 60 |
| review_requested | 40 | unblocked | 50 |
| changes_requested | 20 | reclaimed | 10 |
| — | — | **합계** | **5,000** |

### 1.2 demo-lecture 픽스처 (리플레이, §SPEC 7.3)

- `dashboard/fixtures/demo-lecture.json`: 태스크 5 (Nari spec → Kongyi impl → Bori review → Coco accept 파이프라인 + blocked→unblocked 1건 포함), 이벤트 ≤ 60, 댓글 ≤ 20, run 5. 시나리오 순서: `[PLAN]` → `created/assigned` → `[DECISION]` → run → `review_requested` → `changes_requested` → 재run → `review_requested` → `evidence:accept` → `done`. `created_at_max` 필드 필수.

## 2. 지표와 임계값 (gate)

측정 방법 공통: warmup 1회 후 `repeat=100`회 순차 반복, **p95 = 95퍼센타일 (선형 보간)**, wall-clock (클라이언트 측정: 요청 시작→응답 파싱 완료). 실패(에이스션/타임아웃)는 p95에서 제외하되 **실패율 1% 초과도 게이트 실패**.

| # | 지표 | 데이터셋 | 임계 (p95) | 측정 |
|---|---|---|---|---|
| P1 | `GET /board` 응답 | D2 | ≤ 150 ms | run_bench |
| P2 | `GET /board` 응답 | D3 | ≤ 500 ms | run_bench |
| P3 | `GET /board` payload (단일 응답 bytes) | D2 | ≤ 1.5 MB | run_bench |
| P4 | `GET /board` payload | D3 | ≤ 15 MB | run_bench |
| P5 | `GET /tasks/{id}` (댓글+이벤트 최다 태스크) | D2 | ≤ 100 ms | run_bench |
| P6 | `GET /tasks/{id}/conversation` (전량, `limit` 미지정=전체) | D3 | ≤ 1,000 ms, payload ≤ 10 MB | run_bench |
| P7 | `GET /replay/{fixture_id}` (demo-lecture) | — | ≤ 50 ms | run_bench |
| P8 | WS 이벤트 프레임 지연 (커밋→프레임 수신) | 라이브 픽스처(임시 DB) | ≤ 2,000 ms | run_bench (WS 클라이언트) |
| P9 | UI 초기 렌더 (탭 마운트 → 3패널 DOM 최초 페인트) | D2 | ≤ 2 s | Playwright (e2e/perf.e2e.mjs) |
| P10 | UI 초기 렌더 | D3 | ≤ 5 s | Playwright |
| P11 | 라이브 갱신 (댓글 생성 → 피드 DOM 반영) | 라이브 | ≤ 3 s | e2e E2와 동일 방법 |
| P12 | **Unpaced** ConversationEvent 매핑 레이턴시 — Python `build_conversation(events, comments, runs, tasks)` 단일 호출(전체 D3 스냅샷 → `ConversationEvent[]`, 250ms 틱/페이스 대기 **없음**) | D3 | p95 ≤ 200 ms (warmup 1 + 반복 5) | run_bench |
| P13 | 피드 DOM 동시 렌더 행 | D3 | ≤ 200 (항상) | Playwright (스크롤 후 계수) |
| P14 | **Unpaced** 리플레이 풀 렌더 레이턴시 — D3 픽스처 `t=0→T_max` 시크 일괄 적용(250ms 틱 없음, 가상화 활성), headless chromium에서 DOM settle 완료 | D3 | p95 ≤ 3 s (warmup 1 + 반복 5) | Playwright (e2e/perf.e2e.mjs) |
| P15 | **Unpaced 처리량 게이트 ≥ 60 events/s** (1× paced 재생과 분리) — 1× 재생은 250ms 틱당 seq +1로 정의상 ~4 events/s를 출력하는 UX 페이스이며(P12/P14/P15와 무관, SPEC §7.2), P15는 페이스 대기 없이 측정된 순수 처리력. 두 서브게이트, 각각 **rate = N_out / (t_end − t_start)**: **P15a(매핑)** — D3 전체 스냅샷(입력: 50,000 events + 4,000 comments + 2,500 runs / 2,000 tasks)에 Python `build_conversation` 단일 호출. N_out = 반환된 `ConversationEvent` 수. t_start = 호출 직전, t_end = 반환 직후(`json.dumps` 직렬화 시간 제외). **P15b(렌더)** — 같은 N_out, t_start = D3 픽스처 JSON 파싱 완료 시점(페이지 내), t_end = `t=0→T_max` 일괄 시크(250ms 틱 없음) 후 DOM settle 완료 시점(MutationObserver 250ms 무변화). headless chromium, 가상화 활성. warmup 1회 + 반복 5회, 반복별 rate를 `results-d3.json`에 기록. **N_out 결정론 불변식**: N_out = 커밋된 D3 픽스처 `expected_conversation.json`의 길이(`build_fixtures.py`가 같은 pure 매핑으로 생성) = (이벤트 후보 50,000 − commented 4,000[§4-2a 후보 미발행] − M_run) + 댓글 후보 4,000 + run 종료 후보 2,500, 여기서 M_run = D3 outcome 계열 이벤트(kind ∈ {completed, timed_out, crashed, spawn_failed, gave_up}; D3 분포상 2,500+200+100+100=2,900) 중 **run_id가 실제 task_runs 행과 대응하는 개수**(§4-2b — 대응 run의 종료 후보만 중복 발행이 억제). 0 ≤ M_run ≤ 2,500이므로 **49,600 ≤ N_out ≤ 52,500**이며, `run_bench.py`는 매 실행 N_out == 픽스처 길이임을 assert(불일치 = 결정론 깨짐 = 즉시 FAIL) | D3 | **min(5회 반복) ≥ 60 events/s** (P15a·P15b 각각. P12/P14 레이턴시 상한과 동시 만족) | P15a: run_bench / P15b: Playwright (e2e/perf.e2e.mjs) |

- P1~P8, P12, P15a는 `run_bench.py`가 출력: 각 지표 `mean/p50/p95/max`(P15a는 반복별 rate 포함) + 임계 비교 + `PASS/FAIL`, 전체 FAIL이면 exit 1.
- P9~P11, P13, P14, P15b는 e2e (`e2e/run_all.sh` 내 perf 케이스)가 측정.
- **Paced/unpaced 분리 (확정)**: 1×/2×/4× 재생(틱=250ms, 틱당 seq +1/+2/+4 — SPEC §7.2)은 UX 페이스이며 처리량 게이트와 무관하다(1×는 정의상 ~4 seq/s 출력). P12/P14는 페이스 대기 없는 레이턴시 상한, P15는 페이스 대기 없는 처리량 하한(≥60 events/s)으로 독립 판정.
- **초과 시 동작**: exit 1 + `benchmarks/results-<dataset>.json` 기록. T4(SPEC §21)의 완화(lazy detail)를 구현하되 여전히 초과하면 Nari 재심의 (스펙 변경 커밋) — 구현자의 일방적 임계 변경 금지.

## 3. 정확 명령 (재현)

```bash
cd /home/notorioush2/notolab-agent-team-cockpit
.venv/bin/python benchmarks/build_fixtures.py --datasets d1 d2 d3
.venv/bin/python benchmarks/run_bench.py --dataset d1 --repeat 100
.venv/bin/python benchmarks/run_bench.py --dataset d2 --repeat 100
.venv/bin/python benchmarks/run_bench.py --dataset d3 --repeat 100
./e2e/run_all.sh --perf
```

## 4. 범위 밖 / 한계

- 동시 커넥션 스루풋(멀티 클라이언트) 벤치마크는 MVP 범위 밖 (단일 클라이언트 순차 측정 고정).
- GPU/브라우저 내부 렌더 프로파일링 없음. UI 지표는 DOM 페인트 기준 wall-clock.
- WSL 환경 특이점: 벤치마크 실행 환경이 다르면(다른 머신) 절대값은 달라지나 **임계는 동일** — 실패 시 해당 머신에서 재재현 후 보고.
