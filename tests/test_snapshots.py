"""
Snapshot tests for all reporter output formats: terminal (rich/ANSI-stripped),
markdown, and JSON.

Reporters are implemented by the reporter-engineer.  Until they land, these
tests are skipped.  When `promptredline.reporters` becomes importable, remove
the skip markers.

Checked-in expected snapshots live in tests/snapshots/{terminal,markdown,json}/.
The snapshot update workflow:
  1. Run with UPDATE_SNAPSHOTS=1 to regenerate.
  2. Review diffs, commit if correct.

Blocking symbol: `promptredline.reporters`
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

SNAPSHOTS_DIR = Path(__file__).parent / "snapshots"

# ---------------------------------------------------------------------------
# Guard: skip all reporter tests until reporters are implemented.
# ---------------------------------------------------------------------------
_REPORTERS_MISSING: bool
try:
    import promptredline.reporters as _reporters_mod  # type: ignore[import]

    _REPORTERS_MISSING = False
except ModuleNotFoundError:
    _REPORTERS_MISSING = True

SKIP_UNTIL_REPORTERS = pytest.mark.skipif(
    _REPORTERS_MISSING,
    reason=(
        "promptredline.reporters not yet implemented (blocked on reporter-engineer). "
        "Blocking symbol: promptredline.reporters"
    ),
)

# Also need the engine.
_ENGINE_MISSING: bool
try:
    from promptredline.rules.engine import run as _run  # type: ignore[import]

    _ENGINE_MISSING = False
except ModuleNotFoundError:
    _ENGINE_MISSING = True

SKIP_UNTIL_ENGINE = pytest.mark.skipif(
    _ENGINE_MISSING,
    reason=(
        "promptredline.rules.engine.run not yet implemented "
        "(blocked on diff-rules-engineer). "
        "Blocking symbol: promptredline.rules.engine.run"
    ),
)

UPDATE_SNAPSHOTS = os.environ.get("UPDATE_SNAPSHOTS", "0") == "1"

# The snapshot reference pair is pair_01 (has one clear finding).
_SNAPSHOT_PAIR_DIR = Path(__file__).parent / "corpus" / "rag_answering" / "pair_01"


def _get_reference_report() -> "promptredline.models.Report":  # type: ignore[name-defined]
    """Run engine on pair_01 to get a Report object for snapshot testing."""
    from promptredline.rules.engine import run  # type: ignore[import]

    before = (_SNAPSHOT_PAIR_DIR / "before.txt").read_text(encoding="utf-8")
    after = (_SNAPSHOT_PAIR_DIR / "after.txt").read_text(encoding="utf-8")
    return run(before=before, after=after, prompt_name="pair_01")


def _strip_ansi(text: str) -> str:
    """Remove ANSI escape codes for deterministic terminal snapshot comparison."""
    import re

    ansi_escape = re.compile(r"\x1b\[[0-9;]*m")
    return ansi_escape.sub("", text)


# ---------------------------------------------------------------------------
# JSON reporter snapshot
# ---------------------------------------------------------------------------

@SKIP_UNTIL_ENGINE
@SKIP_UNTIL_REPORTERS
def test_json_reporter_snapshot() -> None:
    """JSON reporter output must match checked-in snapshot."""
    from promptredline.reporters import json_reporter  # type: ignore[import]

    report = _get_reference_report()
    actual = json_reporter.render(report)

    snapshot_path = SNAPSHOTS_DIR / "json" / "pair_01.json"

    if UPDATE_SNAPSHOTS:
        snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        snapshot_path.write_text(actual, encoding="utf-8")
        pytest.skip("Snapshot updated; re-run without UPDATE_SNAPSHOTS to verify.")

    assert snapshot_path.exists(), (
        f"Snapshot not found at {snapshot_path}. "
        "Run with UPDATE_SNAPSHOTS=1 to generate."
    )
    expected = snapshot_path.read_text(encoding="utf-8")
    # Normalise JSON for comparison (key order may vary).
    assert json.loads(actual) == json.loads(expected), (
        "JSON reporter output does not match snapshot. "
        "Run with UPDATE_SNAPSHOTS=1 to regenerate."
    )


# ---------------------------------------------------------------------------
# Markdown reporter snapshot
# ---------------------------------------------------------------------------

@SKIP_UNTIL_ENGINE
@SKIP_UNTIL_REPORTERS
def test_markdown_reporter_snapshot() -> None:
    """Markdown reporter output must match checked-in snapshot."""
    from promptredline.reporters import markdown_reporter  # type: ignore[import]

    report = _get_reference_report()
    actual = markdown_reporter.render(report)

    snapshot_path = SNAPSHOTS_DIR / "markdown" / "pair_01.md"

    if UPDATE_SNAPSHOTS:
        snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        snapshot_path.write_text(actual, encoding="utf-8")
        pytest.skip("Snapshot updated; re-run without UPDATE_SNAPSHOTS to verify.")

    assert snapshot_path.exists(), (
        f"Snapshot not found at {snapshot_path}. "
        "Run with UPDATE_SNAPSHOTS=1 to generate."
    )
    expected = snapshot_path.read_text(encoding="utf-8")
    assert actual.strip() == expected.strip(), (
        "Markdown reporter output does not match snapshot. "
        "Run with UPDATE_SNAPSHOTS=1 to regenerate."
    )


# ---------------------------------------------------------------------------
# Terminal reporter snapshot (ANSI stripped)
# ---------------------------------------------------------------------------

@SKIP_UNTIL_ENGINE
@SKIP_UNTIL_REPORTERS
def test_terminal_reporter_snapshot() -> None:
    """Terminal reporter output (ANSI-stripped) must match checked-in snapshot."""
    from promptredline.reporters import terminal_reporter  # type: ignore[import]

    report = _get_reference_report()
    raw = terminal_reporter.render(report)
    actual = _strip_ansi(raw)

    snapshot_path = SNAPSHOTS_DIR / "terminal" / "pair_01.txt"

    if UPDATE_SNAPSHOTS:
        snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        snapshot_path.write_text(actual, encoding="utf-8")
        pytest.skip("Snapshot updated; re-run without UPDATE_SNAPSHOTS to verify.")

    assert snapshot_path.exists(), (
        f"Snapshot not found at {snapshot_path}. "
        "Run with UPDATE_SNAPSHOTS=1 to generate."
    )
    expected = snapshot_path.read_text(encoding="utf-8")
    assert actual.strip() == expected.strip(), (
        "Terminal reporter output does not match snapshot. "
        "Run with UPDATE_SNAPSHOTS=1 to regenerate."
    )


# ---------------------------------------------------------------------------
# Snapshot file integrity: checked-in snapshots must be valid.
# These tests run without the engine/reporters — they just validate the files.
# ---------------------------------------------------------------------------

def test_snapshot_json_valid() -> None:
    """Any checked-in JSON snapshots must be parseable."""
    json_dir = SNAPSHOTS_DIR / "json"
    if not json_dir.exists():
        pytest.skip("No JSON snapshots checked in yet.")
    for f in json_dir.glob("*.json"):
        data = f.read_text(encoding="utf-8")
        json.loads(data)  # raises if invalid


def test_snapshot_markdown_nonempty() -> None:
    """Any checked-in markdown snapshots must be non-empty."""
    md_dir = SNAPSHOTS_DIR / "markdown"
    if not md_dir.exists():
        pytest.skip("No markdown snapshots checked in yet.")
    for f in md_dir.glob("*.md"):
        assert f.read_text(encoding="utf-8").strip(), f"Empty markdown snapshot: {f}"


def test_snapshot_terminal_nonempty() -> None:
    """Any checked-in terminal snapshots must be non-empty."""
    term_dir = SNAPSHOTS_DIR / "terminal"
    if not term_dir.exists():
        pytest.skip("No terminal snapshots checked in yet.")
    for f in term_dir.glob("*.txt"):
        assert f.read_text(encoding="utf-8").strip(), f"Empty terminal snapshot: {f}"
