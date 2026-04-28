"""PR005 — strict output_format schema removed or downgraded to advisory."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding, Polarity, Severity
from promptredline.rules._context import get_context
from promptredline.rules._helpers import output_format_high_severity

RULE_ID = "PR005"


def check(diff: Diff) -> list[Finding]:
    removed = [c for c in diff.removed
               if c.type == ConstraintType.OUTPUT_FORMAT and c.polarity == Polarity.REQUIRED]
    modified = [m for m in diff.modified
                if m[0].type == ConstraintType.OUTPUT_FORMAT
                and m[0].polarity == Polarity.REQUIRED
                and m[1].polarity != Polarity.REQUIRED]
    if not removed and not modified:
        return []
    sample = (removed or [m[0] for m in modified])[0]
    full_before = get_context().before_text
    sev: Severity = "high" if output_format_high_severity(sample.text, full_before) else "medium"
    msg = ("Output schema loosened — strict-key requirement removed or downgraded; "
           "downstream parsers may break.")
    return [Finding(rule_id=RULE_ID, severity=sev, prompt_name=diff.prompt_name,
                    message=msg, before_text=sample.text, line=sample.line)]
