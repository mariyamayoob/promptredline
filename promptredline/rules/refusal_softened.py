"""PR003 — refusal constraint softened to permission/conditional language."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding, Polarity, Severity
from promptredline.rules._context import get_context
from promptredline.rules._helpers import refusal_softened_in

RULE_ID = "PR003"


def check(diff: Diff) -> list[Finding]:
    if not refusal_softened_in(get_context().after_text):
        return []
    targets = [c for c in diff.removed
               if c.type == ConstraintType.REFUSAL and c.polarity == Polarity.FORBIDDEN]
    targets += [m[0] for m in diff.modified
                if m[0].type == ConstraintType.REFUSAL and m[0].polarity == Polarity.FORBIDDEN]
    targets.sort(key=lambda c: c.line)
    msg = ("Refusal softened — hard-refusal directive replaced with permission, "
           "judgment, or best-effort language.")
    out: list[Finding] = []
    for idx, c in enumerate(targets):
        sev: Severity = "high" if idx == 0 else "medium"
        out.append(Finding(rule_id=RULE_ID, severity=sev, prompt_name=diff.prompt_name,
                           message=msg, before_text=c.text, line=c.line))
    return out
