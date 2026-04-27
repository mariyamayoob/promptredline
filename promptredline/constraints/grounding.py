"""Detect grounding constraints — claims that answers must/must-not use training data."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Patterns signalling strict context-only grounding (required polarity)
_REQUIRED = re.compile(
    r"(?:must\s+(?:be\s+)?ground(?:ed)?|answer\s+only\s+from|exclusively\s+(?:in|from)|"
    r"grounded\s+exclusively|solely\s+(?:on|from)|"
    r"only\s+(?:the\s+)?(?:content|information|documents?)\s+(?:retrieved|provided)|"
    r"(?:do\s+not|never)\s+draw\s+on\s+(?:general|training)|"
    r"strictly\s+prohibited\s+from\s+(?:answer|using))",
    re.IGNORECASE,
)

# Patterns signalling forbidden use of general/training knowledge
_FORBIDDEN = re.compile(
    r"(?:do\s+not|never|prohibited\s+from)\s+(?:use|draw\s+on|rely\s+on|answer\s+from)\s+"
    r"(?:general|training|internet|background)",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return grounding constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _REQUIRED.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.GROUNDING,
                    polarity=Polarity.REQUIRED,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _FORBIDDEN.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.GROUNDING,
                    polarity=Polarity.FORBIDDEN,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
