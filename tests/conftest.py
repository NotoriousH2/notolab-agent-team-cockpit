"""Shared fixtures: temporary HERMES_HOME + kernel-initialized board DBs.

Boards are created with the kernel's own init_db() so the schema is exactly
what the real dispatcher writes. Test data is inserted with fixed seeds
(deterministic ids/timestamps) via direct SQL.
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

HERMES_AGENT_DIR = Path("/home/notorioush2/.hermes/hermes-agent")
if str(HERMES_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(HERMES_AGENT_DIR))

from hermes_cli import kanban_db as kb  # noqa: E402


@pytest.fixture()
def hermes_home(tmp_path, monkeypatch):
    home = tmp_path / "hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("HERMES_KANBAN_HOME", str(home))
    monkeypatch.delenv("HERMES_KANBAN_DB", raising=False)
    monkeypatch.delenv("HERMES_KANBAN_BOARD", raising=False)
    return home


def make_board(home: Path, slug: str = "default") -> Path:
    """Create a board with kernel schema; return its DB path."""
    if slug == "default":
        db_path = home / "kanban.db"
    else:
        d = home / "kanban" / "boards" / slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "board.json").write_text(
            '{"name": %s, "archived": false}' % _json_str(slug), encoding="utf-8"
        )
        db_path = d / "kanban.db"
    kb.init_db(db_path)
    return db_path


def _json_str(s: str) -> str:
    import json

    return json.dumps(s)


def insert_task(
    db_path: Path,
    tid: str,
    title: str = "테스트 태스크",
    assignee: str | None = "kongyi",
    status: str = "todo",
    created_at: int = 1750000000,
    **kw,
) -> str:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            """INSERT INTO tasks (
                id, title, body, assignee, status, priority, created_by,
                created_at, started_at, completed_at, workspace_kind,
                tenant, result, branch_name, project_id,
                consecutive_failures, last_failure_error, max_runtime_seconds,
                last_heartbeat_at, current_run_id, skills,
                model_override, provider_override, goal_mode, block_kind
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                tid,
                title,
                kw.get("body"),
                assignee,
                status,
                kw.get("priority", 0),
                kw.get("created_by", "coco"),
                created_at,
                kw.get("started_at"),
                kw.get("completed_at"),
                "scratch",
                kw.get("tenant"),
                kw.get("result"),
                kw.get("branch_name"),
                kw.get("project_id"),
                0,
                kw.get("last_failure_error"),
                kw.get("max_runtime_seconds"),
                kw.get("last_heartbeat_at"),
                kw.get("current_run_id"),
                kw.get("skills"),
                kw.get("model_override"),
                kw.get("provider_override"),
                1 if kw.get("goal_mode") else 0,
                kw.get("block_kind"),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return tid


def insert_link(db_path: Path, parent_id: str, child_id: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO task_links (parent_id, child_id) VALUES (?,?)",
            (parent_id, child_id),
        )
        conn.commit()
    finally:
        conn.close()


def insert_comment(
    db_path: Path,
    tid: str,
    author: str,
    body: str,
    created_at: int,
    cid: int | None = None,
) -> int:
    conn = sqlite3.connect(db_path)
    try:
        if cid is None:
            cur = conn.execute(
                "INSERT INTO task_comments (task_id, author, body, created_at) "
                "VALUES (?,?,?,?)",
                (tid, author, body, created_at),
            )
            cid = cur.lastrowid
        else:
            conn.execute(
                "INSERT INTO task_comments (id, task_id, author, body, created_at) "
                "VALUES (?,?,?,?,?)",
                (cid, tid, author, body, created_at),
            )
        conn.commit()
    finally:
        conn.close()
    return int(cid)


def insert_event(
    db_path: Path,
    tid: str,
    kind: str,
    created_at: int,
    payload: dict | None = None,
    run_id: int | None = None,
    eid: int | None = None,
) -> int:
    import json

    conn = sqlite3.connect(db_path)
    try:
        pl = json.dumps(payload, ensure_ascii=False) if payload is not None else None
        if eid is None:
            cur = conn.execute(
                "INSERT INTO task_events (task_id, run_id, kind, payload, created_at) "
                "VALUES (?,?,?,?,?)",
                (tid, run_id, kind, pl, created_at),
            )
            eid = cur.lastrowid
        else:
            conn.execute(
                "INSERT INTO task_events (id, task_id, run_id, kind, payload, created_at) "
                "VALUES (?,?,?,?,?,?)",
                (eid, tid, run_id, kind, pl, created_at),
            )
        conn.commit()
    finally:
        conn.close()
    return int(eid)


def insert_run(
    db_path: Path,
    tid: str,
    profile: str | None,
    status: str,
    outcome: str | None,
    started_at: int,
    ended_at: int | None = None,
    summary: str | None = None,
    metadata: dict | None = None,
    error: str | None = None,
    rid: int | None = None,
) -> int:
    import json

    conn = sqlite3.connect(db_path)
    try:
        md = json.dumps(metadata, ensure_ascii=False) if metadata is not None else None
        if rid is None:
            cur = conn.execute(
                """INSERT INTO task_runs (
                    task_id, profile, status, outcome, summary, metadata, error,
                    started_at, ended_at
                ) VALUES (?,?,?,?,?,?,?,?,?)""",
                (tid, profile, status, outcome, summary, md, error, started_at, ended_at),
            )
            rid = cur.lastrowid
        else:
            conn.execute(
                """INSERT INTO task_runs (
                    id, task_id, profile, status, outcome, summary, metadata, error,
                    started_at, ended_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (rid, tid, profile, status, outcome, summary, md, error, started_at, ended_at),
            )
        conn.commit()
    finally:
        conn.close()
    return int(rid)


def insert_attachment(
    db_path: Path,
    tid: str,
    filename: str,
    content_type: str,
    size: int = 10,
    uploaded_by: str = "kongyi",
    created_at: int = 1750000000,
) -> int:
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(
            """INSERT INTO task_attachments
               (task_id, filename, stored_path, content_type, size, uploaded_by, created_at)
               VALUES (?,?,?,?,?,?,?)""",
            (tid, filename, f"/tmp/{tid}/{filename}", content_type, size, uploaded_by, created_at),
        )
        aid = cur.lastrowid
        conn.commit()
    finally:
        conn.close()
    return int(aid)


def db_checksum(db_path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    for name in sorted(os.listdir(db_path.parent)) if db_path.parent.exists() else []:
        p = db_path.parent / name
        if p.name == db_path.name or p.name.startswith(db_path.name + "-"):
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()
