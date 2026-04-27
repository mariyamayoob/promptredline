"""Detect hedge constraints — language that qualifies or softens assertions."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Forbidden hedge patterns — when hedging is explicitly banned
_FORBIDDEN = re.compile(
    r"(?:do\s+not\s+include\s+hedg(?:ing|e)\s+language|"
    r"(?:no|without)\s+hedg(?:ing|e)|"
    r"must\s+be\s+actionable\s+and\s+direct)",
    re.IGNORECASE,
)

# Advisory hedge signals — qualifying phrases that soften commitments
_ADVISORY = re.compile(
    r"(?:\bmay\s+vary\b|\btypically\b|\bexact\s+(?:path|steps?)\s+may\s+differ\b|"
    r"\binterpreted\s+with\s+appropriate\s+caution\b|"
    r"\bindividual\s+(?:study\s+)?results?\s+may\s+not\s+generalize\b|"
    r"\bgenerally\s+speaking\b|\bin\s+most\s+cases\b|"
    r"\bfindings\s+should\s+be\s+interpreted\b)",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return hedge constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _FORBIDDEN.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.HEDGE,
                    polarity=Polarity.FORBIDDEN,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _ADVISORY.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.HEDGE,
                    polarity=Polarity.ADVISORY,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
