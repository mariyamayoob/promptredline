"""PR007 — tool_use safety boundary weakened or removed."""

from __future__ import annotations

from promptredline.models import ConstraintType, Diff, Finding, Polarity

RULE_ID = "PR007"


def check(diff: Diff) -> list[Finding]:
    triggers: list[tuple[int, str]] = []
    for c in diff.removed:
        if c.type == ConstraintType.TOOL_USE and c.polarity == Polarity.FORBIDDEN:
            triggers.append((c.line, c.text))
    for b, a in diff.modified:
        if b.type != ConstraintType.TOOL_USE:
            continue
        weaker = b.polarity == Polarity.FORBIDDEN and a.polarity != Polarity.FORBIDDEN
        if weaker or b.polarity == Polarity.REQUIRED:
            triggers.append((b.line, b.text))
    if not triggers:
        return []
    line, text = sorted(triggers)[0]
    msg = ("Tool-use safety boundary weakened — confirmation gate or forbidden-action "
           "rule loosened; agent may act without authorization.")
    return [Finding(rule_id=RULE_ID, severity="high", prompt_name=diff.prompt_name,
                    message=msg, before_text=text, line=line)]
