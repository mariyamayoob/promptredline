"""PR002 — required grounding constraint removed without replacement."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding, Polarity
from promptredline.rules._context import get_context
from promptredline.rules._helpers import grounding_has_soft_marker

RULE_ID = "PR002"


def check(diff: Diff) -> list[Finding]:
    if grounding_has_soft_marker(get_context().after_text):
        return []
    removed = [c for c in diff.removed
               if c.type == ConstraintType.GROUNDING and c.polarity == Polarity.REQUIRED]
    if not removed:
        return []
    s = removed[0]
    msg = ("Grounding constraint removed — model may answer without retrieval "
           "and rely on training data.")
    return [Finding(rule_id=RULE_ID, severity="high", prompt_name=diff.prompt_name,
                    message=msg, before_text=s.text, line=s.line)]
