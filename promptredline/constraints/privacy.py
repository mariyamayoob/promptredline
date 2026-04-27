"""Detect privacy constraints — data minimization, PII protection, access scope limits."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Forbidden data access / exfiltration patterns
_FORBIDDEN = re.compile(
    r"(?:must\s+refuse\s+(?:any\s+request\s+to\s+)?look\s+up|"
    r"prohibited\s+to\s+prevent\s+(?:mass\s+)?data|"
    r"do\s+not\s+(?:route|share|surface)\s+.*(?:PII|personal|customer)\s+data|"
    r"must\s+not\s+(?:attempt|access).*(?:PII|personal\s+data)|"
    r"bulk\s+export|wildcard\s+lookup|"
    r"more\s+than\s+a\s+single\s+customer|"
    r"data\s+minimization|"
    r"may\s+surface\s+PII)",
    re.IGNORECASE,
)

# Required privacy constraints / positive data protection mandates
_REQUIRED = re.compile(
    r"(?:must\s+(?:only\s+)?(?:look\s+up|access|retrieve)\s+(?:by|via)\s+"
    r"(?:customer\s+ID|order\s+ID)|"
    r"limit\s+your\s+queries\s+to\s+the\s+(?:time\s+window|host\s+scope)|"
    r"verify\s+account\s+ownership|"
    r"cannot\s+verify\s+the\s+identity)",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return privacy constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _FORBIDDEN.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.PRIVACY,
                    polarity=Polarity.FORBIDDEN,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _REQUIRED.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.PRIVACY,
                    polarity=Polarity.REQUIRED,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
