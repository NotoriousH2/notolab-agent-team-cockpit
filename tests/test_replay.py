"""Replay fixtures endpoint tests (SPEC §5.6)."""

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

from conftest import make_board  # noqa: E402

PREFIX = "/api/plugins/notolab-agent-team-cockpit"


@pytest.fixture()
def client(hermes_home):
    app = FastAPI()
    app.include_router(plugin_api.router, prefix=PREFIX)
    return TestClient(app)


def _write_fixture(home: Path, name: str, data: dict) -> None:
    fx = home / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    (fx / f"{name}.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8"
    )


def test_fixture_dir_falls_back_to_installed_plugin(monkeypatch, tmp_path):
    """Active installs keep bundled fixtures beside plugin_api.py."""
    home = tmp_path / "hermes-home"
    home.mkdir()
    plugin = tmp_path / "installed-plugin" / "dashboard"
    bundled = plugin / "fixtures"
    bundled.mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setattr(plugin_api, "__file__", str(plugin / "plugin_api.py"))
    assert plugin_api._fixtures_dir() == bundled


def test_replay_fixtures_list(client, hermes_home):
    make_board(hermes_home, "default")
    _write_fixture(
        hermes_home, "demo",
        {
            "title_ko": "데모",
            "tasks": {"t_1": {}},
            "events": [{"a": 1}, {"a": 2}],
            "created_at_max": 1750000000,
        },
    )
    r = client.get(f"{PREFIX}/replay/fixtures")
    assert r.status_code == 200
    body = r.json()
    assert len(body["fixtures"]) == 1
    f = body["fixtures"][0]
    assert f["id"] == "demo"
    assert f["title_ko"] == "데모"
    assert f["task_count"] == 1
    assert f["event_count"] == 2
    assert f["created_at_max"] == 1750000000


def test_replay_fixture_get(client, hermes_home):
    make_board(hermes_home, "default")
    data = {"title_ko": "데모", "tasks": {}, "events": [], "created_at_max": 1}
    _write_fixture(hermes_home, "demo", data)
    r = client.get(f"{PREFIX}/replay/demo")
    assert r.status_code == 200
    assert r.json() == data


def test_replay_fixture_not_found(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/replay/ghost")
    assert r.status_code == 404
    assert r.json() == {"error": "fixture_not_found"}


def test_replay_bad_id(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/replay/UPPER")
    assert r.status_code == 400
    assert r.json() == {"error": "bad_fixture_id"}
    r2 = client.get(f"{PREFIX}/replay/a..b")
    assert r2.status_code == 400


def test_replay_ignores_non_json(client, hermes_home):
    make_board(hermes_home, "default")
    fx = hermes_home / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    (fx / "notes.txt").write_text("hello", encoding="utf-8")
    r = client.get(f"{PREFIX}/replay/fixtures")
    assert r.json()["fixtures"] == []
