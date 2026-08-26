"""Scenario pack loader + read-only API tests (docs/SCENARIO_PACK_PROTOCOL.md).

Covers SP-02..SP-09 and the AC-L01/AC-L02/AC-L03 error contracts:
deterministic validation errors, 404/400 bodies, no traceback/path leakage,
byte-identical responses, plugin-local fallback for active installs.
"""

from __future__ import annotations

import copy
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
CANONICAL_ID = "lecture-done-vs-l5"
CANONICAL_PACK = (
    REPO / "dashboard" / "scenarios" / CANONICAL_ID / "scenario-pack.json"
)


@pytest.fixture()
def client(hermes_home):
    app = FastAPI()
    app.include_router(plugin_api.router, prefix=PREFIX)
    return TestClient(app)


def _write_pack(home: Path, scenario_id: str, data: dict) -> Path:
    d = home / "scenarios" / scenario_id
    d.mkdir(parents=True, exist_ok=True)
    p = d / "scenario-pack.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def _load_canonical() -> dict:
    return json.loads(CANONICAL_PACK.read_text(encoding="utf-8"))


def _mutate(base: dict, path: list, value) -> dict:
    """Deep-copy base and set base[path[0]][path[1]]... = value (list index or key)."""
    d = copy.deepcopy(base)
    node = d
    for step in path[:-1]:
        node = node[step]
    node[path[-1]] = value
    return d


# ---------------------------------------------------------------------------
# SP-02 / SP-03 / SP-04 / SP-05 / SP-06 — canonical pack passes all validation
# ---------------------------------------------------------------------------


def test_canonical_pack_passes_validation():
    violations = plugin_api.validate_scenario_pack(_load_canonical())
    assert violations == []


def test_canonical_pack_sum_and_chapters():
    d = _load_canonical()
    ch = d["chapters"]
    assert 5 <= len(ch) <= 8
    assert sum(c["duration_minutes"] for c in ch) == d["metadata"]["duration_minutes"]
    assert d["metadata"]["duration_minutes"] == 75
    ids = [c["id"] for c in ch]
    assert len(ids) == len(set(ids))


def test_canonical_pack_choice_rubrics():
    d = _load_canonical()
    for cp in d["checkpoints"]:
        for ch in cp["choices"]:
            r = ch["rubric"]
            assert set(r) == {
                "EVIDENCE_GROUNDING",
                "REVIEWER_INDEPENDENCE",
                "AUDIT_TRAIL",
                "SECURITY_HYGIENE",
                "CONTRACT_INTEGRITY",
            }
            assert all(isinstance(v, int) and 0 <= v <= 2 for v in r.values())
            assert 0 <= sum(r.values()) <= 10


# ---------------------------------------------------------------------------
# V-* cross-field rules — deterministic violation codes and JSONPath paths
# ---------------------------------------------------------------------------


def test_v_sum_violation():
    d = _mutate(_load_canonical(), ["metadata", "duration_minutes"], 76)
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-SUM" in codes


def test_v_sum_violation_path():
    d = _mutate(_load_canonical(), ["metadata", "duration_minutes"], 76)
    vs = plugin_api.validate_scenario_pack(d)
    assert any(
        v["code"] == "V-SUM" and v["path"] == "$.metadata.duration_minutes"
        for v in vs
    )


def test_v_unique_chapter_id():
    d = _mutate(_load_canonical(), ["chapters", 1, "id"], "C1")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-UNIQUE" in codes


def test_v_order_chapter_ids():
    d = _load_canonical()
    d["chapters"][0]["id"], d["chapters"][1]["id"] = "C2", "C1"
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-ORDER" in codes


def test_v_ref_objective_chapter():
    d = _mutate(_load_canonical(), ["learning_objectives", 0, "chapters"], ["C99"])
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_ref_checkpoint_chapter():
    d = _mutate(_load_canonical(), ["checkpoints", 0, "chapter"], "C99")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_ref_checkpoint_id_segment():
    d = _load_canonical()
    d["checkpoints"][0]["id"] = "CP-C99-01"
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_ref_frame_chapter():
    d = _mutate(_load_canonical(), ["replay", "frames", 0, "chapter"], "C99")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_ref_frame_event_cursor():
    d = _mutate(_load_canonical(), ["replay", "frames", 0, "event_cursor"], 999)
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_ref_frame_focus_task():
    d = _mutate(_load_canonical(), ["replay", "frames", 0, "focus", "ref"], "t_ghost")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_ref_fixture_missing_file():
    d = _mutate(_load_canonical(), ["replay", "fixture"], "dashboard/fixtures/ghost.json")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-REF" in codes


