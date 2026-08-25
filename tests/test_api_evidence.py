"""Evidence endpoint tests (SPEC §9)."""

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


def test_evidence_empty(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    insert_task(home / "kanban.db", "t_1", title="빈 태스크")
    r = client.get(f"{PREFIX}/evidence/t_1")
    assert r.status_code == 200
    body = r.json()
    assert body["items"] == []
    assert body["acceptance"]["l5"] is False
    assert set(body["acceptance"]["missing"]) == {"done", "l2_review", "accept_comment"}


def test_evidence_l0_l1(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="구현", status="done", result="PASS")
    insert_run(db, "t_1", "kongyi", "done", "completed", 100, 200,
               summary="구현 완료", metadata={"commit": "b" * 40})
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    tiers = {i["tier"] for i in body["items"]}
    assert 0 in tiers and 1 in tiers
    l1 = next(i for i in body["items"] if i["tier"] == 1)
    assert l1["verified"] is True
    assert l1["ref"]["commit"] == "b" * 40
    # acceptance: done + l2 missing
    assert body["acceptance"]["l5"] is False
    assert "l2_review" in body["acceptance"]["missing"]
    assert "accept_comment" in body["acceptance"]["missing"]
    assert "done" not in body["acceptance"]["missing"]


def test_evidence_l2_via_claimed_event(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="리뷰 태스크", status="done", result="ok")
    insert_run(db, "t_1", "dori", "done", "completed", 100, 200, summary="리뷰 승인")
    insert_event(db, "t_1", "claimed", 90,
                 payload={"run_id": 1, "source_status": "review"}, run_id=1)
    insert_comment(db, "t_1", "coco", "acceptance: 승인합니다", 300)
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    l2 = [i for i in body["items"] if i["tier"] == 2]
    assert len(l2) == 1
    assert l2[0]["verified"] is True
    # done + L2 + accept_comment 모두 충족 → L5 (SPEC §9 L5 행)
    assert body["acceptance"]["l5"] is True
    assert body["acceptance"]["by"] == "coco"


def test_evidence_l2_not_completed_run(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="미완료 리뷰")
    insert_run(db, "t_1", "dori", "running", None, 100, None, summary="진행중")
    insert_event(db, "t_1", "claimed", 90,
                 payload={"run_id": 1, "source_status": "review"}, run_id=1)
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    assert not any(i["tier"] == 2 and i["verified"] for i in body["items"])
    assert "l2_review" in body["acceptance"]["missing"]


def test_evidence_ci_valid_url(client, hermes_home, monkeypatch):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="CI 태스크")
    url = "https://github.com/NotoriousH2/notolab-agent-team-cockpit/actions/runs/12345"
    insert_comment(db, "t_1", "kongyi", f"evidence:ci {url}", 100)
    monkeypatch.setattr(
        plugin_api, "_github_run_status",
        lambda u: ("success", "CI success / success"),
    )
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    ci = [i for i in body["items"] if i["tier"] == 3]
    assert len(ci) == 1
    assert ci[0]["verified"] is True
    assert ci[0]["source"] == "github"
    assert ci[0]["ref"]["url"] == url


def test_evidence_ci_invalid_url(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="CI 유효하지 않음")
    insert_comment(db, "t_1", "kongyi", "evidence:ci ftp://example.com/x", 100)
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    ci = [i for i in body["items"] if i["tier"] == 3]
    assert len(ci) == 1
    assert ci[0]["verified"] is False
    assert "유효하지 않은 링크" in ci[0]["detail_ko"]


def test_evidence_browser_with_screenshot(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="브라우저 태스크")
    insert_attachment(db, "t_1", "shot.png", "image/png", 500, "bori", 100)
    insert_comment(db, "t_1", "bori", "evidence:browser http://localhost:8787/cockpit", 110)
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    br = [i for i in body["items"] if i["tier"] == 4]
    assert len(br) == 1
    assert br[0]["verified"] is True


def test_evidence_accept(client, hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="수락 태스크", status="done", result="ok")
    insert_run(db, "t_1", "dori", "done", "completed", 100, 200, summary="리뷰")
    insert_event(db, "t_1", "claimed", 90,
                 payload={"run_id": 1, "source_status": "review"}, run_id=1)
    insert_comment(db, "t_1", "coco",
                   "evidence:accept https://github.com/NotoriousH2/notolab-agent-team-cockpit/pull/1",
                   300)
    r = client.get(f"{PREFIX}/evidence/t_1")
    body = r.json()
    acc = [i for i in body["items"] if i["tier"] == 5]
    assert len(acc) == 1
    assert acc[0]["verified"] is True
    assert body["acceptance"]["l5"] is True


def test_evidence_task_not_found(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/evidence/ghost")
    assert r.status_code == 404
    assert r.json() == {"error": "task_not_found"}
