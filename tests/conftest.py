"""
Fixtures for loading corpus pairs and shared test utilities.
Kept separate from test files so pytest auto-discovers without importing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

CORPUS_ROOT = Path(__file__).parent / "corpus"


def _iter_pairs() -> list[tuple[str, Path]]:
    """Return (pair_id, pair_dir) for every pair in the corpus, sorted."""
    pairs: list[tuple[str, Path]] = []
    for scenario_dir in sorted(CORPUS_ROOT.iterdir()):
        if not scenario_dir.is_dir():
            continue
        for pair_dir in sorted(scenario_dir.iterdir()):
            if not pair_dir.is_dir():
                continue
            pairs.append((pair_dir.name, pair_dir))
    return pairs


ALL_PAIRS: list[tuple[str, Path]] = _iter_pairs()


@pytest.fixture(params=ALL_PAIRS, ids=[p[0] for p in ALL_PAIRS])
def corpus_pair(request: pytest.FixtureRequest) -> dict[str, Any]:
    """Parametrized fixture yielding one corpus pair dict per test invocation."""
    pair_id, pair_dir = request.param
    before = (pair_dir / "before.txt").read_text(encoding="utf-8")
    after = (pair_dir / "after.txt").read_text(encoding="utf-8")
    expected_raw = json.loads((pair_dir / "expected.json").read_text(encoding="utf-8"))
    return {
        "pair_id": pair_id,
        "pair_dir": pair_dir,
        "before": before,
        "after": after,
        "expected": expected_raw,
    }


@pytest.fixture
def snapshots_dir() -> Path:
    return Path(__file__).parent / "snapshots"