def test_v_order_frames():
    d = _load_canonical()
    d["replay"]["frames"][0]["chapter"], d["replay"]["frames"][1]["chapter"] = (
        "C2",
        "C1",
    )
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-ORDER" in codes


def test_v_safety_html_tag():
    d = _mutate(_load_canonical(), ["metadata", "title"], "x <script>alert(1)</script>")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-SAFETY" in codes


def test_v_safety_javascript_uri():
    d = _mutate(_load_canonical(), ["metadata", "summary"], "go javascript:alert(1) now")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-SAFETY" in codes


def test_v_safety_data_uri():
    d = _mutate(_load_canonical(), ["metadata", "summary"], "see data:text/html,hi")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-SAFETY" in codes


def test_v_safety_template_marker():
    d = _mutate(_load_canonical(), ["metadata", "summary"], "hi {{ user }}")
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-SAFETY" in codes


def test_v_safety_secret_pattern():
    d = _mutate(
        _load_canonical(),
        ["metadata", "summary"],
        "key AKIA0123456789ABCDEF here",
    )
    codes = [v["code"] for v in plugin_api.validate_scenario_pack(d)]
    assert "V-SAFETY" in codes


def test_v_safety_violation_path():
    d = _mutate(_load_canonical(), ["metadata", "title"], "x <b>bold</b>")
    vs = plugin_api.validate_scenario_pack(d)
    assert any(
        v["code"] == "V-SAFETY" and v["path"] == "$.metadata.title" for v in vs
    )


def test_violation_shape():
    d = _mutate(_load_canonical(), ["metadata", "duration_minutes"], 76)
    for v in plugin_api.validate_scenario_pack(d):
        assert set(v) == {"path", "code", "message"}
        assert v["path"].startswith("$.")


# ---------------------------------------------------------------------------
# GET /scenarios — list (deterministic, read-only)
# ---------------------------------------------------------------------------


