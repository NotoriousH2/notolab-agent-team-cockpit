from pathlib import Path
import re

CSS = (Path(__file__).resolve().parents[1] / "dashboard/dist/style.css").read_text(encoding="utf-8")


def blocks(selector: str) -> list[str]:
    matches = re.finditer(re.escape(selector) + r"\s*\{([^}]+)\}", CSS)
    result = [match.group(1) for match in matches]
    assert result, f"missing CSS rule: {selector}"
    return result


def rule(selector: str) -> str:
    return "\n".join(blocks(selector))


def px(selector: str) -> float:
    match = re.search(r"font-size:\s*([0-9.]+)px", rule(selector))
    assert match, f"missing font-size: {selector}"
    return float(match.group(1))


def test_projector_typography_hierarchy():
    assert px(".tk-instructor-panel") >= 18
    assert px(".tk-instructor-panel h2") >= 28
    assert px(".tk-instructor-panel h3") >= 24
    assert px(".tk-chapter-objective") >= 18
    assert px(".tk-rubric-feedback p") >= 18
    assert px(".tk-rubric-feedback li") >= 16


def test_teaching_controls_are_presentation_sized():
    controls = rule(".tk-note-controls button,\n.tk-chapter-nav button")
    assert "min-height: 44px" in controls
    assert "font-size: 16px" in controls


def test_live_replay_density_is_unchanged():
    assert px(".tk-cockpit-root") == 14


def test_instructor_nav_is_presentation_sized():
    header = rule('.tk-cockpit-root[data-mode="instructor"] .tk-cockpit-header h1')
    assert "font-size: 22px" in header
    mode = rule('.tk-cockpit-root[data-mode="instructor"] .tk-mode-btn')
    assert "min-height: 44px" in mode and "font-size: 16px" in mode
    board = rule('.tk-cockpit-root[data-mode="instructor"] .tk-board-select-label select')
    assert "min-height: 44px" in board and "font-size: 16px" in board


def test_mobile_typography_has_explicit_safe_scale():
    media = CSS.split("@media (max-width: 390px)", 1)[1]
    assert ".tk-instructor-panel h2" in media and "font-size: 24px" in media
    assert ".tk-instructor-panel h3" in media and "font-size: 21px" in media
    assert "grid-template-columns: 1fr" in media
