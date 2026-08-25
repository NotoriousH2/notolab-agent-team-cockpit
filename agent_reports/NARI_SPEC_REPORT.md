# Nari Spec Report — t_07ce2c58 (Teaching Cockpit 계약 정의)

- 작성: Nari Spec Critic <nari@notolab.local>
- 작업 공간: /home/notorioush2/notolab-agent-team-cockpit (branch `main`)
- baseline: HEAD `96e852cfd23e48608d63fae75e4ef1663a1a42ec`, 작성 전 `git status --porcelain` = empty (clean), branch `main` 확인
- 범위: 스펙 단계 산출물 4건만 작성. 구현 코드 0, Hermes core/번들 플러그인 0 수정.

## 1. 산출물 (이번 커밋에 정확히 4파일)

| 파일 | 내용 | 크기(바이트) |
|---|---|---|
| `SPEC.md` | 플러그인 레이아웃·인증 API 경계·데이터 모델·상태 기계·증거 계층·휴먼 컨트롤·접근성·보안 하드페일·테스트·E2E·설치/해제·성능 인용·검증 명령·브랜치/승인·Kongyi allowlist·모호성 확정 R1~R14 | 38,203 |
| `TEACHING_EVENT_PROTOCOL.md` | ConversationEvent 스키마·매핑 표(21케이스)·구성 알고리즘(중복 금지 규칙 포함)·scrub 규칙·결정론 예시·JS/Python 동등성 계약 | 7,081 |
| `PERFORMANCE_CONTRACT.md` | 데이터셋 D1/D2/D3(태스크/댓글/런/이벤트 수 + 이벤트 kind 분포 표), 임계 P1~P13, p95 측정 방법, 정확 실행 명령 | 5,882 |
| `agent_reports/NARI_SPEC_REPORT.md` | 본 문서 | (작성 시점) |

## 2. Read-back 검증 (주장 → 증거 매핑, 항목별)

아래 검증은 **작성 후 파일 재읽기(read_file) + 셸 스캔**으로 수행했다. PASS 표기는 각 항목의 증거가 실제로 관찰된 뒤에만 부여한다.

- [x] **V1** 산출물 4건 모두 비어 있지 않음 — `test -s` 4건 전부 exit 0 (SPEC 38203B / PROTOCOL 7081B / PERF 5882B / REPORT 이 파일).
- [x] **V2** SPEC.md 필수 계약 존재 — read-back으로 확인한 섹션: §4 플러그인 레이아웃 + §4.1 manifest, §5.2 엔드포인트 표, §5.3/5.4 스냅샷/상세 필드, §7.1/7.2 상태 기계, §9 증거 계층 + §9.2 URL 정규화(예시 4건), §10 휴먼 컨트롤 4종, §11.1 팔레트/§11.2 상태 레이블/§11.3 접근성, §12 S1~S7, §13 테스트+E2E, §14 install/uninstall, §16 검증 명령, §19 allowlist, §20 R1~R14.
- [x] **V3** PROTOCOL 필수 계약 존재 — §2 스키마(11 필드 고정), §3 매핑 표 21행, §4 알고리즘 6단계(중복 금지 규칙 a/b 포함), §5 scrub 5단계, §6 결정론 예시(5 seq 정확), §7 테스트 계약.
- [x] **V4** PERFORMANCE 필수 계약 존재 — §1.1 D1/D2/D3 표 + D2 kind 분포(합계 5,000 검증), §2 P1~P13 임계 표, §3 정확 명령.
- [x] **V5** Kongyi allowlist 명시 — SPEC §19: 허용 파일 목록, 읽기 전용 5파일, 금지 경로(`~/.hermes/hermes-agent/**`, `profiles/**`, `kanban.db`, `kanban/**`, `plugins/<other>`), 프로파일 allowlist `coco,nari,kongyi,bori,dori`, 리뷰어=`bori`, 수락=`coco`.
- [x] **V6** 모호성 방치 0 — SPEC §20 R1~R14 전부 "확정" 결단 (옵션 2택1 문구 미존재; run 1의 `--keep-source? → 아니오, 확정` leftover도 확정 문구로 교체 확인).
- [x] **V7** 교차참조 정합 — SPEC §5.2 `conversation` 행 → PROTOCOL §2 스키마(§4→§2 수정 반영 확인), scrub 참조 → PROTOCOL §5, §13.1 매핑 참조 → PROTOCOL §3(§6→§3 수정 반영 확인).
- [x] **V8** 비한자/외래어 leftover 0 — `grep -nE '讲解|亮起|取得|从头|同形|形体|人类|avanzar' 3파일` → exit 1(0건).
- [x] **V9** `git diff --check` → exit 0 (whitespace 오류 없음), 커밋 전 확인.
- [x] **V10** 범위 정합 — 커밋된 changed files는 4 산출물만; `SPEC.md` 등 스펙 파일 외 repo 파일 수정 0 (git status --porcelain = `??` 3파일 신규만 확인 후 커밋).
- [x] **V11** 구현 금지 준수 — dashboard/·tests/·scripts/ 등 신규 코드 디렉터리 미생성 (ls -A: .git, .gitignore, PROJECT_BRIEF.md, 산출물 4건만).

## 3. 확정 결정 요약 (run 1의 [DECISION] 이어서, 추가 확정)

1. (이전 run) bundled kanban API = read-only 커넥션 재사용, canonical 상태/결과/이벤트 집합, SDK 표면, 5프로파일.
2. **댓글 대화 이중 발행 금지**: `commented` RawEvent는 후보를 내지 않고 Comment 레코드가 유일한 원천; run 종료 후보는 `task_runs` 행이 유일한 원천 (PROTOCOL §4-2 a/b 추가).
3. **리플레이 속도의 확정**: "틱당 seq 증가량" (1×/2×/4× = 1/2/4 seq per 250ms 틱). 실시간 시차 배속은 결정론과 충돌하므로 R10으로 배제.
4. **성능 임계의 확정**: D1/D2/D3의 레코드 수와 D2 이벤트 kind 분포(합계 5,000) 고정, p95 기준 13개 지표, 벤치 실패 = 게이트 실패.
5. **uninstall 기본값**: `--keep-source`(manifest rename), 원본 제거는 `--remove-source` 명시 옵션만 (run 1 leftover 문장 제거).

## 4. 리스크 (구현/리뷰 단계에서 감시)

- T1~T5 (SPEC §21): 번들 API 시그니처 변동, WAL stale 읽기, register 2초 타임아웃, D3 p95 초과 시 Nari 재심의, Playwright 부재 시 A7 skip.
- S6: `window.__HERMES_SESSION_TOKEN__` 직접 참조는 SDK 가드 테스트 패턴으로 강제 (번들 테스트 존재 확인됨).
- WS 재전송은 전체 스냅샷 재요청(R12) — D3 payload 15MB 임계 내임을 P4 벤치마크로 검증.

## 5. 다음 단계 (Coco 리뷰 후)

- `t_294c9e0b` (Kongyi 구현)이 이 4파일 + PROJECT_BRIEF + §19 allowlist 기준으로 구현.
- 수락: Bori 독립 리뷰 → Coco final acceptance (A1~A12, SPEC §18).
