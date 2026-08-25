"""Conversation mapping tests (TEACHING_EVENT_PROTOCOL.md §3/§4)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "dashboard"))

import plugin_api  # noqa: E402

from conftest import (  # noqa: E402
    insert_comment,
    insert_event,
    insert_run,
    insert_task,
    make_board,
)


def _rows(home, tid="t_1"):
    db = home / "kanban.db"
    import sqlite3

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        tasks = {
            r["id"]: dict(r)
            for r in conn.execute("SELECT * FROM tasks")
        }
        events = [dict(r) for r in conn.execute(
            "SELECT id, task_id, run_id, kind, payload, created_at "
            "FROM task_events WHERE task_id = ? ORDER BY id", (tid,))]
        comments = [dict(r) for r in conn.execute(
            "SELECT id, task_id, author, body, created_at "
            "FROM task_comments WHERE task_id = ? ORDER BY id", (tid,))]
        runs = [dict(r) for r in conn.execute(
            "SELECT id, task_id, profile, status, outcome, summary, metadata, "
            "error, started_at, ended_at FROM task_runs WHERE task_id = ? ORDER BY id",
            (tid,))]
    finally:
        conn.close()
    return events, comments, runs, tasks


def test_dedup_commented_event(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="dedup", assignee="nari")
    insert_event(db, "t_1", "commented", 100, payload={"comment_id": 1})
    insert_comment(db, "t_1", "nari", "본문", 100)
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    # only the comment row survives, not the 'commented' event
    assert len(conv) == 1
    assert conv[0]["kind"] == "comment"
    assert conv[0]["refs"] == [{"comment_id": 1}]


def test_dedup_run_end_event(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="run dedup", assignee="kongyi")
    insert_run(db, "t_1", "kongyi", "done", "completed", 100, 200, summary="ok")
    insert_event(db, "t_1", "completed", 200, payload={"run_id": 1}, run_id=1)
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    assert len(conv) == 1
    assert conv[0]["kind"] == "completed"
    assert conv[0]["refs"] == [{"run_id": 1}]


def test_stable_ordering_same_ts(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="order", assignee="nari")
    # same ts=100: event(id=1), comment(id=1), run(ended 100, id=1)
    insert_event(db, "t_1", "created", 100)
    insert_comment(db, "t_1", "nari", "동시", 100)
    insert_run(db, "t_1", "nari", "done", "completed", 50, 100, summary="s")
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    assert [e["kind"] for e in conv] == ["created", "comment", "completed"]
    assert [e["seq"] for e in conv] == [0, 1, 2]
    # refs distinguish sources
    assert conv[0]["refs"][0].get("event_id") == 1
    assert conv[1]["refs"][0].get("comment_id") == 1
    assert conv[2]["refs"][0].get("run_id") == 1


def test_comment_prefix_mapping(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="prefix", assignee="nari")
    insert_comment(db, "t_1", "nari", "[DECISION] 스코프 확정", 100)
    insert_comment(db, "t_1", "nari", "[HANDOFF] 다음 워커에게", 101)
    insert_comment(db, "t_1", "nari", "일반 댓글", 102)
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    kinds = [e["kind"] for e in conv]
    assert kinds == ["decision", "handoff", "comment"]
    assert conv[0]["title_ko"] == "[DECISION]"
    assert conv[0]["tier"] == 0
    assert conv[2]["title_ko"].startswith("댓글:")


def test_evidence_comment_mapping(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="ev", assignee="kongyi")
    url = "https://github.com/NotoriousH2/notolab-agent-team-cockpit/actions/runs/9"
    insert_comment(db, "t_1", "kongyi", f"evidence:ci {url}", 100)
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    assert conv[0]["kind"] == "evidence_ci"
    assert conv[0]["tier"] == 3
    assert conv[0]["body_ko"] == url


def test_review_approved_run(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="review", assignee="dori")
    insert_run(db, "t_1", "dori", "done", "completed", 100, 200, summary="승인")
    insert_event(db, "t_1", "claimed", 90,
                 payload={"run_id": 1, "source_status": "review"}, run_id=1)
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    kinds = [e["kind"] for e in conv]
    assert "review_approved" in kinds
    ev = next(e for e in conv if e["kind"] == "review_approved")
    assert ev["tier"] == 2
    assert ev["badge_ko"] == "독립 리뷰"


def test_run_failed_kind(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="fail", assignee="kongyi")
    insert_run(db, "t_1", "kongyi", "failed", "timed_out", 100, 200,
               summary=None, error="timeout")
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    assert conv[-1]["kind"] == "run_failed"
    assert "timed_out" in conv[-1]["title_ko"]


def test_key_order_and_speaker(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="keys", assignee="coco")
    insert_event(db, "t_1", "created", 100)
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    ev = conv[0]
    assert list(ev.keys()) == [
        "seq", "ts", "task_id", "tier", "speaker", "speaker_label_ko",
        "kind", "title_ko", "body_ko", "badge_ko", "refs",
    ]
    assert ev["speaker"] == "coco"
    assert ev["speaker_label_ko"] == "코코"
    assert ev["badge_ko"] == "실행 기록"


def test_null_ts_excluded(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="nullts", assignee="nari")
    import sqlite3

    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO task_events (task_id, run_id, kind, payload, created_at) "
        "VALUES ('t_1', NULL, 'heartbeat', NULL, -1)"
    )
    conn.commit()
    conn.close()
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    assert conv == []


def test_future_ts_degrades(hermes_home):
    home = hermes_home
    make_board(home, "default")
    db = home / "kanban.db"
    insert_task(db, "t_1", title="future", assignee="nari")
    import sqlite3, time

    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO task_events (task_id, run_id, kind, payload, created_at) "
        "VALUES ('t_1', NULL, 'heartbeat', NULL, ?)",
        (int(time.time()) + 999999,),
    )
    conn.commit()
    conn.close()
    events, comments, runs, tasks = _rows(home)
    conv = plugin_api.build_conversation(events, comments, runs, tasks)
    assert conv == []
