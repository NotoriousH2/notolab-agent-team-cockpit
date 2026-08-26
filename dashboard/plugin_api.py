"""NotoLAB Agent Team Cockpit — read-only Kanban teaching cockpit.

All handlers are read-only: every SQLite connection uses a ``file:...?mode=ro``
URI. No handler performs INSERT/UPDATE/DELETE against any Kanban database.
Writes (comments, dispatch nudge) are performed by the frontend directly
against the bundled kanban plugin API.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse

PLUGIN_NAME = "notolab-agent-team-cockpit"
PLUGIN_VERSION = "1.0.0"

VALID_STATUSES = {
    "triage", "todo", "scheduled", "ready", "running",
    "blocked", "review", "done", "archived",
}
VALID_BLOCK_KINDS = {"dependency", "needs_input", "capability", "transient"}

COLUMN_ORDER = [
    ("triage", "분류"),
    ("todo", "대기"),
    ("scheduled", "예약"),
    ("ready", "준비"),
    ("running", "실행중"),
    ("blocked", "막힘"),
    ("review", "검토"),
    ("done", "완료"),
    ("archived", "보관"),
]

BLOCK_KIND_LABELS = {
    "dependency": "의존대기",
    "needs_input": "입력대기",
    "capability": "기능제한",
    "transient": "일시장애",
}

PROFILE_LABELS = {
    "coco": "코코",
    "nari": "나리",
    "kongyi": "콩이",
    "bori": "보리",
    "dori": "도리",
    "human": "강사",
}

TIER_LABELS = {
    0: "워커 주장",
    1: "실행 기록",
    2: "독립 리뷰",
    3: "CI",
    4: "브라우저 게이트",
    5: "최종 수락",
}

SENSITIVE_KEY_RE = re.compile(
    r"password|secret|api[_-]?key|token|private_token|authorization", re.IGNORECASE
)
SECRET_VALUE_RE = re.compile(
    r"(Bearer|token|secret|api[_-]?key|password)\s*[:=]\s*\S+", re.IGNORECASE
)
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
FIXTURE_ID_RE = re.compile(r"^[a-z0-9-]+$")
BOARD_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
GITHUB_RUNS_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/actions/runs/(\d+)$"
)
EVIDENCE_COMMENT_RE = re.compile(
    r"^evidence:(ci|browser|accept)\s+(\S+)$"
)
COMMENT_PREFIXES = ("[PLAN]", "[DECISION]", "[UPDATE]", "[HANDOFF]", "[FINDING]")

router = APIRouter()

# ---------------------------------------------------------------------------
# Path resolution (mirrors kernel semantics; read-only)
# ---------------------------------------------------------------------------


def _kanban_home() -> Path:
    override = os.environ.get("HERMES_KANBAN_HOME", "").strip()
    if override:
        return Path(override).expanduser()
    home = os.environ.get("HERMES_HOME", "").strip()
    if home:
        p = Path(home).expanduser()
        if p.name == "profiles" or p.parent.name == "profiles":
            return p.parent.parent if p.name == "profiles" else p
        return p
    return Path.home() / ".hermes"


def _boards_root() -> Path:
    return _kanban_home() / "kanban" / "boards"


def _current_board_path() -> Path:
    return _kanban_home() / "kanban" / "current"


def _board_exists(slug: str) -> bool:
    if slug == "default":
        return True
    d = _boards_root() / slug
    return (d / "board.json").exists() or (d / "kanban.db").exists()


def _active_board() -> str:
    env = os.environ.get("HERMES_KANBAN_BOARD", "").strip()
    if env and BOARD_SLUG_RE.match(env) and _board_exists(env):
        return env
    try:
        f = _current_board_path()
        if f.exists():
            val = f.read_text(encoding="utf-8").strip()
            if val and BOARD_SLUG_RE.match(val) and _board_exists(val):
                return val
    except OSError:
        pass
    return "default"


def _board_db_path(slug: str) -> Path:
    override = os.environ.get("HERMES_KANBAN_DB", "").strip()
    if override:
        return Path(override).expanduser()
    if slug == "default":
        return _kanban_home() / "kanban.db"
    return _boards_root() / slug / "kanban.db"


def _ro_connect(db_path: Path) -> sqlite3.Connection:
    """Open a read-only SQLite connection (WAL-safe)."""
    uri = f"file:{db_path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def _redact_path(p: Path) -> str:
    home = str(Path.home())
    s = str(p)
    if s.startswith(home):
        return "~" + s[len(home):]
    return s


def _now() -> int:
    return int(time.time())


def _valid_ts(v: Any, now: Optional[int] = None) -> Optional[int]:
    """Time fields: negative or >1 day in the future degrade to None.

    0 is a valid epoch timestamp (kept, not falsy-coerced).
    """
    if v is None:
        return None
    try:
        iv = int(v)
    except (TypeError, ValueError):
        return None
    if iv < 0 or iv > (now if now is not None else _now()) + 86400:
        return None
    return iv


def _json_parse(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, (dict, list)):
        return v
    try:
        return json.loads(v)
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# Scrubbing (PROTOCOL §5) + secret masking (SPEC §12 S4)
# ---------------------------------------------------------------------------


def scrub_text(s: Any, limit: int = 500) -> Optional[str]:
    """Control chars -> space, secret values masked, cut to `limit` (+…).

    HTML/markup is intentionally preserved verbatim (rendering safety is the
    frontend's job — text nodes only).
    """
    if s is None:
        return None
    if not isinstance(s, str):
        s = str(s)
    if not s.isprintable():
        s = CONTROL_RE.sub(" ", s)
    if ":" in s or "=" in s:
        lower = s.lower()
        if ("bearer" in lower or "token" in lower or "secret" in lower
                or "api_key" in lower or "api-key" in lower or "password" in lower):
            s = SECRET_VALUE_RE.sub(lambda m: m.group(1) + ": <masked>", s)
    if len(s) > limit:
        s = s[:limit] + "…"
    return s


def scrub_field(s: Any, limit: int = 500) -> Optional[str]:
    """Scrub without length cut (for fields with their own limits)."""
    if s is None:
        return None
    if not isinstance(s, str):
        s = str(s)
    if not s.isprintable():
        s = CONTROL_RE.sub(" ", s)
    if ":" in s or "=" in s:
        lower = s.lower()
        if ("bearer" in lower or "token" in lower or "secret" in lower
                or "api_key" in lower or "api-key" in lower or "password" in lower):
            s = SECRET_VALUE_RE.sub(lambda m: m.group(1) + ": <masked>", s)
    return s


def mask_secrets(obj: Any) -> Any:
    """Recursively mask sensitive JSON keys (S4b)."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(k, str) and SENSITIVE_KEY_RE.search(k):
                out[k] = "<masked>" if isinstance(v, str) else None
            else:
                out[k] = mask_secrets(v)
        return out
    if isinstance(obj, list):
        return [mask_secrets(x) for x in obj]
    return obj


def _sanitize_payload(v: Any) -> Any:
    """Scrub string leaves of an arbitrary JSON-able structure."""
    if isinstance(v, dict):
        return {k: _sanitize_payload(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_sanitize_payload(x) for x in v]
    if isinstance(v, str):
        return scrub_text(v)
    return v


# ---------------------------------------------------------------------------
# L2 approval predicate (SPEC §9.1 — canonical, profile-independent)
# ---------------------------------------------------------------------------


def l2_approved(run: dict, claimed_events: list[dict]) -> bool:
    """L2_approved(run) per SPEC §9.1.

    run: dict with keys outcome, id, metadata (raw string or None).
    claimed_events: task_events rows (kind='claimed') for the same task.
    """
    if run.get("outcome") != "completed":
        return False
    for e in claimed_events:
        if e.get("kind") != "claimed":
            continue
        if e.get("run_id") != run.get("id"):
            continue
        payload = _json_parse(e.get("payload"))
        if isinstance(payload, dict) and payload.get("source_status") == "review":
            return True
    md = _json_parse(run.get("metadata"))
    if isinstance(md, dict) and md.get("source_status") == "review" and md.get("approval") == "manual":
        return True
    return False


# ---------------------------------------------------------------------------
# URL normalization (SPEC §9.2)
# ---------------------------------------------------------------------------


def normalize_evidence_url(raw: Any) -> Optional[str]:
    """Return normalized http(s) URL or None (rejected)."""
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if len(s) > 2048:
        return None
    if " " in s or "\t" in s or "\n" in s:
        return None
    if "<" in s or ">" in s:
        return None
    m = re.match(r"^(https?)://([^/\s]+)(/.*)?$", s)
    if not m:
        return None
    host = m.group(2)
    if not re.fullmatch(r"[A-Za-z0-9.-]+(:\d+)?", host):
        return None
    return s


def is_github_runs_url(url: str) -> bool:
    return bool(GITHUB_RUNS_RE.match(url))


# ---------------------------------------------------------------------------
# Board snapshot / task detail builders
# ---------------------------------------------------------------------------


def _task_row_to_dict(row: sqlite3.Row) -> dict:
    d = dict(row)
    for k in ("created_at", "started_at", "completed_at", "last_heartbeat_at"):
        d[k] = _valid_ts(d.get(k))
    status = d.get("status")
    if status not in VALID_STATUSES:
        d["status"] = "unknown"
        d["warning"] = f"unknown_status:{status}"
    skills = _json_parse(d.get("skills"))
    d["skills"] = skills if isinstance(skills, list) else None
    return d


def _board_snapshot(slug: str, include_archived: bool) -> dict:
    db_path = _board_db_path(slug)
    if not db_path.exists():
        return None
    conn = _ro_connect(db_path)
    try:
        tasks = {r["id"]: _task_row_to_dict(r) for r in conn.execute("SELECT * FROM tasks")}
        links = conn.execute("SELECT parent_id, child_id FROM task_links").fetchall()
        parents: dict[str, list[str]] = {tid: [] for tid in tasks}
        children: dict[str, list[str]] = {tid: [] for tid in tasks}
        for p, c in links:
            if p in tasks and c in tasks:
                children[p].append(c)
                parents[c].append(p)
        for tid in tasks:
            parents[tid].sort()
            children[tid].sort()

        counts: dict[str, dict[str, int]] = {
            tid: {"comments": 0, "events": 0, "attachments": 0} for tid in tasks
        }
        for r in conn.execute(
            "SELECT task_id, COUNT(*) n FROM task_comments GROUP BY task_id"
        ):
            if r["task_id"] in counts:
                counts[r["task_id"]]["comments"] = r["n"]
        for r in conn.execute(
            "SELECT task_id, COUNT(*) n FROM task_events GROUP BY task_id"
        ):
            if r["task_id"] in counts:
                counts[r["task_id"]]["events"] = r["n"]
        for r in conn.execute(
            "SELECT task_id, COUNT(*) n FROM task_attachments GROUP BY task_id"
        ):
            if r["task_id"] in counts:
                counts[r["task_id"]]["attachments"] = r["n"]

        runs: dict[str, list[dict]] = {tid: [] for tid in tasks}
        for r in conn.execute("SELECT * FROM task_runs ORDER BY id"):
            tid = r["task_id"]
            if tid not in runs:
                continue
            runs[tid].append({
                "id": r["id"],
                "profile": r["profile"],
                "status": r["status"],
                "outcome": r["outcome"],
                "started_at": _valid_ts(r["started_at"]),
                "ended_at": _valid_ts(r["ended_at"]),
                "summary_len": len(r["summary"]) if r["summary"] else 0,
            })

        assignees: dict[str, int] = {}
        for t in tasks.values():
            a = t.get("assignee") or "unknown"
            assignees[a] = assignees.get(a, 0) + 1

        event_cursor = conn.execute(
            "SELECT COALESCE(MAX(id), 0) FROM task_events"
        ).fetchone()[0]

        columns = []
        for name, label_ko in COLUMN_ORDER:
            if name == "archived" and not include_archived:
                continue
            columns.append({
                "name": name,
                "label_ko": label_ko,
                "task_ids": sorted(
                    (tid for tid, t in tasks.items() if t["status"] == name),
                    key=lambda x: (tasks[x]["created_at"] or 0, x),
                ),
            })

        out_tasks = {}
        for tid, t in tasks.items():
            item = {
                "id": t["id"],
                "title": scrub_text(t.get("title"), 200) or "",
                "assignee": t.get("assignee"),
                "status": t["status"],
                "block_kind": t.get("block_kind"),
                "priority": t.get("priority") or 0,
                "tenant": t.get("tenant"),
                "created_at": t.get("created_at"),
                "started_at": t.get("started_at"),
                "completed_at": t.get("completed_at"),
                "current_run_id": t.get("current_run_id"),
                "last_heartbeat_at": t.get("last_heartbeat_at"),
                "consecutive_failures": t.get("consecutive_failures") or 0,
                "goal_mode": bool(t.get("goal_mode")),
                "model_override": t.get("model_override"),
                "provider_override": t.get("provider_override"),
                "branch_name": t.get("branch_name"),
                "project_id": t.get("project_id"),
                "workspace_kind": t.get("workspace_kind"),
                "workspace_path": t.get("workspace_path"),
                "skills": t.get("skills"),
                "comment_count": counts[tid]["comments"],
                "event_count": counts[tid]["events"],
                "attachment_count": counts[tid]["attachments"],
                "parents": parents[tid],
                "children": children[tid],
            }
            if "warning" in t:
                item["warning"] = t["warning"]
            out_tasks[tid] = item

        return {
            "board": slug,
            "generated_at": _now(),
            "event_cursor": event_cursor,
            "columns": columns,
            "tasks": out_tasks,
            "runs": runs,
            "assignees": [
                {"profile": p, "seen_tasks": n}
                for p, n in sorted(assignees.items())
            ],
        }
    finally:
        conn.close()


def _task_detail(slug: str, task_id: str) -> Optional[dict]:
    db_path = _board_db_path(slug)
    if not db_path.exists():
        return None
    conn = _ro_connect(db_path)
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return None
        t = _task_row_to_dict(row)
        task = {
            "id": t["id"],
            "title": scrub_text(t.get("title"), 200) or "",
            "body": scrub_field(t.get("body")),
            "assignee": t.get("assignee"),
            "status": t["status"],
            "block_kind": t.get("block_kind"),
            "priority": t.get("priority") or 0,
            "tenant": t.get("tenant"),
            "created_at": t.get("created_at"),
            "started_at": t.get("started_at"),
            "completed_at": t.get("completed_at"),
            "current_run_id": t.get("current_run_id"),
            "last_heartbeat_at": t.get("last_heartbeat_at"),
            "consecutive_failures": t.get("consecutive_failures") or 0,
            "goal_mode": bool(t.get("goal_mode")),
            "model_override": t.get("model_override"),
            "provider_override": t.get("provider_override"),
            "branch_name": t.get("branch_name"),
            "project_id": t.get("project_id"),
            "workspace_kind": t.get("workspace_kind"),
            "workspace_path": t.get("workspace_path"),
            "skills": t.get("skills"),
            "result": scrub_field(t.get("result")),
            "last_failure_error": scrub_text(t.get("last_failure_error"), 200),
            "max_runtime_seconds": t.get("max_runtime_seconds"),
        }
        if "warning" in t:
            task["warning"] = t["warning"]

        links = conn.execute(
            "SELECT parent_id, child_id FROM task_links WHERE parent_id = ? OR child_id = ?",
            (task_id, task_id),
        ).fetchall()
        task["parents"] = sorted({r["parent_id"] for r in links})
        task["children"] = sorted({r["child_id"] for r in links})

        crows = conn.execute(
            "SELECT id, author, body, created_at FROM task_comments "
            "WHERE task_id = ? ORDER BY id DESC LIMIT 201",
            (task_id,),
        ).fetchall()
        has_more = len(crows) > 200
        comments = [
            {
                "id": r["id"],
                "author": r["author"],
                "body": scrub_text(r["body"], 500),
                "created_at": _valid_ts(r["created_at"]),
            }
            for r in crows[:200]
        ]

        erows = conn.execute(
            "SELECT id, run_id, kind, payload, created_at FROM task_events "
            "WHERE task_id = ? ORDER BY id DESC LIMIT 500",
            (task_id,),
        ).fetchall()
        events = [
            {
                "id": r["id"],
                "run_id": r["run_id"],
                "kind": r["kind"],
                "payload": mask_secrets(_sanitize_payload(_json_parse(r["payload"]))),
                "created_at": _valid_ts(r["created_at"]),
            }
            for r in erows
        ]

        rrows = conn.execute(
            "SELECT * FROM task_runs WHERE task_id = ? ORDER BY id", (task_id,)
        ).fetchall()
        runs = [
            {
                "id": r["id"],
                "profile": r["profile"],
                "status": r["status"],
                "outcome": r["outcome"],
                "started_at": _valid_ts(r["started_at"]),
                "ended_at": _valid_ts(r["ended_at"]),
                "summary": scrub_field(r["summary"]),
                "metadata": mask_secrets(_json_parse(r["metadata"])),
                "error": scrub_text(r["error"], 500),
            }
            for r in rrows
        ]

        arows = conn.execute(
            "SELECT id, filename, content_type, size, uploaded_by, created_at "
            "FROM task_attachments WHERE task_id = ? ORDER BY id",
            (task_id,),
        ).fetchall()
        attachments = [
            {
                "id": r["id"],
                "filename": scrub_text(r["filename"], 200) or "",
                "content_type": r["content_type"],
                "size": r["size"],
                "uploaded_by": r["uploaded_by"],
                "created_at": _valid_ts(r["created_at"]),
            }
            for r in arows
        ]

        return {
            "task": task,
            "comments": comments,
            "has_more": has_more,
            "events": events,
            "runs": runs,
            "attachments": attachments,
            "evidence": _evidence_for(slug, task_id, conn),
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Evidence (SPEC §9)
# ---------------------------------------------------------------------------


def _evidence_for(slug: str, task_id: str, conn: sqlite3.Connection) -> dict:
    rows = conn.execute(
        "SELECT id, author, body, created_at FROM task_comments WHERE task_id = ?",
        (task_id,),
    ).fetchall()
    runs = conn.execute(
        "SELECT * FROM task_runs WHERE task_id = ? ORDER BY id", (task_id,)
    ).fetchall()
    events = conn.execute(
        "SELECT id, run_id, kind, payload, created_at FROM task_events WHERE task_id = ?",
        (task_id,),
    ).fetchall()
    task_row = conn.execute(
        "SELECT status, result FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    attachments = conn.execute(
        "SELECT id, filename, content_type FROM task_attachments WHERE task_id = ?",
        (task_id,),
    ).fetchall()

    items: list[dict] = []
    task_status = task_row["status"] if task_row else None
    task_result = task_row["result"] if task_row else None

    # L0: worker claims
    for r in runs:
        if r["outcome"] == "completed" and r["summary"]:
            items.append({
                "tier": 0,
                "label_ko": TIER_LABELS[0],
                "source": "run",
                "ref": {"run_id": r["id"]},
                "verified": False,
                "detail_ko": scrub_text(r["summary"], 300) or "",
                "at": _valid_ts(r["ended_at"]) or _valid_ts(r["started_at"]) or 0,
            })
    if task_result:
        items.append({
            "tier": 0,
            "label_ko": TIER_LABELS[0],
            "source": "run",
            "ref": {},
            "verified": False,
            "detail_ko": scrub_text(task_result, 300) or "",
            "at": _now(),
        })

    # L1: run records
    for r in runs:
        md = _json_parse(r["metadata"])
        commit = None
        if isinstance(md, dict):
            c = md.get("commit")
            if isinstance(c, str) and re.fullmatch(r"[0-9a-f]{40}", c):
                commit = c
        items.append({
            "tier": 1,
            "label_ko": TIER_LABELS[1],
            "source": "run",
            "ref": {"run_id": r["id"], **({"commit": commit} if commit else {})},
            "verified": commit is not None,
            "detail_ko": (
                f"run #{r['id']} outcome={r['outcome'] or '—'}"
                + (" 커밋 검증됨" if commit else " SHA 없음")
            ),
            "at": _valid_ts(r["ended_at"]) or _valid_ts(r["started_at"]) or 0,
        })

    # L2: independent review (canonical predicate)
    claimed = [
        {"id": e["id"], "run_id": e["run_id"], "kind": e["kind"],
         "payload": e["payload"], "created_at": e["created_at"]}
        for e in events
    ]
    l2_run_ids = []
    for r in runs:
        run_d = {
            "id": r["id"],
            "outcome": r["outcome"],
            "metadata": r["metadata"],
        }
        if l2_approved(run_d, claimed):
            l2_run_ids.append(r["id"])
            items.append({
                "tier": 2,
                "label_ko": TIER_LABELS[2],
                "source": "run",
                "ref": {"run_id": r["id"]},
                "verified": True,
                "detail_ko": scrub_text(r["summary"], 300) or "리뷰 승인",
                "at": _valid_ts(r["ended_at"]) or _valid_ts(r["started_at"]) or 0,
            })
    # changes_requested before an approved run => "반려됨" badge
    for e in events:
        if e["kind"] == "changes_requested":
            items.append({
                "tier": 2,
                "label_ko": TIER_LABELS[2],
                "source": "event",
                "ref": {"task_id": task_id},
                "verified": False,
                "detail_ko": "반려됨 (changes_requested)",
                "at": _valid_ts(e["created_at"]) or 0,
            })

    # L3/L4/L5: structured evidence comments
    accept_comment = None
    for c in rows:
        at = _valid_ts(c["created_at"]) or 0
        # coco acceptance comment (non-URL form) — checked before evidence regex
        if c["author"] == "coco" and (c["body"] or "").strip().startswith("acceptance:"):
            accept_comment = {"by": "coco", "at": at}
            continue
        m = EVIDENCE_COMMENT_RE.match((c["body"] or "").strip().splitlines()[0] if c["body"] else "")
        if not m:
            continue
        source, raw_url = m.group(1), m.group(2)
        url = normalize_evidence_url(raw_url)
        if source == "ci":
            if url is None:
                items.append({
                    "tier": 3, "label_ko": TIER_LABELS[3], "source": "comment",
                    "ref": {"comment_id": c["id"]}, "verified": False,
                    "detail_ko": "유효하지 않은 링크", "at": at,
                })
                continue
            if is_github_runs_url(url):
                status, detail = _github_run_status(url)
                items.append({
                    "tier": 3, "label_ko": TIER_LABELS[3], "source": "github",
                    "ref": {"comment_id": c["id"], "url": url},
                    "verified": status == "success",
                    "detail_ko": detail, "at": at,
                })
            else:
                items.append({
                    "tier": 3, "label_ko": TIER_LABELS[3], "source": "comment",
                    "ref": {"comment_id": c["id"], "url": url},
                    "verified": False,
                    "detail_ko": "외부 증거 미확인(링크만)", "at": at,
                })
        elif source == "browser":
            if url is None:
                items.append({
                    "tier": 4, "label_ko": TIER_LABELS[4], "source": "comment",
                    "ref": {"comment_id": c["id"]}, "verified": False,
                    "detail_ko": "유효하지 않은 링크", "at": at,
                })
                continue
            has_shot = any(
                (a["content_type"] or "").startswith("image/") for a in attachments
            )
            items.append({
                "tier": 4, "label_ko": TIER_LABELS[4], "source": "comment",
                "ref": {"comment_id": c["id"], "url": url},
                "verified": has_shot,
                "detail_ko": "브라우저 게이트 확인" if has_shot else "미확인 (스크린샷 첨부 필요)",
                "at": at,
            })
        elif source == "accept":
            if url is None:
                items.append({
                    "tier": 5, "label_ko": TIER_LABELS[5], "source": "comment",
                    "ref": {"comment_id": c["id"]}, "verified": False,
                    "detail_ko": "유효하지 않은 링크", "at": at,
                })
                continue
            items.append({
                "tier": 5, "label_ko": TIER_LABELS[5], "source": "comment",
                "ref": {"comment_id": c["id"], "url": url},
                "verified": True,
                "detail_ko": "수락 증거", "at": at,
            })
            if c["author"] == "coco":
                accept_comment = {"by": "coco", "at": at}

    # L5 acceptance
    missing = []
    if task_status != "done":
        missing.append("done")
    if not l2_run_ids:
        missing.append("l2_review")
    if accept_comment is None:
        missing.append("accept_comment")
    acceptance = (
        {"l5": True, "by": accept_comment["by"], "at": accept_comment["at"]}
        if not missing
        else {"l5": False, "missing": missing}
    )
    items.sort(key=lambda i: (i["at"], i["tier"]))
    return {"items": items, "acceptance": acceptance}


_GH_CACHE: dict[str, tuple[float, str, str]] = {}


def _github_run_status(url: str) -> tuple[str, str]:
    """GET-only, 5s timeout, 60s cache. No token => anonymous. Never leaks token."""
    now = time.time()
    hit = _GH_CACHE.get(url)
    if hit and now - hit[0] < 60:
        return hit[1], hit[2]
    status, detail = "unknown", "외부 증거 미확인(링크만)"
    try:
        import urllib.request

        req = urllib.request.Request(url + ".json", headers={"Accept": "application/vnd.github+json"})
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        status = data.get("status") or "unknown"
        conclusion = data.get("conclusion") or ""
        detail = f"CI {status}" + (f" / {conclusion}" if conclusion else "")
    except Exception:
        status = "unverified"
        detail = "외부 증거 미확인(링크만)"
    _GH_CACHE[url] = (now, status, detail)
    return status, detail


# ---------------------------------------------------------------------------
# Conversation mapping (TEACHING_EVENT_PROTOCOL.md §3/§4)
# ---------------------------------------------------------------------------

SOURCE_ORDER = {"event": 0, "comment": 1, "run_end": 2}
RUN_OUTCOME_KINDS = {"completed", "timed_out", "crashed", "spawn_failed", "gave_up"}


def _speaker_label(speaker: str) -> str:
    return PROFILE_LABELS.get(speaker, "시스템")


def _comment_kind(body: str) -> tuple[str, Optional[str]]:
    """Classify a comment body. Returns (kind, evidence_url_or_None)."""
    first = (body or "").strip().splitlines()[0] if (body or "").strip() else ""
    for p in COMMENT_PREFIXES:
        if first.startswith(p) and (len(first) == len(p) or first[len(p)] in " \t"):
            return p[1:-1].lower(), None
    m = EVIDENCE_COMMENT_RE.match(first)
    if m:
        url = normalize_evidence_url(m.group(2))
        if url is not None:
            return f"evidence_{m.group(1)}", url
    return "comment", None


def build_conversation(
    events: list[dict],
    comments: list[dict],
    runs: list[dict],
    tasks: dict[str, dict],
) -> list[dict]:
    """Pure deterministic mapping per PROTOCOL §3/§4.

    Inputs are raw kernel rows (dicts). Output: ConversationEvent[] with
    fixed key order. No wall-clock, no I/O.
    """
    # Capture wall-clock once so all timestamp validation within one mapping
    # call is consistent and avoids tens of thousands of time.time() calls.
    mapping_now = _now()
    # Pre-compute L2 predicate inputs per task
    claimed_by_task: dict[str, list[dict]] = {}
    for e in events:
        if e.get("kind") == "claimed":
            claimed_by_task.setdefault(e["task_id"], []).append(e)
    runs_by_id = {r["id"]: r for r in runs}
    # outcome events that correspond to a real run row (dedup rule §4-2b)
    outcome_event_run_ids = {
        e.get("run_id")
        for e in events
        if e.get("kind") in RUN_OUTCOME_KINDS and e.get("run_id") in runs_by_id
    }

    candidates: list[dict] = []

    for e in events:
        kind = e.get("kind")
        if kind == "commented":
            continue  # §4-2a: comment rows are the sole source
        if kind in RUN_OUTCOME_KINDS and e.get("run_id") in runs_by_id:
            continue  # §4-2b: run rows are the sole source for run ends
        ts = _valid_ts(e.get("created_at"), mapping_now)
        if ts is None:
            continue
        task = tasks.get(e.get("task_id"), {})
        raw_payload = e.get("payload")
        if raw_payload is None:
            payload = {}
        else:
            payload = _json_parse(raw_payload)
            payload = payload if isinstance(payload, dict) else {}
        speaker = payload.get("profile") or task.get("assignee") or "system"
        cand = {
            "ts": ts,
            "source_order": SOURCE_ORDER["event"],
            "raw_id": int(e["id"]),
            "task_id": e.get("task_id"),
            "kind": kind,
            "payload": payload,
            "task": task,
            "speaker": speaker,
            "refs": [{"event_id": e["id"]}],
        }
        candidates.append(cand)

    for c in comments:
        ts = _valid_ts(c.get("created_at"), mapping_now)
        if ts is None:
            continue
        task = tasks.get(c.get("task_id"), {})
        speaker = c.get("author") or "system"
        kind, ev_url = _comment_kind(c.get("body") or "")
        candidates.append({
            "ts": ts,
            "source_order": SOURCE_ORDER["comment"],
            "raw_id": int(c["id"]),
            "task_id": c.get("task_id"),
            "kind": kind,
            "body": c.get("body") or "",
            "author": speaker,
            "ev_url": ev_url,
            "task": task,
            "speaker": speaker,
            "refs": [{"comment_id": c["id"]}],
        })

    for r in runs:
        ts = _valid_ts(r.get("ended_at"), mapping_now)
        if ts is None:
            ts = _valid_ts(r.get("started_at"), mapping_now)
        if ts is None:
            continue
        task = tasks.get(r.get("task_id"), {})
        speaker = r.get("profile") or task.get("assignee") or "system"
        run_d = {"id": r["id"], "outcome": r.get("outcome"), "metadata": r.get("metadata")}
        approved = l2_approved(run_d, claimed_by_task.get(r.get("task_id"), []))
        outcome = r.get("outcome")
        if approved:
            kind = "review_approved"
        elif outcome == "completed":
            kind = "completed"
        else:
            kind = "run_failed"
        candidates.append({
            "ts": ts,
            "source_order": SOURCE_ORDER["run_end"],
            "raw_id": int(r["id"]),
            "task_id": r.get("task_id"),
            "kind": kind,
            "run": r,
            "approved": approved,
            "task": task,
            "speaker": speaker,
            "refs": [{"run_id": r["id"]}],
        })

    candidates.sort(key=lambda c: (c["ts"], c["source_order"], c["raw_id"]))

    out: list[dict] = []
    for seq, c in enumerate(candidates):
        if c["kind"] == "heartbeat":
            speaker = c["speaker"]
            out.append({
                "seq": seq,
                "ts": c["ts"],
                "task_id": c["task_id"],
                "tier": 1,
                "speaker": speaker,
                "speaker_label_ko": PROFILE_LABELS.get(speaker, "시스템"),
                "kind": "heartbeat",
                "title_ko": "하트비트",
                "body_ko": (scrub_text(c["payload"].get("note"), 500)
                            if c["payload"].get("note") is not None else "진행중"),
                "badge_ko": TIER_LABELS[1],
                "refs": c["refs"],
            })
            continue
        ev = _candidate_to_event(seq, c)
        if ev is not None:
            out.append(ev)
    return out


def _candidate_to_event(seq: int, c: dict) -> Optional[dict]:
    kind = c["kind"]
    task = c.get("task", {})
    speaker = c.get("speaker") or "system"
    title = ""
    body = None
    tier = 1

    if kind == "created":
        title = f"생성: {scrub_text(task.get('title'), 80) or ''}"
        body = scrub_text(task.get("title"), 500)
    elif kind == "assigned":
        title = f"담당 지정: {c['payload'].get('assignee') or '—'}"
    elif kind in ("started", "claimed"):
        title = f"런 시작 (run #{c['payload'].get('run_id') or c.get('raw_id')})"
    elif kind == "spawned":
        title = f"워커 스폰 (pid {c['payload'].get('pid') or '—'})"
    elif kind == "heartbeat":
        title = "하트비트"
        note = c["payload"].get("note")
        body = scrub_text(note, 500) if note is not None else "진행중"
    elif kind in ("plan", "decision", "update", "handoff"):
        label = {"plan": "[PLAN]", "decision": "[DECISION]",
                 "update": "[UPDATE]", "handoff": "[HANDOFF]"}[kind]
        title = label
        body = scrub_text(c.get("body"), 500)
        tier = 0
    elif kind == "comment":
        title = f"댓글: {c.get('author') or '—'}"
        body = scrub_text(c.get("body"), 500)
        tier = 0
    elif kind == "evidence_ci":
        title = "외부 증거: CI"
        body = c.get("ev_url")
        tier = 3
    elif kind == "evidence_browser":
        title = "외부 증거: 브라우저 게이트"
        body = c.get("ev_url")
        tier = 4
    elif kind == "evidence_accept":
        title = "수락 증거"
        body = c.get("ev_url")
        tier = 5
    elif kind == "blocked":
        bk = c["payload"].get("block_kind") or task.get("block_kind") or ""
        title = f"막힘: {BLOCK_KIND_LABELS.get(bk, bk or '—')}"
        body = scrub_text(task.get("result"), 500)
    elif kind == "unblocked":
        title = "해제"
    elif kind == "review_approved":
        title = f"리뷰 승인 ({c.get('run', {}).get('profile') or speaker})"
        body = scrub_text(c.get("run", {}).get("summary"), 500)
        tier = 2
    elif kind == "completed":
        summary = c.get("run", {}).get("summary") or ""
        title = f"런 완료: {scrub_text(summary, 120) or '—'}"
        body = scrub_text(summary, 500)
        tier = 0
    elif kind == "hallucination":
        title = "완성 차단: 환각 참조"
        body = scrub_text(str(c["payload"].get("phantom_cards")), 500)
    elif kind == "review_requested":
        title = f"리뷰 요청 (reviewer: {c['payload'].get('reviewer') or '—'})"
        body = scrub_text(c["payload"].get("summary"), 500)
        tier = 2
    elif kind == "changes_requested":
        title = "리뷰 반려"
        body = scrub_text(c["payload"].get("reason"), 500)
        tier = 2
    elif kind == "reclaimed":
        title = "재수집 (재시도)"
    elif kind == "run_failed":
        r = c.get("run", {})
        title = f"런 실패: {r.get('outcome') or '—'}"
        body = scrub_text(r.get("error"), 200)
    elif kind == "archived":
        title = "보관"
    else:
        title = f"{kind} (원문)"
        vals = [v for v in c["payload"].values() if isinstance(v, str)]
        body = scrub_text(" ".join(vals), 500)

    refs = c.get("refs", [])[:5]
    return {
        "seq": seq,
        "ts": c["ts"],
        "task_id": c.get("task_id"),
        "tier": tier,
        "speaker": speaker,
        "speaker_label_ko": PROFILE_LABELS.get(speaker, "시스템"),
        "kind": kind,
        "title_ko": title,
        "body_ko": body,
        "badge_ko": TIER_LABELS[tier],
        "refs": refs,
    }


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


def _resolve_board(board: Optional[str]) -> tuple[Optional[str], Optional[JSONResponse]]:
    """Resolve board slug; returns (slug, None) or (None, error_response)."""
    if board is None or board == "":
        return _active_board(), None
    if not BOARD_SLUG_RE.match(board):
        return None, JSONResponse(status_code=400, content={"error": "bad_board_slug"})
    if not _board_exists(board):
        return None, JSONResponse(status_code=404, content={"error": "board_not_found"})
    return board, None


@router.get("/health")
async def health(board: Optional[str] = Query(None)):
    slug, err = _resolve_board(board)
    if err:
        return err
    db_path = _board_db_path(slug)
    if not db_path.exists():
        return JSONResponse(status_code=503, content={"error": "no_board_db"})
    return {
        "ok": True,
        "board": slug,
        "db_path": _redact_path(db_path),
        "version": PLUGIN_VERSION,
    }


@router.get("/boards")
async def boards():
    active = _active_board()
    out = []
    for meta in _list_board_metas():
        slug = meta["slug"]
        db_path = _board_db_path(slug)
        task_count = 0
        if db_path.exists():
            try:
                conn = _ro_connect(db_path)
                try:
                    task_count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
                finally:
                    conn.close()
            except sqlite3.Error:
                pass
        out.append({
            "slug": slug,
            "name": meta.get("name") or slug,
            "archived": bool(meta.get("archived")),
            "active": slug == active,
            "task_count": task_count,
        })
    if not out:
        return JSONResponse(status_code=503, content={"error": "no_board_db"})
    return {"boards": out, "active": active}


def _list_board_metas() -> list[dict]:
    metas = []
    default_meta = {"slug": "default", "name": "default", "archived": False}
    metas.append(default_meta)
    root = _boards_root()
    if root.is_dir():
        for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_dir():
                continue
            if not BOARD_SLUG_RE.match(child.name):
                continue
            if not ((child / "kanban.db").exists() or (child / "board.json").exists()):
                continue
            meta = {"slug": child.name, "name": child.name, "archived": False}
            try:
                bj = json.loads((child / "board.json").read_text(encoding="utf-8"))
                if isinstance(bj, dict):
                    meta["name"] = bj.get("name") or child.name
                    meta["archived"] = bool(bj.get("archived"))
            except (OSError, ValueError):
                pass
            metas.append(meta)
    return metas


@router.get("/board")
async def board_snapshot(board: Optional[str] = Query(None), include_archived: bool = Query(False)):
    slug, err = _resolve_board(board)
    if err:
        return err
    snap = _board_snapshot(slug, include_archived)
    if snap is None:
        return JSONResponse(status_code=503, content={"error": "no_board_db"})
    return snap


@router.get("/tasks/{task_id}")
async def task_detail(task_id: str, board: Optional[str] = Query(None)):
    slug, err = _resolve_board(board)
    if err:
        return err
    detail = _task_detail(slug, task_id)
    if detail is None:
        return JSONResponse(status_code=404, content={"error": "task_not_found"})
    return detail


@router.get("/tasks/{task_id}/conversation")
async def task_conversation(
    task_id: str,
    board: Optional[str] = Query(None),
    after_seq: Optional[int] = Query(None),
    limit: Optional[int] = Query(None),
):
    slug, err = _resolve_board(board)
    if err:
        return err
    db_path = _board_db_path(slug)
    if not db_path.exists():
        return JSONResponse(status_code=404, content={"error": "task_not_found"})
    conn = _ro_connect(db_path)
    try:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return JSONResponse(status_code=404, content={"error": "task_not_found"})
        tasks = {row["id"]: _task_row_to_dict(row)}
        events = [
            dict(r) for r in conn.execute(
                "SELECT id, task_id, run_id, kind, payload, created_at "
                "FROM task_events WHERE task_id = ? ORDER BY id", (task_id,)
            )
        ]
        comments = [
            dict(r) for r in conn.execute(
                "SELECT id, task_id, author, body, created_at "
                "FROM task_comments WHERE task_id = ? ORDER BY id", (task_id,)
            )
        ]
        runs = [
            dict(r) for r in conn.execute(
                "SELECT id, task_id, profile, status, outcome, summary, metadata, "
                "error, started_at, ended_at FROM task_runs WHERE task_id = ? ORDER BY id",
                (task_id,),
            )
        ]
    finally:
        conn.close()

    conv = build_conversation(events, comments, runs, tasks)
    total = len(conv)
    start = max(0, after_seq or 0)
    events_out = conv[start:]
    if limit is not None and limit >= 0:
        events_out = events_out[:limit]
    next_cursor = start + len(events_out) if start + len(events_out) < total else None
    return {"events": events_out, "next_cursor": next_cursor, "total": total}


@router.get("/evidence/{task_id}")
async def evidence(task_id: str, board: Optional[str] = Query(None)):
    slug, err = _resolve_board(board)
    if err:
        return err
    db_path = _board_db_path(slug)
    if not db_path.exists():
        return JSONResponse(status_code=404, content={"error": "task_not_found"})
    conn = _ro_connect(db_path)
    try:
        row = conn.execute("SELECT id FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if row is None:
            return JSONResponse(status_code=404, content={"error": "task_not_found"})
        return _evidence_for(slug, task_id, conn)
    finally:
        conn.close()


def _fixtures_dir() -> Path:
    home = os.environ.get("HERMES_HOME", "").strip()
    if home:
        candidate = Path(home).expanduser() / "fixtures"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parent / "fixtures"


@router.get("/replay/fixtures")
async def replay_fixtures():
    out = []
    fx = _fixtures_dir()
    if fx.is_dir():
        for f in sorted(fx.iterdir()):
            if not f.is_file() or f.suffix != ".json":
                continue
            if not FIXTURE_ID_RE.match(f.stem):
                continue
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append({
                "id": f.stem,
                "title_ko": data.get("title_ko") or f.stem,
                "task_count": len(data.get("tasks") or {}),
                "event_count": len(data.get("events") or []),
                "created_at_max": data.get("created_at_max"),
            })
    return {"fixtures": out}


@router.get("/replay/{fixture_id}")
async def replay_fixture(fixture_id: str):
    if not FIXTURE_ID_RE.match(fixture_id):
        return JSONResponse(status_code=400, content={"error": "bad_fixture_id"})
    f = _fixtures_dir() / f"{fixture_id}.json"
    if not f.is_file():
        return JSONResponse(status_code=404, content={"error": "fixture_not_found"})
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return JSONResponse(status_code=404, content={"error": "fixture_not_found"})
    return data


@router.websocket("/events")
async def ws_events(ws: WebSocket, since: Optional[int] = Query(None), board: Optional[str] = Query(None)):
    slug, err = _resolve_board(board)
    if err:
        await ws.close(code=1008)
        return
    db_path = _board_db_path(slug)
    if not db_path.exists():
        await ws.close(code=1008)
        return
    if since is not None:
        try:
            since = int(since)
        except (TypeError, ValueError):
            await ws.close(code=1008)
            return
    await ws.accept()
    cursor = since if since is not None else 0
    try:
        while True:
            conn = _ro_connect(db_path)
            try:
                rows = conn.execute(
                    "SELECT id, task_id, run_id, kind, payload, created_at "
                    "FROM task_events WHERE id > ? ORDER BY id LIMIT 200",
                    (cursor,),
                ).fetchall()
            finally:
                conn.close()
            if rows:
                frames = [
                    {
                        "id": r["id"],
                        "task_id": r["task_id"],
                        "run_id": r["run_id"],
                        "kind": r["kind"],
                        "payload": mask_secrets(_sanitize_payload(_json_parse(r["payload"]))),
                        "created_at": _valid_ts(r["created_at"]),
                    }
                    for r in rows
                ]
                cursor = rows[-1]["id"]
                await ws.send_json({"events": frames, "cursor": cursor})
            else:
                await ws.send_json({"events": [], "cursor": cursor})
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await ws.close(code=1011)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Scenario packs (docs/SCENARIO_PACK_PROTOCOL.md) — read-only loader + API
# ---------------------------------------------------------------------------

SCENARIO_ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
SCENARIO_ID_MAX = 64

SAFETY_HTML_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")
SAFETY_URI_RE = re.compile(r"(javascript|data)\s*:", re.IGNORECASE)
SAFETY_TEMPLATE_RE = re.compile(r"(\{\{|\}\}|\$\{)")
SAFETY_SECRET_RES = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"BEGIN .* PRIVATE KEY"),
    re.compile(r"AKID[0-9A-Z]{16}"),
)

RUBRIC_DIMENSION_IDS = (
    "EVIDENCE_GROUNDING",
    "REVIEWER_INDEPENDENCE",
    "AUDIT_TRAIL",
    "SECURITY_HYGIENE",
    "CONTRACT_INTEGRITY",
)

_FOCUS_COLLECTIONS = {
    "task": "tasks",
    "run": "runs",
    "event": "events",
    "comment": "comments",
}


def _scenarios_dir() -> Path:
    home = os.environ.get("HERMES_HOME", "").strip()
    if home:
        candidate = Path(home).expanduser() / "scenarios"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parent / "scenarios"


def _schema_path() -> Path:
    home = os.environ.get("HERMES_HOME", "").strip()
    if home:
        candidate = Path(home).expanduser() / "scenarios" / "schema.json"
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve().parent / "scenarios" / "schema.json"


def _jsonpath(parts: list) -> str:
    out = "$"
    for p in parts:
        if isinstance(p, int):
            out += f"[{p}]"
        else:
            out += f".{p}"
    return out


def _violation(path: list, code: str, message: str) -> dict:
    return {"path": _jsonpath(path), "code": code, "message": message}


def _iter_strings(node: Any, path: list):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _iter_strings(v, path + [k])
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _iter_strings(v, path + [i])
    elif isinstance(node, str):
        yield path, node


def _check_safety(s: str) -> Optional[str]:
    if SAFETY_HTML_TAG_RE.search(s):
        return "html tag"
    if SAFETY_URI_RE.search(s):
        return "forbidden uri scheme"
    if SAFETY_TEMPLATE_RE.search(s):
        return "template marker"
    for rx in SAFETY_SECRET_RES:
        if rx.search(s):
            return "secret-like pattern"
    return None


def _chapter_num(cid: str) -> int:
    m = re.fullmatch(r"^C([0-9]{1,2})$", cid)
    return int(m.group(1)) if m else -1


def _frame_key(chapter: str, index: int) -> tuple:
    n = _chapter_num(chapter)
    return (n, index)


def _validate_cross_fields(
    d: dict,
    fixture: Optional[dict],
    fixture_path: list,
    violations: list,
) -> None:
    meta = d.get("metadata")
    chapters = d.get("chapters") or []
    checkpoints = d.get("checkpoints") or []
    objectives = d.get("learning_objectives") or []
    frames = (d.get("replay") or {}).get("frames") or []

    # V-UNIQUE: chapter ids
    seen = set()
    for i, c in enumerate(chapters):
        cid = c.get("id")
        if isinstance(cid, str):
            if cid in seen:
                violations.append(_violation(
                    ["chapters", i, "id"], "V-UNIQUE", "duplicate chapter id"))
            seen.add(cid)
    chapter_ids = {c.get("id") for c in chapters if isinstance(c.get("id"), str)}

    # V-ORDER: chapter ids strictly increasing
    nums = [_chapter_num(c.get("id")) for c in chapters if isinstance(c.get("id"), str)]
    for i in range(1, len(nums)):
        if nums[i] <= nums[i - 1]:
            violations.append(_violation(
                ["chapters", i, "id"], "V-ORDER",
                "chapter ids must be strictly increasing in array order"))
            break

    # V-SUM
    total = sum(
        c.get("duration_minutes") for c in chapters
        if isinstance(c.get("duration_minutes"), int)
    )
    if isinstance(meta, dict) and isinstance(meta.get("duration_minutes"), int):
        if total != meta["duration_minutes"]:
            violations.append(_violation(
                ["metadata", "duration_minutes"], "V-SUM",
                f"sum of chapters[].duration_minutes ({total}) must equal "
                f"metadata.duration_minutes ({meta['duration_minutes']})"))

    # V-REF: learning_objectives -> chapters
    for i, lo in enumerate(objectives):
        for j, ref in enumerate(lo.get("chapters") or []):
            if ref not in chapter_ids:
                violations.append(_violation(
                    ["learning_objectives", i, "chapters", j], "V-REF",
                    f"unknown chapter id {ref!r}"))

    # V-REF: checkpoints -> chapter (+ id segment match)
    cp_ids = set()
    for i, cp in enumerate(checkpoints):
        cid = cp.get("id")
        if isinstance(cid, str):
            if cid in cp_ids:
                violations.append(_violation(
                    ["checkpoints", i, "id"], "V-UNIQUE", "duplicate checkpoint id"))
            cp_ids.add(cid)
        ch = cp.get("chapter")
        if isinstance(ch, str) and ch not in chapter_ids:
            violations.append(_violation(
                ["checkpoints", i, "chapter"], "V-REF",
                f"unknown chapter id {ch!r}"))
        if isinstance(cid, str) and isinstance(ch, str):
            m = re.fullmatch(r"^CP-(C[0-9]{1,2})-[0-9]{2}$", cid)
            if m and m.group(1) != ch:
                violations.append(_violation(
                    ["checkpoints", i, "id"], "V-REF",
                    "checkpoint id chapter segment must match chapter"))

    # V-REF: chapter.checkpoints -> checkpoints
    for i, c in enumerate(chapters):
        for j, ref in enumerate(c.get("checkpoints") or []):
            if ref not in cp_ids:
                violations.append(_violation(
                    ["chapters", i, "checkpoints", j], "V-REF",
                    f"unknown checkpoint id {ref!r}"))

    # V-REF: replay frames -> chapter / fixture event / focus ref
    if fixture is None:
        event_ids = set()
        focus_ids = {kind: set() for kind in _FOCUS_COLLECTIONS}
    else:
        event_ids = {
            e.get("id") for e in fixture.get("events") or []
            if isinstance(e, dict)
        }
        focus_ids = {}
        for kind, coll in _FOCUS_COLLECTIONS.items():
            items = fixture.get(coll) or []
            if isinstance(items, dict):
                ids = set(items.keys())
            else:
                ids = {
                    it.get("id") for it in items
                    if isinstance(it, dict)
                }
            if kind == "event":
                # fixture event ids are integers; focus.ref is a string
                ids = {str(x) for x in ids if x is not None}
            focus_ids[kind] = ids

    for i, f in enumerate(frames):
        ch = f.get("chapter")
        if isinstance(ch, str) and ch not in chapter_ids:
            violations.append(_violation(
                ["replay", "frames", i, "chapter"], "V-REF",
                f"unknown chapter id {ch!r}"))
        ec = f.get("event_cursor")
        if isinstance(ec, int) and fixture is not None and ec not in event_ids:
            violations.append(_violation(
                ["replay", "frames", i, "event_cursor"], "V-REF",
                "event_cursor not found in fixture events"))
        focus = f.get("focus")
        if isinstance(focus, dict):
            kind = focus.get("kind")
            ref = focus.get("ref")
            if kind in focus_ids and isinstance(ref, str) and ref not in focus_ids[kind]:
                violations.append(_violation(
                    ["replay", "frames", i, "focus", "ref"], "V-REF",
                    f"focus ref {ref!r} not found in fixture {kind} collection"))

    # V-ORDER: frames sorted by (chapter order, array position)
    keys = [
        _frame_key(f.get("chapter"), i)
        for i, f in enumerate(frames)
        if isinstance(f.get("chapter"), str)
    ]
    for i in range(1, len(keys)):
        if keys[i] < keys[i - 1]:
            violations.append(_violation(
                ["replay", "frames", i, "chapter"], "V-ORDER",
                "frames must be sorted by chapter order"))
            break


def validate_scenario_pack(
    d: Any,
    repo_root: Optional[Path] = None,
    schema: Optional[dict] = None,
) -> list:
    """Validate a scenario pack dict. Returns a list of violation dicts.

    Each violation: {"path": "<JSONPath>", "code": "V-*", "message": str}.
    Empty list = valid. Deterministic: same input -> same violations.
    """
    violations: list = []
    if not isinstance(d, dict):
        return [_violation([], "V-TYPE", "pack must be a JSON object")]

    if schema is None:
        try:
            schema = json.loads(_schema_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            schema = None
    if schema is not None:
        try:
            import jsonschema
        except ImportError:
            jsonschema = None
        if jsonschema is not None:
            try:
                validator = jsonschema.Draft202012Validator(schema)
                for err in sorted(
                    validator.iter_errors(d),
                    key=lambda e: (list(e.path), e.message),
                ):
                    code = "V-REQUIRED" if "required" in err.validator else "V-TYPE"
                    violations.append(_violation(
                        list(err.path), code, err.message))
            except Exception:
                pass

    # V-SAFETY: every string field
    for path, s in _iter_strings(d, []):
        hit = _check_safety(s)
        if hit:
            violations.append(_violation(path, "V-SAFETY", hit))

    # Cross-field rules (fixture-dependent ones degrade gracefully)
    fixture = None
    fixture_path: list = []
    replay = d.get("replay")
    if isinstance(replay, dict) and isinstance(replay.get("fixture"), str):
        fixture_path = ["replay", "fixture"]
        root = repo_root if repo_root is not None else Path(__file__).resolve().parents[1]
        rel = Path(replay["fixture"])
        candidates: list[Path] = []
        if not rel.is_absolute() and ".." not in rel.parts:
            candidates.append(root / rel)
            stripped = Path(*rel.parts[1:]) if rel.parts and rel.parts[0] == "dashboard" else rel
            if stripped != rel:
                # Active HERMES_HOME overrides keep fixtures at <home>/fixtures.
                candidates.append(root / stripped)
            home = os.environ.get("HERMES_HOME", "").strip()
            if home:
                candidates.append(Path(home).expanduser() / stripped)
            # Installed plugins keep fixtures at <plugin>/dashboard/fixtures.
            plugin_root = Path(__file__).resolve().parents[1]
            candidates.append(plugin_root / rel)
        seen: set[Path] = set()
        fx_file = next(
            (p for p in candidates if not (p in seen or seen.add(p)) and p.is_file()),
            None,
        )
        try:
            if fx_file is None:
                raise FileNotFoundError
            fixture = json.loads(fx_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            violations.append(_violation(
                fixture_path, "V-REF", "fixture file not found or unreadable"))
            fixture = None
        if not isinstance(fixture, dict):
            fixture = None

    _validate_cross_fields(d, fixture, fixture_path, violations)
    return violations


def _scenario_dirs() -> list:
    out = []
    seen = set()
    for base in (
        _scenarios_dir(),
        Path(__file__).resolve().parent / "scenarios",
    ):
        if base not in seen:
            seen.add(base)
            out.append(base)
    return out


def _scenario_repo_root() -> Path:
    """Repo root for resolving fixture paths relative to the active install."""
    home = os.environ.get("HERMES_HOME", "").strip()
    if home:
        candidate = Path(home).expanduser()
        if (candidate / "scenarios").is_dir():
            return candidate
    return Path(__file__).resolve().parents[1]


def _scenario_pack_path(scenario_id: str) -> Optional[Path]:
    if not SCENARIO_ID_RE.match(scenario_id) or len(scenario_id) > SCENARIO_ID_MAX:
        return None
    for base in _scenario_dirs():
        p = base / scenario_id / "scenario-pack.json"
        if p.is_file():
            return p
    return None


def _scenario_meta_summary(d: dict) -> dict:
    meta = d.get("metadata") or {}
    return {
        "id": meta.get("id"),
        "title": meta.get("title"),
        "language": meta.get("language"),
        "level": meta.get("level"),
        "duration_minutes": meta.get("duration_minutes"),
        "chapter_count": len(d.get("chapters") or []),
        "checkpoint_count": len(d.get("checkpoints") or []),
    }


@router.get("/scenarios")
async def list_scenarios():
    found = []
    for base in _scenario_dirs():
        if not base.is_dir():
            continue
        for entry in sorted(base.iterdir()):
            if not entry.is_dir():
                continue
            p = entry / "scenario-pack.json"
            if not p.is_file():
                continue
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if validate_scenario_pack(d):
                continue
            found.append(_scenario_meta_summary(d))
    if not found:
        return JSONResponse(
            status_code=404, content={"error": "no_scenarios_installed"}
        )
    return {"scenarios": found}


@router.get("/scenarios/{scenario_id}")
async def scenario_detail(scenario_id: str):
    p = _scenario_pack_path(scenario_id)
    if p is None:
        return JSONResponse(
            status_code=404,
            content={"error": "unknown_scenario", "scenario_id": scenario_id},
        )
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return JSONResponse(
            status_code=400,
            content={
                "error": "schema_violation",
                "scenario_id": scenario_id,
                "violations": [
                    {
                        "path": "$",
                        "code": "V-TYPE",
                        "message": "pack is not valid JSON",
                    }
                ],
            },
        )
    violations = validate_scenario_pack(d, repo_root=_scenario_repo_root())
    if violations:
        return JSONResponse(
            status_code=400,
            content={
                "error": "schema_violation",
                "scenario_id": scenario_id,
                "violations": violations,
            },
        )
    return {"scenario_id": scenario_id, "pack": d}
