"""Run extractor + diff + 8 rules and return a Report."""

from __future__ import annotations

from promptredline.diff import diff_constraints
from promptredline.extractor import extract
from promptredline.models import ConstraintType, Diff, Finding, Polarity, Report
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

_RULES = (
    grounding_weakened,
    grounding_removed,
    refusal_softened,
    refusal_removed,
    output_schema_loosened,
    citation_removed,
    tool_use_boundary_weakened,
    hedge_phrase_introduced,
)


def run(before: str, after: str, prompt_name: str) -> Report:
    """Extract, diff, and apply all 8 rules deterministically."""
    diff = diff_constraints(extract(before), extract(after), prompt_name=prompt_name)
    set_context(RunContext(before_text=before, after_text=after, prompt_name=prompt_name))
    try:
        findings: list[Finding] = []
        for module in _RULES:
            findings.extend(module.check(diff))
    finally:
        reset()

    findings = _apply_suppressions(findings, diff)
    findings.sort(key=lambda f: (f.rule_id, f.line if f.line is not None else 0))
    return Report(findings=findings)


def _apply_suppressions(findings: list[Finding], diff: Diff) -> list[Finding]:
    fired = {f.rule_id for f in findings}
    g_lines = _coverage(diff, ConstraintType.GROUNDING) if {"PR001", "PR002"} & fired else set()
    r_lines = _coverage(diff, ConstraintType.REFUSAL) if "PR003" in fired else set()
    t_lines = _coverage(diff, ConstraintType.TOOL_USE) if "PR007" in fired else set()
    out: list[Finding] = []
    for f in findings:
        if f.rule_id == "PR004" and (f.line in g_lines or f.line in t_lines):
            continue
        # A line that triggered PR003 (refusal softened) often also looks like a
        # grounding change because one sentence can carry both constraint types;
        # suppress the grounding finding in that case to avoid double-counting.
        if f.rule_id in {"PR001", "PR002"} and f.line is not None and f.line in r_lines:
            continue
        out.append(f)
    return out


def _coverage(diff: Diff, ctype: ConstraintType) -> set[int]:
    if ctype == ConstraintType.REFUSAL:
        lines = {c.line for c in diff.removed
                 if c.type == ctype and c.polarity == Polarity.FORBIDDEN}
        lines |= {b.line for b, _ in diff.modified
                  if b.type == ctype and b.polarity == Polarity.FORBIDDEN}
        return lines
    lines = {c.line for c in diff.removed if c.type == ctype}
    lines |= {b.line for b, _ in diff.modified if b.type == ctype}
    return lines
