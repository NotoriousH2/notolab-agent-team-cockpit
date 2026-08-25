"""API tests for /health, /boards, /board (SPEC §5.2/§5.3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "dashboard"))

import plugin_api  # noqa: E402

from conftest import (  # noqa: E402
    insert_comment,
    insert_event,
    insert_link,
    insert_run,
    insert_task,
    make_board,
)


@pytest.fixture()
def client(hermes_home):
    app = FastAPI()
    app.include_router(plugin_api.router, prefix="/api/plugins/notolab-agent-team-cockpit")
    return TestClient(app)


def test_health_ok(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["board"] == "default"
    assert body["version"] == "1.0.0"
    assert body["db_path"].startswith("~") or body["db_path"].startswith("/")


def test_health_no_board_db(client, hermes_home):
    # No DB file at all
    r = client.get("/api/plugins/notolab-agent-team-cockpit/health")
    assert r.status_code == 503
    assert r.json() == {"error": "no_board_db"}


def test_boards_lists_default_and_named(client, hermes_home):
    make_board(hermes_home, "default")
    make_board(hermes_home, "lecture")
    insert_task(hermes_home / "kanban.db", "t_a", title="A")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/boards")
    assert r.status_code == 200
    body = r.json()
    slugs = {b["slug"] for b in body["boards"]}
    assert {"default", "lecture"} <= slugs
    assert body["active"] == "default"
    d = next(b for b in body["boards"] if b["slug"] == "default")
    assert d["task_count"] == 1
    assert d["active"] is True
    assert d["archived"] is False


def test_board_empty_snapshot(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/board")
    assert r.status_code == 200
    body = r.json()
    assert body["board"] == "default"
    assert isinstance(body["generated_at"], int)
    names = [c["name"] for c in body["columns"]]
    assert names == [
        "triage", "todo", "scheduled", "ready", "running",
        "blocked", "review", "done",
    ]
    assert body["tasks"] == {}
    assert body["runs"] == {}
    assert body["assignees"] == []


def test_board_archived_column_only_when_requested(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/board")
    assert "archived" not in [c["name"] for c in r.json()["columns"]]
    r2 = client.get(
        "/api/plugins/notolab-agent-team-cockpit/board?include_archived=true"
    )
    assert "archived" in [c["name"] for c in r2.json()["columns"]]


def test_board_bad_slug(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/board?board=../etc")
    assert r.status_code == 400
    assert r.json() == {"error": "bad_board_slug"}


def test_board_not_found(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/board?board=ghost")
    assert r.status_code == 404
    assert r.json() == {"error": "board_not_found"}


def test_board_snapshot_fields(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(
        db, "t_1", title="스펙 작성", assignee="nari", status="done",
        created_at=1750000000, completed_at=1750000100,
    )
    insert_task(
        db, "t_2", title="구현", assignee="kongyi", status="running",
        created_at=1750000010, started_at=1750000050,
        last_heartbeat_at=1750000090, current_run_id=1,
    )
    insert_link(db, "t_1", "t_2")
    insert_comment(db, "t_1", "nari", "[PLAN] 시작", 1750000020)
    insert_event(db, "t_1", "created", 1750000000)
    insert_run(db, "t_1", "nari", "done", "completed", 1750000030, 1750000090,
               summary="spec done")

    r = client.get("/api/plugins/notolab-agent-team-cockpit/board")
    assert r.status_code == 200
    body = r.json()
    t1 = body["tasks"]["t_1"]
    assert t1["title"] == "스펙 작성"
    assert t1["assignee"] == "nari"
    assert t1["status"] == "done"
    assert t1["comment_count"] == 1
    assert t1["event_count"] == 1
    assert t1["attachment_count"] == 0
    assert t1["parents"] == []
    assert t1["children"] == ["t_2"]
    t2 = body["tasks"]["t_2"]
    assert t2["parents"] == ["t_1"]
    assert t2["current_run_id"] == 1
    assert t2["last_heartbeat_at"] == 1750000090
    # runs: summary_len only, no raw summary
    run = body["runs"]["t_1"][0]
    assert run["summary_len"] == len("spec done")
    assert "summary" not in run
    # columns contain the right ids
    cols = {c["name"]: c["task_ids"] for c in body["columns"]}
    assert cols["done"] == ["t_1"]
    assert cols["running"] == ["t_2"]
    # assignees
    profs = {a["profile"]: a["seen_tasks"] for a in body["assignees"]}
    assert profs == {"nari": 1, "kongyi": 1}


def test_board_unknown_status_degrades(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_x", title="이상한 상태", status="weird_status")
    r = client.get("/api/plugins/notolab-agent-team-cockpit/board")
    body = r.json()
    assert body["tasks"]["t_x"]["status"] == "unknown"
    assert "warning" in body["tasks"]["t_x"]
    # unknown status appears in no column
    all_ids = [tid for c in body["columns"] for tid in c["task_ids"]]
    assert "t_x" not in all_ids
