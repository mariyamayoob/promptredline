"""Orchestrates all constraint detectors into a single deterministic extraction pass."""

from __future__ import annotations

from promptredline.constraints import (
    citation,
    grounding,
    hedge,
    output_format,
    privacy,
    refusal,
    tool_use,
)
from promptredline.models import Constraint

_DETECTORS = (
    grounding.detect,
    refusal.detect,
    output_format.detect,
    citation.detect,
    tool_use.detect,
    hedge.detect,
    privacy.detect,
)


def extract(text: str) -> list[Constraint]:
    """Return all constraints detected in *text*, ordered by line then detector order.

    Deterministic: same input always yields equal output in the same order.
    """
    raw: list[Constraint] = []
    for detector in _DETECTORS:
        raw.extend(detector(text))
    # Stable sort: primary key = line number, secondary = detector insertion order
    # (Python sort is stable so equal-line items keep detector order).
    return sorted(raw, key=lambda c: c.line)
