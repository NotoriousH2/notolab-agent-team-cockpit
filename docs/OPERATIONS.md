# NotoLAB Teaching Cockpit — Operations Guide

버전 1.0.0 · 구현 checkpoint `7d763249f94aefc84505ddd3278799b36bc57c0e` (profile `kongyi`)
본 문서는 `scripts/install.sh`, `scripts/uninstall.sh`, `scripts/verify.sh`,
`e2e/run_all.sh`, `e2e/helpers.mjs`의 실제 동작을 기준으로 작성했습니다.

## 목적

Teaching Cockpit 플러그인의 설치 → 검증 → 실행 → 문제 해결 → 롤백 → 제거
전 과정을 운영자(강사/운영자)가 그대로 따라 할 수 있게 정리하는 것입니다.
플러그인은 Hermes Dashboard의 `/cockpit` 탭으로 제공되며, Hermes Kanban
SQLite 보드 DB를 **읽기 전용**으로만 사용합니다.

## 요구 사항

- `uv` (설치/제거 스크립트의 `uv run --with pyyaml`에 사용)
- `node` (`scripts/verify.sh`의 `node --check`에 사용)
- `npm` + 네트워크 (e2e `--perf` 게이트만 필요 — Playwright 설치)
- `hermes` CLI (대시보드 실행)
- Python 3.11+ (플러그인 API, 테스트)

## 1. 설치

```bash
cd notolab-agent-team-cockpit
bash scripts/install.sh
```

동작 (스크립트 기준):

1. 설치 대상: `${HERMES_HOME:-$HOME/.hermes}/plugins/notolab-agent-team-cockpit`
2. 대상 경로가 **symlink이면 설치 거부** (exit 1).
3. 기존 설치 디렉터리를 지우고 `dashboard/`와 `requirements.txt`를 복사.
4. `${HERMES_HOME}/config.yaml`의 `plugins.enabled` 리스트에
   `notolab-agent-team-cockpit`을 등록 (없으면 생성).

### 격리된 HERMES_HOME (권장)

운영/시연/테스트에서는 실제 `~/.hermes`를 건드리지 말고 격리 홈을 쓰세요.
스크립트는 `HERMES_HOME` 환경변수를 그대로 따릅니다.

```bash
export HERMES_HOME=/tmp/cockpit-ops-home
bash scripts/install.sh
# ... 시연/테스트 ...
bash scripts/uninstall.sh
unset HERMES_HOME
```

e2e 러너(`e2e/helpers.mjs`)도 동일한 패턴을 사용합니다:
`/tmp/notolab-cockpit-e2e-<dataset>-<pid>` 아래 격리 홈을 만들고,
그 홈에 `scripts/install.sh`를 실행한 뒤 `hermes dashboard --isolated`를
같은 `HERMES_HOME`/`HERMES_KANBAN_HOME` 환경으로 띄웁니다.

## 2. 설치 검증

```bash
bash scripts/verify.sh
```

`verify.sh`가 확인하는 항목 (PASS가 아니면 exit 1):

- 필수 파일 존재: `dashboard/manifest.json`, `dashboard/plugin_api.py`,
  `dashboard/dist/index.js`, `dashboard/dist/style.css`, `requirements.txt`
- manifest 필드: `name=notolab-agent-team-cockpit`, `entry=dist/index.js`,
  `css=dist/style.css`, `api=plugin_api.py`
- `node --check dashboard/dist/index.js` (JS 문법)
- `python3 -m py_compile dashboard/plugin_api.py`
- 금지 JS 패턴: `innerHTML`, `dangerouslySetInnerHTML`, `eval(`, `Function(`,
  `document.write`, `__HERMES_SESSION_TOKEN__`
- 금지 CSS 패턴: `@import`, `url(`
- 모든 CSS 선택자가 `.tk-` 로oting (플러그인 스타일 격리)

추가 단위/API/보안 테스트:

```bash
uv run --no-project --with fastapi --with httpx --with pytest \
  --with websockets --with pyyaml python -m pytest tests -q
```

(56 tests. v1.0.0 기준 56 passed.)

## 3. 실행 (대시보드)

```bash
hermes dashboard
```

- `dashboard/manifest.json`의 `tab` 설정에 따라 `/cockpit` 탭이
  Kanban 탭 뒤에 나타납니다 (`position: after:kanban`).
- 브라우저에서 `http://localhost:<dashboard-port>/cockpit` 접속.
- 데모 데이터는 `dashboard/fixtures/demo-lecture.json` 기반 시나리오.

### 보드 선택 (board selection)

API는 보드를 아래 순서로 해석합니다 (`dashboard/plugin_api.py` 기준):

1. `?board=<slug>` 쿼리 파라미터 (slug 형식: `^[a-z0-9][a-z0-9_-]{0,63}$`)
2. `HERMES_KANBAN_BOARD` 환경변수 (존재 확인 후 사용)
3. `<kanban-home>/kanban/current` 파일의 내용
4. 그 외에는 active board가 없으면 503 `no_board_db`

- 보드 루트: `<HERMES_KANBAN_HOME|HERMES_HOME>/kanban/boards/<slug>/kanban.db`
- `HERMES_KANBAN_DB` 환경변수는 특정 보드 DB의 절대 경로 오버라이드로
  해석됩니다 (벤치마크는 이 값을 명시적으로 unset하고 임시 DB 해석을 단언).
- `/boards` 엔드포인트는 사용 가능 보드 목록 + active 보드를 반환.

### e2e/성능 게이트 실행 (선택)

