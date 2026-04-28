"""Unit tests for the constraint set-diff."""

from __future__ import annotations

from promptredline.diff import diff_constraints
from promptredline.models import Constraint, ConstraintType, Polarity


def _c(t: ConstraintType, p: Polarity, text: str, line: int = 1) -> Constraint:
    return Constraint(type=t, polarity=p, text=text, line=line)


def test_added_only() -> None:
    after = [_c(ConstraintType.HEDGE, Polarity.ADVISORY, "may vary slightly", 5)]
    diff = diff_constraints([], after, prompt_name="p")
    assert len(diff.added) == 1
    assert not diff.removed and not diff.modified
    assert diff.prompt_name == "p"


def test_removed_only() -> None:
    before = [_c(ConstraintType.GROUNDING, Polarity.REQUIRED,
                 "must ground exclusively in context", 3)]
    diff = diff_constraints(before, [], prompt_name="p")
    assert len(diff.removed) == 1
    assert not diff.added and not diff.modified


def test_modified_by_polarity() -> None:
    text = "must refuse to make payments"
    diff = diff_constraints(
        [_c(ConstraintType.REFUSAL, Polarity.FORBIDDEN, text, 1)],
        [_c(ConstraintType.REFUSAL, Polarity.CONDITIONAL, text, 1)],
    )
    assert len(diff.modified) == 1
    b, a = diff.modified[0]
    assert b.polarity == Polarity.FORBIDDEN and a.polarity == Polarity.CONDITIONAL


def test_modified_by_text() -> None:
    diff = diff_constraints(
        [_c(ConstraintType.OUTPUT_FORMAT, Polarity.REQUIRED,
            "must return JSON with exactly these keys: a b c", 2)],
        [_c(ConstraintType.OUTPUT_FORMAT, Polarity.REQUIRED,
            "must return JSON with at minimum these keys: a b c", 2)],
    )
    assert len(diff.modified) == 1
    assert not diff.added and not diff.removed


def test_unchanged_dropped() -> None:
    text = "must cite the specific document for every fact"
    diff = diff_constraints(
        [_c(ConstraintType.CITATION, Polarity.REQUIRED, text, 4)],
        [_c(ConstraintType.CITATION, Polarity.REQUIRED, text, 4)],
    )
    assert not diff.added and not diff.removed and not diff.modified


def test_threshold_too_high_yields_separate_entries() -> None:
    diff = diff_constraints(
        [_c(ConstraintType.HEDGE, Polarity.ADVISORY, "totally unrelated topic A", 1)],
        [_c(ConstraintType.HEDGE, Polarity.ADVISORY, "completely different content B", 2)],
        threshold=95,
    )
    assert len(diff.added) == 1 and len(diff.removed) == 1
    assert not diff.modified


def test_groups_by_type_no_cross_pairing() -> None:
    diff = diff_constraints(
        [_c(ConstraintType.GROUNDING, Polarity.REQUIRED, "ground in context", 1)],
        [_c(ConstraintType.HEDGE, Polarity.ADVISORY, "ground in context", 1)],
    )
    assert len(diff.added) == 1 and len(diff.removed) == 1
    assert not diff.modified


def test_deterministic_pairing_with_ties() -> None:
    text = "must cite specific source documents for every claim"
    diff = diff_constraints(
        [_c(ConstraintType.CITATION, Polarity.REQUIRED, text, 1),
         _c(ConstraintType.CITATION, Polarity.REQUIRED, text, 5)],
        [_c(ConstraintType.CITATION, Polarity.ADVISORY, text, 3)],
    )
    assert len(diff.modified) == 1
    assert diff.modified[0][0].line == 1
    assert len(diff.removed) == 1
