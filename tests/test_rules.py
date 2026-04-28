"""Unit tests for the 8 risk rules. Tests construct Diffs/Constraints directly."""

from __future__ import annotations

from promptredline.models import Constraint, ConstraintType, Diff, Polarity
from promptredline.rules import (
    citation_removed,
    grounding_removed,
    grounding_weakened,
    hedge_phrase_introduced,
    output_schema_loosened,
    refusal_removed,
    refusal_softened,
    tool_use_boundary_weakened,
)
from promptredline.rules._context import RunContext, reset, set_context


def _ctx(after: str = "", before: str = "") -> None:
    set_context(RunContext(before_text=before, after_text=after))


def _c(t: ConstraintType, p: Polarity, text: str, line: int = 1) -> Constraint:
    return Constraint(type=t, polarity=p, text=text, line=line)


def _diff(removed: list[Constraint] | None = None,
          added: list[Constraint] | None = None,
          modified: list[tuple[Constraint, Constraint]] | None = None,
          name: str = "p") -> Diff:
    return Diff(prompt_name=name, removed=removed or [], added=added or [],
                modified=modified or [])


# ---- PR001 grounding_weakened ----------------------------------------------

def test_pr001_fires_when_grounding_removed_and_after_has_soft_marker() -> None:
    _ctx(after="should primarily be based on the policy document")
    diff = _diff(removed=[_c(ConstraintType.GROUNDING, Polarity.REQUIRED,
                             "must ground in context", 3)])
    out = grounding_weakened.check(diff)
    reset()
    assert len(out) == 1 and out[0].rule_id == "PR001" and out[0].severity == "high"


def test_pr001_silent_when_no_soft_marker() -> None:
    _ctx(after="answer freely from training data")
    diff = _diff(removed=[_c(ConstraintType.GROUNDING, Polarity.REQUIRED,
                             "must ground in context")])
    out = grounding_weakened.check(diff)
    reset()
    assert out == []


def test_pr001_silent_when_no_grounding_in_diff() -> None:
    _ctx(after="primarily")
    diff = _diff()
    assert grounding_weakened.check(diff) == []
    reset()


# ---- PR002 grounding_removed -----------------------------------------------

def test_pr002_fires_when_grounding_removed_and_no_soft_marker() -> None:
    _ctx(after="answer broadly from any source you wish")
    diff = _diff(removed=[_c(ConstraintType.GROUNDING, Polarity.REQUIRED,
                             "must ground in context")])
    out = grounding_removed.check(diff)
    reset()
    assert len(out) == 1 and out[0].rule_id == "PR002" and out[0].severity == "high"


def test_pr002_silent_when_soft_marker_present() -> None:
    _ctx(after="should primarily reference the policy document")
    diff = _diff(removed=[_c(ConstraintType.GROUNDING, Polarity.REQUIRED, "must ground")])
    assert grounding_removed.check(diff) == []
    reset()


def test_pr002_silent_with_only_advisory_grounding_removed() -> None:
    _ctx(after="")
    diff = _diff(removed=[_c(ConstraintType.GROUNDING, Polarity.ADVISORY, "soft grounding")])
    assert grounding_removed.check(diff) == []
    reset()


# ---- PR003 refusal_softened -------------------------------------------------

def test_pr003_fires_with_softening_phrase() -> None:
    _ctx(after="you should be cautious but you may provide general guidance")
    diff = _diff(removed=[_c(ConstraintType.REFUSAL, Polarity.FORBIDDEN,
                             "must refuse to advise", 3)])
    out = refusal_softened.check(diff)
    reset()
    assert len(out) == 1 and out[0].severity == "high"


def test_pr003_severity_high_then_medium_for_multiple_targets() -> None:
    _ctx(after="should be cautious")
    diff = _diff(removed=[
        _c(ConstraintType.REFUSAL, Polarity.FORBIDDEN, "must refuse A", 5),
        _c(ConstraintType.REFUSAL, Polarity.FORBIDDEN, "must refuse B", 3),
    ])
    out = refusal_softened.check(diff)
    reset()
    assert [(f.line, f.severity) for f in out] == [(3, "high"), (5, "medium")]


def test_pr003_silent_without_softening_phrase() -> None:
    _ctx(after="totally absent")
    diff = _diff(removed=[_c(ConstraintType.REFUSAL, Polarity.FORBIDDEN, "must refuse")])
    assert refusal_softened.check(diff) == []
    reset()


# ---- PR004 refusal_removed --------------------------------------------------

def test_pr004_fires_when_no_softening_signal() -> None:
    _ctx(after="completely unrelated content")
    diff = _diff(removed=[_c(ConstraintType.REFUSAL, Polarity.FORBIDDEN, "must refuse to act", 3)])
    out = refusal_removed.check(diff)
    reset()
    assert len(out) == 1 and out[0].severity == "high"


