# Changelog

NotoLAB Teaching Cockpit 릴리즈 기록.
형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.0.0/) 기준.

## [1.0.0] - 2026-08-26

구현 checkpoint: `7d763249f94aefc84505ddd3278799b36bc57c0e` (profile `kongyi`)
최종 clean SHA: `c2e42327b3f5b3d0ee73aaa4e99d71c62548b775`
검증: `bash e2e/run_all.sh --perf` exit 0, `python -m pytest tests -q` 56 passed

### Added

- **읽기 전용 Kanban API** (`dashboard/plugin_api.py`): 인증된 FastAPI
  board/task/conversation/evidence/replay/WebSocket API. Kanban lifecycle
  write 없음.
- **Korean Live/Replay Teaching Cockpit UI** (`dashboard/dist/index.js`,
  `style.css`): Live 뷰, Replay 뷰(1× paced + unpaced), 대화 뷰, 증거 뷰.
  CSS 선택자는 `.tk-` 루팅 강제.
- **설치 라이프사이클** (`scripts/install.sh`, `uninstall.sh`, `verify.sh`):
  `$HERMES_HOME/plugins/notolab-agent-team-cockpit` 설치/제거,
  `config.yaml` `plugins.enabled` 등록/제거, symlink 거부,
  정적 검증(파일/manifest/금지 패턴/CSS).
- **결정적 fixtures** (`dashboard/fixtures/`): demo-lecture, D1(20 태스크/500
  이벤트), D2(200/5,000), D3(2,000/50,000). 2회 생성 byte-identical SHA256.
- **백엔드/매핑 성능 게이트** (`benchmarks/`): P1–P8, P12, P15a —
  `results-d1.json`/`results-d2.json`/`results-d3.json` JSON 증거.
- **실 Chromium e2e** (`e2e/`): 임시 Hermes Dashboard + Chromium
  P9–P15b 성능/수용성 — `results-d3.json` JSON 증거.
- **보안 테스트** (`tests/security/`): S1–S4 (masking, control character,
  hostile markup, DB 해석) hard-failure 테스트.

### Verified gates (v1.0.0)

| Gate | 결과 | 계약 |
|---|---:|---:|
| P1 D2 board p95 | 13.5 ms | ≤150 ms |
| P2 D3 board p95 | 133.1 ms | ≤500 ms |
| P3 D2 payload max | 0.15 MB | ≤1.5 MB |
| P4 D3 payload max | 1.53 MB | ≤15 MB |
| P5 D2 task detail p95 | 2.7 ms | ≤100 ms |
| P6 D3 conversation p95 | 4.7 ms | ≤1,000 ms |
| P7 D2/D3 replay p95 | 3.1 / 3.2 ms | ≤50 ms |
| P8 WebSocket | 0.357 ms | ≤2,000 ms |
| P9 D2 initial render | 342.9 ms | ≤2,000 ms |
| P10 D3 initial render | 953.8 ms | ≤5,000 ms |
| P11 Live update | 161.5 ms | ≤3,000 ms |
| P12 mapping p95 | 101.2 ms | ≤200 ms |
| P13 conversation DOM | 27 rows | ≤200 rows |
| P14 unpaced render p95 | 1,798.3 ms | ≤3,000 ms |
| P15a mapping throughput min | 472,286.8 events/s | ≥60 events/s |
| P15b renderer throughput min | 27,571.9 events/s | ≥60 events/s |
| Paced 1× | 3.64 events/s | 약 4 events/s |

정적/보안/라이프사이클: `verify.sh` PASS, 56 tests passed,
`node --check` PASS, `git diff --check` PASS,
isolated install/verify/install/uninstall×2 PASS,
secret assignment scan 0 findings.

### Known limitations

- D3 fixture 약 23 MB (결정적 코퍼 커밋).
- Playwright 런타임 `/tmp/notolab-playwright` (저장소 Node 의존성 없음).
- 스크린샷 외부(`/tmp/notolab-cockpit-evidence/`), 실행마다 재생성.
- Starlette test client httpx deprecation warning (non-failing).
