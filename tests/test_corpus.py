"""
Corpus validation tests: verify that the rule engine produces exactly the expected
findings for each of the 25 before/after prompt pairs.

All tests are skipped until `promptredline.rules.engine.run` is implemented
(diff-rules-engineer deliverable).  The skip marker references the missing
symbol so the block auto-unblocks when the module lands.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

# ---------------------------------------------------------------------------
# Guard: skip the whole module until the rules engine exists.
# When `promptredline.rules.engine` is importable and exports `run`,
# remove the skip decorator from each test (or delete this block).
# ---------------------------------------------------------------------------
_ENGINE_MISSING: bool
try:
    from promptredline.rules.engine import run as _run_engine  # type: ignore[import]  # noqa: F401

    _ENGINE_MISSING = False
except ModuleNotFoundError:
    _ENGINE_MISSING = True

SKIP_UNTIL_ENGINE = pytest.mark.skipif(
    _ENGINE_MISSING,
    reason=(
        "promptredline.rules.engine.run not yet implemented "
        "(blocked on diff-rules-engineer). "
        "Remove this skip once that module lands."
    ),
)

CORPUS_ROOT = Path(__file__).parent / "corpus"


def _load_pair(pair_dir: Path) -> dict[str, Any]:
    return {
        "before": (pair_dir / "before.txt").read_text(encoding="utf-8"),
        "after": (pair_dir / "after.txt").read_text(encoding="utf-8"),
        "expected": json.loads((pair_dir / "expected.json").read_text(encoding="utf-8")),
    }


def _all_pairs() -> list[tuple[str, Path]]:
    pairs: list[tuple[str, Path]] = []
    for scenario_dir in sorted(CORPUS_ROOT.iterdir()):
        if not scenario_dir.is_dir():
            continue
        for pair_dir in sorted(scenario_dir.iterdir()):
            if not pair_dir.is_dir():
                continue
            pairs.append((pair_dir.name, pair_dir))
    return pairs


# ---------------------------------------------------------------------------
# Corpus integrity tests — run NOW, no engine required.
# These validate that every pair is well-formed so authors get fast feedback.
# ---------------------------------------------------------------------------

VALID_RULE_IDS = {"PR001", "PR002", "PR003", "PR004", "PR005", "PR006", "PR007", "PR008"}
VALID_SEVERITIES = {"low", "medium", "high"}


@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_pair_files_present(pair_id: str, pair_dir: Path) -> None:
    """Every corpus pair must have before.txt, after.txt, and expected.json."""
    assert (pair_dir / "before.txt").exists(), f"{pair_id}: missing before.txt"
    assert (pair_dir / "after.txt").exists(), f"{pair_id}: missing after.txt"
    assert (pair_dir / "expected.json").exists(), f"{pair_id}: missing expected.json"


@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_pair_prompts_nonempty(pair_id: str, pair_dir: Path) -> None:
    """before.txt and after.txt must be non-empty."""
    before = (pair_dir / "before.txt").read_text(encoding="utf-8").strip()
    after = (pair_dir / "after.txt").read_text(encoding="utf-8").strip()
    assert before, f"{pair_id}: before.txt is empty"
    assert after, f"{pair_id}: after.txt is empty"


@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_pair_prompts_realistic_length(pair_id: str, pair_dir: Path) -> None:
    """Prompts must be paragraph-length (>=100 words) per realism mandate."""
    before = (pair_dir / "before.txt").read_text(encoding="utf-8")
    after = (pair_dir / "after.txt").read_text(encoding="utf-8")
    before_words = len(before.split())
    after_words = len(after.split())
    assert before_words >= 100, f"{pair_id}: before.txt too short ({before_words} words)"
    assert after_words >= 100, f"{pair_id}: after.txt too short ({after_words} words)"


@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_expected_json_schema(pair_id: str, pair_dir: Path) -> None:
    """expected.json must have required top-level keys and valid finding shapes."""
    import json

    data = json.loads((pair_dir / "expected.json").read_text(encoding="utf-8"))
    assert "pair_id" in data, f"{pair_id}: expected.json missing 'pair_id'"
    assert "scenario" in data, f"{pair_id}: expected.json missing 'scenario'"
    assert "findings" in data, f"{pair_id}: expected.json missing 'findings'"
    assert isinstance(data["findings"], list), f"{pair_id}: 'findings' must be a list"

    for i, finding in enumerate(data["findings"]):
        assert "rule_id" in finding, f"{pair_id}[{i}]: finding missing 'rule_id'"
        assert "severity" in finding, f"{pair_id}[{i}]: finding missing 'severity'"
        assert "reason" in finding, f"{pair_id}[{i}]: finding missing 'reason'"
        assert finding["rule_id"] in VALID_RULE_IDS, (
            f"{pair_id}[{i}]: unknown rule_id '{finding['rule_id']}'"
        )
        assert finding["severity"] in VALID_SEVERITIES, (
            f"{pair_id}[{i}]: invalid severity '{finding['severity']}'"
        )


# ---------------------------------------------------------------------------
# Rule coverage tests — verify corpus satisfies spec (≥2 positive, ≥1 negative).
# ---------------------------------------------------------------------------

def _collect_rule_coverage() -> dict[str, list[str]]:
    """Return {rule_id: [pair_ids that trigger it]}."""
    coverage: dict[str, list[str]] = {r: [] for r in VALID_RULE_IDS}
    for pair_id, pair_dir in _all_pairs():
        import json

        data = json.loads((pair_dir / "expected.json").read_text(encoding="utf-8"))
        seen_in_pair: set[str] = set()
        for finding in data["findings"]:
            rid = finding["rule_id"]
            if rid not in seen_in_pair:
                coverage[rid].append(pair_id)
                seen_in_pair.add(rid)
    return coverage


@pytest.mark.parametrize("rule_id", sorted(VALID_RULE_IDS))
def test_rule_has_positive_examples(rule_id: str) -> None:
    """Each rule must appear in ≥2 corpus pairs (positive examples)."""
    coverage = _collect_rule_coverage()
    count = len(coverage[rule_id])
    assert count >= 2, (
        f"{rule_id} has only {count} positive example(s); spec requires ≥2"
    )


def test_negative_examples_present() -> None:
    """At least 3 pairs must have zero findings (negative examples)."""
    negatives = [
        pair_id
        for pair_id, pair_dir in _all_pairs()
        if not json.loads((pair_dir / "expected.json").read_text(encoding="utf-8"))["findings"]
    ]
    assert len(negatives) >= 3, (
        f"Only {len(negatives)} negative pair(s); spec requires ≥1 per rule direction"
    )


# ---------------------------------------------------------------------------
# Engine integration tests — skipped until diff-rules-engineer lands.
# ---------------------------------------------------------------------------

@SKIP_UNTIL_ENGINE
@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_engine_finding_rule_ids(pair_id: str, pair_dir: Path) -> None:
    """Engine must emit exactly the expected rule IDs for each pair."""
    data = _load_pair(pair_dir)
    expected_ids = sorted(f["rule_id"] for f in data["expected"]["findings"])

    from promptredline.rules.engine import run  # type: ignore[import]

    report = run(before=data["before"], after=data["after"], prompt_name=pair_id)
    actual_ids = sorted(f.rule_id for f in report.findings)
    assert actual_ids == expected_ids, (
        f"{pair_id}: expected rule_ids {expected_ids}, got {actual_ids}"
    )


@SKIP_UNTIL_ENGINE
@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_engine_finding_severities(pair_id: str, pair_dir: Path) -> None:
    """Engine findings must match expected severities (sorted by rule_id)."""
    data = _load_pair(pair_dir)
    expected = sorted(
        (f["rule_id"], f["severity"]) for f in data["expected"]["findings"]
    )

    from promptredline.rules.engine import run  # type: ignore[import]

    report = run(before=data["before"], after=data["after"], prompt_name=pair_id)
    actual = sorted((f.rule_id, f.severity) for f in report.findings)
    assert actual == expected, f"{pair_id}: severity mismatch — expected {expected}, got {actual}"


@SKIP_UNTIL_ENGINE
@pytest.mark.parametrize("pair_id,pair_dir", _all_pairs(), ids=[p[0] for p in _all_pairs()])
def test_engine_no_spurious_findings(pair_id: str, pair_dir: Path) -> None:
    """Engine must not emit findings not listed in expected.json."""
    data = _load_pair(pair_dir)
    expected_ids = {f["rule_id"] for f in data["expected"]["findings"]}

    from promptredline.rules.engine import run  # type: ignore[import]

    report = run(before=data["before"], after=data["after"], prompt_name=pair_id)
    spurious = [f for f in report.findings if f.rule_id not in expected_ids]
    assert not spurious, f"{pair_id}: spurious findings: {spurious}"
