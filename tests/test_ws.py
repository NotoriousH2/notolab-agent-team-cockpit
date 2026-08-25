"""WebSocket /events tests (SPEC §5.5)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "dashboard"))

import plugin_api  # noqa: E402

from conftest import (  # noqa: E402
    insert_event,
    insert_task,
    make_board,
)

PREFIX = "/api/plugins/notolab-agent-team-cockpit"


@pytest.fixture()
def client(hermes_home):
    app = FastAPI()
    app.include_router(plugin_api.router, prefix=PREFIX)
    return TestClient(app)


def test_ws_replays_new_events(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="ws")
    insert_event(db, "t_1", "created", 100)
    with client.websocket_connect(f"{PREFIX}/events?since=0") as ws:
        msg = ws.receive_json()
        assert msg["cursor"] == 1
        assert len(msg["events"]) == 1
        assert msg["events"][0]["kind"] == "created"
        # insert while connected; next poll should deliver it
        insert_event(db, "t_1", "heartbeat", 200, payload={"note": "alive"})
        msg2 = ws.receive_json()
        assert msg2["cursor"] == 2
        assert len(msg2["events"]) == 1
        assert msg2["events"][0]["kind"] == "heartbeat"


def test_ws_since_cursor(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="ws2")
    insert_event(db, "t_1", "created", 100)
    insert_event(db, "t_1", "heartbeat", 150)
    with client.websocket_connect(f"{PREFIX}/events?since=1") as ws:
        msg = ws.receive_json()
        assert msg["cursor"] == 2
        assert len(msg["events"]) == 1
        assert msg["events"][0]["id"] == 2


def test_ws_bad_board_closes(client, hermes_home):
    make_board(hermes_home, "default")
    with pytest.raises(Exception):
        with client.websocket_connect(f"{PREFIX}/events?board=ghost"):
            pass


def test_ws_payload_masked(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="ws3")
    insert_event(db, "t_1", "spawned", 100,
                 payload={"token": "abc123", "pid": 42})
    with client.websocket_connect(f"{PREFIX}/events?since=0") as ws:
        msg = ws.receive_json()
        blob = str(msg["events"])
        assert "abc123" not in blob
        assert "<masked>" in blob
