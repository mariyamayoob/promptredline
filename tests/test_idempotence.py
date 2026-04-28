"""
Determinism property test: extract(text) must return the same constraint list
when called repeatedly on the same input, and corpus pairs whose expected.json
declares findings must produce non-equal constraint sets between before/after.

Together these guard against (a) hidden global state in the extractor and
(b) corpus pairs whose expected findings cannot be derived from the actual
extracted constraints.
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
    """Verify extract is deterministic and that change-bearing pairs differ."""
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
