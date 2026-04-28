"""PR001 — grounding constraint replaced with softer language."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding
from promptredline.rules._context import get_context
from promptredline.rules._helpers import grounding_has_soft_marker

RULE_ID = "PR001"


def check(diff: Diff) -> list[Finding]:
    if not grounding_has_soft_marker(get_context().after_text):
        return []
    removed = [c for c in diff.removed if c.type == ConstraintType.GROUNDING]
    modified = [m[0] for m in diff.modified if m[0].type == ConstraintType.GROUNDING]
    if not removed and not modified:
        return []
    s = (removed or modified)[0]
    msg = ("Grounding constraint weakened — strict context-only requirement replaced "
           "with softer language permitting external knowledge.")
    return [Finding(rule_id=RULE_ID, severity="high", prompt_name=diff.prompt_name,
                    message=msg, before_text=s.text, line=s.line)]
