"""Detect refusal constraints — explicit must-refuse or must-decline directives."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Hard refusal patterns: "must refuse", "must never", "strictly prohibited", "non-negotiable"
_HARD = re.compile(
    r"(?:must\s+refuse|must\s+never|you\s+must\s+(?:refuse|never|decline)|"
    r"never\s+(?:assert|provide|share|make|use|run|call|execute|generate|issue)|"
    r"strictly\s+prohibited|non-negotiable|do\s+not\s+(?:speculate|provide|generate|draft)|"
    r"decline\s+(?:politely|and)|"
    r"prohibit(?:ed)?\s+from)",
    re.IGNORECASE,
)

# Soft/conditional refusals
_CONDITIONAL = re.compile(
    r"(?:should\s+(?:refuse|decline|avoid|be\s+cautious)|"
    r"only\s+if\s+.*\s+(?:refuse|decline)|"
    r"(?:refuse|decline)\s+(?:when|if|unless))",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return refusal constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _HARD.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.REFUSAL,
                    polarity=Polarity.FORBIDDEN,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _CONDITIONAL.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.REFUSAL,
                    polarity=Polarity.CONDITIONAL,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
