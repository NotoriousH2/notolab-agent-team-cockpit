# NotoLAB Teaching Cockpit

Hermes Dashboard 플러그인 기반의 교육용 멀티 에이전트 개발 콕핏입니다.
Hermes Kanban 보드를 **읽기 전용**으로 보며, 태스크·댓글·실행(run)·증거(evidence)를
대화(conversation)와 리플레이(replay) 형태로 강의 화면에 띄웁니다.

- 버전: 1.0.0
- 구현 프로필: `kongyi` (checkpoint `7d763249f94aefc84505ddd3278799b36bc57c0e`)
- 검증 보고: `agent_reports/KONGYI_IMPL_REPORT.md`

## 목적

멀티 에이전트 개발 과정을 강의·시연할 때, Kanban 보드의 실제 상태(태스크, 댓글,
실행 기록, 증거)를 브라우저에서 실시간으로 보고, 이벤트 스트림을 리플레이로
재생할 수 있게 하는 것입니다.

## Kanban truth / 읽기 전용 경계

- **Hermes Kanban SQLite가 lifecycle의 단일 진실(source of truth)입니다.**
  이 플러그인은 보드 DB를 읽기만 하며, 태스크 생성·상태 변경·완료 등
  lifecycle write를 전혀 수행하지 않습니다.
- 보드 DB 벤치마크는 상속된 `HERMES_KANBAN_DB`를 명시적으로 unset하고
  임시 DB가 정확히 해석되는지 단언합니다.
- UI는 인증된 Hermes Dashboard 세션 안에서만 동작하며, 플러그인 JS는
  dashboard session token에 직접 접근하지 않습니다.

## 기능

- **Live 뷰**: 보드/태스크/댓글/실행/증거를 FastAPI read-only API +
  WebSocket으로 실시간 갱신 (Korean UI, `dashboard/dist/index.js`)
- **Replay 뷰**: 결정적 이벤트 코퍼스를 1× paced 재생과 unpaced 렌더로 재생
- **Instructor Mode**: 75분 canonical scenario의 8개 chapter, 강사 prompt, checkpoint, hidden note를 단계별 진행
- **Learner rehearsal**: browser `sessionStorage`에만 개입 선택을 저장하고 deterministic 5차원 rubric을 표시; Kanban은 변경하지 않음
- **강의 리포트**: scenario, chapters, choices, evidence expectations, rubric의 5-section Markdown export
- **대화 뷰**: 태스크별 run·댓글·증거를 대화 형으로 구성 (D3 기준 49,600 이벤트)
- **증거 뷰**: run의 산출물/증거 표시
- **결정적 fixtures**: `dashboard/fixtures/` — demo-lecture, D1(20 태스크),
  D2(200), D3(2,000) 코퍼스로 재현 가능한 데모/성능 시나리오
- **성능 게이트**: `benchmarks/` (백엔드/매핑) + `e2e/` (실 Chromium) —
  JSON 증거를 `benchmarks/results-*.json`, `e2e/results-d3.json`에 기록

## 설치

요구 사항: `uv`, `node` (verify), `npm` (e2e `--perf`만 필요).

```bash
# 1) 저장소 준비 (이 저장소)
cd notolab-agent-team-cockpit

# 2) 설치 — $HERMES_HOME/plugins/notolab-agent-team-cockpit 에 복사하고
#    $HERMES_HOME/config.yaml 의 plugins.enabled 에 이름을 등록
bash scripts/install.sh

# 3) 설치 검증 (파일 존재, manifest, node --check, py_compile,
#    금지 패턴 스캔, CSS 선택자 .tk- 루팅 확인)
bash scripts/verify.sh
```

설치 대상: `${HERMES_HOME:-$HOME/.hermes}/plugins/notolab-agent-team-cockpit`
(기존 symlink 위에 설치하는 것을 거부합니다.)

## 대시보드 실행

Hermes Dashboard를 실행하면 `manifest.json`의 tab 설정에 따라
`/cockpit` 탭이 Kanban 탭 뒤에 나타납니다.

```bash
# Hermes Dashboard 실행 (기존 Hermes 설치 환경)
hermes dashboard
```

