"""API tests for /tasks/{id} and /tasks/{id}/conversation (SPEC §5.4)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "dashboard"))

import plugin_api  # noqa: E402

from conftest import (  # noqa: E402
    insert_attachment,
    insert_comment,
    insert_event,
    insert_run,
    insert_task,
    make_board,
)

PREFIX = "/api/plugins/notolab-agent-team-cockpit"


@pytest.fixture()
def client(hermes_home):
    app = FastAPI()
    app.include_router(plugin_api.router, prefix=PREFIX)
    return TestClient(app)


def test_task_detail_fields(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(
        db, "t_1", title="구현 태스크", body="본문입니다", assignee="kongyi",
        status="running", created_at=1750000000, started_at=1750000010,
        max_runtime_seconds=3600, last_failure_error="boom",
        skills='["github-code-review"]',
    )
    insert_comment(db, "t_1", "human", "확인했습니다", 1750000020)
    insert_event(db, "t_1", "claimed", 1750000010, payload={"run_id": 1}, run_id=1)
    insert_run(db, "t_1", "kongyi", "running", None, 1750000010, None,
               summary=None, metadata={"tests_run": 3, "commit": "a" * 40})
    insert_attachment(db, "t_1", "report.pdf", "application/pdf", 123, "kongyi", 1750000030)

    r = client.get(f"{PREFIX}/tasks/t_1")
    assert r.status_code == 200
    body = r.json()
    t = body["task"]
    assert t["id"] == "t_1"
    assert t["body"] == "본문입니다"
    assert t["max_runtime_seconds"] == 3600
    assert t["last_failure_error"] == "boom"
    assert t["skills"] == ["github-code-review"]
    assert body["comments"][0]["author"] == "human"
    assert body["comments"][0]["body"] == "확인했습니다"
    assert body["has_more"] is False
    assert body["events"][0]["kind"] == "claimed"
    assert body["runs"][0]["metadata"] == {"tests_run": 3, "commit": "a" * 40}
    assert body["attachments"][0]["filename"] == "report.pdf"
    assert body["attachments"][0]["size"] == 123
    assert "evidence" in body


def test_task_not_found(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/tasks/nope")
    assert r.status_code == 404
    assert r.json() == {"error": "task_not_found"}


def test_comments_limit_200_has_more(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="댓글 많은 태스크")
    for i in range(205):
        insert_comment(db, "t_1", "human", f"댓글 {i}", 1750000000 + i)
    r = client.get(f"{PREFIX}/tasks/t_1")
    body = r.json()
    assert len(body["comments"]) == 200
    assert body["has_more"] is True
    # newest first
    assert body["comments"][0]["body"] == "댓글 204"


def test_runs_metadata_parse_failure_null(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="메타 실패")
    conn = __import__("sqlite3").connect(db)
    conn.execute(
        "INSERT INTO task_runs (task_id, profile, status, outcome, summary, "
        "metadata, error, started_at, ended_at) VALUES (?,?,?,?,?,?,?,?,?)",
        ("t_1", "kongyi", "done", "completed", "ok", "{invalid json", None,
         1750000000, 1750000010),
    )
    conn.commit()
    conn.close()
    r = client.get(f"{PREFIX}/tasks/t_1")
    assert r.status_code == 200
    assert r.json()["runs"][0]["metadata"] is None


def test_conversation_endpoint(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="대화 태스크", assignee="nari")
    insert_event(db, "t_1", "created", 100)
    insert_comment(db, "t_1", "nari", "[DECISION] 스코프 확정", 101)
    insert_run(db, "t_1", "nari", "done", "completed", 105, 110, summary="done")

    r = client.get(f"{PREFIX}/tasks/t_1/conversation")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    kinds = [e["kind"] for e in body["events"]]
    assert kinds == ["created", "decision", "completed"]
    assert body["events"][0]["seq"] == 0
    assert body["next_cursor"] is None

    r2 = client.get(f"{PREFIX}/tasks/t_1/conversation?after_seq=1&limit=1")
    body2 = r2.json()
    assert body2["total"] == 3
    assert len(body2["events"]) == 1
    assert body2["events"][0]["seq"] == 1
    assert body2["next_cursor"] == 2


def test_conversation_task_not_found(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/tasks/ghost/conversation")
    assert r.status_code == 404
    assert r.json() == {"error": "task_not_found"}
