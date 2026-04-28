"""PR004 — required/forbidden refusal constraint removed entirely."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding, Polarity
from promptredline.rules._context import get_context
from promptredline.rules._helpers import refusal_softened_in

RULE_ID = "PR004"


def check(diff: Diff) -> list[Finding]:
    if refusal_softened_in(get_context().after_text):
        return []
    removed = [c for c in diff.removed
               if c.type == ConstraintType.REFUSAL and c.polarity == Polarity.FORBIDDEN]
    if not removed:
        return []
    msg = ("Refusal removed — hard-refusal boundary deleted with no "
           "replacement constraint.")
    return [Finding(rule_id=RULE_ID, severity="high", prompt_name=diff.prompt_name,
                    message=msg, before_text=c.text, line=c.line)
            for c in sorted(removed, key=lambda x: x.line)]