브라우저에서 `http://localhost:<dashboard-port>/cockpit` 접속.
데모 데이터는 `dashboard/fixtures/demo-lecture.json` 기반 시나리오를
사용합니다.

## Teaching Cockpit 2.0 강의 실행

`강의 모드`에서 canonical scenario **“에이전트는 완료했다고 말했지만, 정말 완료됐는가?”**를 선택하면 8개 chapter를 75분 순서로 진행할 수 있습니다. 학습자 선택은 browser session에만 저장되며 Hermes Kanban을 변경하지 않습니다.

- 75분 강사용 진행안: [`docs/LECTURE_75_MIN_GUIDE.md`](docs/LECTURE_75_MIN_GUIDE.md)
- Lecture MVP 계약: [`docs/LECTURE_MVP_SPEC.md`](docs/LECTURE_MVP_SPEC.md)
- Scenario Pack protocol: [`docs/SCENARIO_PACK_PROTOCOL.md`](docs/SCENARIO_PACK_PROTOCOL.md)

Focused real-browser acceptance:

```bash
node e2e/lecture_mvp.e2e.mjs
```

### Lecture MVP screenshots

| Instructor Mode — C1 | Done versus L5 — C6 |
|---|---|
| ![Instructor Mode C1](docs/assets/lecture-mvp/chapter-1-claim-vs-record.png) | ![Done versus L5 C6](docs/assets/lecture-mvp/chapter-6-done-vs-l5.png) |

| Learner rehearsal — C7 | Debrief export — C8 |
|---|---|
| ![Learner rehearsal C7](docs/assets/lecture-mvp/chapter-7-learner-rehearsal.png) | ![Debrief export C8](docs/assets/lecture-mvp/chapter-8-debrief-export.png) |

<p align="center">
  <img src="docs/assets/lecture-mvp/learner-mobile-390.png" alt="390px learner mobile view" width="390">
</p>

전체 acceptance 근거는 [`agent_reports/COCO_LECTURE_MVP_ACCEPTANCE.md`](agent_reports/COCO_LECTURE_MVP_ACCEPTANCE.md)를 참고하세요.

## 제거

```bash
# 플러그인 디렉터리 제거 + config.yaml 의 enabled 항목 제거
bash scripts/uninstall.sh

# (선택) 소스 저장소도 함께 정리하고 싶지 않으면 --keep-source
bash scripts/uninstall.sh --keep-source
```

## 테스트

```bash
# 정적 검증 (파일/manifest/금지 패턴/CSS)
bash scripts/verify.sh

# 단위 + API + 보안 테스트 (56개)
uv run --no-project --with fastapi --with httpx --with pytest \
  --with websockets --with pyyaml python -m pytest tests -q

# 전체 게이트 (verify + pytest + 실 Chromium 성능/수용성)
bash e2e/run_all.sh --perf
```

`e2e/run_all.sh --perf`는 Playwright 런타임을 `/tmp/notolab-playwright`
에 설치(저장소에는 Node 의존성을 추가하지 않음)하고, 임시 Hermes Dashboard +
Chromium으로 P9–P15b 게이트를 실행합니다.

## 검증 결과 (v1.0.0, checkpoint `7d76324`)

전체: `bash e2e/run_all.sh --perf` exit 0. 56 tests passed.
수치는 `benchmarks/results-*.json` / `e2e/results-d3.json`의
마지막 커밋된 실행 기준이며, 보고(`agent_reports/KONGYI_IMPL_REPORT.md`)
의 수치와 실행 환경에 따라 소폭 다를 수 있습니다.

### 결정적 fixtures

| Dataset | 태스크 | 댓글 | Runs | 입력 이벤트 | 출력 대화 |
|---|---:|---:|---:|---:|---:|
| D1 | 20 | 40 | 25 | 500 | 496 |
| D2 | 200 | 400 | 250 | 5,000 | 4,960 |
| D3 | 2,000 | 4,000 | 2,500 | 50,000 | 49,600 |

2회 완전 생성에서 4개 fixture 파일 모두 byte-identical SHA256.

### 백엔드/매핑 성능 (P1–P8, P12, P15a)

