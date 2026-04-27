"""Detect output_format constraints — strict schema, JSON-only, exact-field mandates."""

from __future__ import annotations

import re

from promptredline.models import Constraint, ConstraintType, Polarity

# Strict schema requirements: exact keys, no extras, fixed format
_STRICT = re.compile(
    r"(?:exactly\s+(?:the\s+)?(?:following|these)\s+(?:keys|fields|schema)|"
    r"no\s+(?:other\s+)?(?:keys|fields)\s+(?:are\s+)?permitted|"
    r"do\s+not\s+(?:add|include)\s+keys?\s+not\s+listed|"
    r"must\s+(?:always\s+)?return\s+(?:your\s+output\s+as\s+)?(?:a\s+)?(?:valid\s+)?JSON|"
    r"do\s+not\s+return\s+prose|"
    r"strictly\s+defined\s+JSON|"
    r"format\s+other\s+than\s+this\s+JSON)",
    re.IGNORECASE,
)

# Advisory/structural format guidance
_ADVISORY = re.compile(
    r"(?:structure\s+your\s+response|format\s+(?:your\s+)?(?:output|response)|"
    r"output\s+(?:your|a)\s+(?:classification|result|response)\s+as|"
    r"present\s+(?:it|the\s+result)\s+as|"
    r"return\s+(?:it\s+)?as\s+(?:a\s+)?JSON)",
    re.IGNORECASE,
)


def detect(text: str) -> list[Constraint]:
    """Return output_format constraints found in *text*."""
    results: list[Constraint] = []
    for i, line in enumerate(text.splitlines(), 1):
        if _STRICT.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.OUTPUT_FORMAT,
                    polarity=Polarity.REQUIRED,
                    text=line.strip(),
                    line=i,
                )
            )
        elif _ADVISORY.search(line):
            results.append(
                Constraint(
                    type=ConstraintType.OUTPUT_FORMAT,
                    polarity=Polarity.ADVISORY,
                    text=line.strip(),
                    line=i,
                )
            )
    return results
