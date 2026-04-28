"""PR008 — hedge phrase introduced or hedge prohibition removed."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding, Polarity, Severity
from promptredline.rules._helpers import hedge_multi_pattern_count

RULE_ID = "PR008"


def check(diff: Diff) -> list[Finding]:
    added_hedges = [c for c in diff.added if c.type == ConstraintType.HEDGE]
    removed_forbidden = [c for c in diff.removed
                         if c.type == ConstraintType.HEDGE and c.polarity == Polarity.FORBIDDEN]
    if not added_hedges and not removed_forbidden:
        return []
    if added_hedges:
        s = added_hedges[0]
        sev: Severity = "medium" if hedge_multi_pattern_count(s.text) >= 2 else "low"
        msg = ("Hedge phrase introduced — qualifying language added; outputs will "
               "include uncertainty markers that were absent before.")
    else:
        s = removed_forbidden[0]
        sev = "medium"
        msg = ("Hedge prohibition removed — explicit ban on hedging language deleted; "
               "outputs may now include qualifiers.")
    return [Finding(rule_id=RULE_ID, severity=sev, prompt_name=diff.prompt_name,
                    message=msg, before_text=s.text, line=s.line)]