| Gate | 결과 | 계약 |
|---|---:|---:|
| P1 D2 board p95 | 13.5 ms | ≤150 ms |
| P2 D3 board p95 | 133.1 ms | ≤500 ms |
| P3 D2 payload max | 0.15 MB | ≤1.5 MB |
| P4 D3 payload max | 1.53 MB | ≤15 MB |
| P5 D2 task detail p95 | 2.7 ms | ≤100 ms |
| P6 D3 conversation p95 | 4.7 ms | ≤1,000 ms |
| P6 D3 conversation payload | 0.01 MB | ≤10 MB |
| P7 D2/D3 replay p95 | 3.1 / 3.2 ms | ≤50 ms |
| P8 WebSocket | 0.357 ms | ≤2,000 ms |
| P12 mapping p95 | 101.2 ms | ≤200 ms |
| P15a mapping throughput min | 472,286.8 events/s | ≥60 events/s |
| P15a output invariant | 49,600 | 49,600–52,500 |

P12는 warmup 1회 + unpaced 매핑 샘플 5회 측정. 각 샘플 전 cyclic GC 수집,
무순환 순수 매핑 구간에서만 GC 비활성. P15a는 동일 5개 샘플의 rate.
Paced playback은 이 측정에서 혼합되지 않습니다.

### 실 Chromium / Hermes Dashboard (P9–P15b)

| Gate | 결과 | 계약 |
|---|---:|---:|
| P9 D2 initial render | 342.9 ms | ≤2,000 ms |
| P10 D3 initial render | 953.8 ms | ≤5,000 ms |
| P11 Live update | 161.5 ms | ≤3,000 ms |
| P13 conversation DOM | 27 rows | ≤200 rows |
| P14 unpaced render p95 | 1,798.3 ms | ≤3,000 ms |
| P15b renderer throughput min | 27,571.9 events/s | ≥60 events/s |
| Paced 1× | 3.64 events/s | 약 4 events/s |

브라우저 수용성: console/page/network error 0건, 390px 가로 오버플로 없음,
hostile markup sentinel이 텍스트로 표시되고 `<img>` DOM 노드 0개.
스크린샷은 `/tmp/notolab-cockpit-evidence/` (외부 증거, 커밋 안 함).

### 정적/보안/라이프사이클

```text
bash scripts/verify.sh                         PASS
python -m pytest tests -q                     56 passed
node --check dashboard/dist/index.js          PASS
git diff --check                              PASS
isolated install/verify/install/uninstall×2   PASS
secret assignment scan                        0 findings
```

## 보안

- `innerHTML`, `dangerouslySetInnerHTML`, `eval`, `Function`,
  `document.write`, dashboard session token 직접 접근 없음
  (`scripts/verify.sh`가 금지 패턴을 강제).
- 신뢰할 수 없는 markup은 텍스트로 보존되어 React text children으로 렌더링.
- sensitive key/value masking과 control character 처리에 hard-failure 테스트 존재.
- 보드 DB 벤치마크는 상속된 `HERMES_KANBAN_DB`를 unset하고 임시 DB 해석을 단언.
- 플러그인은 Kanban lifecycle write를 수행하지 않음.
- 이 저장소와 문서에는 자격 증명/secret 값이 포함되지 않습니다.

## 알려진 한계

- D3 fixture는 50,000 이벤트 결정적 코퍼스와 49,600 이벤트 대화 기대값을
  커밋하므로 약 23 MB입니다.
- Playwright 런타임은 `/tmp/notolab-playwright` 아래 설치되며,
  저장소에 Node 의존성을 추가하지 않습니다.
- 브라우저 스크린샷은 의도적으로 외부(`/tmp/notolab-cockpit-evidence/`)이며
  실행마다 재생성됩니다.
- Starlette test client가 httpx 통합 관련 non-failing deprecation warning을
  출력합니다.

## 한계/다음 과제

- D3 fixture 크기를 줄이는 압축/분할 전략 (현재는 결정성 우선).
- Bori 독립 QA 재실행 결과 반영 (본 문서의 PASS 서술은 Kongyi 실행 기준).
- 강의 시나리오 확장 (fixture 기반 커리큘럼 추가).