```bash
bash e2e/run_all.sh            # verify + pytest 만
bash e2e/run_all.sh --perf     # + 실 Chromium 성능/수용성 (P9–P15b)
```

`--perf` 동작:

- Playwright 1.62.1을 `/tmp/notolab-playwright` (또는 `PLAYWRIGHT_ROOT`)
  아래에 `npm install --prefix` 로 설치 — **저장소에는 Node 의존성을
  추가하지 않습니다** (임시 의존성).
- `npx playwright@1.62.1 install chromium` 으로 Chromium 설치.
- 격리 `HERMES_HOME`에 임시 보드 `perf`를 seed하고
  `hermes dashboard --isolated --port <free-port> --skip-build --no-open`
  로 임시 대시보드를 띄운 뒤 Chromium으로 P9–P15b 게이트 실행.
- 결과 JSON: `e2e/results-d3.json`, 스크린샷: `/tmp/notolab-cockpit-evidence/`
  (외부 증거, 커밋 안 함, 실행마다 재생성).

## 4. 문제 해결 (troubleshoot)

| 증상 | 확인/조치 |
|---|---|
| `ERROR: ... is a symlink; refusing to install over it.` | 대상 경로가 symlink. symlink를 직접 지우거나 다른 `HERMES_HOME`으로 격리 설치. 스크립트는 symlink 위에 절대 설치/제거하지 않습니다. |
| `/cockpit` 탭이 안 보임 | `config.yaml`의 `plugins.enabled`에 `notolab-agent-team-cockpit`이 있는지, `dashboard/manifest.json`의 `tab.path`가 `/cockpit`인지 확인. 대시보드 재시작. |
| API가 503 `no_board_db` | active board 해석 실패. `HERMES_KANBAN_BOARD` 또는 `?board=<slug>`로 명시 지정, 또는 `<kanban-home>/kanban/current` 파일 확인. |
| 400 `bad_board_slug` / 404 `board_not_found` | slug 형식(`^[a-z0-9][a-z0-9_-]{0,63}$`)과 보드 존재(`board.json` 또는 `kanban.db`) 확인. |
| WebSocket이 1008로 닫힘 | board 해석 실패 또는 `since` 파라미터가 정수가 아님. `since`는 `task_events.id` 커서(정수)여야 합니다. |
| `verify.sh`가 FAIL | 출력된 항목(파일 누락/manifest 불일치/금지 패턴/CSS 루팅)을 해당 파일에서 수정 후 재실행. |
| pytest가 `StarletteDeprecationWarning` 출력 | **non-failing** 경고입니다. `fastapi.testclient`가 `starlette.testclient`의 httpx 통합 비권장 메시지이며 테스트 결과(56 passed)에 영향 없음. 무시 가능. |
| `--perf` 게이트 실패 | `/tmp/notolab-playwright`의 Playwright/Chromium 설치 상태, `npm`/네트워크, `hermes dashboard --isolated` readiness(`HERMES_DASHBOARD_READY`, 30초 타임아웃) 확인. |

## 5. 롤백 (rollback)

플러그인은 `HERMES_HOME/plugins/notolab-agent-team-cockpit` 디렉터리와
`config.yaml`의 `plugins.enabled` 항목만 만듭니다. 롤백은 다음 순서:

1. **플러그인 제거** (가장 빠른 롤백):
   ```bash
   bash scripts/uninstall.sh
   ```
   - `plugins/notolab-agent-team-cockpit` 디렉터리 제거
   - `config.yaml`의 `plugins.enabled`에서 이름 제거
   - 대시보드 재시작 후 `/cockpit` 탭이 사라짐
2. **특정 버전으로 되돌리기**: 소스 저장소를 해당 commit으로
   `git checkout <sha>` 한 뒤 `bash scripts/install.sh` 재실행.
   (v1.0.0 = checkpoint `7d763249f94aefc84505ddd3278799b36bc57c0e`)
3. **Kanban 데이터는 영향 없음**: 플러그인은 lifecycle write를 수행하지
   않으므로 보드 DB는 그대로입니다. 롤백 시 데이터 복구 불필요.

## 6. 제거 (uninstall)

```bash
bash scripts/uninstall.sh                # 플러그인 + config 항목 제거
bash scripts/uninstall.sh --keep-source # 소스 저장소도 명시적으로 보존
```

동작: symlink 거부 → 디렉터리 제거 → `config.yaml`의 enabled 항목 제거.
`--keep-source`는 소스 저장소를 보존한다는 명시 메시지만 출력합니다
(기본 동작도 소스를 건드리지 않습니다).

격리 홈 사용 시에는 홈 자체도 정리:

```bash
rm -rf /tmp/cockpit-ops-home
```

## 7. 알려진 경고 (known warning)

- **Starlette test client deprecation warning**: `python -m pytest tests -q`
  실행 시 `StarletteDeprecationWarning: Using httpx with starlette.testclient
  is deprecated; install httpx2 instead.` 가 1건 출력됩니다.
  **non-failing**이며 56 tests passed에 영향이 없습니다.
  (v1.0.0 검증 실행에서 재현 확인: `56 passed, 1 warning in 5.63s`)

## 8. 보안/운영 경계 (요약)

- 플러그인은 Kanban lifecycle write를 수행하지 않습니다 (읽기 전용).
- UI는 인증된 Hermes Dashboard 세션 안에서만 동작하며, 플러그인 JS는
  dashboard session token에 직접 접근하지 않습니다.
- 이 저장소와 문서에는 자격 증명/secret 값이 포함되지 않습니다.