def test_list_scenarios_canonical(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/scenarios")
    assert r.status_code == 200
    body = r.json()
    assert body["scenarios"] == [
        {
            "id": CANONICAL_ID,
            "title": "에이전트는 완료했다고 말했지만, 정말 완료됐는가?",
            "language": "ko",
            "level": "intro",
            "duration_minutes": 75,
            "chapter_count": 8,
            "checkpoint_count": 7,
        }
    ]


def test_list_scenarios_deterministic_bytes(client, hermes_home):
    make_board(hermes_home, "default")
    r1 = client.get(f"{PREFIX}/scenarios")
    r2 = client.get(f"{PREFIX}/scenarios")
    assert r1.content == r2.content


def test_list_scenarios_no_scenarios_dir(client, hermes_home, monkeypatch, tmp_path):
    make_board(hermes_home, "default")
    plugin = tmp_path / "installed-plugin" / "dashboard"
    plugin.mkdir(parents=True)
    monkeypatch.setattr(plugin_api, "__file__", str(plugin / "plugin_api.py"))
    r = client.get(f"{PREFIX}/scenarios")
    assert r.status_code == 404
    assert r.json() == {"error": "no_scenarios_installed"}


def test_list_scenarios_empty_dir(client, hermes_home, monkeypatch, tmp_path):
    make_board(hermes_home, "default")
    plugin = tmp_path / "installed-plugin" / "dashboard"
    (plugin / "scenarios").mkdir(parents=True)
    monkeypatch.setattr(plugin_api, "__file__", str(plugin / "plugin_api.py"))
    r = client.get(f"{PREFIX}/scenarios")
    assert r.status_code == 404
    assert r.json() == {"error": "no_scenarios_installed"}


def test_list_scenarios_invalid_pack_excluded(client, hermes_home):
    make_board(hermes_home, "default")
    bad = _mutate(_load_canonical(), ["metadata", "duration_minutes"], 76)
    _write_pack(hermes_home, "bad-pack", bad)
    r = client.get(f"{PREFIX}/scenarios")
    assert r.status_code == 200
    assert [s["id"] for s in r.json()["scenarios"]] == [CANONICAL_ID]


# ---------------------------------------------------------------------------
# GET /scenarios/{scenario_id} — detail
# ---------------------------------------------------------------------------


def test_detail_canonical(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/scenarios/{CANONICAL_ID}")
    assert r.status_code == 200
    body = r.json()
    assert body["scenario_id"] == CANONICAL_ID
    assert body["pack"]["metadata"]["id"] == CANONICAL_ID
    assert body["pack"]["protocol"] == "scenario-pack"
    assert body["pack"]["protocol_version"] == "1.0"


def test_detail_deterministic_bytes(client, hermes_home):
    make_board(hermes_home, "default")
    r1 = client.get(f"{PREFIX}/scenarios/{CANONICAL_ID}")
    r2 = client.get(f"{PREFIX}/scenarios/{CANONICAL_ID}")
    assert r1.content == r2.content


def test_detail_unknown_404(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/scenarios/ghost-scenario")
    assert r.status_code == 404
    assert r.json() == {"error": "unknown_scenario", "scenario_id": "ghost-scenario"}


def test_detail_invalid_pack_400_contract(client, hermes_home):
    make_board(hermes_home, "default")
    bad = _mutate(_load_canonical(), ["metadata", "duration_minutes"], 76)
    _write_pack(hermes_home, "bad-pack", bad)
    r = client.get(f"{PREFIX}/scenarios/bad-pack")
    assert r.status_code == 400
    body = r.json()
    assert body["error"] == "schema_violation"
    assert body["scenario_id"] == "bad-pack"
    assert isinstance(body["violations"], list) and body["violations"]
    for v in body["violations"]:
        assert set(v) == {"path", "code", "message"}
        assert v["path"].startswith("$.")
    assert any(v["code"] == "V-SUM" for v in body["violations"])


def test_detail_400_no_traceback_or_paths(client, hermes_home):
    make_board(hermes_home, "default")
    bad = _mutate(_load_canonical(), ["metadata", "duration_minutes"], 76)
    _write_pack(hermes_home, "bad-pack", bad)
    r = client.get(f"{PREFIX}/scenarios/bad-pack")
    text = r.text
    assert "Traceback" not in text
    assert "File \"" not in text
    assert str(hermes_home) not in text
    assert str(REPO) not in text


def test_detail_bad_id_404(client, hermes_home):
    make_board(hermes_home, "default")
    r = client.get(f"{PREFIX}/scenarios/UPPER_CASE")
    assert r.status_code == 404
    assert r.json() == {
        "error": "unknown_scenario",
        "scenario_id": "UPPER_CASE",
    }


def test_detail_home_override_pack(client, hermes_home):
    make_board(hermes_home, "default")
    d = _load_canonical()
    d["metadata"]["id"] = "home-pack"
    d["metadata"]["title"] = "홈 오버라이드 팩"
    _write_pack(hermes_home, "home-pack", d)
    fx = hermes_home / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    (fx / "demo-lecture.json").write_text(
        (REPO / "dashboard" / "fixtures" / "demo-lecture.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    r = client.get(f"{PREFIX}/scenarios/home-pack")
    assert r.status_code == 200
    assert r.json()["pack"]["metadata"]["title"] == "홈 오버라이드 팩"


def test_detail_falls_back_to_installed_plugin(client, hermes_home, monkeypatch, tmp_path):
    """Active installs keep bundled scenarios beside plugin_api.py."""
    make_board(hermes_home, "default")
    plugin = tmp_path / "installed-plugin" / "dashboard"
    (plugin / "scenarios" / CANONICAL_ID).mkdir(parents=True)
    (plugin / "scenarios" / CANONICAL_ID / "scenario-pack.json").write_text(
        CANONICAL_PACK.read_text(encoding="utf-8"), encoding="utf-8"
    )
    # Active install: fixture lives beside the installed scenarios dir.
    fx = hermes_home / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    (fx / "demo-lecture.json").write_text(
        (REPO / "dashboard" / "fixtures" / "demo-lecture.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    monkeypatch.setattr(plugin_api, "__file__", str(plugin / "plugin_api.py"))
    r = client.get(f"{PREFIX}/scenarios/{CANONICAL_ID}")
    assert r.status_code == 200
    assert r.json()["pack"]["metadata"]["id"] == CANONICAL_ID


def test_detail_no_scenarios_installed(client, hermes_home, monkeypatch, tmp_path):
    make_board(hermes_home, "default")
    plugin = tmp_path / "installed-plugin" / "dashboard"
    plugin.mkdir(parents=True)
    monkeypatch.setattr(plugin_api, "__file__", str(plugin / "plugin_api.py"))
    r = client.get(f"{PREFIX}/scenarios/{CANONICAL_ID}")
    assert r.status_code == 404
    assert r.json() == {
        "error": "unknown_scenario",
        "scenario_id": CANONICAL_ID,
    }
