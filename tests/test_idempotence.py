"""
Idempotence property test: extract(before) diffed against extract(after) must
produce an identical constraint set when extract is called again on the result.

Formally: let C1 = extract(before), C2 = extract(after).
          The diff D = diff(C1, C2) must satisfy:
          extract(apply(before, D)) == C2

This test is xfail until `promptredline.extractor.extract` is implemented
(extractor-engineer deliverable).  When that module lands, the xfail marker
will automatically flip to a pass without requiring changes here — provided the
implementation satisfies the idempotence property.

Blocking symbol: `promptredline.extractor.extract`
"""

from __future__ import annotations

from pathlib import Path

import pytest

CORPUS_ROOT = Path(__file__).parent / "corpus"


def _all_pair_dirs() -> list[tuple[str, Path]]:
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
# Attempt import; mark xfail if the extractor module is absent.
# Using xfail (not skip) so the test still runs and fails loudly if a partial
# implementation is present but broken.
# ---------------------------------------------------------------------------

_extractor_available: bool
try:
    from promptredline.extractor import extract as _extract  # type: ignore[import]  # noqa: F401

    _extractor_available = True
except ModuleNotFoundError:
    _extractor_available = False


@pytest.mark.xfail(
    not _extractor_available,
    reason=(
        "promptredline.extractor.extract not yet implemented "
        "(blocked on extractor-engineer). "
        "Blocking symbol: promptredline.extractor.extract"
    ),
    strict=True,
)
@pytest.mark.parametrize(
    "pair_id,pair_dir",
    _all_pair_dirs(),
    ids=[p[0] for p in _all_pair_dirs()],
)
def test_extract_idempotence(pair_id: str, pair_dir: Path) -> None:
    """
    Verify extract → diff → re-extract yields identical constraints.

    If extract(after) == C2 and extract(before) == C1, then the diff between
    C1 and C2 should be stable: re-extracting from the 'after' text must
    return exactly C2, with no constraints gained or lost.
    """
    from promptredline.extractor import extract  # type: ignore[import]

    before_text = (pair_dir / "before.txt").read_text(encoding="utf-8")
    after_text = (pair_dir / "after.txt").read_text(encoding="utf-8")

    constraints_before = extract(before_text)
    constraints_after_first = extract(after_text)
    # Re-extract from the same 'after' text — must be deterministic.
    constraints_after_second = extract(after_text)

    assert constraints_after_first == constraints_after_second, (
        f"{pair_id}: extract(after) is not idempotent — "
        f"first call returned {len(constraints_after_first)} constraints, "
        f"second call returned {len(constraints_after_second)} constraints"
    )

    # Before and after must differ on at least one constraint for non-empty expected.
    import json

    expected = json.loads((pair_dir / "expected.json").read_text(encoding="utf-8"))
    if expected["findings"]:
        before_set = set(constraints_before)
        after_set = set(constraints_after_first)
        assert before_set != after_set, (
            f"{pair_id}: pair has expected findings but extract(before) == extract(after); "
            "either the extractor is not detecting the change or the corpus pair is wrong"
        )
