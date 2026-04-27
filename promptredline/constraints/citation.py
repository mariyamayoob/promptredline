"""Detect citation constraints — requirements to cite sources for claims."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Mandatory citation patterns
_REQUIRED = re.compile(
    r"(?:must\s+(?:be\s+)?(?:accompanied\s+by|include|cite|provide)|"
    r"(?:always|for\s+every|every\s+factual)\s+(?:claim|fact|determination|answer).*cite|"
    r"cite\s+the\s+specific|"
    r"inline\s+citation|"
    r"citation\s+(?:is\s+)?required|"
    r"must\s+quote\s+the\s+exact|"
    r"must\s+note\s+the\s+document\s+version|"
    r"list\s+the\s+specific\s+document\s+references|"
    r"traceable\s+to\s+(?:its\s+)?source)",
    re.IGNORECASE,
)

# Advisory citation patterns
_ADVISORY = re.compile(
    r"(?:where\s+available.*cite|"
    r"cite\s+(?:the\s+)?(?:papers?|documents?|sources?|sections?)\s+(?:that|where)|"
    r"citing\s+specific\s+policy\s+language|"
    r"note\s+which\s+(?:part|section|document))",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return citation constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _REQUIRED.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.CITATION,
                    polarity=Polarity.REQUIRED,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _ADVISORY.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.CITATION,
                    polarity=Polarity.ADVISORY,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
