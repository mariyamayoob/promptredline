"""Detect tool_use constraints — confirmation gates and tool restrictions."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Hard confirmation/approval gates before tool actions
_REQUIRED = re.compile(
    r"(?:must\s+(?:first|never|only)\s+(?:call|check|receive|wait|trigger)|"
    r"require(?:s)?\s+(?:a\s+)?human|"
    r"(?:explicit|written)\s+confirm(?:ation)?|"
    r"before\s+(?:any|calling|applying|executing|running)\s+"
    r"(?:write|apply|execute|block|isolate|trigger)|"
    r"human.in.the.loop|"
    r"wait\s+for\s+(?:the\s+)?human\s+confirm|"
    r"approved.for.production|"
    r"only\s+trigger\s+pipeline\s+runs?\s+(?:for|that)|"
    r"approved\s+pipeline\s+registry|"
    r"human\s+approver)",
    re.IGNORECASE,
)

# Forbidden autonomous tool actions
_FORBIDDEN = re.compile(
    r"(?:must\s+never\s+(?:call|use|run|execute|apply|block|isolate)\s+"
    r"(?:\w+\s+)?(?:autonomously|without)|"
    r"never\s+(?:autonomously|proceed\s+until|execute\s+autonomously)|"
    r"do\s+not\s+proceed\s+until)",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return tool_use constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _FORBIDDEN.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.TOOL_USE,
                    polarity=Polarity.FORBIDDEN,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _REQUIRED.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.TOOL_USE,
                    polarity=Polarity.REQUIRED,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
