"""Security tests (SPEC §12 S1–S4)."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "dashboard"))
sys.path.insert(0, str(REPO / "tests"))

import plugin_api  # noqa: E402

from conftest import (  # noqa: E402
    db_checksum,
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


def test_read_only_connection(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    conn = plugin_api._ro_connect(db)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("INSERT INTO tasks (id, title) VALUES ('x', 'y')")
    conn.close()


def test_no_write_endpoints(client, hermes_home):
    make_board(hermes_home, "default")
    for method in ("post", "put", "patch", "delete"):
        r = getattr(client, method)(f"{PREFIX}/tasks/t_1")
        assert r.status_code == 405, method
        r2 = getattr(client, method)(f"{PREFIX}/board")
        assert r2.status_code == 405, method


def test_db_checksum_unchanged(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="checksum")
    before = db_checksum(db)
    client.get(f"{PREFIX}/board")
    client.get(f"{PREFIX}/tasks/t_1")
    client.get(f"{PREFIX}/tasks/t_1/conversation")
    client.get(f"{PREFIX}/evidence/t_1")
    client.get(f"{PREFIX}/boards")
    client.get(f"{PREFIX}/health")
    assert db_checksum(db) == before


def test_secret_masking_in_events(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="secret")
    insert_event(
        db, "t_1", "spawned", 100,
        payload={"env": {"GITHUB_TOKEN": "ghp_secretvalue", "PATH": "/usr/bin"}},
    )
    r = client.get(f"{PREFIX}/tasks/t_1")
    body = r.json()
    blob = str(body["events"])
    assert "ghp_secretvalue" not in blob
    assert "<masked>" in blob


def test_secret_masking_in_run_metadata(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="secret2")
    insert_run(
        db, "t_1", "kongyi", "done", "completed", 100, 200,
        summary="ok", metadata={"api_key": "sk-123456", "tests_run": 5},
    )
    r = client.get(f"{PREFIX}/tasks/t_1")
    body = r.json()
    assert body["runs"][0]["metadata"]["api_key"] == "<masked>"
    assert body["runs"][0]["metadata"]["tests_run"] == 5


def test_control_chars_scrubbed(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="ctrl")
    insert_comment(db, "t_1", "human", "line1\x00\x01\x1fline2", 100)
    r = client.get(f"{PREFIX}/tasks/t_1")
    body = r.json()
    assert "\x00" not in body["comments"][0]["body"]
    assert "\x01" not in body["comments"][0]["body"]
    assert "line1" in body["comments"][0]["body"]


def test_text_limit_500(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="long")
    insert_comment(db, "t_1", "human", "x" * 1200, 100)
    r = client.get(f"{PREFIX}/tasks/t_1")
    body = r.json()
    assert len(body["comments"][0]["body"]) <= 501
    assert body["comments"][0]["body"].endswith("…")


def test_unknown_status_degrades(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="badstatus", status="not_a_status")
    r = client.get(f"{PREFIX}/tasks/t_1")
    assert r.status_code == 200
    assert r.json()["task"]["status"] == "unknown"
    assert "warning" in r.json()["task"]


def test_bad_board_slug(client, hermes_home):
    make_board(hermes_home, "default")
    for bad in ("../etc", "a/b", "UPPER", "has space", "a" * 100):
        r = client.get(f"{PREFIX}/board", params={"board": bad})
        assert r.status_code == 400, bad
        assert r.json() == {"error": "bad_board_slug"}


def test_board_not_found(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/board", params={"board": "ghost"})
    assert r.status_code == 404
    assert r.json() == {"error": "board_not_found"}


def test_fixture_id_validation(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/replay/../secret")
    assert r.status_code in (400, 404)
    r2 = client.get(f"{PREFIX}/replay/UPPER")
    assert r2.status_code in (400, 404)


def test_url_normalization():
    ok = [
        "https://github.com/NotoriousH2/notolab-agent-team-cockpit/actions/runs/1",
        "http://localhost:8787/cockpit",
        "https://example.com/a/b?c=d",
    ]
    for u in ok:
        assert plugin_api.normalize_evidence_url(u) == u
    bad = [
        "ftp://example.com",
        "https://exa mple.com",
        "https://exa<mp>le.com",
        "javascript:alert(1)",
        "https://",
        "x" * 3000,
        "https://exa mple.com/a b",
    ]
    for u in bad:
        assert plugin_api.normalize_evidence_url(u) is None, u


def test_github_runs_url_match():
    assert plugin_api.is_github_runs_url(
        "https://github.com/NotoriousH2/notolab-agent-team-cockpit/actions/runs/123"
    )
    assert not plugin_api.is_github_runs_url("https://github.com/evil.com/x")
    assert not plugin_api.is_github_runs_url("https://github.com/a/b/c/d/1")
