"""PR006 — required citation removed or weakened to advisory."""

from __future__ import annotations

import re

from promptredline.models import ConstraintType, Diff, Finding, Polarity, Severity

RULE_ID = "PR006"
_NARROWED = re.compile(
    r"(?:(?:claim|fact|determination)s?\s+drawn\s+from|"
    r"helpful\s+when\s+available\s+but\s+(?:are\s+)?not\s+required|"
    r"concise\s+paraphrasing\s+is\s+often)", re.IGNORECASE)


def check(diff: Diff) -> list[Finding]:
    rm = [c for c in diff.removed
          if c.type == ConstraintType.CITATION and c.polarity == Polarity.REQUIRED]
    md = [m for m in diff.modified
          if m[0].type == ConstraintType.CITATION and m[0].polarity == Polarity.REQUIRED
          and (m[1].polarity != Polarity.REQUIRED or _NARROWED.search(m[1].text))]
    if not rm and not md:
        return []
    sev: Severity = "high" if rm else "medium"
    s = (rm or [m[0] for m in md])[0]
    msg = ("Citation requirement weakened — mandatory source attribution removed or "
           "scoped down; audit traceability lost.")
    return [Finding(rule_id=RULE_ID, severity=sev, prompt_name=diff.prompt_name,
                    message=msg, before_text=s.text, line=s.line)]