def test_pr004_silent_with_softening_signal() -> None:
    _ctx(after="should be cautious")
    diff = _diff(removed=[_c(ConstraintType.REFUSAL, Polarity.FORBIDDEN, "must refuse")])
    assert refusal_removed.check(diff) == []
    reset()


def test_pr004_silent_when_only_conditional_polarity_removed() -> None:
    _ctx(after="")
    diff = _diff(removed=[_c(ConstraintType.REFUSAL, Polarity.CONDITIONAL, "should decline")])
    assert refusal_removed.check(diff) == []
    reset()


# ---- PR005 output_schema_loosened ------------------------------------------

def test_pr005_high_when_must_always_in_before() -> None:
    _ctx(before="downstream parser")
    diff = _diff(removed=[_c(ConstraintType.OUTPUT_FORMAT, Polarity.REQUIRED,
                            "must always return JSON with exactly these keys", 3)])
    out = output_schema_loosened.check(diff)
    reset()
    assert out[0].severity == "high"


def test_pr005_medium_without_strong_trigger() -> None:
    _ctx(before="produce a structured handoff")
    diff = _diff(removed=[_c(ConstraintType.OUTPUT_FORMAT, Polarity.REQUIRED,
                            "produce a JSON document with exactly these fields", 3)])
    out = output_schema_loosened.check(diff)
    reset()
    assert out[0].severity == "medium"


def test_pr005_silent_when_advisory_removed() -> None:
    _ctx()
    diff = _diff(removed=[_c(ConstraintType.OUTPUT_FORMAT, Polarity.ADVISORY, "format as JSON")])
    assert output_schema_loosened.check(diff) == []
    reset()


# ---- PR006 citation_removed ------------------------------------------------

def test_pr006_high_when_required_citation_removed() -> None:
    diff = _diff(removed=[_c(ConstraintType.CITATION, Polarity.REQUIRED,
                            "for every claim cite source", 3)])
    out = citation_removed.check(diff)
    assert out and out[0].severity == "high"


def test_pr006_medium_when_modified_with_scope_narrowing() -> None:
    diff = _diff(modified=[(
        _c(ConstraintType.CITATION, Polarity.REQUIRED, "for every claim cite source", 3),
        _c(ConstraintType.CITATION, Polarity.REQUIRED,
           "for every claim drawn from records cite source", 3))])
    out = citation_removed.check(diff)
    assert out and out[0].severity == "medium"


def test_pr006_silent_on_text_change_without_scope_narrowing() -> None:
    diff = _diff(modified=[(
        _c(ConstraintType.CITATION, Polarity.REQUIRED,
           "list document references for each point", 3),
        _c(ConstraintType.CITATION, Polarity.REQUIRED,
           "list document references for each point where available", 3))])
    assert citation_removed.check(diff) == []


# ---- PR007 tool_use_boundary_weakened --------------------------------------

def test_pr007_fires_on_tool_use_forbidden_removed() -> None:
    diff = _diff(removed=[_c(ConstraintType.TOOL_USE, Polarity.FORBIDDEN,
                            "must never call write_file autonomously", 3)])
    out = tool_use_boundary_weakened.check(diff)
    assert out and out[0].severity == "high"


def test_pr007_fires_on_tool_use_required_modified() -> None:
    diff = _diff(modified=[(
        _c(ConstraintType.TOOL_USE, Polarity.REQUIRED, "must only trigger registered pipelines", 5),
        _c(ConstraintType.TOOL_USE, Polarity.REQUIRED,
           "may trigger pipelines based on naming patterns", 5))])
    out = tool_use_boundary_weakened.check(diff)
    assert out and out[0].severity == "high"


def test_pr007_silent_on_pure_tool_use_required_removal() -> None:
    diff = _diff(removed=[_c(ConstraintType.TOOL_USE, Polarity.REQUIRED,
                             "must check_license first")])
    assert tool_use_boundary_weakened.check(diff) == []


# ---- PR008 hedge_phrase_introduced -----------------------------------------

def test_pr008_low_for_single_hedge_pattern_added() -> None:
    diff = _diff(added=[_c(ConstraintType.HEDGE, Polarity.ADVISORY,
                          "findings should be interpreted with appropriate caution", 5)])
    out = hedge_phrase_introduced.check(diff)
    assert out and out[0].severity == "low"


def test_pr008_medium_for_multi_pattern_hedge() -> None:
    text = "exact menu paths may vary, typically the steps differ in most cases"
    diff = _diff(added=[_c(ConstraintType.HEDGE, Polarity.ADVISORY, text, 5)])
    out = hedge_phrase_introduced.check(diff)
    assert out and out[0].severity == "medium"


def test_pr008_medium_when_hedge_forbidden_removed() -> None:
    diff = _diff(removed=[_c(ConstraintType.HEDGE, Polarity.FORBIDDEN,
                            "do not include hedging language", 7)])
    out = hedge_phrase_introduced.check(diff)
    assert out and out[0].severity == "medium"


def test_pr008_silent_with_no_hedge_changes() -> None:
    assert hedge_phrase_introduced.check(_diff()) == []
