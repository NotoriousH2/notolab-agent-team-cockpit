#!/usr/bin/env python3
"""NotoLAB Agent Team Cockpit — performance benchmark runner (P1-P8, P12, P15a)."""
from __future__ import annotations

import argparse
import gc
import json
import os
import random
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run performance benchmarks")
    p.add_argument("--dataset", required=True, choices=["d1", "d2", "d3"])
    p.add_argument("--repeat", type=int, required=True)
    return p.parse_args()


# ---------------------------------------------------------------------------
# Percentile (linear interpolation)
# ---------------------------------------------------------------------------

def percentile_linear(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


# ---------------------------------------------------------------------------
# Fixture loading
# ---------------------------------------------------------------------------

def load_fixture(dataset: str) -> dict:
    base = Path(__file__).resolve().parent.parent / "dashboard" / "fixtures"
    path = base / f"perf-{dataset}.json"
    if not path.exists():
        print(f"FAIL: fixture not found: {path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# SQLite seeding
# ---------------------------------------------------------------------------

def seed_db(db_path: Path, fixture: dict) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    try:
        cur = conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                title TEXT,
                body TEXT,
                assignee TEXT,
                status TEXT,
                block_kind TEXT,
                priority INTEGER DEFAULT 0,
                tenant TEXT,
                created_at INTEGER,
                started_at INTEGER,
                completed_at INTEGER,
                current_run_id TEXT,
                last_heartbeat_at INTEGER,
                consecutive_failures INTEGER DEFAULT 0,
                goal_mode INTEGER DEFAULT 0,
                model_override TEXT,
                provider_override TEXT,
                branch_name TEXT,
                project_id TEXT,
                workspace_kind TEXT,
                workspace_path TEXT,
                skills TEXT,
                result TEXT,
                last_failure_error TEXT,
                max_runtime_seconds INTEGER
            );
            CREATE TABLE IF NOT EXISTS task_links (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_id TEXT,
                child_id TEXT
            );
            CREATE TABLE IF NOT EXISTS task_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT,
                author TEXT,
                body TEXT,
                created_at INTEGER
            );
            CREATE TABLE IF NOT EXISTS task_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT,
                run_id TEXT,
                kind TEXT,
                payload TEXT,
                created_at INTEGER
            );
            CREATE TABLE IF NOT EXISTS task_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT,
                profile TEXT,
                status TEXT,
                outcome TEXT,
                summary TEXT,
                metadata TEXT,
                error TEXT,
                started_at INTEGER,
                ended_at INTEGER
            );
            CREATE TABLE IF NOT EXISTS task_attachments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT,
                filename TEXT,
                content_type TEXT,
                size INTEGER,
                uploaded_by TEXT,
                created_at INTEGER
            );
        """)

        tasks_raw = fixture.get("tasks", {})
        tasks = list(tasks_raw.values()) if isinstance(tasks_raw, dict) else tasks_raw
        comments = fixture.get("comments", [])
        events = fixture.get("events", [])
        runs = fixture.get("runs", [])

        task_rows = []
        for t in tasks:
            task_rows.append((
                t.get("id"), t.get("title"), t.get("body"), t.get("assignee"),
                t.get("status"), t.get("block_kind"), t.get("priority", 0),
                t.get("tenant"), t.get("created_at"), t.get("started_at"),
                t.get("completed_at"), t.get("current_run_id"),
                t.get("last_heartbeat_at"), t.get("consecutive_failures", 0),
                t.get("goal_mode", 0), t.get("model_override"),
                t.get("provider_override"), t.get("branch_name"),
                t.get("project_id"), t.get("workspace_kind"),
                t.get("workspace_path"), t.get("skills"), t.get("result"),
                t.get("last_failure_error"), t.get("max_runtime_seconds"),
            ))
        cur.executemany("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", task_rows)

        comment_rows = []
        for c in comments:
            comment_rows.append((
                c.get("id"), c.get("task_id"), c.get("author"),
                c.get("body"), c.get("created_at"),
            ))
        cur.executemany("INSERT INTO task_comments (id, task_id, author, body, created_at) VALUES (?,?,?,?,?)", comment_rows)

        event_rows = []
        for e in events:
            payload = e.get("payload")
            if isinstance(payload, dict):
                payload = json.dumps(payload)
            event_rows.append((
                e.get("id"), e.get("task_id"), e.get("run_id"),
                e.get("kind"), payload, e.get("created_at"),
            ))
        cur.executemany("INSERT INTO task_events (id, task_id, run_id, kind, payload, created_at) VALUES (?,?,?,?,?,?)", event_rows)

        run_rows = []
        for r in runs:
            metadata = r.get("metadata")
            if isinstance(metadata, dict):
                metadata = json.dumps(metadata)
            run_rows.append((
                r.get("id"), r.get("task_id"), r.get("profile"),
                r.get("status"), r.get("outcome"), r.get("summary"),
                metadata, r.get("error"), r.get("started_at"),
                r.get("ended_at"),
            ))
        cur.executemany("INSERT INTO task_runs (id, task_id, profile, status, outcome, summary, metadata, error, started_at, ended_at) VALUES (?,?,?,?,?,?,?,?,?,?)", run_rows)

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

def setup_app(tmp_dir: Path, fixture: dict) -> Any:
    hermes_home = tmp_dir / "hermes"
    kanban_home = tmp_dir / "kanban"
    fixture_dir = hermes_home / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    source_fixture_dir = Path(__file__).resolve().parent.parent / "dashboard" / "fixtures"
    for source in source_fixture_dir.glob("*.json"):
        (fixture_dir / source.name).write_bytes(source.read_bytes())
    board_dir = kanban_home / "kanban" / "boards" / "perf"
    board_dir.mkdir(parents=True, exist_ok=True)

    board_json = board_dir / "board.json"
    board_json.write_text(json.dumps({"name": "perf", "archived": False}), encoding="utf-8")

    db_path = board_dir / "kanban.db"
    seed_db(db_path, fixture)

    os.environ["HERMES_HOME"] = str(hermes_home)
    os.environ["HERMES_KANBAN_HOME"] = str(kanban_home)
    os.environ["HERMES_KANBAN_BOARD"] = "perf"
    os.environ.pop("HERMES_KANBAN_DB", None)

    # Import plugin_api
    plugin_dir = Path(__file__).resolve().parent.parent / "dashboard"
    if str(plugin_dir) not in sys.path:
        sys.path.insert(0, str(plugin_dir))

    import plugin_api
    resolved_db = plugin_api._board_db_path("perf").resolve()
    if resolved_db != db_path.resolve():
        raise RuntimeError(f"benchmark DB isolation failed: {resolved_db} != {db_path.resolve()}")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    app.include_router(plugin_api.router, prefix="/api/plugins/notolab-agent-team-cockpit")
    client = TestClient(app)
    return client, db_path


# ---------------------------------------------------------------------------
# Benchmark helpers
# ---------------------------------------------------------------------------

def measure_endpoint(client: Any, url: str, repeat: int) -> tuple[list[float], list[Optional[int]], int]:
    """Returns (latencies_ms, payload_sizes_bytes, failures)."""
    latencies = []
    sizes = []
    failures = 0
    for _ in range(repeat):
        t0 = time.perf_counter()
        try:
            resp = client.get(url)
            if resp.status_code != 200:
                failures += 1
                latencies.append((time.perf_counter() - t0) * 1000.0)
                sizes.append(None)
                continue
            data = resp.json()
            elapsed = (time.perf_counter() - t0) * 1000.0
            latencies.append(elapsed)
            sizes.append(len(json.dumps(data).encode("utf-8")))
        except Exception:
            failures += 1
            latencies.append((time.perf_counter() - t0) * 1000.0)
            sizes.append(None)
    return latencies, sizes, failures


def find_busiest_task(fixture: dict) -> str:
    """Find task with most comments + events."""
    counts: dict[str, int] = {}
    for c in fixture.get("comments", []):
        tid = c.get("task_id")
        if tid:
            counts[tid] = counts.get(tid, 0) + 1
    for e in fixture.get("events", []):
        tid = e.get("task_id")
        if tid:
            counts[tid] = counts.get(tid, 0) + 1
    if not counts:
        tasks = fixture.get("tasks", {})
        if isinstance(tasks, dict):
            return next(iter(tasks), "t_p0001")
        return tasks[0]["id"] if tasks else "t_p0001"
    return max(counts, key=counts.get)


# ---------------------------------------------------------------------------
# P8: WebSocket test
# ---------------------------------------------------------------------------

def test_websocket(client: Any, db_path: Path) -> tuple[Optional[float], bool]:
    """Test WS event frame latency. Returns (latency_ms, success)."""
    try:
        with client.websocket_connect("/api/plugins/notolab-agent-team-cockpit/events?board=perf") as ws:
            # Insert a new event to trigger a frame
            conn = sqlite3.connect(str(db_path))
            try:
                cur = conn.cursor()
                cur.execute("SELECT MAX(id) FROM task_events")
                row = cur.fetchone()
                max_id = row[0] if row and row[0] else 0
                new_id = max_id + 1
                cur.execute(
                    "INSERT INTO task_events (id, task_id, run_id, kind, payload, created_at) VALUES (?,?,?,?,?,?)",
                    (new_id, "t_p0001", None, "heartbeat", json.dumps({"note": "bench"}), int(time.time())),
                )
                conn.commit()
            finally:
                conn.close()

            t0 = time.perf_counter()
            data = ws.receive_json()
            elapsed = (time.perf_counter() - t0) * 1000.0
            if "events" in data and len(data["events"]) > 0:
                return elapsed, True
            return elapsed, False
    except Exception:
        return None, False


# ---------------------------------------------------------------------------
# P12/P15a: build_conversation benchmark
# ---------------------------------------------------------------------------

def benchmark_build_conversation(fixture: dict, repeat: int) -> tuple[list[float], list[float], int, int]:
    """Returns (latencies_ms, rates_events_per_s, n_out, expected_len)."""
    plugin_dir = Path(__file__).resolve().parent.parent / "dashboard"
    if str(plugin_dir) not in sys.path:
        sys.path.insert(0, str(plugin_dir))
    import plugin_api

    events = fixture.get("events", [])
    comments = fixture.get("comments", [])
    runs = fixture.get("runs", [])
    tasks_raw = fixture.get("tasks", {})
    tasks = tasks_raw if isinstance(tasks_raw, dict) else {t["id"]: t for t in tasks_raw}

    expected_conversation = fixture.get("expected_conversation")
    expected_len = len(expected_conversation) if isinstance(expected_conversation, list) else None
    if expected_len is None:
        # Compute expected: events - commented - M_run + comments + runs
        # M_run = outcome events with run_id matching actual runs
        run_ids = {r["id"] for r in runs}
        outcome_kinds = {"completed", "timed_out", "crashed", "spawn_failed", "gave_up"}
        m_run = sum(1 for e in events if e.get("kind") in outcome_kinds and e.get("run_id") in run_ids)
        commented_count = sum(1 for e in events if e.get("kind") == "commented")
        expected_len = len(events) - commented_count - m_run + len(comments) + len(runs)

    # Warmup
    plugin_api.build_conversation(events, comments, runs, tasks)

    latencies = []
    rates = []
    n_out = 0
    for _ in range(repeat):
        # Mapping creates only acyclic dict/list output. Collect before each
        # sample and exclude unrelated cyclic-GC scheduling from the pure
        # operation interval required by P12/P15a.
        gc.collect()
        gc_was_enabled = gc.isenabled()
        if gc_was_enabled:
            gc.disable()
        try:
            t0 = time.perf_counter()
            result = plugin_api.build_conversation(events, comments, runs, tasks)
            elapsed = time.perf_counter() - t0
        finally:
            if gc_was_enabled:
                gc.enable()
        latencies.append(elapsed * 1000.0)
        n_out = len(result)
        if elapsed > 0:
            rates.append(n_out / elapsed)

    return latencies, rates, n_out, expected_len


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    args = parse_args()
    dataset = args.dataset
    repeat = args.repeat

    fixture = load_fixture(dataset)

    with tempfile.TemporaryDirectory(prefix="hermes_bench_") as tmp:
        tmp_dir = Path(tmp)
        client, db_path = setup_app(tmp_dir, fixture)

        results: dict[str, Any] = {
            "dataset": dataset,
            "repeat": repeat,
            "metrics": {},
            "failures": 0,
            "overall": "PASS",
        }

        all_pass = True

        # --- P1/P2: GET /board latency ---
        board_url = "/api/plugins/notolab-agent-team-cockpit/board?board=perf"
        # Warmup
        client.get(board_url)
        latencies, sizes, failures = measure_endpoint(client, board_url, repeat)
        results["failures"] += failures
        sorted_lat = sorted(latencies)
        p95 = percentile_linear(sorted_lat, 95)
        p50 = percentile_linear(sorted_lat, 50)
        mean = sum(latencies) / len(latencies) if latencies else 0
        mx = max(latencies) if latencies else 0

        if dataset == "d2":
            threshold = 150.0
            metric_name = "P1"
        elif dataset == "d3":
            threshold = 500.0
            metric_name = "P2"
        else:
            threshold = None
            metric_name = "P1"

        if threshold is not None:
            passed = p95 <= threshold and failures <= repeat * 0.01
            if not passed:
                all_pass = False
            results["metrics"][metric_name] = {
                "mean": mean, "p50": p50, "p95": p95, "max": mx,
                "threshold": threshold, "pass": passed,
                "raw_samples": latencies,
            }
            print(f"{metric_name} board: p95={p95:.1f}ms threshold={threshold}ms {'PASS' if passed else 'FAIL'}")

        # --- P3/P4: GET /board payload size ---
        if dataset in ("d2", "d3"):
            valid_sizes = [s for s in sizes if s is not None]
            if valid_sizes:
                max_size = max(valid_sizes)
                if dataset == "d2":
                    threshold = 1.5 * 1024 * 1024
                    metric_name = "P3"
                else:
                    threshold = 15 * 1024 * 1024
                    metric_name = "P4"
                passed = max_size <= threshold
                if not passed:
                    all_pass = False
                results["metrics"][metric_name] = {
                    "max_bytes": max_size,
                    "threshold": threshold,
                    "pass": passed,
                    "raw_samples": valid_sizes,
                }
                print(f"{metric_name} payload: max={max_size/1024/1024:.2f}MB threshold={threshold/1024/1024:.1f}MB {'PASS' if passed else 'FAIL'}")

        # --- P5: GET /tasks/{id} busiest (D2) ---
        if dataset == "d2":
            busiest = find_busiest_task(fixture)
            task_url = f"/api/plugins/notolab-agent-team-cockpit/tasks/{busiest}?board=perf"
            client.get(task_url)  # warmup
            latencies, sizes, failures = measure_endpoint(client, task_url, repeat)
            results["failures"] += failures
            sorted_lat = sorted(latencies)
            p95 = percentile_linear(sorted_lat, 95)
            p50 = percentile_linear(sorted_lat, 50)
            mean = sum(latencies) / len(latencies) if latencies else 0
            mx = max(latencies) if latencies else 0
            threshold = 100.0
            passed = p95 <= threshold and failures <= repeat * 0.01
            if not passed:
                all_pass = False
            results["metrics"]["P5"] = {
                "task_id": busiest,
                "mean": mean, "p50": p50, "p95": p95, "max": mx,
                "threshold": threshold, "pass": passed,
                "raw_samples": latencies,
            }
            print(f"P5 task detail: p95={p95:.1f}ms threshold={threshold}ms {'PASS' if passed else 'FAIL'}")

        # --- P6: GET /tasks/{id}/conversation (D3) ---
        if dataset == "d3":
            busiest = find_busiest_task(fixture)
            conv_url = f"/api/plugins/notolab-agent-team-cockpit/tasks/{busiest}/conversation?board=perf"
            client.get(conv_url)  # warmup
            latencies, sizes, failures = measure_endpoint(client, conv_url, repeat)
            results["failures"] += failures
            sorted_lat = sorted(latencies)
            p95 = percentile_linear(sorted_lat, 95)
            p50 = percentile_linear(sorted_lat, 50)
            mean = sum(latencies) / len(latencies) if latencies else 0
            mx = max(latencies) if latencies else 0
            valid_sizes = [s for s in sizes if s is not None]
            max_size = max(valid_sizes) if valid_sizes else 0
            threshold_ms = 1000.0
            threshold_bytes = 10 * 1024 * 1024
            passed = p95 <= threshold_ms and max_size <= threshold_bytes and failures <= repeat * 0.01
            if not passed:
                all_pass = False
            results["metrics"]["P6"] = {
                "task_id": busiest,
                "mean": mean, "p50": p50, "p95": p95, "max": mx,
                "max_bytes": max_size,
                "threshold_ms": threshold_ms,
                "threshold_bytes": threshold_bytes,
                "pass": passed,
                "raw_samples": latencies,
            }
            print(f"P6 conversation: p95={p95:.1f}ms max_payload={max_size/1024/1024:.2f}MB {'PASS' if passed else 'FAIL'}")

        # --- P7: GET /replay/demo-lecture ---
        replay_url = "/api/plugins/notolab-agent-team-cockpit/replay/demo-lecture"
        client.get(replay_url)  # warmup
        latencies, sizes, failures = measure_endpoint(client, replay_url, repeat)
        results["failures"] += failures
        sorted_lat = sorted(latencies)
        p95 = percentile_linear(sorted_lat, 95)
        p50 = percentile_linear(sorted_lat, 50)
        mean = sum(latencies) / len(latencies) if latencies else 0
        mx = max(latencies) if latencies else 0
        threshold = 50.0
        passed = p95 <= threshold and failures <= repeat * 0.01
        if not passed:
            all_pass = False
        results["metrics"]["P7"] = {
            "mean": mean, "p50": p50, "p95": p95, "max": mx,
            "threshold": threshold, "pass": passed,
            "raw_samples": latencies,
        }
        print(f"P7 replay: p95={p95:.1f}ms threshold={threshold}ms {'PASS' if passed else 'FAIL'}")

        # --- P8: WebSocket (D3) ---
        if dataset == "d3":
            ws_latency, ws_ok = test_websocket(client, db_path)
            threshold = 2000.0
            passed = ws_ok and ws_latency is not None and ws_latency <= threshold
            if not passed:
                all_pass = False
            results["metrics"]["P8"] = {
                "latency_ms": ws_latency,
                "threshold": threshold,
                "pass": passed,
            }
            print(f"P8 websocket: latency={ws_latency if ws_latency is not None else 'N/A'}ms threshold={threshold}ms {'PASS' if passed else 'FAIL'}")

        # --- P12/P15a shared unpaced mapping samples (D3) ---
        mapping_latencies: list[float] = []
        mapping_rates: list[float] = []
        mapping_n_out = 0
        mapping_expected_len = 0
        if dataset == "d3":
            mapping_latencies, mapping_rates, mapping_n_out, mapping_expected_len = benchmark_build_conversation(fixture, 5)
            sorted_lat = sorted(mapping_latencies)
            p95 = percentile_linear(sorted_lat, 95)
            p50 = percentile_linear(sorted_lat, 50)
            mean = sum(mapping_latencies) / len(mapping_latencies) if mapping_latencies else 0
            mx = max(mapping_latencies) if mapping_latencies else 0
            threshold = 200.0
            passed = p95 <= threshold
            if not passed:
                all_pass = False
            results["metrics"]["P12"] = {
                "mean": mean, "p50": p50, "p95": p95, "max": mx,
                "threshold": threshold, "pass": passed,
                "raw_samples": mapping_latencies,
                "gc_method": "collect before sample; disable cyclic GC during acyclic mapping interval",
            }
            print(f"P12 build_conversation: p95={p95:.1f}ms threshold={threshold}ms {'PASS' if passed else 'FAIL'}")

        # --- P15a: build_conversation throughput (D3) ---
        if dataset == "d3":
            # Reuse the exact same five unpaced samples measured for P12.
            if mapping_n_out != mapping_expected_len:
                print(f"FAIL: P15a N_out={mapping_n_out} != expected={mapping_expected_len}")
                all_pass = False
                results["metrics"]["P15a"] = {
                    "n_out": mapping_n_out,
                    "expected": mapping_expected_len,
                    "pass": False,
                    "error": "N_out mismatch",
                }
            else:
                in_range = 49600 <= mapping_n_out <= 52500
                min_rate = min(mapping_rates) if mapping_rates else 0
                passed = in_range and min_rate >= 60.0
                if not passed:
                    all_pass = False
                results["metrics"]["P15a"] = {
                    "n_out": mapping_n_out,
                    "expected": mapping_expected_len,
                    "in_range": in_range,
                    "min_rate": min_rate,
                    "rates": mapping_rates,
                    "threshold_rate": 60.0,
                    "pass": passed,
                }
                print(f"P15a throughput: N_out={mapping_n_out} min_rate={min_rate:.1f}ev/s threshold=60ev/s {'PASS' if passed else 'FAIL'}")

        # --- Overall ---
        results["overall"] = "PASS" if all_pass else "FAIL"

        # Write results
        results_path = Path(__file__).resolve().parent / f"results-{dataset}.json"
        with open(results_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"Results written to {results_path}")

    if not all_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()
