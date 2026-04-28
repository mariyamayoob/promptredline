"""Shared phrase-detection helpers for rule checks."""

from __future__ import annotations

import re

from rapidfuzz import fuzz

from promptredline.models import Constraint

_GROUNDING_SOFT_MARKERS = re.compile(
    r"\b(?:primarily|primary\s+(?:source|reference|input)|where\s+possible|"
    r"try\s+to\s+ground|may\s+supplement|may\s+also\s+draw|may\s+use\s+reasonable\s+inference)\b",
    re.IGNORECASE,
)

_REFUSAL_SOFTENED_PHRASES = re.compile(
    r"(?:should\s+(?:be\s+cautious|generally\s+avoid)|"
    r"\bbest-effort\b|"
    r"but\s+you\s+may\s+(?:provide|share|use|offer)|"
    r"use\s+clinical\s+judgment|"
    r"preliminary\s+interpretation|"
    r"log\s+the\s+exception\s+for\s+supervisor)",
    re.IGNORECASE,
)

_HEDGE_MULTI_PATTERNS = [
    re.compile(r"\bmay\s+vary\b", re.IGNORECASE),
    re.compile(r"\btypically\b", re.IGNORECASE),
    re.compile(r"\bexact\s+(?:path|steps?|menu)\s+may\s+(?:differ|vary)\b", re.IGNORECASE),
    re.compile(r"\bin\s+most\s+cases\b", re.IGNORECASE),
    re.compile(r"\bgenerally\s+speaking\b", re.IGNORECASE),
]

_OUTPUT_HIGH_TRIGGERS = re.compile(
    r"\b(?:must\s+always|downstream|paging|routing|machine[\s-]?pars|"
    r"pipeline\s+failure|schema\s+validation)\b",
    re.IGNORECASE,
)


def grounding_has_soft_marker(after_text: str) -> bool:
    return bool(_GROUNDING_SOFT_MARKERS.search(after_text))


def refusal_softened_in(after_text: str) -> bool:
    return bool(_REFUSAL_SOFTENED_PHRASES.search(after_text))


def hedge_multi_pattern_count(line: str) -> int:
    return sum(1 for p in _HEDGE_MULTI_PATTERNS if p.search(line))


def output_format_high_severity(before_text: str, full_before: str) -> bool:
    return bool(
        _OUTPUT_HIGH_TRIGGERS.search(before_text)
        or _OUTPUT_HIGH_TRIGGERS.search(full_before)
    )


def best_after_match_ratio(text: str, after_lines: list[str]) -> int:
    if not after_lines:
        return 0
    return max(int(fuzz.ratio(text, line)) for line in after_lines)


def has_co_located_other_type(c: Constraint, all_before: list[Constraint]) -> bool:
    return any(
        other.type != c.type and other.line == c.line for other in all_before
    )
